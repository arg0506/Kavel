"""B2B Risk API endpoints designed for wallets, portfolio apps, and trading bots.

Exposes clean, single-call token risk verdicts backed directly by Kavel's SQLite store,
deterministic on-chain labels, and live baseline forecasts.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Query

from kavel.db.store import Store
from kavel.scoring.report import build_go_no_go_report

DISCLAIMER = (
    "Probabilities and deterministic on-chain evidence only — not financial advice. "
    "A high risk tier does not prove malicious intent."
)


def _lookup_token_risk(store: Store, token_address: str) -> dict[str, Any]:
    addr = token_address.strip()
    row = store._conn.execute(
        """
        SELECT p.*, l.label, l.liquidity_pull, l.sell_trap, l.insider_dump,
               l.evidence_json, l.horizon_block
        FROM pairs p
        LEFT JOIN labels l ON l.pair_address = p.pair_address
        WHERE lower(p.token_address) = lower(?) OR lower(p.pair_address) = lower(?)
        ORDER BY p.snapshot_block DESC
        LIMIT 1
        """,
        (addr, addr),
    ).fetchone()

    if row is None:
        return {
            "token_address": addr,
            "chain": "base",
            "found": False,
            "risk_tier": "unknown",
            "risk_probability": None,
            "recommended_action": "untracked",
            "status": "not_indexed",
            "disclaimer": DISCLAIMER,
        }

    baseline_row = store._conn.execute(
        """
        SELECT probability, model_name
        FROM baseline_predictions
        WHERE lower(token_address) = lower(?)
        ORDER BY CASE model_name WHEN 'rule_baseline' THEN 0 ELSE 1 END, rowid DESC
        LIMIT 1
        """,
        (str(row["token_address"]),),
    ).fetchone()

    status = str(row["status"])
    label = int(row["label"]) if row["label"] is not None else None
    weth_wei = int(row["snapshot_weth_wei"]) if row["snapshot_weth_wei"] is not None else None
    prob = float(baseline_row["probability"]) if baseline_row is not None else None
    prob_source = str(baseline_row["model_name"]) if baseline_row is not None else None

    if label == 1 or status == "intake_failed":
        risk_tier = "critical"
        action = "block_or_warn_high_risk"
        reasons = [
            name
            for name, flag in (
                ("intake_failed", status == "intake_failed"),
                ("liquidity_pull", bool(row["liquidity_pull"])),
                ("sell_trap", bool(row["sell_trap"])),
                ("insider_dump", bool(row["insider_dump"])),
            )
            if flag
        ]
        if row["intake_reason"]:
            reasons.append(str(row["intake_reason"]))
    elif label == 0:
        risk_tier = "low"
        action = "allow_with_monitoring"
        reasons = []
    elif prob is not None and prob >= 0.70:
        risk_tier = "elevated"
        action = "warn_elevated_risk"
        reasons = ["baseline_above_0.70"]
    else:
        risk_tier = "pending"
        action = "monitor_until_horizon"
        reasons = []

    return {
        "token_address": str(row["token_address"]),
        "pair_address": str(row["pair_address"]),
        "chain": "base",
        "found": True,
        "status": status,
        "risk_tier": risk_tier,
        "risk_probability": prob,
        "probability_source": prob_source,
        "recommended_action": action,
        "reasons": reasons,
        "snapshot_block": int(row["snapshot_block"]),
        "horizon_block": int(row["horizon_block"]) if row["horizon_block"] is not None else None,
        "snapshot_weth": round(weth_wei / 1e18, 4) if weth_wei is not None else None,
        "resolved_label": label,
        "disclaimer": DISCLAIMER,
    }


def create_risk_router(open_store: Callable[[], Store], db_name: str) -> APIRouter:
    """Build the `/api/v1/*` product API router for wallets and trading bots."""
    router = APIRouter(prefix="/api/v1", tags=["risk-api"])

    @router.get("/summary")
    def api_summary() -> dict[str, Any]:
        with open_store() as store:
            rep = build_go_no_go_report(store)
        return {
            "api_version": "v1",
            "chain": "base",
            "db_name": db_name,
            "positioning": "held_token_and_portfolio_survival_15m_to_24h",
            "pairs_monitored": rep["pairs_total"],
            "pairs_by_status": rep["pairs_by_status"],
            "resolved_labels": rep["resolved_labels"],
            "avg_rule_baseline_brier": rep["avg_rule_baseline_brier"],
            "concentration_status": rep["concentration_status"],
            "funder_emission_scale": rep["funder_emission_scale"],
            "disclaimer": DISCLAIMER,
        }

    @router.get("/track-record")
    def api_track_record() -> dict[str, Any]:
        with open_store() as store:
            rep = build_go_no_go_report(store)
        resolved = int(rep["resolved_labels"])
        bad = int(rep["bad_labels"])
        clean = resolved - bad
        class_balanced = resolved >= 50 and 0.15 <= (bad / max(1, resolved)) <= 0.85
        return {
            "resolved_labels": resolved,
            "bad_labels": bad,
            "clean_labels": clean,
            "observed_bad_rate": rep["base_rate"],
            "label_reasons": rep["label_reasons"],
            "avg_miner_brier": rep["avg_miner_brier"],
            "avg_rule_baseline_brier": rep["avg_rule_baseline_brier"],
            "avg_base_rate_brier": rep["avg_base_rate_brier"],
            "best_miner_skill": rep["best_miner_skill"],
            "production_ready_balance": class_balanced,
            "min_resolved_gate": 50,
            "note": (
                "Honest out-of-sample track record. Class-balanced mainnet scale requires "
                ">=50 resolved pairs with 15-85% bad rate."
            ),
            "disclaimer": DISCLAIMER,
        }

    @router.get("/risk")
    def api_risk_batch(
        tokens: str = Query(..., description="Comma-separated ERC-20 token addresses (max 50)"),
    ) -> dict[str, Any]:
        addrs = [t.strip() for t in tokens.split(",") if t.strip()][:50]
        with open_store() as store:
            items = [_lookup_token_risk(store, addr) for addr in addrs]
        return {
            "chain": "base",
            "count": len(items),
            "results": items,
            "disclaimer": DISCLAIMER,
        }

    @router.get("/risk/{token_address}")
    def api_risk_single(token_address: str) -> dict[str, Any]:
        with open_store() as store:
            return _lookup_token_risk(store, token_address)

    return router
