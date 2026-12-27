"""Brier score, skill calculation, near-duplicate clustering, and weight normalization."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

MISSING_PREDICTION = 0.5
DEFAULT_MIN_RESOLVED = 50
DEFAULT_MIN_COVERAGE = 0.80
DEFAULT_DEDUP_THRESHOLD = 0.005
DEFAULT_CORR_THRESHOLD = 0.995
DEFAULT_CORR_MAX_MAE = 0.04
DEFAULT_CORR_MIN_TOKENS = 8


def _clamp_prob(probability: float) -> float:
    return max(0.0, min(1.0, probability))


def brier_error(probability: float | None, label: int) -> float:
    """Squared error (p - label)^2; missing predictions default to 0.5."""
    if label not in (0, 1):
        raise ValueError(f"Label must be 0 or 1, got {label!r}.")
    p = MISSING_PREDICTION if probability is None else _clamp_prob(probability)
    return (p - label) ** 2


def mean_brier_error(
    predictions: Mapping[str, float | None],
    labels: Mapping[str, int],
) -> float:
    """Average Brier error across all resolved tokens in labels."""
    if not labels:
        raise ValueError("Cannot compute Brier error with no resolved tokens.")
    total = sum(brier_error(predictions.get(token), y) for token, y in labels.items())
    return total / len(labels)


@dataclass(frozen=True)
class MinerScore:
    hotkey: str
    miner_brier: float
    base_rate_brier: float
    rule_baseline_brier: float
    reference_brier: float
    skill: float
    coverage: float
    resolved_count: int
    predictions: dict[str, float]


def score_miner(
    hotkey: str,
    predictions: Mapping[str, float | None],
    labels: Mapping[str, int],
    *,
    base_rate: float,
    rule_baseline_preds: Mapping[str, float],
) -> MinerScore:
    """Score a single miner against the better of base rate and rule baseline."""
    if not labels:
        raise ValueError("Cannot score miner with no resolved labels.")

    resolved_count = len(labels)
    answered = sum(1 for token in labels if predictions.get(token) is not None)
    coverage = answered / resolved_count

    miner_brier = mean_brier_error(predictions, labels)
    base_preds = {token: base_rate for token in labels}
    base_brier = mean_brier_error(base_preds, labels)
    rule_brier = mean_brier_error(rule_baseline_preds, labels)
    reference_brier = min(base_brier, rule_brier)
    skill = max(0.0, reference_brier - miner_brier)
    if skill < 1e-12:
        skill = 0.0

    filled_preds = {
        token: MISSING_PREDICTION if predictions.get(token) is None else _clamp_prob(p)
        for token in labels
        for p in [predictions.get(token)]
    }

    return MinerScore(
        hotkey=hotkey,
        miner_brier=miner_brier,
        base_rate_brier=base_brier,
        rule_baseline_brier=rule_brier,
        reference_brier=reference_brier,
        skill=skill,
        coverage=coverage,
        resolved_count=resolved_count,
        predictions=filled_preds,
    )


def _mean_abs_diff(
    a: Mapping[str, float],
    b: Mapping[str, float],
    tokens: Sequence[str],
) -> float:
    if not tokens:
        return 0.0
    total_diff = sum(
        abs(a.get(t, MISSING_PREDICTION) - b.get(t, MISSING_PREDICTION)) for t in tokens
    )
    return total_diff / len(tokens)


def _pearson_correlation(
    a: Mapping[str, float],
    b: Mapping[str, float],
    tokens: Sequence[str],
) -> float | None:
    if len(tokens) < 2:
        return None
    xs = [a.get(t, MISSING_PREDICTION) for t in tokens]
    ys = [b.get(t, MISSING_PREDICTION) for t in tokens]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    dx = sum((x - mx) ** 2 for x in xs)
    dy = sum((y - my) ** 2 for y in ys)
    if dx <= 1e-18 or dy <= 1e-18:
        return None
    return num / ((dx * dy) ** 0.5)


def cluster_near_identical_predictions(
    scores: Sequence[MinerScore],
    *,
    threshold: float = DEFAULT_DEDUP_THRESHOLD,
    corr_threshold: float = DEFAULT_CORR_THRESHOLD,
    corr_max_mae: float = DEFAULT_CORR_MAX_MAE,
    corr_min_tokens: int = DEFAULT_CORR_MIN_TOKENS,
) -> list[list[MinerScore]]:
    """Group miners with near-identical forecasts, resisting small random-noise evasion.

    Two miners merge if MAE <= threshold, OR if they share >= corr_min_tokens forecasts
    with Pearson correlation >= corr_threshold AND MAE <= corr_max_mae.
    """
    if not scores:
        return []
    ordered = sorted(scores, key=lambda s: (-s.skill, s.hotkey))
    clusters: list[list[MinerScore]] = []

    for score in ordered:
        placed = False
        for cluster in clusters:
            rep = cluster[0]
            tokens = sorted(set(rep.predictions) | set(score.predictions))
            mae = _mean_abs_diff(rep.predictions, score.predictions, tokens)
            corr_match = False
            if len(tokens) >= corr_min_tokens and mae <= corr_max_mae:
                corr = _pearson_correlation(rep.predictions, score.predictions, tokens)
                corr_match = corr is not None and corr >= corr_threshold
            if mae <= threshold or corr_match:
                cluster.append(score)
                placed = True
                break
        if not placed:
            clusters.append([score])
    return clusters


def compute_weights(
    miner_scores: Sequence[MinerScore],
    *,
    min_resolved: int = DEFAULT_MIN_RESOLVED,
    min_coverage: float = DEFAULT_MIN_COVERAGE,
    dedup_threshold: float = DEFAULT_DEDUP_THRESHOLD,
    corr_threshold: float = DEFAULT_CORR_THRESHOLD,
    corr_max_mae: float = DEFAULT_CORR_MAX_MAE,
) -> dict[str, float]:
    """Compute normalized miner weights with eligibility gates and near-duplicate sharing.

    - Miners need >= min_resolved tokens and >= min_coverage before earning.
    - Near-identical or noise-perturbed clone vectors share a single reward.
    - If no eligible miner beats the reference (skill > 0), returns {} (burn/withhold).
    """
    eligible = [
        score
        for score in miner_scores
        if score.resolved_count >= min_resolved
        and score.coverage >= min_coverage
        and score.skill > 0.0
    ]
    if not eligible:
        return {}

    clusters = cluster_near_identical_predictions(
        eligible,
        threshold=dedup_threshold,
        corr_threshold=corr_threshold,
        corr_max_mae=corr_max_mae,
    )
    raw_weights: dict[str, float] = {}
    for cluster in clusters:
        cluster_skill = max(member.skill for member in cluster)
        share = cluster_skill / len(cluster)
        for member in cluster:
            raw_weights[member.hotkey] = share

    total = sum(raw_weights.values())
    if total <= 0.0:
        return {}
    return {hotkey: weight / total for hotkey, weight in raw_weights.items()}
