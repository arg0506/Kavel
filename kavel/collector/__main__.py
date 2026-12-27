"""CLI entrypoint for running the Kavel Base pair collector."""

from __future__ import annotations

import argparse
import logging

from kavel.collector.collector import PairCollector
from kavel.config import load_settings
from kavel.db.store import Store


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect Base Uniswap v2 WETH pairs for Kavel.")
    parser.add_argument("--from-block", type=int, default=None, help="Starting block override.")
    parser.add_argument("--lookback", type=int, default=1000, help="Initial lookback blocks.")
    parser.add_argument("--chunk-size", type=int, default=1000, help="Log query block chunk size.")
    parser.add_argument("--poll-seconds", type=float, default=15.0, help="Poll interval seconds.")
    parser.add_argument("--once", action="store_true", help="Run a single scan + snapshot pass.")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = load_settings()

    with Store(settings.db_path) as store:
        collector = PairCollector(settings, store)
        if args.once:
            summary = collector.run_once(
                from_block=args.from_block,
                lookback_blocks=args.lookback,
                chunk_size=args.chunk_size,
            )
            logging.info("Done: %s", summary)
        else:
            collector.run_forever(
                poll_seconds=args.poll_seconds,
                from_block=args.from_block,
                lookback_blocks=args.lookback,
                chunk_size=args.chunk_size,
            )


if __name__ == "__main__":
    main()
