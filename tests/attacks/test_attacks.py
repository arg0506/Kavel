"""Adversarial and anti-manipulation tests for Kavel."""

import math

import pytest
from fastapi.testclient import TestClient

from kavel.config import DEFAULT_BASE_WETH, Settings
from kavel.db import PairRecord, Store
from kavel.neurons import (
    Validator,
    compute_commit_hash,
    create_miner_app,
    verify_commit_reveal,
)
from kavel.scoring import LabelResult, compute_weights, score_miner


def _pair(idx: int, *, funder: str | None = None) -> PairRecord:
    return PairRecord(
        pair_address=f"0x{idx:040x}",
        token_address=f"0x{idx + 1000:040x}",
        weth_address=DEFAULT_BASE_WETH,
        token_is_token0=True,
        created_block=1000 + idx,
        created_tx=f"0x{idx:064x}",
        snapshot_block=1450 + idx,
        snapshot_weth_wei=2 * 10**18,
        deployer=f"0x{idx + 5000:040x}",
        funder=funder,
        status="intake_passed",
    )


def test_commit_reveal_rejects_tampering_and_wrong_metadata() -> None:
    probs = {"0xaaa": 0.8, "0xbbb": 0.2}
    digest = compute_commit_hash(batch_id="b1", hotkey="hk1", salt="s1", probabilities=probs)

    ok, norm, reason = verify_commit_reveal(
        expected_hash=digest,
        batch_id="b1",
        hotkey="hk1",
        salt="s1",
        probabilities={"0xAAA": 0.8, "0xBBB": 0.2},
    )
    assert ok and reason is None and norm == probs

    # Modified probability fails.
    ok, norm, reason = verify_commit_reveal(
        expected_hash=digest,
        batch_id="b1",
        hotkey="hk1",
        salt="s1",
        probabilities={"0xaaa": 0.79, "0xbbb": 0.2},
    )
    assert not ok and norm is None and reason == "hash_mismatch"

    # Wrong salt fails.
    ok, _, reason = verify_commit_reveal(
        expected_hash=digest,
        batch_id="b1",
        hotkey="hk1",
        salt="wrong",
        probabilities=probs,
    )
    assert not ok and reason == "hash_mismatch"

    # Wrong hotkey fails.
    ok, _, reason = verify_commit_reveal(
        expected_hash=digest,
        batch_id="b1",
        hotkey="hk2",
        salt="s1",
        probabilities=probs,
    )
    assert not ok and reason == "hash_mismatch"


@pytest.mark.parametrize("bad_prob", [-0.1, 1.1, math.nan, math.inf, True])
def test_commit_reveal_rejects_invalid_probabilities(bad_prob: object) -> None:
    ok, norm, reason = verify_commit_reveal(
        expected_hash="0" * 64,
        batch_id="b1",
        hotkey="hk1",
        salt="s1",
        probabilities={"0xaaa": bad_prob},  # type: ignore[dict-item]
    )
    assert not ok and norm is None and reason is not None
    assert reason.startswith("invalid_probabilities")


def test_miner_rejects_unsigned_requests_when_auth_enabled() -> None:
    app = create_miner_app(hotkey_ss58="5TestHotkey", require_auth=True)
    client = TestClient(app)

    resp = client.post(
        "/commit",
        json={"batch_id": "b001", "chain": "base", "tokens": []},
    )
    assert resp.status_code == 401


def test_always_rug_miner_gets_zero_weight_against_base_rate() -> None:
    labels = {f"t{i}": (1 if i % 2 == 0 else 0) for i in range(60)}
    always_rug = {t: 1.0 for t in labels}
    rule_preds = {t: 0.5 for t in labels}

    scored = score_miner(
        "always_rug",
        always_rug,
        labels,
        base_rate=0.5,
        rule_baseline_preds=rule_preds,
    )
    assert scored.miner_brier == pytest.approx(0.5)
    assert scored.reference_brier == pytest.approx(0.25)
    assert scored.skill == 0.0
    assert compute_weights([scored], min_resolved=50) == {}


def test_early_rug_excluded_and_tampered_reveal_treated_as_missing() -> None:
    p_normal = _pair(1, funder="0xf1")
    p_early = _pair(2, funder="0xf2")
    settings = Settings()

    with Store(":memory:") as store:
        store.upsert_pair(p_normal)
        store.upsert_pair(p_early)
        validator = Validator(settings, store)
        validator.create_batch(
            batch_id="b001",
            candidates=[p_normal, p_early],
            selection_block=2000,
            selection_block_hash="0x" + "11" * 32,
        )
        validator.exclude_early_rugs("b001", [p_early.token_address])

        # Store a valid commit hash for a cheater, then save an unverified reveal.
        store.save_commit(batch_id="b001", hotkey="cheater", commit_hash="a" * 64)
        store.save_reveal(
            batch_id="b001",
            hotkey="cheater",
            salt="bad",
            probabilities={p_normal.token_address.lower(): 0.99},
            verified=False,
        )

        def fake_label(pair: PairRecord) -> LabelResult:
            return LabelResult(
                pair_address=pair.pair_address,
                snapshot_block=pair.snapshot_block,
                horizon_block=pair.snapshot_block + settings.horizon_blocks,
                label=1,
                liquidity_pull=True,
                sell_trap=False,
                insider_dump=False,
                evidence={},
            )

        res = validator.resolve_and_score_batch("b001", label_fn=fake_label, min_resolved=1)
        # Early rug was excluded, so only 1 token is scored.
        assert res.resolved_tokens == 1
        assert len(res.miner_scores) == 1
        # Unverified reveal is treated as missing (0.5 -> Brier 0.25, coverage 0.0).
        cheater = res.miner_scores[0]
        assert cheater.coverage == 0.0
        assert cheater.miner_brier == pytest.approx(0.25)
        assert res.weights == {}
