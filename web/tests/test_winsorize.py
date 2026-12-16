"""Queue 18: winsorization fits on training rows and never touches the scoring target."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import archive as archive_mod
import winsorize as winsor


def test_quantile_matches_linear_interpolation() -> None:
    values = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert winsor.quantile(values, 0.0) == 1.0
    assert winsor.quantile(values, 1.0) == 5.0
    assert winsor.quantile(values, 0.5) == 3.0
    assert winsor.quantile(values, 0.1) == pytest.approx(1.4)


def test_fit_on_train_apply_on_test_and_none_stays_none() -> None:
    train = [float(i) for i in range(101)]
    bounds = winsor.fit_bounds(train, 0.01, 0.99)
    assert bounds.low == pytest.approx(1.0)
    assert bounds.high == pytest.approx(99.0)
    test = [-50.0, 50.0, None, 500.0]
    assert winsor.apply_bounds(test, bounds) == [1.0, 50.0, None, 99.0]
    assert winsor.clip_share([-50.0, 50.0, 500.0], bounds) == pytest.approx(2 / 3)
    assert winsor.truncate(test, bounds) == [1]


def test_winsorize_by_group_uses_each_cross_section() -> None:
    values = [0.0, 1.0, 2.0, 100.0, 10.0, 11.0, 12.0, -100.0]
    groups = ["Q3"] * 4 + ["Q4"] * 4
    out = winsor.winsorize_by_group(values, groups, 0.25, 0.75)
    assert max(out[:4]) < 100.0
    assert min(out[4:]) > -100.0
    assert out[1] == 1.0 and out[5] == 11.0


def test_rank_target_only_changes_by_ties_at_the_bounds() -> None:
    car1 = [-0.6, -0.1, -0.02, 0.0, 0.01, 0.03, 0.08, 0.74]
    raw_ranks = archive_mod.percentile_ranks(car1)
    clipped = winsor.winsorize(car1, 0.2, 0.8)
    clipped_ranks = archive_mod.percentile_ranks([float(v) for v in clipped])
    # Order is never reversed: winsorizing is monotone.
    for i in range(len(car1)):
        for j in range(len(car1)):
            if raw_ranks[i] < raw_ranks[j]:
                assert clipped_ranks[i] <= clipped_ranks[j]
    # The tails tie, so the scoring target must stay on raw car1.
    assert clipped_ranks[0] == clipped_ranks[1]
    assert clipped_ranks != raw_ranks


def test_bad_bounds_rejected() -> None:
    with pytest.raises(ValueError):
        winsor.fit_bounds([1.0, 2.0], 0.9, 0.1)
    with pytest.raises(ValueError):
        winsor.fit_bounds([None, None])
    assert winsor.main([]) == 0
