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
) -> dict:
    items: list[dict] = []
    if vol is not None or move is not None:
        content: dict = {"as_of": "2026-08-01T00:00:00Z"}
        if vol is not None:
            content["implied_earnings_volatility"] = {"value": vol, "status": "ok"}
        if move is not None:
            content["implied_absolute_earnings_move"] = {"value": move, "status": "ok"}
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
    return {
        "event_id": event_id,
        "focal_assets": [{"identifier_value": ticker}],
        "event_returns": returns,
        "metrics": metrics,
        "disclosure": {"items": items},
    }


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
