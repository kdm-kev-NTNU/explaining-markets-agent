"""Queue 18: winsorization and truncation for 3b features and raw car1.

The competition scores percentile ranks of raw car1, so the scoring target is
never winsorized. Winsorizing car1 before ranking would only tie the clipped
tails. These tools are for two other uses:

- continuous features (implied vol, implied move, vol/move, skew, and later
  size and momentum from the preview), and
- raw car1 used as a training target for fitted models (queues 26 and 29).

Bounds are fitted on training rows and applied to test rows, never refitted on
the rows they clip. Missing values stay None. Standard library only.
"""

from __future__ import annotations

import argparse
import math
from collections.abc import Hashable, Sequence
from dataclasses import dataclass
from pathlib import Path

from em_research import archive as archive_mod

DEFAULT_LOWER = 0.01
DEFAULT_UPPER = 0.99


@dataclass(frozen=True)
class Bounds:
    low: float
    high: float


def quantile(values: Sequence[float], q: float) -> float:
    """Linear-interpolation quantile (type 7, as numpy's default) of non-empty values."""
    if not values:
        raise ValueError("quantile of an empty sequence")
    if not 0.0 <= q <= 1.0:
        raise ValueError("q must be in [0, 1]")
    ordered = sorted(float(value) for value in values)
    position = q * (len(ordered) - 1)
    below = math.floor(position)
    above = math.ceil(position)
    if below == above:
        return ordered[below]
    weight = position - below
    return ordered[below] * (1.0 - weight) + ordered[above] * weight


def _present(values: Sequence[float | None]) -> list[float]:
    return [float(value) for value in values if value is not None and not isinstance(value, bool)]


def fit_bounds(
    values: Sequence[float | None],
    lower: float = DEFAULT_LOWER,
    upper: float = DEFAULT_UPPER,
) -> Bounds:
    """Quantile bounds from the present values. Fit these on training rows only."""
    if not 0.0 <= lower < upper <= 1.0:
        raise ValueError("need 0 <= lower < upper <= 1")
    present = _present(values)
    if not present:
        raise ValueError("no values to fit bounds on")
    return Bounds(low=quantile(present, lower), high=quantile(present, upper))


def apply_bounds(values: Sequence[float | None], bounds: Bounds) -> list[float | None]:
    """Clip each present value into [low, high]. None stays None."""
    out: list[float | None] = []
    for value in values:
        if value is None:
            out.append(None)
        else:
            out.append(min(bounds.high, max(bounds.low, float(value))))
    return out


def winsorize(
    values: Sequence[float | None],
    lower: float = DEFAULT_LOWER,
    upper: float = DEFAULT_UPPER,
) -> list[float | None]:
    """Fit and apply on the same values. Use only for diagnostics, not inside CV."""
    return apply_bounds(values, fit_bounds(values, lower, upper))


def winsorize_by_group(
    values: Sequence[float | None],
    groups: Sequence[Hashable],
    lower: float = DEFAULT_LOWER,
    upper: float = DEFAULT_UPPER,
) -> list[float | None]:
    """Winsorize inside each cross-section (e.g. quarter), as in Bali et al. ch. 1."""
    if len(values) != len(groups):
        raise ValueError("values and groups must have the same length")
    members: dict[Hashable, list[int]] = {}
    for index, group in enumerate(groups):
        members.setdefault(group, []).append(index)
    out: list[float | None] = list(values)
    for indices in members.values():
        subset = [values[i] for i in indices]
        if not _present(subset):
            continue
        clipped = winsorize(subset, lower, upper)
        for index, value in zip(indices, clipped, strict=True):
            out[index] = value
    return out


def truncate(values: Sequence[float | None], bounds: Bounds) -> list[int]:
    """Indices kept by truncation: present values inside [low, high]."""
    return [
        index
        for index, value in enumerate(values)
        if value is not None and bounds.low <= float(value) <= bounds.high
    ]


def clip_share(values: Sequence[float | None], bounds: Bounds) -> float:
    """Share of present values that the bounds would change."""
    present = _present(values)
    if not present:
        return 0.0
    changed = sum(1 for value in present if value < bounds.low or value > bounds.high)
    return changed / len(present)


def _ratio(vol: float | None, move: float | None) -> float | None:
    if vol is None or move is None or move <= 0:
        return None
    return vol / move


def describe(rows: Sequence[archive_mod.ArchiveRow], lower: float, upper: float) -> list[str]:
    """One line per column: n, min, bounds, max, and clipped share."""
    columns: dict[str, list[float | None]] = {
        "car1": [row.car1 for row in rows],
        "implied_vol": [row.implied_vol for row in rows],
        "implied_abs_move": [row.implied_abs_move for row in rows],
        "vol_over_move": [_ratio(row.implied_vol, row.implied_abs_move) for row in rows],
        "skew_25d": [row.skew_25d for row in rows],
    }
    lines: list[str] = []
    for name, values in columns.items():
        present = _present(values)
        if not present:
            lines.append(f"{name} n=0")
            continue
        bounds = fit_bounds(present, lower, upper)
        lines.append(
            f"{name} n={len(present)} min={min(present):.6f} "
            f"p{lower * 100:g}={bounds.low:.6f} p{upper * 100:g}={bounds.high:.6f} "
            f"max={max(present):.6f} clipped={clip_share(present, bounds):.4f}"
        )
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 18 winsorization diagnostics.")
    parser.add_argument("--archive", type=Path, action="append", help="gzip-JSONL archive file")
    parser.add_argument("--lower", type=float, default=DEFAULT_LOWER)
    parser.add_argument("--upper", type=float, default=DEFAULT_UPPER)
    args = parser.parse_args(argv)
    print(f"lower={args.lower}")
    print(f"upper={args.upper}")
    print("target=raw car1 ranks (never winsorized for scoring)")
    if not args.archive:
        return 0
    rows = archive_mod.load_many(args.archive)
    quarters = sorted({row.quarter or "unknown" for row in rows})
    for quarter in quarters:
        subset = [row for row in rows if (row.quarter or "unknown") == quarter]
        print(f"quarter={quarter} rows={len(subset)}")
        for line in describe(subset, args.lower, args.upper):
            print(f"  {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
