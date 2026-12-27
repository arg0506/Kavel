#!/usr/bin/env python3
"""Run a self-contained SYNTHETIC local demo populating data/demo.db.

Never modifies data/kavel.db. Useful for inspecting the full commit-reveal,
scoring, Sybil dedup, and dashboard UI before live 24-hour Base batches resolve.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from kavel.config import DEFAULT_BASE_WETH, Settings
from kavel.db import PairRecord, Store
from kavel.neurons import MinerEndpoint, TokenSpec, Validator, create_miner_app
from kavel.scoring import LabelResult, build_go_no_go_report


def run_demo(db_path: Path = Path("data/demo.db")) -> dict[str, object]:
    if db_path.exists():
        db_path.unlink()

    pairs = [
        PairRecord(
            pair_address=f"0x{i:040x}",
            token_address=f"0x{i + 1000:040x}",
            weth_address=DEFAULT_BASE_WETH,
            token_is_token0=True,
            created_block=10_000 + i * 20,
            created_tx=f"0x{i:064x}",
            snapshot_block=10_450 + i * 20,
            snapshot_weth_wei=(2 + (i % 5)) * 10**18,
            deployer=f"0x{i + 5000:040x}",
            funder=f"0x{i + 9000:040x}",
            status="intake_passed",
        )
        for i in range(1, 11)
    ]
    bad_tokens = {p.token_address.lower() for i, p in enumerate(pairs) if i % 2 == 0}

    def smart_pred(tokens: list[TokenSpec]) -> dict[str, float]:
        return {
            t.address.lower(): (0.88 if t.address.lower() in bad_tokens else 0.14)
            for t in tokens
        }

    def clone_pred(tokens: list[TokenSpec]) -> dict[str, float]:
        return {
            t.address.lower(): (0.878 if t.address.lower() in bad_tokens else 0.142)
            for t in tokens
        }

    def always_rug_pred(tokens: list[TokenSpec]) -> dict[str, float]:
        return {t.address.lower(): 0.99 for t in tokens}

    miners = [
        ("5DemoSmartMiner", smart_pred),
        ("5DemoSybilClone", clone_pred),
        ("5DemoAlwaysRug", always_rug_pred),
    ]

    settings = Settings(bt_netuid=1)
    with Store(db_path) as store:
        for pair in pairs:
            store.upsert_pair(pair)

        validator = Validator(settings, store)
        validator.create_batch(
            batch_id="demo-001",
            candidates=pairs,
            selection_block=12_000,
            selection_block_hash="0x" + "de" * 32,
        )

        for hotkey, pred_fn in miners:
            client = TestClient(
                create_miner_app(hotkey_ss58=hotkey, predictor=pred_fn, require_auth=False)
            )
            local_val = Validator(settings, store, http_client=client)
            ep = MinerEndpoint(hotkey=hotkey, url="http://testserver")
            local_val.collect_commit("demo-001", ep)
            local_val.collect_reveal("demo-001", ep)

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
                evidence={"synthetic_demo": True},
            )

        resolution = validator.resolve_and_score_batch(
            "demo-001",
            label_fn=fake_label,
            min_resolved=10,
            min_coverage=0.80,
        )
        report = build_go_no_go_report(store)
        return {
            "db_path": str(db_path),
            "batch_id": resolution.batch_id,
            "weights": resolution.weights,
            "report": report,
        }


if __name__ == "__main__":
    summary = run_demo()
    print(json.dumps(summary, indent=2))
    print("\nView this synthetic demo live with:")
    print("  .venv/bin/python -m kavel.dashboard --db data/demo.db --port 8080")
