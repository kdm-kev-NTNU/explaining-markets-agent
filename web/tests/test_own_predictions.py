"""Queue 15/30: our own logged predictions joined to archive outcomes."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
for folder in (ABLATIONS, Path(__file__).resolve().parent):  # conftest holds the archive writer
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import archive as archive_mod  # noqa: E402
import edge_decay as ed  # noqa: E402
import own_predictions as own  # noqa: E402
import validation_hygiene as hygiene  # noqa: E402
from conftest import write_timed_archive  # noqa: E402


def _write_logs(folder: Path, archive_path: Path) -> dict[tuple[str, str], float]:
    """One record per archive event: p_llm tracks the outcome, p_final adds a little noise."""
    rows = archive_mod.load_rows(archive_path)
    y, _, rows = archive_mod.with_percentiles(rows)
    finals: dict[tuple[str, str], float] = {}
    for i, row in enumerate(rows):
        p_llm = 0.5 + 0.3 * (y[i] - 0.5)
        p_final = min(1.0, max(0.0, p_llm + (0.05 if i % 3 else -0.05)))
        finals[(row.event_id, row.ticker)] = p_final
        record = {"schema_version": 1, "event_id": row.event_id, "ticker": row.ticker, "quarter": "2026Q3",
                  "source": "llm", "p_llm": p_llm, "p_final": p_final}
        (folder / "2026Q3").mkdir(parents=True, exist_ok=True)
        (folder / "2026Q3" / f"{row.event_id}__{row.ticker}.json").write_text(json.dumps(record))
    test = {"event_id": "test_1", "ticker": "TEST", "source": "test", "p_final": 0.5}
    (folder / "2026Q3" / "test_1__TEST.json").write_text(json.dumps(test))
    (folder / "2026Q3" / "broken.json").write_text("{not json")
    return finals


def test_load_own_reads_records_and_rescued_spread(tmp_path: Path) -> None:
    archive_path = write_timed_archive(tmp_path / "a.jsonl.gz")
    finals = _write_logs(tmp_path / "logs", archive_path)
    spread = {"keys": ["ea_0:T0", "ea_1:T1"], "percentiles": [0.2, 0.8]}
    (tmp_path / "logs" / "2026Q4_spread.json").write_text(json.dumps(spread))
    loaded = own.load_own(tmp_path / "logs")
    assert loaded["own/final"] == finals  # test deliveries and broken files are skipped
    assert len(loaded["own/llm"]) == len(finals)
    assert loaded["own/spread"] == {("ea_0", "T0"): 0.2, ("ea_1", "T1"): 0.8}
    assert own.load_own(tmp_path / "missing") == {}


def test_score_matches_the_competition_metric(tmp_path: Path) -> None:
    archive_path = write_timed_archive(tmp_path / "a.jsonl.gz")
    finals = _write_logs(tmp_path / "logs", archive_path)
    lines = own.score(archive_path, own.load_own(tmp_path / "logs"), n_boot=200)
    rows = archive_mod.load_rows(archive_path)
    y, surprise, rows = archive_mod.with_percentiles(rows)
    expected = hygiene.delta_r_squared(y, surprise, [finals[(r.event_id, r.ticker)] for r in rows])
    final_line = next(line for line in lines if line.startswith("| own/final"))
    assert f"{expected:.4f}" in final_line
    assert any(line.startswith("Stackerens gevinst") for line in lines)


def test_edge_decay_includes_own_predictions(tmp_path: Path) -> None:
    archive_path = write_timed_archive(tmp_path / "a.jsonl.gz", n=240)
    _write_logs(tmp_path / "logs", archive_path)
    edges = ed.quarter_edge(archive_path, "2026Q3", own.load_own(tmp_path / "logs"))
    assert {"own/final", "own/llm"} <= set(edges)
    assert edges["own/llm"].delta_r2 > 0
