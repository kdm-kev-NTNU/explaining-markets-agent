"""Queue 16: purged k-fold with embargo keeps events and label windows apart."""

from __future__ import annotations

import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import archive as archive_mod
import purged_cv

START = datetime(2026, 7, 1, 20, 0, tzinfo=timezone.utc)
HORIZON = timedelta(days=4)
EMBARGO = timedelta(days=2)


def _times_groups(n_days: int = 40, per_day: int = 3) -> tuple[list[datetime], list[str]]:
    times: list[datetime] = []
    groups: list[str] = []
    for day in range(n_days):
        for k in range(per_day):
            times.append(START + timedelta(days=day, hours=k))
            groups.append(f"ea_{day}_{k}")
    return times, groups


def test_every_row_is_tested_once_and_folds_are_contiguous() -> None:
    times, groups = _times_groups()
    folds = purged_cv.purged_kfold(times, groups, n_splits=5, label_horizon=HORIZON, embargo=EMBARGO)
    assert len(folds) == 5
    tested = sorted(i for fold in folds for i in fold.test)
    assert tested == list(range(len(times)))
    for earlier, later in zip(folds, folds[1:]):
        assert earlier.test_end < later.test_start


def test_no_label_overlap_and_embargo_is_applied() -> None:
    times, groups = _times_groups()
    folds = purged_cv.purged_kfold(times, groups, n_splits=5, label_horizon=HORIZON, embargo=EMBARGO)
    for fold in folds:
        span_end = fold.test_end + HORIZON
        test_groups = {groups[i] for i in fold.test}
        for i in fold.train:
            assert groups[i] not in test_groups
            start, end = times[i], times[i] + HORIZON
            assert not (start <= span_end and end >= fold.test_start)
            assert not (span_end < start <= span_end + EMBARGO)
        for i in fold.embargoed:
            assert span_end < times[i] <= span_end + EMBARGO
        assert set(fold.train) | set(fold.test) | set(fold.purged) | set(fold.embargoed) == set(
            range(len(times))
        )
    # Interior folds lose rows on both sides; the last fold has no embargo after it.
    assert folds[1].purged and folds[1].embargoed
    assert not folds[-1].embargoed


def test_rows_of_one_event_stay_in_one_fold() -> None:
    times, groups = _times_groups(n_days=20, per_day=2)
    groups = [g.split("_")[1] for g in groups]  # two rows per event (same day)
    folds = purged_cv.purged_kfold(times, groups, n_splits=4)
    for fold in folds:
        test_groups = {groups[i] for i in fold.test}
        train_groups = {groups[i] for i in fold.train}
        assert not test_groups & train_groups


def test_deterministic_and_rejects_bad_input() -> None:
    times, groups = _times_groups()
    a = purged_cv.purged_kfold(times, groups)
    b = purged_cv.purged_kfold(times, groups)
    assert a == b
    with pytest.raises(ValueError):
        purged_cv.purged_kfold(times, groups, n_splits=1)
    with pytest.raises(ValueError):
        purged_cv.purged_kfold(times[:3], groups[:3], n_splits=5)


def test_fold_target_uses_training_rows_only() -> None:
    train = [0.05, -0.02, 0.01, 0.30]
    assert purged_cv.fold_target(train, "rank") == archive_mod.percentile_ranks(train)
    clipped = purged_cv.fold_target(train, "winsor_car1", lower=0.0, upper=0.5)
    assert max(clipped) < 0.30
    with pytest.raises(ValueError):
        purged_cv.fold_target(train, "raw")


def test_oof_predictions_and_scores() -> None:
    rng = random.Random(3)
    times, groups = _times_groups(n_days=30, per_day=4)
    n = len(times)
    y = archive_mod.percentile_ranks([rng.random() for _ in range(n)])
    surprise = archive_mod.percentile_ranks([rng.random() for _ in range(n)])
    folds = purged_cv.purged_kfold(times, groups, n_splits=4)

    def fit_predict(train: tuple[int, ...], test: tuple[int, ...]) -> list[float]:
        # Oracle on the test rows: proves the plumbing, not a model.
        return [y[i] for i in test]

    oof = purged_cv.oof_predictions(n, folds, fit_predict)
    assert oof == pytest.approx(y)
    result = purged_cv.oof_delta_r2(y, surprise, oof, folds)
    assert result.pooled_delta_r2 > 0.9
    assert len(result.fold_delta_r2) == 4
    assert sum(result.fold_n) == n

    with pytest.raises(ValueError):
        purged_cv.oof_predictions(n, folds, lambda train, test: [0.5])


def test_archive_rows_need_timestamps() -> None:
    row = archive_mod.ArchiveRow("e1", "A", 0.01, 0.001, None, None)
    with pytest.raises(ValueError):
        purged_cv.rows_times_groups([row])
    stamped = archive_mod.ArchiveRow(
        "e1", "A", 0.01, 0.001, None, None, event_datetime="2026-07-01T20:00:00+00:00"
    )
    times, groups = purged_cv.rows_times_groups([stamped])
    assert times[0] == START and groups == ["e1"]
