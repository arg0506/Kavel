#!/usr/bin/env python3
"""Finish resolving and scoring existing batch base-001 in data/kavel.db."""

from __future__ import annotations

import json
import logging

from web3 import Web3

from kavel.config import load_settings
from kavel.db import Store
from kavel.neurons import Validator
from kavel.scoring import Labeler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("resolve_base_001")


def main(batch_id: str = "base-001") -> None:
    settings = load_settings()
    w3 = Web3(Web3.HTTPProvider(settings.require_archive_rpc_url(), request_kwargs={"timeout": 20}))
    with Store(settings.db_path) as store:
        validator = Validator(settings, store)
        labeler = Labeler(settings, store, archive_w3=w3)
        resolution = validator.resolve_and_score_batch(
            batch_id,
            label_fn=lambda p: labeler.label_pair(p, persist=True),
            min_resolved=1,
            min_coverage=0.80,
        )
        audit = validator.export_batch_audit(batch_id)
        print(
            json.dumps(
                {
                    "batch_id": resolution.batch_id,
                    "resolved_tokens": resolution.resolved_tokens,
                    "base_rate": resolution.base_rate,
                    "weights_dry_run": resolution.weights,
                    "labels": {
                        k: {
                            "label": v["label"],
                            "liquidity_pull": v["liquidity_pull"],
                            "sell_trap": v["sell_trap"],
                            "insider_dump": v["insider_dump"],
                        }
                        for k, v in audit["labels"].items()
                    },
                    "scores": audit["scores"],
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
