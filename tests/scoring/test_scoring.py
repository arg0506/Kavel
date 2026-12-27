"""Unit tests for Brier scoring, reference baselines, gates, and Sybil dedup."""

import pytest

from kavel.scoring import (
    RuleBaselineFeatures,
    brier_error,
    bytecode_has_mint_selector,
    compute_base_rate,
    compute_weights,
    is_renounced_owner,
    score_miner,
    score_rule_baseline,
)


def test_brier_error_and_missing() -> None:
    assert brier_error(0.0, 0) == pytest.approx(0.0)
    assert brier_error(1.0, 1) == pytest.approx(0.0)
    assert brier_error(0.8, 1) == pytest.approx(0.04)
    assert brier_error(None, 1) == pytest.approx(0.25)
    assert brier_error(None, 0) == pytest.approx(0.25)


def test_base_rate_and_rule_baseline() -> None:
    assert compute_base_rate([]) == 0.5
    assert compute_base_rate([1, 0, 1, 1]) == pytest.approx(0.75)

    assert bytecode_has_mint_selector(b"\x00\x40\xc1\x0f\x19\x00")
    assert not bytecode_has_mint_selector(b"\x00\x01\x02\x03")
    assert is_renounced_owner("0x000000000000000000000000000000000000dEaD")
    assert not is_renounced_owner("0x0000000000000000000000000000000000000001")

    safe = score_rule_baseline(
        RuleBaselineFeatures(
            owner_renounced=True,
            has_mint_function=False,
            lp_locked_ratio=1.0,
            top10_holder_share=0.1,
        )
    )
    risky = score_rule_baseline(
        RuleBaselineFeatures(
            owner_renounced=False,
            has_mint_function=True,
            lp_locked_ratio=0.0,
            top10_holder_share=0.9,
        )
    )
    assert 0.0 <= safe < risky <= 1.0


def test_score_miner_and_weight_gates_and_dedup() -> None:
    labels = {f"t{i}": i % 2 for i in range(60)}
    rule_preds = {t: 0.5 for t in labels}

    strong_a = {t: (0.9 if y == 1 else 0.1) for t, y in labels.items()}
    strong_a_clone = {t: (0.898 if y == 1 else 0.102) for t, y in labels.items()}
    strong_b = {t: (0.8 if y == 1 else 0.2) for t, y in labels.items()}
    weak = {t: 0.5 for t in labels}
    low_cov = {t: strong_a[t] if i < 30 else None for i, t in enumerate(labels)}

    scores = [
        score_miner("a1", strong_a, labels, base_rate=0.5, rule_baseline_preds=rule_preds),
        score_miner("a2", strong_a_clone, labels, base_rate=0.5, rule_baseline_preds=rule_preds),
        score_miner("b", strong_b, labels, base_rate=0.5, rule_baseline_preds=rule_preds),
        score_miner("weak", weak, labels, base_rate=0.5, rule_baseline_preds=rule_preds),
        score_miner("lowcov", low_cov, labels, base_rate=0.5, rule_baseline_preds=rule_preds),
    ]

    weights = compute_weights(scores, min_resolved=50, min_coverage=0.80, dedup_threshold=0.005)
    assert set(weights) == {"a1", "a2", "b"}
    assert sum(weights.values()) == pytest.approx(1.0)
    # Clones a1 and a2 share a single reward, so each gets half of the cluster's weight.
    assert weights["a1"] == pytest.approx(weights["a2"])
    # Cluster (a1 + a2) has higher skill than b (0.24 vs 0.21), so a1 + a2 > b.
    assert weights["a1"] + weights["a2"] > weights["b"]

    # If no miner meets min_resolved, withhold weights entirely.
    assert compute_weights(scores, min_resolved=100) == {}
    # If no miner beats the reference, withhold weights entirely.
    only_weak = [score_miner("w", weak, labels, base_rate=0.5, rule_baseline_preds=rule_preds)]
    assert compute_weights(only_weak, min_resolved=50) == {}


def test_sybil_noise_evasion_is_clustered_and_laplace_base_rate() -> None:
    # Laplace smoothing prevents early all-bad batches from collapsing base_rate to 1.0.
    assert compute_base_rate([1] * 11, smoothing=1.0) == pytest.approx(12 / 13)
    assert compute_base_rate([0] * 11, smoothing=1.0) == pytest.approx(1 / 13)

    # Shallow liquidity scores higher risk than deep liquidity.
    thin = score_rule_baseline(
        RuleBaselineFeatures(True, False, 0.2, 0.4, snapshot_weth=1.2)
    )
    deep = score_rule_baseline(
        RuleBaselineFeatures(True, False, 0.2, 0.4, snapshot_weth=25.0)
    )
    assert thin > deep

    # A Sybil adding +/-0.008 jitter dodges MAE <= 0.005, yet still correlates >= 0.995
    # within MAE <= 0.04 and MUST share one reward slot with the original miner.
    labels = {f"t{i}": i % 2 for i in range(60)}
    rule_preds = {t: 0.5 for t in labels}
    orig = {t: (0.85 if y == 1 else 0.15) for t, y in labels.items()}
    jitter = {
        t: (p + (0.008 if i % 2 == 0 else -0.008))
        for i, (t, p) in enumerate(orig.items())
    }
    independent = {t: (0.72 if y == 1 else 0.28) for t, y in labels.items()}

    scores = [
        score_miner("orig", orig, labels, base_rate=0.5, rule_baseline_preds=rule_preds),
        score_miner("jitter", jitter, labels, base_rate=0.5, rule_baseline_preds=rule_preds),
        score_miner("indep", independent, labels, base_rate=0.5, rule_baseline_preds=rule_preds),
    ]
    weights = compute_weights(scores, min_resolved=50, min_coverage=0.80)
    assert weights["orig"] == pytest.approx(weights["jitter"])
    assert weights["orig"] + weights["jitter"] > weights["indep"]
