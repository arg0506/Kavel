"""Brier score, skill calculation, near-duplicate clustering, and weight normalization."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

MISSING_PREDICTION = 0.5
DEFAULT_MIN_RESOLVED = 50
DEFAULT_MIN_COVERAGE = 0.80
DEFAULT_DEDUP_THRESHOLD = 0.005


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


def cluster_near_identical_predictions(
    scores: Sequence[MinerScore],
    *,
    threshold: float = DEFAULT_DEDUP_THRESHOLD,
) -> list[list[MinerScore]]:
    """Group miners whose prediction vectors are within mean absolute diff <= threshold."""
    if not scores:
        return []
    ordered = sorted(scores, key=lambda s: (-s.skill, s.hotkey))
    clusters: list[list[MinerScore]] = []

    for score in ordered:
        placed = False
        for cluster in clusters:
            rep = cluster[0]
            tokens = sorted(set(rep.predictions) | set(score.predictions))
            if _mean_abs_diff(rep.predictions, score.predictions, tokens) <= threshold:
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
) -> dict[str, float]:
    """Compute normalized miner weights with eligibility gates and near-duplicate sharing.

    - Miners need >= min_resolved tokens and >= min_coverage before earning.
    - Near-identical prediction sets share a single reward (representative skill split equally).
    - If no eligible miner beats the reference (skill > 0), returns {} (withhold/burn).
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

    clusters = cluster_near_identical_predictions(eligible, threshold=dedup_threshold)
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
