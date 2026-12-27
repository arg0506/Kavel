"""Pure-Python chronological logistic regression trainer for Kavel.

Trains strictly on older resolved tokens (ordered by snapshot_block) and
evaluates on later held-out tokens to prevent future-information leakage.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from kavel.db.store import Store
from kavel.scoring.baseline import compute_base_rate
from kavel.scoring.score import brier_error

FEATURE_NAMES = (
    "log_snapshot_weth",
    "owner_not_renounced",
    "has_mint_function",
    "lp_unlocked_ratio",
    "top10_holder_share",
    "intake_tax_ratio",
)


@dataclass(frozen=True)
class TrainingSample:
    pair_address: str
    snapshot_block: int
    features: tuple[float, ...]
    label: int
    rule_baseline_prob: float | None = None


@dataclass(frozen=True)
class LogisticModel:
    feature_names: tuple[str, ...]
    means: tuple[float, ...]
    stds: tuple[float, ...]
    weights: tuple[float, ...]
    bias: float

    def predict_proba(self, features: tuple[float, ...] | list[float]) -> float:
        z = self.bias
        for x, mean, std, w in zip(features, self.means, self.stds, self.weights, strict=True):
            scaled = (x - mean) / std if std > 1e-12 else 0.0
            z += w * scaled
        z = max(-35.0, min(35.0, z))
        return 1.0 / (1.0 + math.exp(-z))

    def to_dict(self) -> dict[str, object]:
        return {
            "feature_names": list(self.feature_names),
            "means": list(self.means),
            "stds": list(self.stds),
            "weights": list(self.weights),
            "bias": self.bias,
        }


@dataclass(frozen=True)
class EvaluationReport:
    train_count: int
    test_count: int
    train_base_rate: float
    model_brier: float
    base_rate_brier: float
    rule_baseline_brier: float | None
    skill_vs_base_rate: float
    skill_vs_reference: float


def _sigmoid(z: float) -> float:
    z = max(-35.0, min(35.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def _fit_scaler(rows: list[tuple[float, ...]]) -> tuple[tuple[float, ...], tuple[float, ...]]:
    n = len(rows)
    dims = len(rows[0])
    means = [sum(r[j] for r in rows) / n for j in range(dims)]
    stds = []
    for j in range(dims):
        var = sum((r[j] - means[j]) ** 2 for r in rows) / n
        stds.append(math.sqrt(var) if var > 1e-12 else 1.0)
    return tuple(means), tuple(stds)


def train_chronological(
    samples: list[TrainingSample],
    *,
    train_fraction: float = 0.7,
    learning_rate: float = 0.1,
    epochs: int = 400,
    l2_reg: float = 1e-2,
) -> tuple[LogisticModel, EvaluationReport]:
    """Train on oldest `train_fraction` of samples, evaluate on newest holdout."""
    if len(samples) < 4:
        raise ValueError(f"Need at least 4 labelled samples to train/evaluate, got {len(samples)}.")
    if not (0.2 <= train_fraction <= 0.9):
        raise ValueError("train_fraction must be between 0.2 and 0.9.")

    ordered = sorted(samples, key=lambda s: (s.snapshot_block, s.pair_address))
    split_idx = max(2, min(len(ordered) - 1, int(len(ordered) * train_fraction)))
    train_set = ordered[:split_idx]
    test_set = ordered[split_idx:]

    x_train_raw = [s.features for s in train_set]
    y_train = [s.label for s in train_set]
    means, stds = _fit_scaler(x_train_raw)

    dims = len(FEATURE_NAMES)
    x_train = [
        tuple((row[j] - means[j]) / stds[j] for j in range(dims))
        for row in x_train_raw
    ]

    weights = [0.0] * dims
    bias = 0.0
    n_train = len(train_set)

    for _ in range(epochs):
        grad_w = [0.0] * dims
        grad_b = 0.0
        for row, y in zip(x_train, y_train, strict=True):
            z = bias + sum(w * x for w, x in zip(weights, row, strict=True))
            err = _sigmoid(z) - y
            for j in range(dims):
                grad_w[j] += err * row[j]
            grad_b += err
        for j in range(dims):
            weights[j] -= learning_rate * (grad_w[j] / n_train + l2_reg * weights[j])
        bias -= learning_rate * (grad_b / n_train)

    model = LogisticModel(
        feature_names=FEATURE_NAMES,
        means=means,
        stds=stds,
        weights=tuple(weights),
        bias=bias,
    )

    train_base_rate = compute_base_rate(y_train)
    model_brier_sum = sum(
        brier_error(model.predict_proba(s.features), s.label) for s in test_set
    )
    model_brier = model_brier_sum / len(test_set)
    base_brier = sum(brier_error(train_base_rate, s.label) for s in test_set) / len(test_set)

    rule_samples = [s for s in test_set if s.rule_baseline_prob is not None]
    rule_brier = (
        sum(brier_error(s.rule_baseline_prob, s.label) for s in rule_samples) / len(rule_samples)
        if rule_samples
        else None
    )
    ref_brier = min(base_brier, rule_brier) if rule_brier is not None else base_brier

    report = EvaluationReport(
        train_count=len(train_set),
        test_count=len(test_set),
        train_base_rate=train_base_rate,
        model_brier=model_brier,
        base_rate_brier=base_brier,
        rule_baseline_brier=rule_brier,
        skill_vs_base_rate=max(0.0, base_brier - model_brier),
        skill_vs_reference=max(0.0, ref_brier - model_brier),
    )
    return model, report


def build_dataset_from_store(store: Store) -> list[TrainingSample]:
    """Load labelled pairs joined with intake tax and stored rule baseline features."""
    rows = store._conn.execute(
        """
        SELECT
            p.pair_address,
            p.token_address,
            p.snapshot_block,
            p.snapshot_weth_wei,
            l.label,
            (
                SELECT s.tax_ratio FROM intake_simulations s
                WHERE s.pair_address = p.pair_address
                ORDER BY s.id DESC LIMIT 1
            ) AS tax_ratio,
            (
                SELECT bp.probability FROM baseline_predictions bp
                WHERE lower(bp.token_address) = lower(p.token_address)
                  AND bp.model_name = 'rule_baseline'
                ORDER BY bp.created_at DESC LIMIT 1
            ) AS rule_prob,
            (
                SELECT bp.features_json FROM baseline_predictions bp
                WHERE lower(bp.token_address) = lower(p.token_address)
                  AND bp.model_name = 'rule_baseline'
                ORDER BY bp.created_at DESC LIMIT 1
            ) AS rule_features_json
        FROM pairs p
        INNER JOIN labels l ON l.pair_address = p.pair_address
        WHERE p.snapshot_weth_wei IS NOT NULL
        ORDER BY p.snapshot_block ASC, p.pair_address ASC
        """
    ).fetchall()

    samples: list[TrainingSample] = []
    for row in rows:
        weth_val = int(row["snapshot_weth_wei"]) / 1e18
        raw_feats = json.loads(row["rule_features_json"]) if row["rule_features_json"] else {}
        owner_not_renounced = 0.0 if raw_feats.get("owner_renounced", True) else 1.0
        has_mint = 1.0 if raw_feats.get("has_mint_function", False) else 0.0
        lp_unlocked = 1.0 - float(raw_feats.get("lp_locked_ratio", 0.0))
        top10 = float(raw_feats.get("top10_holder_share", 0.5))
        tax = float(row["tax_ratio"]) if row["tax_ratio"] is not None else 0.0
        rule_prob = float(row["rule_prob"]) if row["rule_prob"] is not None else None

        samples.append(
            TrainingSample(
                pair_address=str(row["pair_address"]),
                snapshot_block=int(row["snapshot_block"]),
                features=(
                    math.log1p(max(0.0, weth_val)),
                    owner_not_renounced,
                    has_mint,
                    lp_unlocked,
                    top10,
                    tax,
                ),
                label=int(row["label"]),
                rule_baseline_prob=rule_prob,
            )
        )
    return samples


def save_model(model: LogisticModel, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(model.to_dict(), indent=2) + "\n")


def load_model(path: str | Path) -> LogisticModel:
    data = json.loads(Path(path).read_text())
    return LogisticModel(
        feature_names=tuple(data["feature_names"]),
        means=tuple(float(v) for v in data["means"]),
        stds=tuple(float(v) for v in data["stds"]),
        weights=tuple(float(v) for v in data["weights"]),
        bias=float(data["bias"]),
    )
