"""Go/no-go diagnostic report computed directly from a Kavel SQLite database."""

from __future__ import annotations

from typing import Any

from kavel.collector.sampling import concentration_status, funder_concentration_scale
from kavel.db.store import Store


def build_go_no_go_report(store: Store) -> dict[str, Any]:
    """Summarize Kavel's key go/no-go metrics from collected and resolved data."""
    overview = store.overview_stats()
    batches = store.list_batches(limit=200)
    scores = store.list_scores()

    label_breakdown = store._conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(label), 0) AS bad,
            COALESCE(SUM(liquidity_pull), 0) AS liquidity_pull,
            COALESCE(SUM(sell_trap), 0) AS sell_trap,
            COALESCE(SUM(insider_dump), 0) AS insider_dump
        FROM labels
        """
    ).fetchone()

    total_labels = int(label_breakdown["total"]) if label_breakdown else 0
    bad_labels = int(label_breakdown["bad"]) if label_breakdown else 0
    max_funder_share = max(
        (
            float(b["largest_funder_share"])
            for b in batches
            if b.get("largest_funder_share") is not None
        ),
        default=None,
    )

    best_miner_skill = max((float(s["skill"]) for s in scores), default=None)
    avg_miner_brier = (
        sum(float(s["miner_brier"]) for s in scores) / len(scores) if scores else None
    )
    avg_rule_brier = (
        sum(float(s["rule_baseline_brier"]) for s in scores) / len(scores) if scores else None
    )
    avg_base_brier = (
        sum(float(s["base_rate_brier"]) for s in scores) / len(scores) if scores else None
    )

    return {
        "pairs_total": overview["pairs_total"],
        "pairs_by_status": overview["pairs_by_status"],
        "batches_total": len(batches),
        "batches_by_status": overview["batches_by_status"],
        "resolved_labels": total_labels,
        "bad_labels": bad_labels,
        "base_rate": (bad_labels / total_labels) if total_labels > 0 else None,
        "label_reasons": {
            "liquidity_pull": int(label_breakdown["liquidity_pull"]) if label_breakdown else 0,
            "sell_trap": int(label_breakdown["sell_trap"]) if label_breakdown else 0,
            "insider_dump": int(label_breakdown["insider_dump"]) if label_breakdown else 0,
        },
        "max_largest_funder_share": max_funder_share,
        "concentration_status": concentration_status(max_funder_share),
        "funder_emission_scale": funder_concentration_scale(max_funder_share),
        "best_miner_skill": best_miner_skill,
        "avg_miner_brier": avg_miner_brier,
        "avg_rule_baseline_brier": avg_rule_brier,
        "avg_base_rate_brier": avg_base_brier,
    }
