"""CLI entrypoint for block-anchored labelling and go/no-go reporting."""

from __future__ import annotations

import argparse
import json
import logging

from web3 import Web3

from kavel.config import load_settings
from kavel.db.store import Store
from kavel.scoring.labels import Labeler
from kavel.scoring.report import build_go_no_go_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Label resolved pairs or print go/no-go report.")
    parser.add_argument(
        "--report",
        action="store_true",
        help="Print the go/no-go summary JSON from SQLite and exit.",
    )
    parser.add_argument(
        "--statuses",
        default="batched,intake_passed",
        help="Comma-separated pair statuses eligible for labelling.",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = load_settings()

    with Store(settings.db_path) as store:
        if args.report:
            print(json.dumps(build_go_no_go_report(store), indent=2))
            return

        w3 = Web3(Web3.HTTPProvider(settings.require_archive_rpc_url()))
        latest = int(w3.eth.block_number)
        labeler = Labeler(settings, store, archive_w3=w3)

        statuses = [s.strip() for s in args.statuses.split(",") if s.strip()]
        labeled = 0
        for status in statuses:
            for pair in store.list_pairs_by_status(status):
                horizon = pair.snapshot_block + settings.horizon_blocks
                if horizon > latest:
                    continue
                if store.get_label(pair.pair_address) is not None:
                    continue
                result = labeler.label_pair(pair, persist=True)
                labeled += 1
                logging.info(
                    "Labeled %s -> %d (pull=%s, trap=%s, dump=%s)",
                    pair.pair_address,
                    result.label,
                    result.liquidity_pull,
                    result.sell_trap,
                    result.insider_dump,
                )
        logging.info("Labelling complete: %d pairs labeled (latest block %d)", labeled, latest)


if __name__ == "__main__":
    main()
