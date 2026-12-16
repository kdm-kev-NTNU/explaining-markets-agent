"""Queue 24: surprise scaled by the option-implied earnings move.

Natenberg, ch. 7 and 19. The options market prices how large the move around
the release will be. For a given surprise, a name with a large priced move
should land further out in the quarter's car1 distribution. The benchmark is
linear in surprise; the interaction surprise × priced move is new.

24A: prediction = 0.5 + (s - 0.5) * m, where s is the quarter surprise
percentile and m is the cross-sectional rank of implied abs move among rows
with a positive value (missing -> 0.5). Implied vol is not used: on the Q3
archive move = vol * sqrt(2/pi), so they are the same feature.

No parameter is estimated, no language model is called, and the live agent
is not touched. Plan: implied_move_plan.md (frozen before any archive run).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from em_research import archive as archive_mod
from em_research import surprise_convexity as convexity
from em_research import validation_hygiene as hygiene

TRIAL_24A = "24A"
TRIALS = (TRIAL_24A,)
FAMILY = "24"
PLAN = "research/plans/implied_move_plan.md"
CUTOFF_ASSUMPTION = "unknown"
MISSING_MOVE_RANK = 0.5


def move_rank(implied_moves: Sequence[float | None]) -> list[float]:
    """Cross-sectional rank of positive implied moves; missing or non-positive -> 0.5."""
    indexed: list[tuple[int, float]] = []
    for index, value in enumerate(implied_moves):
        if value is None or isinstance(value, bool) or value <= 0:
            continue
        indexed.append((index, float(value)))
    out = [MISSING_MOVE_RANK] * len(implied_moves)
    if not indexed:
        return out
    ranks = archive_mod.percentile_ranks([value for _, value in indexed])
    for (index, _), rank in zip(indexed, ranks, strict=True):
        out[index] = rank
    return out


def scaled_surprise(surprise_percentile: float, move_weight: float) -> float:
    """0.5 + (s - 0.5) * m, with s and m clamped to [0, 1]."""
    if isinstance(surprise_percentile, bool) or isinstance(move_weight, bool):
        raise TypeError("surprise percentile and move weight must be numbers")
    s = min(1.0, max(0.0, float(surprise_percentile)))
    m = min(1.0, max(0.0, float(move_weight)))
    return 0.5 + (s - 0.5) * m


def predictions(
    trial_id: str,
    surprise_pct: Sequence[float],
    rows: Sequence[archive_mod.ArchiveRow],
) -> list[float]:
    if trial_id != TRIAL_24A:
        raise ValueError(f"unknown trial {trial_id!r}")
    weights = move_rank([row.implied_abs_move for row in rows])
    return [scaled_surprise(s, m) for s, m in zip(surprise_pct, weights, strict=True)]


def offline_arms(
    surprise_pct: Sequence[float], rows: Sequence[archive_mod.ArchiveRow]
) -> dict[str, list[float]]:
    """Every offline arm run so far, for PBO: surprise-only, 13A, 13B, 24A."""
    arms: dict[str, list[float]] = {"surprise_only": list(surprise_pct)}
    for trial_id in convexity.TRIALS:
        arms[trial_id] = convexity.predictions(trial_id, surprise_pct, rows)
    for trial_id in TRIALS:
        arms[trial_id] = predictions(trial_id, surprise_pct, rows)
    return arms


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 24 implied-move scaling.")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--run", action="store_true", help="Run 24A on an archive file")
    parser.add_argument("--archive", type=Path, help="Path to a gzip-JSONL archive file")
    parser.add_argument("--n-boot", type=int, default=hygiene.DEFAULT_BOOTSTRAP)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--record", action="store_true", help="Append to the queue 17 ledger")
    parser.add_argument("--ledger", type=Path, help="Ledger path (default results/trials.jsonl)")
    args = parser.parse_args(argv)
    if args.record and not args.run:
        print("refusing: --record requires --run", file=sys.stderr)
        return 2
    if not args.run:
        print(f"trial={TRIAL_24A}")
        print(f"missing_move_rank={MISSING_MOVE_RANK}")
        print(f"cutoff_assumption={CUTOFF_ASSUMPTION}")
        print("prompt=unchanged")
        return 0
    if args.archive is None:
        print("refusing: --run requires --archive PATH", file=sys.stderr)
        return 2
    rows = archive_mod.load_rows(args.archive)
    y, surprise_pct, rows = archive_mod.with_percentiles(rows)
    if len(rows) < 3:
        print(f"refusing: need at least 3 scored rows, got {len(rows)}", file=sys.stderr)
        return 2
    print(f"archive={args.archive}")
    print("prompt=unchanged")
    pred = predictions(TRIAL_24A, surprise_pct, rows)
    result = hygiene.paired_delta_delta(
        list(y), list(surprise_pct), pred, list(surprise_pct), n_boot=args.n_boot, seed=args.seed
    )
    convexity._print_result(TRIAL_24A, result)
    if args.record:
        from em_research import trial_ledger as ledger

        times = [archive_mod.parse_datetime(row.event_datetime) for row in rows]
        diagnostics = ledger.family_diagnostics(
            y,
            surprise_pct,
            times,  # type: ignore[arg-type]
            [row.event_id for row in rows],
            offline_arms(surprise_pct, rows),
            TRIALS,
        )
        entry = ledger.make_entry(
            result,
            trial_id=TRIAL_24A,
            family=FAMILY,
            seed=args.seed,
            plan=PLAN,
            archive=Path(args.archive).name,
            archive_sha256=ledger.file_sha256(args.archive),
            commit=ledger.git_commit(),
            diagnostics=diagnostics[TRIAL_24A],
        )
        ledger.append(entry, args.ledger or ledger.LEDGER_PATH)
        extra = " ".join(f"{k}={v:.6f}" for k, v in diagnostics[TRIAL_24A].items())
        print(f"recorded={TRIAL_24A} {extra}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
