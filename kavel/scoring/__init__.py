"""Block-anchored labelling, baselines, Brier scoring, and skill calculation."""

from kavel.scoring.baseline import (
    RuleBaselineFeatures,
    bytecode_has_mint_selector,
    compute_base_rate,
    is_renounced_owner,
    score_rule_baseline,
)
from kavel.scoring.labels import (
    DEFAULT_INSIDER_DUMP_RATIO,
    DEFAULT_LIQUIDITY_PULL_RATIO,
    DEFAULT_SELL_TRAP_MIN_RETURN,
    Labeler,
    LabelResult,
    compute_label_from_evidence,
)
from kavel.scoring.score import (
    DEFAULT_DEDUP_THRESHOLD,
    DEFAULT_MIN_COVERAGE,
    DEFAULT_MIN_RESOLVED,
    MISSING_PREDICTION,
    MinerScore,
    brier_error,
    cluster_near_identical_predictions,
    compute_weights,
    mean_brier_error,
    score_miner,
)

__all__ = [
    "DEFAULT_DEDUP_THRESHOLD",
    "DEFAULT_INSIDER_DUMP_RATIO",
    "DEFAULT_LIQUIDITY_PULL_RATIO",
    "DEFAULT_MIN_COVERAGE",
    "DEFAULT_MIN_RESOLVED",
    "DEFAULT_SELL_TRAP_MIN_RETURN",
    "MISSING_PREDICTION",
    "LabelResult",
    "Labeler",
    "MinerScore",
    "RuleBaselineFeatures",
    "brier_error",
    "bytecode_has_mint_selector",
    "cluster_near_identical_predictions",
    "compute_base_rate",
    "compute_label_from_evidence",
    "compute_weights",
    "is_renounced_owner",
    "mean_brier_error",
    "score_miner",
    "score_rule_baseline",
]
