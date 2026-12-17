"""Queue 36: ticker history from earlier quarters as stacker features.

For each event, only the same ticker's events in **earlier quarters** count. Same-quarter events
are left out because a quarter's percentile ranks use that whole quarter's outcomes. Features:

- ``hist_prev_reaction``: car1 percentile (within its quarter) of the ticker's latest earlier event;
- ``hist_prev_surprise``: surprise percentile of that event;
- ``hist_mean_reaction``: mean car1 percentile over all earlier events;
- ``hist_n``: number of earlier events (0 for a new ticker; the other three are then NaN).

``history_table`` builds the per-ticker summary the live agent looks up; ``history_matrix`` gives
the feature rows for one quarter in walk-forward. Both use the same summary function.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from datetime import datetime

import numpy as np

HISTORY_FEATURES = ("hist_prev_reaction", "hist_prev_surprise", "hist_mean_reaction", "hist_n")


def _events(quarter_data) -> list[tuple[str, datetime | None, float, float]]:
    """(ticker, time, car1 percentile, surprise percentile) for every row of one quarter."""
    return [
        (row.ticker, time, float(y), float(s))
        for row, time, y, s in zip(
            quarter_data.rows, quarter_data.times, quarter_data.y, quarter_data.surprise, strict=True
        )
    ]


def summarise(events: Sequence[tuple[datetime | None, float, float]]) -> list[float]:
    """Feature values from one ticker's earlier events (any order)."""
    if not events:
        return [math.nan, math.nan, math.nan, 0.0]
    latest = max(events, key=lambda e: (e[0] is not None, e[0] or datetime.min))
    reactions = [e[1] for e in events]
    return [latest[1], latest[2], sum(reactions) / len(reactions), float(len(events))]


def history_table(quarters: Sequence) -> dict[str, list[float]]:
    """ticker -> feature values from all events in ``quarters`` (the live agent's lookup table)."""
    by_ticker: dict[str, list[tuple[datetime | None, float, float]]] = {}
    for quarter_data in quarters:
        for ticker, time, y, s in _events(quarter_data):
            by_ticker.setdefault(ticker, []).append((time, y, s))
    return {ticker: summarise(events) for ticker, events in by_ticker.items()}


def history_matrix(quarter_data, earlier: Sequence) -> np.ndarray:
    """Feature rows for ``quarter_data`` from the ``earlier`` quarters only."""
    table = history_table(earlier)
    empty = summarise([])
    return np.asarray([table.get(row.ticker, empty) for row in quarter_data.rows], dtype=float)


def all_history(data: Mapping[str, object], quarters: Sequence[str]) -> dict[str, np.ndarray]:
    """quarter -> history rows, each built only from the quarters before it in ``quarters``."""
    return {q: history_matrix(data[q], [data[p] for p in quarters[: quarters.index(q)]]) for q in quarters}
