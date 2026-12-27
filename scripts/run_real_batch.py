#!/usr/bin/env python3
"""Run a real end-to-end Kavel batch on collected Base Mainnet pairs in data/kavel.db."""

from __future__ import annotations

import json
import logging

import bittensor as bt
from fastapi.testclient import TestClient
from web3 import Web3

from kavel.config import load_settings
from kavel.db import Store
from kavel.neurons import MinerEndpoint, TokenSpec, Validator, create_miner_app
from kavel.scoring import Labeler, extract_rule_features, score_rule_baseline
from kavel.simulation import run_intake_filter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("run_real_batch")


def main(max_candidates: int = 12, batch_id: str = "base-001") -> None:
    settings = load_settings()
    w3 = Web3(Web3.HTTPProvider(settings.require_archive_rpc_url(), request_kwargs={"timeout": 20}))
    latest = int(w3.eth.block_number)
    horizon_cutoff = latest - settings.horizon_blocks - 100

    with Store(settings.db_path) as store:
        ready = [
            p
            for p in store.list_pairs_by_status("snapshot_ready")
            if p.snapshot_block <= horizon_cutoff
        ]
        targets = ready[:max_candidates]
        log.info(
            "Latest block %d; %d resolved-eligible snapshot_ready pairs; evaluating %d",
            latest,
            len(ready),
            len(targets),
        )
        if not targets:
            raise SystemExit("No resolved-eligible snapshot_ready pairs found.")

        # 1. Real Anvil buy/sell intake simulations at snapshot_block.
        intake_results = run_intake_filter(settings, store, pairs=targets)
        passed_pairs = [
            p for p, r in zip(targets, intake_results, strict=True) if r.passed
        ]
        log.info("Intake passed: %d / %d", len(passed_pairs), len(targets))
        if not passed_pairs:
            raise SystemExit("No pairs passed intake simulation in this sample.")

        # 2. Extract real on-chain rule baseline features at snapshot_block.
        rule_probs: dict[str, float] = {}
        rule_feats: dict[str, dict[str, object]] = {}
        for pair in passed_pairs:
            feats = extract_rule_features(w3, pair)
            prob = score_rule_baseline(feats)
            rule_probs[pair.token_address.lower()] = prob
            rule_feats[pair.token_address.lower()] = {
                "owner_renounced": feats.owner_renounced,
                "has_mint_function": feats.has_mint_function,
                "lp_locked_ratio": feats.lp_locked_ratio,
                "top10_holder_share": feats.top10_holder_share,
            }
            log.info(
                "Rule baseline %s -> %.3f %s",
                pair.token_address,
                prob,
                rule_feats[pair.token_address.lower()],
            )

        # 3. Create real batch anchored to a post-launch Base Mainnet block hash.
        sel_block = max(p.snapshot_block for p in passed_pairs) + 5
        sel_hash = w3.eth.get_block(sel_block)["hash"].hex()
        if not sel_hash.startswith("0x"):
            sel_hash = f"0x{sel_hash}"

        val_wallet = bt.Wallet(
            name=settings.bt_validator_wallet,
            hotkey=settings.bt_validator_hotkey,
        )
        miner_wallet = bt.Wallet(name=settings.bt_miner_wallet, hotkey=settings.bt_miner_hotkey)

        validator = Validator(settings, store, wallet=val_wallet)
        sample = validator.create_batch(
            batch_id=batch_id,
            candidates=passed_pairs,
            selection_block=sel_block,
            selection_block_hash=sel_hash,
            rule_baseline_fn=lambda p: rule_probs[p.token_address.lower()],
        )
        for pair in sample.selected:
            tok = pair.token_address.lower()
            store.save_baseline_prediction(
                batch_id=batch_id,
                token_address=pair.token_address,
                model_name="rule_baseline",
                probability=rule_probs[tok],
                features=rule_feats[tok],
            )
        log.info(
            "Created batch %s: %d tokens, largest_funder_share=%.3f",
            batch_id,
            len(sample.selected),
            sample.largest_funder_share,
        )

        # 4. Real bt.http_auth commit & reveal with local Kavel hotkeys.
        def real_miner_pred(tokens: list[TokenSpec]) -> dict[str, float]:
            # Uses validator-comparable snapshot features slightly shifted for testing.
            return {
                t.address.lower(): min(1.0, max(0.0, rule_probs.get(t.address.lower(), 0.5)))
                for t in tokens
            }

        miner_app = create_miner_app(
            hotkey_ss58=miner_wallet.hotkey.ss58_address,
            predictor=real_miner_pred,
            require_auth=True,
            allowed_validators={val_wallet.hotkey.ss58_address},
        )
        val_with_miner = Validator(
            settings,
            store,
            wallet=val_wallet,
            http_client=TestClient(miner_app),
        )
        ep = MinerEndpoint(hotkey=miner_wallet.hotkey.ss58_address, url="http://testserver")
        digest = val_with_miner.collect_commit(batch_id, ep)
        verified = val_with_miner.collect_reveal(batch_id, ep)
        log.info("Signed commit=%s reveal_verified=%s", digest, verified)

        # 5. Real 24-hour block-anchored labelling (Burn/Swap logs + Anvil checkpoints).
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
