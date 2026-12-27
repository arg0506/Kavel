"""End-to-end test: batch creation -> commit -> reveal -> label -> score -> weights -> audit."""

import pytest
from fastapi.testclient import TestClient

from kavel.config import DEFAULT_BASE_WETH, Settings
from kavel.db import PairRecord, Store
from kavel.neurons import MinerEndpoint, TokenSpec, Validator, create_miner_app
from kavel.scoring import LabelResult


def _pair(idx: int) -> PairRecord:
    return PairRecord(
        pair_address=f"0x{idx:040x}",
        token_address=f"0x{idx + 1000:040x}",
        weth_address=DEFAULT_BASE_WETH,
        token_is_token0=True,
        created_block=1000 + idx,
        created_tx=f"0x{idx:064x}",
        snapshot_block=1450 + idx,
        snapshot_weth_wei=3 * 10**18,
        deployer=f"0x{idx + 5000:040x}",
        funder=f"0x{idx + 9000:040x}",
        status="intake_passed",
    )


def test_full_validator_miner_round() -> None:
    pairs = [_pair(i) for i in range(1, 5)]
    bad_tokens = {pairs[0].token_address.lower(), pairs[2].token_address.lower()}

    def smart_predictor(tokens: list[TokenSpec]) -> dict[str, float]:
        return {
            t.address.lower(): (0.9 if t.address.lower() in bad_tokens else 0.1)
            for t in tokens
        }

    miner_app = create_miner_app(
        hotkey_ss58="5SmartMiner",
        predictor=smart_predictor,
        require_auth=False,
    )
    miner_client = TestClient(miner_app)

    settings = Settings(bt_netuid=1)
    with Store(":memory:") as store:
        for pair in pairs:
            store.upsert_pair(pair)

        validator = Validator(settings, store, http_client=miner_client)
        sample = validator.create_batch(
            batch_id="b042",
            candidates=pairs,
            selection_block=5000,
            selection_block_hash="0x" + "ab" * 32,
        )
        assert len(sample.selected) == 4

        endpoint = MinerEndpoint(hotkey="5SmartMiner", url="http://testserver")
        digest = validator.collect_commit("b042", endpoint)
        assert digest is not None and len(digest) == 64

        verified = validator.collect_reveal("b042", endpoint)
        assert verified is True

        def fake_label(pair: PairRecord) -> LabelResult:
            is_bad = pair.token_address.lower() in bad_tokens
            return LabelResult(
                pair_address=pair.pair_address,
                snapshot_block=pair.snapshot_block,
                horizon_block=pair.snapshot_block + settings.horizon_blocks,
                label=1 if is_bad else 0,
                liquidity_pull=is_bad,
                sell_trap=False,
                insider_dump=False,
                evidence={"mock": True},
            )

        resolution = validator.resolve_and_score_batch(
            "b042",
            label_fn=fake_label,
            min_resolved=4,
            min_coverage=0.80,
        )
        assert resolution.resolved_tokens == 4
        assert resolution.miner_scores[0].miner_brier == pytest.approx(0.01)
        assert resolution.miner_scores[0].skill == pytest.approx(0.24)
        assert resolution.weights == {"5SmartMiner": pytest.approx(1.0)}

        dry_weights = validator.set_weights_on_chain(
            resolution.weights,
            uids_by_hotkey={"5SmartMiner": 7},
            dry_run=True,
        )
        assert dry_weights == {7: pytest.approx(1.0)}

        # Zero-skill fallback routes 100% weight to burn UID 0 (or withholds if None).
        assert validator.set_weights_on_chain(
            {}, uids_by_hotkey={"5SmartMiner": 7}, dry_run=True
        ) == {0: 1.0}
        assert validator.set_weights_on_chain(
            {}, uids_by_hotkey={"5SmartMiner": 7}, burn_uid=None, dry_run=True
        ) == {}
        # Concentrated batches taper excess emission share straight to burn UID 0.
        assert validator.set_weights_on_chain(
            resolution.weights,
            uids_by_hotkey={"5SmartMiner": 7},
            largest_funder_share=0.35,
            dry_run=True,
        ) == {7: pytest.approx(0.5), 0: pytest.approx(0.5)}
        assert validator.set_weights_on_chain(
            resolution.weights,
            uids_by_hotkey={"5SmartMiner": 7},
            largest_funder_share=0.60,
            dry_run=True,
        ) == {0: 1.0}

        audit = validator.export_batch_audit("b042")
        assert audit["batch"]["status"] == "resolved"
        assert len(audit["commits"]) == 1
        assert len(audit["reveals"]) == 1
        assert len(audit["labels"]) == 4
        assert len(audit["scores"]) == 1


def test_miner_persists_commit_across_restart(tmp_path) -> None:
    state_db = tmp_path / "miner_state.db"
    payload = {
        "batch_id": "persist-001",
        "chain": "base",
        "tokens": [{"address": "0x" + "2" * 40, "pair": "0x" + "1" * 40, "snapshot_block": 500}],
    }

    app1 = create_miner_app(
        hotkey_ss58="5PersistMiner",
        predictor=lambda tokens: {t.address.lower(): 0.77 for t in tokens},
        require_auth=False,
        state_db_path=state_db,
    )
    commit_resp = TestClient(app1).post("/commit", json=payload)
    assert commit_resp.status_code == 200
    commit_hash = commit_resp.json()["hash"]

    # Simulate process restart with a brand new FastAPI app sharing state_db.
    app2 = create_miner_app(
        hotkey_ss58="5PersistMiner",
        predictor=lambda tokens: {t.address.lower(): 0.11 for t in tokens},
        require_auth=False,
        state_db_path=state_db,
    )
    client2 = TestClient(app2)
    assert client2.get("/health").json()["persistent_state"] is True
    assert client2.post("/commit", json=payload).json()["hash"] == commit_hash

    reveal_resp = client2.post("/reveal", json={"batch_id": "persist-001"})
    assert reveal_resp.status_code == 200
    assert reveal_resp.json()["probabilities"] == {"0x" + "2" * 40: 0.77}
