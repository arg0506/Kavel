"""CLI entrypoint for operating the Kavel validator across a batch lifecycle."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import bittensor as bt
from web3 import Web3

from kavel.config import load_settings
from kavel.db.store import Store
from kavel.neurons.validator import MinerEndpoint, Validator
from kavel.scoring.baseline import score_rule_baseline
from kavel.scoring.features import extract_rule_features
from kavel.scoring.labels import Labeler
from kavel.scoring.report import build_go_no_go_report


def _parse_miners(raw: list[str]) -> list[MinerEndpoint]:
    endpoints: list[MinerEndpoint] = []
    for item in raw:
        if "=" not in item:
            raise ValueError(f"Expected HOTKEY=URL, got {item!r}")
        hotkey, url = item.split("=", 1)
        endpoints.append(MinerEndpoint(hotkey=hotkey.strip(), url=url.strip()))
    return endpoints


def main() -> None:
    parser = argparse.ArgumentParser(description="Operate the Kavel validator.")
    parser.add_argument("--db", default=None, help="SQLite path override.")
    parser.add_argument("--no-wallet", action="store_true", help="Skip loading validator wallet.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_batch = sub.add_parser("create-batch", help="Sample intake_passed pairs into a new batch.")
    p_batch.add_argument("--batch-id", required=True)
    p_batch.add_argument("--max-tokens", type=int, default=None)
    p_batch.add_argument("--with-rule-baseline", action="store_true")

    p_commit = sub.add_parser("commit", help="Collect commits from miner endpoints.")
    p_commit.add_argument("--batch-id", required=True)
    p_commit.add_argument("--miner", action="append", required=True, help="HOTKEY=URL")

    p_reveal = sub.add_parser("reveal", help="Collect and verify reveals from miner endpoints.")
    p_reveal.add_argument("--batch-id", required=True)
    p_reveal.add_argument("--miner", action="append", required=True, help="HOTKEY=URL")

    p_resolve = sub.add_parser("resolve", help="Label, score, and compute weights for a batch.")
    p_resolve.add_argument("--batch-id", required=True)
    p_resolve.add_argument("--min-resolved", type=int, default=50)
    p_resolve.add_argument("--min-coverage", type=float, default=0.80)

    p_audit = sub.add_parser("export-audit", help="Export full audit JSON for a batch.")
    p_audit.add_argument("--batch-id", required=True)
    p_audit.add_argument("--out", default=None, help="Optional output JSON file path.")

    sub.add_parser("report", help="Print the go/no-go summary JSON from SQLite.")

    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = load_settings()
    db_path = args.db or settings.db_path
    wallet = (
        None
        if args.no_wallet
        else bt.Wallet(name=settings.bt_validator_wallet, hotkey=settings.bt_validator_hotkey)
    )

    with Store(db_path) as store:
        validator = Validator(settings, store, wallet=wallet)

        if args.command == "report":
            print(json.dumps(build_go_no_go_report(store), indent=2))
            return

        if args.command == "create-batch":
            candidates = store.list_pairs_by_status("intake_passed")
            if not candidates:
                raise SystemExit("No intake_passed pairs available to batch.")
            w3 = Web3(Web3.HTTPProvider(settings.require_archive_rpc_url()))
            latest = int(w3.eth.block_number)
            block_hash = w3.eth.get_block(latest)["hash"].hex()
            if not block_hash.startswith("0x"):
                block_hash = f"0x{block_hash}"
            rule_fn = (
                (lambda p: score_rule_baseline(extract_rule_features(w3, p)))
                if args.with_rule_baseline
                else None
            )
            sample = validator.create_batch(
                batch_id=args.batch_id,
                candidates=candidates,
                selection_block=latest,
                selection_block_hash=block_hash,
                rule_baseline_fn=rule_fn,
                max_tokens=args.max_tokens,
            )
            print(
                json.dumps(
                    {
                        "batch_id": args.batch_id,
                        "selected": len(sample.selected),
                        "largest_funder_share": sample.largest_funder_share,
                        "selection_block": latest,
                    },
                    indent=2,
                )
            )
            return

        if args.command == "commit":
            results = {}
            for miner in _parse_miners(args.miner):
                results[miner.hotkey] = validator.collect_commit(args.batch_id, miner)
            print(json.dumps(results, indent=2))
            return

        if args.command == "reveal":
            results = {}
            for miner in _parse_miners(args.miner):
                results[miner.hotkey] = validator.collect_reveal(args.batch_id, miner)
            print(json.dumps(results, indent=2))
            return

        if args.command == "resolve":
            labeler = Labeler(settings, store)
            resolution = validator.resolve_and_score_batch(
                args.batch_id,
                label_fn=lambda p: labeler.label_pair(p, persist=True),
                min_resolved=args.min_resolved,
                min_coverage=args.min_coverage,
            )
            print(
                json.dumps(
                    {
                        "batch_id": resolution.batch_id,
                        "resolved_tokens": resolution.resolved_tokens,
                        "base_rate": resolution.base_rate,
                        "weights": resolution.weights,
                    },
                    indent=2,
                )
            )
            return

        if args.command == "export-audit":
            audit = validator.export_batch_audit(args.batch_id)
            rendered = json.dumps(audit, indent=2)
            if args.out:
                Path(args.out).write_text(rendered + "\n")
                logging.info("Wrote audit bundle to %s", args.out)
            else:
                print(rendered)


if __name__ == "__main__":
    main()
