"""Queue 13: monotone surprise reaction given valuation uncertainty.

The benchmark treats surprise as one linear term. These arms are pre-registered
shapes on top of the surprise percentile: steeper near the median and flatter
toward the tails when uncertainty is high, and linear when uncertainty is low.

13A uses u = clip(vol / abs_move - 1, 0, 1).
13B uses u = cross-sectional percentile rank of implied vol.

Neither arm calls a language model. The live prompt stays unchanged until a
paired archive contrast is positive.
"""

from __future__ import annotations

import argparse
import math
import sys
from collections.abc import Sequence
from pathlib import Path

from em_research import archive as archive_mod
from em_research import validation_hygiene as hygiene

# Frozen before any archive run. Not estimated.
CURVATURE_K = 2.0
TRIAL_13A = "13A"
TRIAL_13B = "13B"
TRIALS = (TRIAL_13A, TRIAL_13B)
TRIAL_ID = TRIAL_13A  # kept for older tests that import the primary trial id
CUTOFF_ASSUMPTION = "unknown"
FAMILY = "13"
PLAN = "research/plans/surprise_convexity_plan.md"


def uncertainty(implied_vol: float | None, implied_abs_move: float | None) -> float:
    """Map option stats to u in [0, 1] for trial 13A. Missing inputs are u = 0.

    u = clip(vol / abs_move - 1, 0, 1). A ratio of 1 is the linear case.
    A ratio of 2 is the most curved case. Preview fields are not used.
    """
    if (
        implied_vol is None
        or implied_abs_move is None
        or isinstance(implied_vol, bool)
        or isinstance(implied_abs_move, bool)
        or implied_vol <= 0
        or implied_abs_move <= 0
    ):
        return 0.0
    return max(0.0, min(1.0, implied_vol / implied_abs_move - 1.0))


def uncertainty_vol_rank(implied_vols: Sequence[float | None]) -> list[float]:
    """Trial 13B: cross-sectional rank of positive implied vol; missing → 0."""
    indexed: list[tuple[int, float]] = []
    for index, value in enumerate(implied_vols):
        if value is None or isinstance(value, bool) or value <= 0:
            continue
        indexed.append((index, float(value)))
    out = [0.0] * len(implied_vols)
    if not indexed:
        return out
    ranks = archive_mod.percentile_ranks([value for _, value in indexed])
    for (index, _), rank in zip(indexed, ranks, strict=True):
        out[index] = rank
    return out


def surprise_reaction(surprise_percentile: float, u: float, *, k: float = CURVATURE_K) -> float:
    """Monotone map of a surprise percentile. Endpoints and the median stay fixed.

    t = 2s - 1. High u mixes t with tanh(k t) / tanh(k), which is steeper at
    0 and flatter near ±1. u = 0 returns s unchanged.
    """
    if isinstance(surprise_percentile, bool) or isinstance(u, bool):
        raise TypeError("surprise percentile and uncertainty must be numbers")
    s = min(1.0, max(0.0, float(surprise_percentile)))
    weight = min(1.0, max(0.0, float(u)))
    if weight == 0.0:
        return s
    t = 2.0 * s - 1.0
    if t == 0.0:
        curved = t
    else:
        curved = math.tanh(k * t) / math.tanh(k)
    mixed = (1.0 - weight) * t + weight * curved
    return 0.5 + 0.5 * mixed


def _predictions_13a(
    surprise_pct: Sequence[float], rows: Sequence[archive_mod.ArchiveRow]
) -> list[float]:
    return [
        surprise_reaction(s, uncertainty(row.implied_vol, row.implied_abs_move))
        for s, row in zip(surprise_pct, rows, strict=True)
    ]


def _predictions_13b(
    surprise_pct: Sequence[float], rows: Sequence[archive_mod.ArchiveRow]
) -> list[float]:
    weights = uncertainty_vol_rank([row.implied_vol for row in rows])
    return [
        surprise_reaction(s, weight)
        for s, weight in zip(surprise_pct, weights, strict=True)
    ]


def predictions(
    trial_id: str,
    surprise_pct: Sequence[float],
    rows: Sequence[archive_mod.ArchiveRow],
) -> list[float]:
    """The frozen prediction vector of one trial."""
    if trial_id == TRIAL_13A:
        return _predictions_13a(surprise_pct, rows)
    if trial_id == TRIAL_13B:
        return _predictions_13b(surprise_pct, rows)
    raise ValueError(f"unknown trial {trial_id!r}")


def run_trial(
    trial_id: str,
    y: Sequence[float],
    surprise_pct: Sequence[float],
    rows: Sequence[archive_mod.ArchiveRow],
    *,
    n_boot: int = hygiene.DEFAULT_BOOTSTRAP,
    seed: int = 0,
) -> hygiene.PairedDelta:
    """Paired ΔR² of the trial prediction against linear surprise on the same events."""
    pred = predictions(trial_id, surprise_pct, rows)
    return hygiene.paired_delta_delta(
        list(y),
        list(surprise_pct),
        pred,
        list(surprise_pct),
        n_boot=n_boot,
        seed=seed,
    )


def family_diagnostics(
    y: Sequence[float],
    surprise_pct: Sequence[float],
    rows: Sequence[archive_mod.ArchiveRow],
) -> dict[str, dict[str, float]]:
    """PBO across {surprise-only, 13A, 13B} and weekly Fama-MacBeth per trial.

    Needs event_datetime on every row. Returns {trial_id: diagnostics}.
    """
    from em_research import trial_ledger as ledger

    times = [archive_mod.parse_datetime(row.event_datetime) for row in rows]
    arms: dict[str, list[float]] = {"surprise_only": list(surprise_pct)}
    for trial_id in TRIALS:
        arms[trial_id] = predictions(trial_id, surprise_pct, rows)
    return ledger.family_diagnostics(
        y,
        surprise_pct,
        times,  # type: ignore[arg-type]
        [row.event_id for row in rows],
        arms,
        TRIALS,
    )


def _print_result(trial_id: str, result: hygiene.PairedDelta) -> None:
    print(f"trial={trial_id}")
    print(f"delta_r2_a={result.delta_r2_a:.6f}")
    print(f"delta_r2_b={result.delta_r2_b:.6f}")
    print(f"delta_delta={result.delta_delta:.6f}")
    print(f"ci_low={result.ci_low:.6f}")
    print(f"ci_high={result.ci_high:.6f}")
    print(f"n={result.n}")
    print(f"n_boot={result.n_boot}")
    print(f"trials={result.trials}")
    print(f"cutoff_assumption={result.cutoff_assumption}")
    print(f"p_value={result.p_value:.6f}")
    print(f"p_method={result.p_method}")
    print(f"z_stat={result.z_stat:.4f}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 13 surprise-convexity arms.")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--run", action="store_true", help="Run 13A and 13B on an archive file")
    parser.add_argument("--archive", type=Path, help="Path to a gzip-JSONL archive file")
    parser.add_argument("--n-boot", type=int, default=hygiene.DEFAULT_BOOTSTRAP)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--record",
        action="store_true",
        help="Append both runs to the queue 17 trial ledger with PBO and weekly FM",
    )
    parser.add_argument("--ledger", type=Path, help="Ledger path (default results/trials.jsonl)")
    args = parser.parse_args(argv)
    if args.record and not args.run:
        print("refusing: --record requires --run", file=sys.stderr)
        return 2
    if args.run:
        if args.archive is None:
            print("refusing: --run requires --archive PATH", file=sys.stderr)
            return 2
        rows = archive_mod.load_rows(args.archive)
        y, surprise_pct, rows = archive_mod.with_percentiles(rows)
        if len(rows) < 3:
            print(f"refusing: need at least 3 scored rows, got {len(rows)}", file=sys.stderr)
            return 2
        print(f"archive={args.archive}")
        print(f"k={CURVATURE_K}")
        print("prompt=unchanged")
        results = {}
        for trial_id in TRIALS:
            result = run_trial(
                trial_id, y, surprise_pct, rows, n_boot=args.n_boot, seed=args.seed
            )
            results[trial_id] = result
            _print_result(trial_id, result)
        if args.record:
            from em_research import trial_ledger as ledger

            diagnostics = family_diagnostics(y, surprise_pct, rows)
            sha = ledger.file_sha256(args.archive)
            commit = ledger.git_commit()
            for trial_id in TRIALS:
                entry = ledger.make_entry(
                    results[trial_id],
                    trial_id=trial_id,
                    family=FAMILY,
                    seed=args.seed,
                    plan=PLAN,
                    archive=Path(args.archive).name,
                    archive_sha256=sha,
                    commit=commit,
                    diagnostics=diagnostics[trial_id],
                )
                ledger.append(entry, args.ledger or ledger.LEDGER_PATH)
                extra = " ".join(f"{k}={v:.6f}" for k, v in diagnostics[trial_id].items())
                print(f"recorded={trial_id} {extra}")
        return 0
    print(f"trial={TRIAL_13A},{TRIAL_13B}")
    print(f"k={CURVATURE_K}")
    print(f"cutoff_assumption={CUTOFF_ASSUMPTION}")
    print("prompt=unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
