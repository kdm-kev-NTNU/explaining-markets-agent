"""Archive loader rejects unscored events and keeps missing option stats as None."""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import pytest

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import archive as archive_mod


def _write_gz(path: Path, records: list[dict]) -> Path:
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record) + "\n")
    return path


def _record(
    *,
    event_id: str = "ea_1",
    ticker: str = "AAA",
    car1: float | None = 0.01,
    surprise: float | None = 0.002,
    surprise_ok: bool = True,
    vol: float | None = 0.08,
    move: float | None = 0.05,
    skew: float | None = None,
    event_datetime: str | None = None,
) -> dict:
    items: list[dict] = []
    if vol is not None or move is not None:
        content: dict = {"as_of": "2026-08-01T00:00:00Z"}
        if vol is not None:
            content["implied_earnings_volatility"] = {"value": vol, "status": "ok"}
        if move is not None:
            content["implied_absolute_earnings_move"] = {"value": move, "status": "ok"}
        if skew is not None:
            content["skew_25_delta"] = {"value": skew, "status": "ok"}
        items.append({"id": "option-implied-stats", "kind": "stats", "content": content})
    returns = {}
    if car1 is not None:
        returns[ticker] = {"car1": car1, "return_status": "ok"}
    metrics = {
        "earnings_surprise": {
            "surprise": surprise,
            "surprise_status": "ok" if surprise_ok else "missing",
        }
    }
    record = {
        "event_id": event_id,
        "focal_assets": [{"identifier_value": ticker}],
        "event_returns": returns,
        "metrics": metrics,
        "disclosure": {"items": items},
    }
    if event_datetime is not None:
        record["event_datetime"] = event_datetime
    return record


def test_load_rows_keeps_option_stats_and_rejects_incomplete(tmp_path: Path) -> None:
    path = _write_gz(
        tmp_path / "ok.jsonl.gz",
        [
            _record(event_id="ea_ok", car1=0.02, surprise=0.001, vol=0.09, move=0.06),
            _record(event_id="ea_no_car", car1=None, surprise=0.001),
            _record(event_id="ea_no_sur", car1=0.01, surprise_ok=False),
        ],
    )
    rows = archive_mod.load_rows(path)
    assert len(rows) == 1
    assert rows[0].event_id == "ea_ok"
    assert rows[0].implied_vol == pytest.approx(0.09)
    assert rows[0].implied_abs_move == pytest.approx(0.06)


def test_missing_option_stats_are_none_not_zero(tmp_path: Path) -> None:
    path = _write_gz(
        tmp_path / "thin.jsonl.gz",
        [_record(event_id="ea_thin", vol=None, move=None)],
    )
    rows = archive_mod.load_rows(path)
    assert len(rows) == 1
    assert rows[0].implied_vol is None
    assert rows[0].implied_abs_move is None


def test_file_with_events_but_no_scored_rows_raises(tmp_path: Path) -> None:
    path = _write_gz(
        tmp_path / "empty_score.jsonl.gz",
        [_record(event_id="ea_bad", car1=None, surprise_ok=False)],
    )
    with pytest.raises(archive_mod.ArchiveSchemaError):
        archive_mod.load_rows(path)


def test_percentile_ranks_match_competition_ties() -> None:
    assert archive_mod.percentile_ranks([1.0, 2.0, 3.0]) == [0.0, 0.5, 1.0]
    assert archive_mod.percentile_ranks([1.0, 1.0, 2.0]) == [0.25, 0.25, 1.0]


def test_rows_carry_time_quarter_and_skew(tmp_path: Path) -> None:
    path = _write_gz(
        tmp_path / "timed.jsonl.gz",
        [
            _record(event_id="ea_t", skew=-0.03, event_datetime="2026-08-04T20:05:00+00:00"),
            _record(event_id="ea_u", vol=None, move=None),
        ],
    )
    rows = archive_mod.load_rows(path)
    assert rows[0].event_datetime == "2026-08-04T20:05:00+00:00"
    assert rows[0].quarter == "2026Q3"
    assert rows[0].skew_25d == pytest.approx(-0.03)
    assert rows[1].event_datetime is None and rows[1].quarter is None
    assert rows[1].skew_25d is None
    moment = archive_mod.parse_datetime("2026-08-04T20:05:00Z")
    assert moment is not None and moment.utcoffset().total_seconds() == 0
    assert archive_mod.parse_datetime("not a time") is None
    assert archive_mod.date_of("2026-08-04T20:05:00Z") == "2026-08-04"


def test_load_many_ranks_inside_each_quarter(tmp_path: Path) -> None:
    q3 = _write_gz(
        tmp_path / "q3.jsonl.gz",
        [
            _record(event_id="a", car1=0.10, surprise=0.1, event_datetime="2026-08-01T20:00:00Z"),
            _record(event_id="b", car1=0.20, surprise=0.2, event_datetime="2026-08-02T20:00:00Z"),
        ],
    )
    q4 = _write_gz(
        tmp_path / "q4.jsonl.gz",
        [
            _record(event_id="c", car1=-0.50, surprise=-0.1, event_datetime="2026-11-01T20:00:00Z"),
            _record(event_id="d", car1=-0.40, surprise=0.0, event_datetime="2026-11-02T20:00:00Z"),
        ],
    )
    rows = archive_mod.load_many([q3, q4])
    assert [row.quarter for row in rows] == ["2026Q3", "2026Q3", "2026Q4", "2026Q4"]
    y, surprise, _ = archive_mod.with_percentiles_by_quarter(rows)
    assert y == [0.0, 1.0, 0.0, 1.0]
    assert surprise == [0.0, 1.0, 0.0, 1.0]
    pooled, _, _ = archive_mod.with_percentiles(rows)
    assert pooled != y
