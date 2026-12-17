"""Queue 36: ticker history features, leakage guard and the frozen history stage."""

from __future__ import annotations

import gzip
import json
import math
import random
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

from em_research import history_features as hist
from em_research import ml_models as ml
from em_research import stacker


@dataclass(frozen=True)
class _Row:
    ticker: str


@dataclass(frozen=True)
class _Quarter:
    quarter: str
    rows: list
    times: list
    y: np.ndarray
    surprise: np.ndarray


def _quarter(name: str, tickers: list[str], y: list[float], day0: int = 0) -> _Quarter:
    start = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=day0)
    return _Quarter(
        quarter=name,
        rows=[_Row(t) for t in tickers],
        times=[start + timedelta(days=i) for i in range(len(tickers))],
        y=np.asarray(y, dtype=float),
        surprise=np.asarray([0.5] * len(tickers), dtype=float),
    )


def test_summarise_uses_the_latest_event_and_counts() -> None:
    assert hist.summarise([])[3] == 0.0 and math.isnan(hist.summarise([])[0])
    early, late = datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 2, 1, tzinfo=UTC)
    values = hist.summarise([(late, 0.9, 0.2), (early, 0.1, 0.8)])
    assert values == [0.9, 0.2, pytest.approx(0.5), 2.0]


def test_history_only_uses_earlier_quarters() -> None:
    q1 = _quarter("Q1", ["A", "B"], [0.2, 0.8])
    q2 = _quarter("Q2", ["A", "C"], [0.6, 0.4], day0=100)
    q3 = _quarter("Q3", ["A", "B", "C"], [0.1, 0.5, 0.9], day0=200)
    rows = hist.all_history({"Q1": q1, "Q2": q2, "Q3": q3}, ["Q1", "Q2", "Q3"])
    assert rows["Q1"][:, 3].tolist() == [0.0, 0.0]  # nothing before the first quarter
    assert rows["Q3"][0].tolist() == [0.6, 0.5, pytest.approx(0.4), 2.0]  # A: latest is Q2, mean of 0.2 and 0.6
    assert rows["Q3"][1].tolist() == [0.8, 0.5, 0.8, 1.0]  # B: only Q1
    # Leakage guard: a quarter's own or later outcomes never change its features.
    changed = {"Q1": q1, "Q2": replace(q2, y=np.asarray([0.0, 0.0])), "Q3": replace(q3, y=np.asarray([1.0, 1.0, 1.0]))}
    again = hist.all_history(changed, ["Q1", "Q2", "Q3"])
    assert np.array_equal(again["Q2"], rows["Q2"], equal_nan=True)
    assert not np.array_equal(again["Q3"], rows["Q3"], equal_nan=True)  # Q2 is earlier for Q3, so it may matter
    assert np.array_equal(
        hist.all_history({"Q1": replace(q1, y=np.asarray([0.9, 0.9]))}, ["Q1"])["Q1"], rows["Q1"], equal_nan=True
    )


STARTS = {
    "2025Q4": datetime(2025, 10, 6, tzinfo=UTC),
    "2026Q1": datetime(2026, 1, 6, tzinfo=UTC),
    "2026Q2": datetime(2026, 4, 6, tzinfo=UTC),
    "2026Q3": datetime(2026, 7, 6, tzinfo=UTC),
    "2026Q4": datetime(2026, 10, 6, tzinfo=UTC),
}


FACTS = (
    ["Revenue grew and beat estimates on strong demand.", "The company raised guidance."],
    ["Revenue declined on weak demand.", "The company lowered guidance on headwinds."],
    ["Margins expanded as costs fell.", "Management reiterated the outlook."],
    ["Bookings slowed in Europe.", "Inventory rose ahead of the holiday season."],
)


def _write_quarters(folder: Path, n_tickers: int = 160) -> Path:
    """Same tickers every quarter; each ticker has a persistent reaction effect that history can learn."""
    effect = {f"T{i}": random.Random(i).gauss(0, 0.03) for i in range(n_tickers)}
    for k, (quarter, start) in enumerate(STARTS.items()):
        rng = random.Random(100 + k)
        with gzip.open(folder / f"EARNINGS_RELEASE_{quarter}.jsonl.gz", "wt", encoding="utf-8") as handle:
            for i in range(n_tickers):
                ticker = f"T{i}"
                record = {
                    "event_id": f"ea_{quarter}_{i}",
                    "event_datetime": (start + timedelta(days=i % 60)).isoformat(),
                    "focal_assets": [{"identifier_value": ticker}],
                    "event_returns": {ticker: {"car1": effect[ticker] + rng.gauss(0, 0.01)}},
                    "metrics": {"earnings_surprise": {"surprise": rng.gauss(0, 0.01), "surprise_status": "ok"}},
                    "disclosure": {
                        "items": [{"id": "earnings-call-facts", "kind": "facts", "content": rng.choice(FACTS)}]
                    },
                }
                handle.write(json.dumps(record) + "\n")
    return folder


def test_history_stage_finds_a_persistent_ticker_effect(tmp_path: Path, capsys) -> None:
    folder = _write_quarters(tmp_path)
    data = {q: ml.load_quarter(folder / f"EARNINGS_RELEASE_{q}.jsonl.gz", q) for q in ml.QUARTERS}
    rows = hist.all_history(data, list(ml.QUARTERS))
    assert rows["2025Q4"][:, 3].max() == 0 and rows["2026Q4"][:, 3].min() == 4  # every ticker seen in all 4 earlier
    assert stacker.main(["--archive-dir", str(folder), "--stage", "history", "--n-boot", "200"]) == 0
    out = capsys.readouterr().out
    assert "| 2026Q4 | 100% |" in out and "VERDICT 36A: GODKJENT" in out
