"""Block-anchored labelling, baselines, Brier scoring, and skill calculation."""

from kavel.scoring.baseline import (
    RuleBaselineFeatures,
    bytecode_has_mint_selector,
    compute_base_rate,
    is_renounced_owner,
    score_rule_baseline,
)
from kavel.scoring.features import (
    compute_top10_holder_share_from_transfers,
    extract_rule_features,
)
from kavel.scoring.labels import (
    DEFAULT_CHECKPOINT_JITTER,
    DEFAULT_INSIDER_DUMP_RATIO,
    DEFAULT_LIQUIDITY_PULL_RATIO,
    DEFAULT_SELL_TRAP_MIN_RETURN,
    Labeler,
    LabelResult,
    compute_jittered_checkpoints,
    compute_label_from_evidence,
)
from kavel.scoring.report import build_go_no_go_report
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
    "DEFAULT_CHECKPOINT_JITTER",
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
    "build_go_no_go_report",
    "bytecode_has_mint_selector",
    "cluster_near_identical_predictions",
    "compute_base_rate",
    "compute_jittered_checkpoints",
    "compute_label_from_evidence",
    "compute_top10_holder_share_from_transfers",
    "compute_weights",
    "extract_rule_features",
    "is_renounced_owner",
    "mean_brier_error",
    "score_miner",
    "score_rule_baseline",
]
