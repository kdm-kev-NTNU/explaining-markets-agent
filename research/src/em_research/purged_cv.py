"""Queue 16: purged k-fold cross-validation with embargo for 3b trials.

López de Prado, AFML ch. 7. Test folds are contiguous blocks of time, not
shuffled rows. Every row of one event_id stays in one fold. A training row is
purged when its label window [t_i, t_i + h] overlaps the test label span
[t_start, t_end + h]. After that span, an embargo drops training rows that start
in (t_end + h, t_end + h + embargo], where serial correlation can still leak.

Rank leakage: the competition ranks car1 over the whole quarter, including the
test rows. A fitted model's training target must therefore come from the
training rows alone (fold_target). Scoring still uses the quarter ranks.

This module does not fit a model, does not call a language model, and does
not change the live agent. Standard library only.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Hashable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from em_research import archive as archive_mod
from em_research import validation_hygiene as hygiene
from em_research import winsorize as winsor

DEFAULT_SPLITS = 5
# car1 is the next trading day. Four calendar days cover an event after a
# Friday close whose return lands on Monday.
DEFAULT_LABEL_HORIZON = timedelta(days=4)
DEFAULT_EMBARGO = timedelta(days=2)


@dataclass(frozen=True)
class Fold:
    index: int
    train: tuple[int, ...]
    test: tuple[int, ...]
    purged: tuple[int, ...]
    embargoed: tuple[int, ...]
    test_start: datetime
    test_end: datetime


@dataclass(frozen=True)
class OofResult:
    """Out-of-fold scores. fold_delta_r2 uses each fold's own rows."""

    pooled_delta_r2: float
    pooled_delta_adj: float
    fold_delta_r2: tuple[float, ...]
    fold_n: tuple[int, ...]


def _group_chunks(
    times: Sequence[datetime], groups: Sequence[Hashable], n_splits: int
) -> list[list[Hashable]]:
    """Unique groups in time order, cut into n_splits contiguous chunks of similar row count."""
    first: dict[Hashable, datetime] = {}
    count: dict[Hashable, int] = {}
    for time, group in zip(times, groups, strict=True):
        if group not in first or time < first[group]:
            first[group] = time
        count[group] = count.get(group, 0) + 1
    ordered = sorted(first, key=lambda group: (first[group], str(group)))
    if len(ordered) < n_splits:
        raise ValueError(f"need at least {n_splits} groups, got {len(ordered)}")
    total = sum(count.values())
    chunks: list[list[Hashable]] = [[] for _ in range(n_splits)]
    seen = 0
    last = 0
    for position, group in enumerate(ordered):
        remaining_groups = len(ordered) - position
        chunk = min(n_splits - 1, (seen * n_splits) // total)
        # Never skip a chunk, and leave at least one group for every later chunk.
        chunk = min(chunk, last + 1)
        chunk = max(chunk, n_splits - remaining_groups)
        chunks[chunk].append(group)
        seen += count[group]
        last = chunk
    if any(not chunk for chunk in chunks):
        raise ValueError("could not form non-empty folds")
    return chunks


def purged_kfold(
    times: Sequence[datetime],
    groups: Sequence[Hashable],
    *,
    n_splits: int = DEFAULT_SPLITS,
    label_horizon: timedelta = DEFAULT_LABEL_HORIZON,
    embargo: timedelta = DEFAULT_EMBARGO,
) -> list[Fold]:
    """Contiguous-in-time folds with purging and embargo. Deterministic."""
    if n_splits < 2:
        raise ValueError("n_splits must be at least 2")
    if len(times) != len(groups):
        raise ValueError("times and groups must have the same length")
    if any(time is None for time in times):
        raise ValueError("every row needs a timestamp for purged CV")
    if label_horizon < timedelta(0) or embargo < timedelta(0):
        raise ValueError("label_horizon and embargo must be non-negative")
    chunks = _group_chunks(times, groups, n_splits)
    folds: list[Fold] = []
    for index, chunk in enumerate(chunks):
        members = set(chunk)
        test = [i for i, group in enumerate(groups) if group in members]
        test_start = min(times[i] for i in test)
        test_end = max(times[i] for i in test)
        span_end = test_end + label_horizon
        train: list[int] = []
        purged: list[int] = []
        embargoed: list[int] = []
        for i, group in enumerate(groups):
            if group in members:
                continue
            start = times[i]
            end = start + label_horizon
            if start <= span_end and end >= test_start:
                purged.append(i)
            elif span_end < start <= span_end + embargo:
                embargoed.append(i)
            else:
                train.append(i)
        folds.append(
            Fold(
                index=index,
                train=tuple(train),
                test=tuple(test),
                purged=tuple(purged),
                embargoed=tuple(embargoed),
                test_start=test_start,
                test_end=test_end,
            )
        )
    return folds


def rows_times_groups(
    rows: Sequence[archive_mod.ArchiveRow],
) -> tuple[list[datetime], list[str]]:
    """Parsed event times and event_id groups for archive rows."""
    times: list[datetime] = []
    for row in rows:
        parsed = archive_mod.parse_datetime(row.event_datetime)
        if parsed is None:
            raise ValueError(f"row {row.event_id} has no usable event_datetime")
        times.append(parsed)
    return times, [row.event_id for row in rows]


def fold_target(
    car1_train: Sequence[float],
    mode: str = "rank",
    *,
    lower: float = winsor.DEFAULT_LOWER,
    upper: float = winsor.DEFAULT_UPPER,
) -> list[float]:
    """Training target built from training rows only.

    mode="rank": percentile ranks inside the training fold.
    mode="winsor_car1": raw car1 clipped at bounds fitted on the training fold.
    """
    values = [float(value) for value in car1_train]
    if mode == "rank":
        return archive_mod.percentile_ranks(values)
    if mode == "winsor_car1":
        bounds = winsor.fit_bounds(values, lower, upper)
        return [float(value) for value in winsor.apply_bounds(values, bounds)]
    raise ValueError(f"unknown target mode {mode!r}")


def oof_predictions(
    n_rows: int,
    folds: Sequence[Fold],
    fit_predict: Callable[[tuple[int, ...], tuple[int, ...]], Sequence[float]],
) -> list[float]:
    """Collect out-of-fold predictions. fit_predict(train, test) returns len(test) values."""
    out: list[float | None] = [None] * n_rows
    for fold in folds:
        predicted = list(fit_predict(fold.train, fold.test))
        if len(predicted) != len(fold.test):
            raise ValueError(f"fold {fold.index}: expected {len(fold.test)} predictions")
        for index, value in zip(fold.test, predicted, strict=True):
            if out[index] is not None:
                raise ValueError(f"row {index} is in more than one test fold")
            out[index] = float(value)
    missing = [i for i, value in enumerate(out) if value is None]
    if missing:
        raise ValueError(f"{len(missing)} rows were never in a test fold")
    return [float(value) for value in out]  # type: ignore[arg-type]


def oof_delta_r2(
    y: Sequence[float],
    surprise: Sequence[float],
    oof: Sequence[float],
    folds: Sequence[Fold],
) -> OofResult:
    """ΔR² of out-of-fold predictions, pooled and per fold.

    y and surprise are the competition's quarter ranks. Compare two arms with
    validation_hygiene.paired_delta_delta on the pooled OOF vectors.
    """
    pooled = hygiene.delta_r_squared(list(y), list(surprise), list(oof))
    pooled_adj = hygiene.delta_adj_r_squared(list(y), list(surprise), list(oof))
    per_fold: list[float] = []
    sizes: list[int] = []
    for fold in folds:
        idx = fold.test
        sizes.append(len(idx))
        if len(idx) < 3:
            per_fold.append(0.0)
            continue
        per_fold.append(
            hygiene.delta_r_squared(
                [y[i] for i in idx], [surprise[i] for i in idx], [oof[i] for i in idx]
            )
        )
    return OofResult(
        pooled_delta_r2=pooled,
        pooled_delta_adj=pooled_adj,
        fold_delta_r2=tuple(per_fold),
        fold_n=tuple(sizes),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 16 purged k-fold with embargo.")
    parser.add_argument("--archive", type=Path, action="append", help="gzip-JSONL archive file")
    parser.add_argument("--splits", type=int, default=DEFAULT_SPLITS)
    parser.add_argument("--horizon-days", type=float, default=DEFAULT_LABEL_HORIZON.days)
    parser.add_argument("--embargo-days", type=float, default=DEFAULT_EMBARGO.days)
    args = parser.parse_args(argv)
    print(f"splits={args.splits}")
    print(f"label_horizon_days={args.horizon_days:g}")
    print(f"embargo_days={args.embargo_days:g}")
    if not args.archive:
        return 0
    rows = archive_mod.load_many(args.archive)
    times, groups = rows_times_groups(rows)
    folds = purged_kfold(
        times,
        groups,
        n_splits=args.splits,
        label_horizon=timedelta(days=args.horizon_days),
        embargo=timedelta(days=args.embargo_days),
    )
    print(f"rows={len(rows)}")
    for fold in folds:
        print(
            f"fold={fold.index} test={len(fold.test)} train={len(fold.train)} "
            f"purged={len(fold.purged)} embargoed={len(fold.embargoed)} "
            f"test_start={fold.test_start.date()} test_end={fold.test_end.date()}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
