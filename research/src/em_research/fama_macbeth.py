"""Queue 19: Fama-MacBeth view of ΔR² and the prediction coefficient per period.

Bali, Engle and Murray, ch. 6. y and surprise keep the competition's quarter
ranks. Inside each period (ISO week, month, or quarter) the module fits
y = a + b2·surprise + b1·prediction and records b1, ΔR², and adjusted ΔR².
The Fama-MacBeth estimate is the time-series mean of each period's value,
with plain and Newey-West standard errors.

Periods with fewer than min_n rows are merged into the previous period (the
first into the next). The output feeds queue 30 (edge decay).

No language model is called and the live agent is not touched.
"""

from __future__ import annotations

import argparse
import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from em_research import archive as archive_mod
from em_research import validation_hygiene as hygiene

PERIODS = ("week", "month", "quarter")
DEFAULT_MIN_N = 30
DEFAULT_NW_LAGS = 2


@dataclass(frozen=True)
class PeriodResult:
    label: str
    n: int
    beta_pred: float
    beta_surprise: float
    r2_full: float
    r2_surprise: float
    delta_r2: float
    delta_adj: float


@dataclass(frozen=True)
class FmSummary:
    periods: int
    weighting: str
    mean_beta_pred: float
    se_beta_pred: float
    nw_se_beta_pred: float
    t_beta_pred: float
    nw_t_beta_pred: float
    mean_delta_r2: float
    mean_delta_adj: float
    share_beta_positive: float
    share_same_sign: float


def period_key(moment: datetime, period: str) -> str:
    if period == "week":
        year, week, _ = moment.isocalendar()
        return f"{year}-W{week:02d}"
    if period == "month":
        return f"{moment.year}-{moment.month:02d}"
    if period == "quarter":
        return f"{moment.year}Q{(moment.month - 1) // 3 + 1}"
    raise ValueError(f"unknown period {period!r}; use one of {PERIODS}")


def assign_periods(
    times: Sequence[datetime], period: str, *, min_n: int = DEFAULT_MIN_N
) -> list[str]:
    """Period label per row, with small periods merged into a neighbour."""
    if min_n < 1:
        raise ValueError("min_n must be positive")
    keys = [period_key(moment, period) for moment in times]
    first_seen: dict[str, datetime] = {}
    counts: dict[str, int] = {}
    for key, moment in zip(keys, times, strict=True):
        counts[key] = counts.get(key, 0) + 1
        if key not in first_seen or moment < first_seen[key]:
            first_seen[key] = moment
    order = sorted(counts, key=lambda key: first_seen[key])
    # Left to right: a small period joins the previous block, and a small
    # leading block keeps absorbing periods until it reaches min_n.
    blocks: list[list[str]] = []
    for key in order:
        if blocks and (sum(counts[k] for k in blocks[-1]) < min_n or counts[key] < min_n):
            blocks[-1].append(key)
        else:
            blocks.append([key])
    label_of: dict[str, str] = {}
    for block in blocks:
        label = block[0] if len(block) == 1 else f"{block[0]}..{block[-1]}"
        for key in block:
            label_of[key] = label
    return [label_of[key] for key in keys]


def cross_section(
    y: Sequence[float], surprise: Sequence[float], prediction: Sequence[float], label: str
) -> PeriodResult:
    outcome = [float(value) for value in y]
    bench = [float(value) for value in surprise]
    pred = [float(value) for value in prediction]
    full = hygiene._ols(outcome, [bench, pred])
    reduced = hygiene._ols(outcome, [bench])
    delta = full.r2 - reduced.r2
    if full.n_params == reduced.n_params or full.n <= full.n_params:
        delta_adj = 0.0
    else:
        delta_adj = hygiene.adjusted_r2(full.r2, full.n, full.n_params) - hygiene.adjusted_r2(
            reduced.r2, reduced.n, reduced.n_params
        )
    return PeriodResult(
        label=label,
        n=len(outcome),
        beta_pred=full.beta[2],
        beta_surprise=full.beta[1],
        r2_full=full.r2,
        r2_surprise=reduced.r2,
        delta_r2=delta,
        delta_adj=delta_adj,
    )


def per_period(
    y: Sequence[float],
    surprise: Sequence[float],
    prediction: Sequence[float],
    labels: Sequence[str],
) -> list[PeriodResult]:
    if not len(y) == len(surprise) == len(prediction) == len(labels):
        raise ValueError("y, surprise, prediction, and labels must align")
    members: dict[str, list[int]] = {}
    for index, label in enumerate(labels):
        members.setdefault(label, []).append(index)
    results: list[PeriodResult] = []
    for label, idx in members.items():
        if len(idx) < 4:
            continue
        results.append(
            cross_section(
                [y[i] for i in idx],
                [surprise[i] for i in idx],
                [prediction[i] for i in idx],
                label,
            )
        )
    return results


def newey_west_se(series: Sequence[float], lags: int = DEFAULT_NW_LAGS) -> float:
    """Newey-West (Bartlett) standard error of the mean of a time series."""
    t = len(series)
    if t < 2:
        return float("nan")
    mean = sum(series) / t
    dev = [value - mean for value in series]
    gamma0 = sum(d * d for d in dev) / t
    total = gamma0
    for lag in range(1, min(lags, t - 1) + 1):
        weight = 1.0 - lag / (lags + 1)
        cov = sum(dev[i] * dev[i - lag] for i in range(lag, t)) / t
        total += 2.0 * weight * cov
    return math.sqrt(max(total, 0.0) / t)


def _ratio_or_nan(numerator: float, denominator: float) -> float:
    if math.isfinite(denominator) and denominator > 0:
        return numerator / denominator
    return float("nan")


def _weighted_mean(values: Sequence[float], weights: Sequence[float]) -> float:
    total = sum(weights)
    return sum(v * w for v, w in zip(values, weights, strict=True)) / total


def summarize(
    results: Sequence[PeriodResult],
    *,
    weighting: str = "equal",
    lags: int = DEFAULT_NW_LAGS,
) -> FmSummary:
    if not results:
        raise ValueError("no periods to summarize")
    if weighting not in ("equal", "n"):
        raise ValueError("weighting must be 'equal' or 'n'")
    weights = [1.0 if weighting == "equal" else float(r.n) for r in results]
    betas = [r.beta_pred for r in results]
    mean_beta = _weighted_mean(betas, weights)
    t = len(results)
    if t > 1:
        variance = sum((b - sum(betas) / t) ** 2 for b in betas) / (t - 1)
        se = math.sqrt(variance / t)
    else:
        se = float("nan")
    nw_se = newey_west_se(betas, lags)
    sign = 1.0 if mean_beta >= 0 else -1.0
    return FmSummary(
        periods=t,
        weighting=weighting,
        mean_beta_pred=mean_beta,
        se_beta_pred=se,
        nw_se_beta_pred=nw_se,
        t_beta_pred=_ratio_or_nan(mean_beta, se),
        nw_t_beta_pred=_ratio_or_nan(mean_beta, nw_se),
        mean_delta_r2=_weighted_mean([r.delta_r2 for r in results], weights),
        mean_delta_adj=_weighted_mean([r.delta_adj for r in results], weights),
        share_beta_positive=sum(1 for b in betas if b > 0) / t,
        share_same_sign=sum(1 for b in betas if b * sign > 0) / t,
    )


def fama_macbeth(
    y: Sequence[float],
    surprise: Sequence[float],
    prediction: Sequence[float],
    times: Sequence[datetime],
    *,
    period: str = "week",
    min_n: int = DEFAULT_MIN_N,
    weighting: str = "equal",
    lags: int = DEFAULT_NW_LAGS,
) -> tuple[list[PeriodResult], FmSummary]:
    labels = assign_periods(times, period, min_n=min_n)
    results = per_period(y, surprise, prediction, labels)
    return results, summarize(results, weighting=weighting, lags=lags)


def _print_arm(name: str, results: Sequence[PeriodResult], summary: FmSummary) -> None:
    print(f"arm={name}")
    for r in results:
        print(
            f"  period={r.label} n={r.n} beta_pred={r.beta_pred:.4f} "
            f"delta_r2={r.delta_r2:.5f} delta_adj={r.delta_adj:.5f}"
        )
    print(
        f"  fm periods={summary.periods} weighting={summary.weighting} "
        f"mean_beta_pred={summary.mean_beta_pred:.4f} se={summary.se_beta_pred:.4f} "
        f"nw_se={summary.nw_se_beta_pred:.4f} t={summary.t_beta_pred:.2f} "
        f"nw_t={summary.nw_t_beta_pred:.2f}"
    )
    print(
        f"  fm mean_delta_r2={summary.mean_delta_r2:.5f} "
        f"mean_delta_adj={summary.mean_delta_adj:.5f} "
        f"share_beta_positive={summary.share_beta_positive:.2f} "
        f"share_same_sign={summary.share_same_sign:.2f}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 19 Fama-MacBeth per period.")
    parser.add_argument("--archive", type=Path, action="append", help="gzip-JSONL archive file")
    parser.add_argument("--period", choices=PERIODS, default="week")
    parser.add_argument("--min-n", type=int, default=DEFAULT_MIN_N)
    parser.add_argument("--weighting", choices=("equal", "n"), default="equal")
    parser.add_argument("--lags", type=int, default=DEFAULT_NW_LAGS)
    args = parser.parse_args(argv)
    print(f"period={args.period}")
    print(f"min_n={args.min_n}")
    print(f"weighting={args.weighting}")
    print(f"nw_lags={args.lags}")
    if not args.archive:
        return 0
    from em_research import surprise_convexity as convexity  # local: surprise_convexity imports this module

    rows = archive_mod.load_many(args.archive)
    y, surprise_pct, rows = archive_mod.with_percentiles_by_quarter(rows)
    times = [archive_mod.parse_datetime(row.event_datetime) for row in rows]
    if any(moment is None for moment in times):
        print("refusing: rows without event_datetime")
        return 2
    print(f"rows={len(rows)}")
    for trial_id in convexity.TRIALS:
        prediction = convexity.predictions(trial_id, surprise_pct, rows)
        results, summary = fama_macbeth(
            y,
            surprise_pct,
            prediction,
            times,  # type: ignore[arg-type]
            period=args.period,
            min_n=args.min_n,
            weighting=args.weighting,
            lags=args.lags,
        )
        _print_arm(trial_id, results, summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
