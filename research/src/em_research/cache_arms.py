"""Fill the per-archive prediction cache with the non-fitted arms already run.

13A, 13B, 24A, 23A and 23B need no fitting, so their predictions on an archive
are recomputed here and cached for PBO (queue 17). Nothing is scored and the
ledger is not touched.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from em_research import archive as archive_mod
from em_research import implied_move, preview_factors
from em_research import surprise_convexity as convexity
from em_research import trial_ledger as ledger


def cache_archive(path: Path, cache_dir: Path = ledger.PREDICTIONS_DIR) -> list[str]:
    rows = archive_mod.load_rows(path)
    _, surprise_pct, rows = archive_mod.with_percentiles(rows)
    keys = ledger.row_keys([r.event_id for r in rows], [r.ticker for r in rows])
    factors = {k: preview_factors.extract(v) for k, v in preview_factors.load_previews(path).items()}
    arms: dict[str, list[float]] = {}
    for trial_id in convexity.TRIALS:
        arms[trial_id] = convexity.predictions(trial_id, surprise_pct, rows)
    for trial_id in implied_move.TRIALS:
        arms[trial_id] = implied_move.predictions(trial_id, surprise_pct, rows)
    for trial_id in preview_factors.TRIALS:
        arms[trial_id] = preview_factors.predictions(trial_id, rows, factors)
    for trial_id, prediction in arms.items():
        ledger.save_arm(path.name, trial_id, keys, prediction, cache_dir)
    return list(arms)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cache non-fitted arms for PBO.")
    parser.add_argument("--archive", type=Path, action="append", required=True)
    parser.add_argument("--cache-dir", type=Path, default=ledger.PREDICTIONS_DIR)
    args = parser.parse_args(argv)
    for path in args.archive:
        cached = cache_archive(path, args.cache_dir)
        print(f"archive={path.name} cached={','.join(cached)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
