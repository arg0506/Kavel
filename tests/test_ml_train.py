"""Unit tests for the chronological pure-Python logistic regression trainer."""

import math
from pathlib import Path

import pytest

from kavel.ml import TrainingSample, load_model, save_model, train_chronological


def test_train_chronological_beats_base_rate_and_roundtrips(tmp_path: Path) -> None:
    samples: list[TrainingSample] = []
    for i in range(40):
        is_bad = i % 2 == 0
        # Older tokens come first; features strongly separate label=1 from label=0.
        weth = 1.2 if is_bad else 15.0
        feats = (
            math.log1p(weth),
            1.0 if is_bad else 0.0,
            1.0 if is_bad else 0.0,
            0.95 if is_bad else 0.1,
            0.85 if is_bad else 0.25,
            0.12 if is_bad else 0.01,
        )
        samples.append(
            TrainingSample(
                pair_address=f"0x{i:040x}",
                snapshot_block=1000 + i * 50,
                features=feats,
                label=1 if is_bad else 0,
                rule_baseline_prob=0.5,
            )
        )

    model, report = train_chronological(samples, train_fraction=0.7, epochs=300)
    assert report.train_count == 28
    assert report.test_count == 12
    assert report.model_brier < report.base_rate_brier
    assert report.skill_vs_reference > 0.15

    out = tmp_path / "model.json"
    save_model(model, out)
    reloaded = load_model(out)
    for s in samples[:4]:
        assert reloaded.predict_proba(s.features) == pytest.approx(model.predict_proba(s.features))
        assert 0.0 <= reloaded.predict_proba(s.features) <= 1.0


def test_train_chronological_requires_minimum_samples() -> None:
    with pytest.raises(ValueError, match="at least 4"):
        train_chronological(
            [TrainingSample("0x1", 100, (0.0,) * 6, 1)],
        )
