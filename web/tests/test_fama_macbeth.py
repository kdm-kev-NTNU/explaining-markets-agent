"""Queue 19: Fama-MacBeth per period recovers known slopes and merges small periods."""

from __future__ import annotations

import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import fama_macbeth as fm

MONDAY = datetime(2026, 7, 6, 20, 0, tzinfo=timezone.utc)


def test_period_keys() -> None:
    assert fm.period_key(MONDAY, "week") == "2026-W28"
    assert fm.period_key(MONDAY, "month") == "2026-07"
    assert fm.period_key(MONDAY, "quarter") == "2026Q3"
    with pytest.raises(ValueError):
        fm.period_key(MONDAY, "day")


def test_small_periods_merge_into_a_neighbour() -> None:
    times = (
        [MONDAY + timedelta(hours=i) for i in range(40)]
        + [MONDAY + timedelta(days=7, hours=i) for i in range(5)]
        + [MONDAY + timedelta(days=14, hours=i) for i in range(35)]
    )
    labels = fm.assign_periods(times, "week", min_n=30)
    assert len(set(labels)) == 2
    assert labels[40] == labels[0]  # the 5-row week joined the previous one
    leading = [MONDAY + timedelta(hours=i) for i in range(5)] + [
        MONDAY + timedelta(days=7, hours=i) for i in range(40)
    ]
    assert len(set(fm.assign_periods(leading, "week", min_n=30))) == 1


def _panel(betas: list[float], per_period: int = 60, seed: int = 0):
    rng = random.Random(seed)
    y, surprise, pred, times = [], [], [], []
    for week, beta in enumerate(betas):
        for i in range(per_period):
            s = rng.random()
            p = rng.random()
            y.append(0.2 * s + beta * p + rng.gauss(0.0, 0.01))
            surprise.append(s)
            pred.append(p)
            times.append(MONDAY + timedelta(days=7 * week, minutes=i))
    return y, surprise, pred, times


def test_recovers_known_slopes_per_period() -> None:
    betas = [0.1, 0.3, 0.2, 0.4]
    y, surprise, pred, times = _panel(betas)
    results, summary = fm.fama_macbeth(y, surprise, pred, times, period="week", min_n=30)
    assert [round(r.beta_pred, 2) for r in results] == pytest.approx(betas, abs=0.02)
    assert summary.periods == 4
    assert summary.mean_beta_pred == pytest.approx(sum(betas) / 4, abs=0.02)
    assert summary.share_beta_positive == 1.0
    assert summary.share_same_sign == 1.0
    assert summary.se_beta_pred > 0
    assert summary.nw_se_beta_pred > 0
    assert all(r.delta_r2 > 0 for r in results)


def test_constant_prediction_scores_zero_each_period() -> None:
    y, surprise, _, times = _panel([0.2, 0.2, 0.2])
    results, summary = fm.fama_macbeth(y, surprise, [0.5] * len(y), times, min_n=30)
    assert all(r.delta_r2 == 0.0 and r.beta_pred == 0.0 for r in results)
    assert summary.mean_delta_r2 == 0.0
    assert summary.share_beta_positive == 0.0


def test_newey_west_matches_plain_without_autocorrelation_lags() -> None:
    series = [0.1, 0.3, 0.2, 0.4, 0.25]
    nw0 = fm.newey_west_se(series, lags=0)
    mean = sum(series) / len(series)
    expected = (sum((v - mean) ** 2 for v in series) / len(series) / len(series)) ** 0.5
    assert nw0 == pytest.approx(expected)
    assert fm.main([]) == 0
