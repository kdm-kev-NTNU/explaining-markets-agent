"""Queue 31: choose the live size-tilt weight w on Q3, validate on Q4.

Procedure frozen in size_tilt_plan.md. The organisers' LLM baselines stand in
for our own LLM. Size rank is measured against a fixed reference
distribution of log10 market caps from earlier previews, as the live agent
would.
"""

from __future__ import annotations

import argparse
import bisect
import math
from collections.abc import Mapping, Sequence
from pathlib import Path

from em_research import archive as archive_mod
from em_research import edge_decay, preview_factors
from em_research import validation_hygiene as hygiene

GRID = (0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15)


def reference_log_caps(paths: Sequence[Path]) -> list[float]:
    """Sorted log10 market caps from every preview in these archives."""
    values: list[float] = []
    for path in paths:
        for text in preview_factors.load_previews(path).values():
            cap = preview_factors.parse_market_cap(text)
            if cap:
                values.append(math.log10(cap))
    return sorted(values)


def size_percentile(log_cap: float, reference: Sequence[float]) -> float:
    """Mid-rank percentile of log_cap inside the sorted reference, in [0, 1]."""
    if not reference:
        return 0.5
    low = bisect.bisect_left(reference, log_cap)
    high = bisect.bisect_right(reference, log_cap)
    return ((low + high) / 2) / len(reference)


def tilt(p: float, size_pct: float | None, w: float) -> float:
    if size_pct is None or w == 0.0:
        return p
    return min(1.0, max(0.0, p + w * (size_pct - 0.5)))


def grid_scores(path: Path, reference: Sequence[float]) -> dict[str, dict[float, float]]:
    """baseline → w → ΔR² of the tilted baseline."""
    rows = archive_mod.load_rows(path)
    y, surprise, rows = archive_mod.with_percentiles(rows)
    caps = {
        event_id: preview_factors.parse_market_cap(text)
        for event_id, text in preview_factors.load_previews(path).items()
    }
    pct: list[float | None] = []
    for row in rows:
        cap = caps.get(row.event_id)
        pct.append(size_percentile(math.log10(cap), reference) if cap else None)
    out: dict[str, dict[float, float]] = {}
    for model, preds in edge_decay.baseline_predictions(path).items():
        idx = [i for i, r in enumerate(rows) if (r.event_id, r.ticker) in preds]
        if len(idx) < 100:
            continue
        yy = [y[i] for i in idx]
        ss = [surprise[i] for i in idx]
        out[model] = {
            w: hygiene.delta_r_squared(
                yy, ss, [tilt(preds[(rows[i].event_id, rows[i].ticker)], pct[i], w) for i in idx]
            )
            for w in GRID
        }
    return out


def mean_by_w(scores: Mapping[str, Mapping[float, float]]) -> dict[float, float]:
    return {w: sum(s[w] for s in scores.values()) / len(scores) for w in GRID}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 31 size-tilt weight.")
    parser.add_argument("--archive-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    q3 = args.archive_dir / "EARNINGS_RELEASE_2026Q3.jsonl.gz"
    q4 = args.archive_dir / "EARNINGS_RELEASE_2026Q4.jsonl.gz"
    reference = reference_log_caps([q3])
    print(f"reference_caps={len(reference)} (Q3 previews)")
    chosen = None
    for label, path in (("Q3 (selection)", q3), ("Q4 (validation)", q4)):
        scores = grid_scores(path, reference)
        means = mean_by_w(scores)
        print(f"{label}: baselines={len(scores)}")
        for w in GRID:
            print(f"  w={w:.2f} mean_delta_r2={means[w]:.5f} gain_vs_w0={means[w] - means[0.0]:+.5f}")
        if chosen is None:
            chosen = max(GRID, key=lambda w: (means[w], -w))
            print(f"  chosen_w={chosen:.2f}")
        else:
            best = max(GRID, key=lambda w: (means[w], -w))
            print(f"  q4_best_w={best:.2f} q4_gain_at_chosen={means[chosen] - means[0.0]:+.5f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
