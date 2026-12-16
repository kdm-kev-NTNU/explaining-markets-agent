"""Paired replay scoring: LLM-path filter, shared events, contrast against the first run."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
for folder in (ABLATIONS, Path(__file__).resolve().parent):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import archive as archive_mod  # noqa: E402
import replay_score  # noqa: E402
import validation_hygiene as hygiene  # noqa: E402
from conftest import write_timed_archive  # noqa: E402


def _write_run(path: Path, archive_path: Path, strength: float, drop: int = 0) -> None:
    rows = archive_mod.load_rows(archive_path)
    y, _, rows = archive_mod.with_percentiles(rows)
    with path.open("w", encoding="utf-8") as handle:
        for i, row in enumerate(rows):
            p = 0.5 + strength * (y[i] - 0.5) + (0.02 if i % 2 else -0.02)
            trace = {"ticker": row.ticker, "source": "llm", "p_llm": p, "p_final": p}
            if i < drop:
                trace["source"] = "neutral"  # fallback rows never count
            handle.write(json.dumps({"event_id": row.event_id, "error": None, "traces": [trace]}) + "\n")
        handle.write(json.dumps({"event_id": "broken", "error": "Timeout", "traces": []}) + "\n")


def test_runs_are_scored_on_shared_llm_events(tmp_path: Path) -> None:
    archive_path = write_timed_archive(tmp_path / "a.jsonl.gz", n=80)
    _write_run(tmp_path / "live__run1.jsonl", archive_path, 0.3)
    _write_run(tmp_path / "live__run2.jsonl", archive_path, 0.6, drop=5)
    runs = [(p.stem, replay_score.load_run(p)) for p in (tmp_path / "live__run1.jsonl", tmp_path / "live__run2.jsonl")]
    assert len(runs[0][1]) == 80 and len(runs[1][1]) == 75
    lines = replay_score.score(archive_path, runs, n_boot=200)
    assert lines[0].startswith("Felles events med utfall: 75")
    rows = archive_mod.load_rows(archive_path)
    y, surprise, rows = archive_mod.with_percentiles(rows)
    keys = [(r.event_id, r.ticker) for r in rows][5:]
    idx = {(r.event_id, r.ticker): i for i, r in enumerate(rows)}
    expected = hygiene.delta_r_squared([y[idx[k]] for k in keys], [surprise[idx[k]] for k in keys], [runs[0][1][k] for k in keys])
    assert any(line.startswith(f"| live__run1 | {expected:.4f}") for line in lines)
    second = next(line for line in lines if line.startswith("| live__run2"))
    assert "| +" in second  # the stronger run beats the reference


def test_too_few_shared_events(tmp_path: Path) -> None:
    archive_path = write_timed_archive(tmp_path / "a.jsonl.gz", n=20)
    _write_run(tmp_path / "x.jsonl", archive_path, 0.3)
    lines = replay_score.score(archive_path, [("x", replay_score.load_run(tmp_path / "x.jsonl"))])
    assert lines[-1].startswith("For få felles events")
