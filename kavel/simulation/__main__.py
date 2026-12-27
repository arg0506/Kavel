"""CLI entrypoint for running the Kavel Anvil intake filter."""

from __future__ import annotations

import argparse
import logging

from kavel.config import load_settings
from kavel.db.store import Store
from kavel.simulation.simulator import DEFAULT_BUY_WETH_WEI, run_intake_filter


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run Anvil buy/sell intake simulations for snapshot_ready pairs."
    )
    parser.add_argument(
        "--buy-weth-wei",
        type=int,
        default=DEFAULT_BUY_WETH_WEI,
        help="Probe buy size in wei (default 0.01 WETH).",
    )
    parser.add_argument(
        "--min-return-ratio",
        type=float,
        default=0.50,
        help="Minimum round-trip WETH return ratio required to pass intake.",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = load_settings()
    with Store(settings.db_path) as store:
        results = run_intake_filter(
            settings,
            store,
            buy_weth_wei=args.buy_weth_wei,
            min_return_ratio=args.min_return_ratio,
        )
        passed = sum(1 for r in results if r.passed)
        logging.info("Intake complete: %d evaluated (%d passed, %d failed)",
                     len(results), passed, len(results) - passed)


if __name__ == "__main__":
    main()
