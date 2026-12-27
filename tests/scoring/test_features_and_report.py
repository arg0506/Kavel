"""Unit tests for on-chain rule baseline feature extraction and go/no-go reporting."""

import pytest

from kavel.config import DEFAULT_BASE_WETH, Settings
from kavel.db import PairRecord, Store
from kavel.neurons import Validator
from kavel.scoring import (
    LabelResult,
    build_go_no_go_report,
    compute_top10_holder_share_from_transfers,
)


def test_top10_holder_share_excludes_pair_and_burn() -> None:
    zero = "0x0000000000000000000000000000000000000000"
    pair = "0xpair"
    whale = "0xwhale"
    retail = [f"0xuser{i}" for i in range(15)]

    transfers: list[tuple[str, str, int]] = [(zero, whale, 500)]
    for u in retail:
        transfers.append((zero, u, 10))
    # Large LP reserve held by pair must be excluded.
    transfers.append((zero, pair, 10_000))

    share = compute_top10_holder_share_from_transfers(
        transfers,
        excluded_addresses={pair, zero},
        top_n=10,
    )
    # Total non-pool supply = 500 + 150 = 650; top 10 = 500 + 9*10 = 590.
    assert share == pytest.approx(590 / 650)


def test_go_no_go_report_summarizes_store() -> None:
    pairs = [
        PairRecord(
            pair_address=f"0x{i:040x}",
            token_address=f"0x{i + 100:040x}",
            weth_address=DEFAULT_BASE_WETH,
            token_is_token0=True,
            created_block=100 + i,
            created_tx=f"0x{i:064x}",
            snapshot_block=550 + i,
            snapshot_weth_wei=2 * 10**18,
            deployer=f"0x{i + 200:040x}",
            funder="0xf1" if i <= 2 else f"0xf{i}",
            status="intake_passed",
        )
        for i in range(1, 5)
    ]
    with Store(":memory:") as store:
        for p in pairs:
            store.upsert_pair(p)
        validator = Validator(Settings(), store)
        validator.create_batch(
            batch_id="b1",
            candidates=pairs,
            selection_block=700,
            selection_block_hash="0x" + "aa" * 32,
        )
        validator.resolve_and_score_batch(
            "b1",
            label_fn=lambda p: LabelResult(
                pair_address=p.pair_address,
                snapshot_block=p.snapshot_block,
                horizon_block=p.snapshot_block + 43200,
                label=1 if p.pair_address.endswith("1") else 0,
                liquidity_pull=p.pair_address.endswith("1"),
                sell_trap=False,
                insider_dump=False,
                evidence={},
            ),
            min_resolved=1,
        )
        report = build_go_no_go_report(store)
        assert report["pairs_total"] == 4
        assert report["resolved_labels"] == 3  # 1 duplicate funder deduped
        assert report["bad_labels"] == 1
        assert report["base_rate"] == pytest.approx(1 / 3)
        assert report["label_reasons"]["liquidity_pull"] == 1
        assert report["max_largest_funder_share"] == pytest.approx(0.5)
