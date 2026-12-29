"""Queue 37: cutoff guard, ridge fit and offline rescoring of scorecard replays."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from em_research import archive as archive_mod
from em_research import replay_score
from em_research import scorecard_regression as sr
from tests.helpers import write_timed_archive

REPO = Path(__file__).resolve().parents[2]


def _card(ticker: str, guidance: float, tone: float = 0.0) -> dict:
    return {"ticker": ticker, **{name: 0 for name in sr.FIELD_NAMES}, "guidance": guidance, "tone": tone}


def _write_run(path: Path, archive_path: Path) -> None:
    """Cards whose guidance follows the outcome rank, plus one error row and one row without cards."""
    rows = archive_mod.load_rows(archive_path)
    y, _, rows = archive_mod.with_percentiles(rows)
    with path.open("w", encoding="utf-8") as handle:
        for i, row in enumerate(rows):
            guidance = round(4 * (y[i] - 0.5))
            trace = {"ticker": row.ticker, "source": "llm", "p_llm": 0.5, "p_final": 0.5}
            out = {
                "event_id": row.event_id,
                "error": None,
                "traces": [trace],
                "scorecards": [_card(row.ticker, guidance)],
            }
            handle.write(json.dumps(out) + "\n")
        handle.write(json.dumps({"event_id": "broken", "error": "Timeout", "traces": [], "scorecards": []}) + "\n")
        handle.write(
            json.dumps({"event_id": "nocards", "error": None, "traces": [{"ticker": "X", "source": "llm"}]}) + "\n"
        )


def test_field_names_match_the_agent() -> None:
    tree = ast.parse((REPO / "agent/src/explaining_markets/scorecard.py").read_text(encoding="utf-8"))
    fields = next(
        node.value
        for node in tree.body
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", None) == "FIELDS"
    )
    names = tuple(element.elts[0].value for element in fields.elts)
    assert names == sr.FIELD_NAMES


def test_cutoff_is_strict_and_needs_a_date() -> None:
    assert not sr.after_cutoff("2026-06-30T21:00:00+00:00")
    assert sr.after_cutoff("2026-07-01T12:00:00+00:00")
    assert not sr.after_cutoff(None)
    assert not sr.after_cutoff("garbage")


def test_training_set_keeps_only_events_after_the_cutoff() -> None:
    rows = [
        archive_mod.ArchiveRow("old", "A", 0.05, 0.01, None, None, "2026-05-02T20:00:00+00:00", "2026Q2"),
        archive_mod.ArchiveRow("nodate", "B", 0.02, 0.0, None, None, None, None),
        archive_mod.ArchiveRow("n1", "C", 0.03, 0.02, None, None, "2026-08-01T20:00:00+00:00", "2026Q3"),
        archive_mod.ArchiveRow("n2", "D", -0.03, -0.01, None, None, "2026-08-02T20:00:00+00:00", "2026Q3"),
        archive_mod.ArchiveRow("n3", "E", 0.00, 0.00, None, None, "2026-08-03T20:00:00+00:00", "2026Q3"),
    ]
    cards = {
        ("old", "A"): [{n: 1.0 for n in sr.FIELD_NAMES}],
        ("nodate", "B"): [{n: 1.0 for n in sr.FIELD_NAMES}],
        ("n1", "C"): [{n: 1.0 for n in sr.FIELD_NAMES}, {n: 0.0 for n in sr.FIELD_NAMES}],
        ("n2", "D"): [{n: -1.0 for n in sr.FIELD_NAMES}],
        ("n3", "E"): [{n: 0.0 for n in sr.FIELD_NAMES}],
        ("ghost", "Z"): [{n: 0.0 for n in sr.FIELD_NAMES}],
    }
    data = sr.training_set(rows, cards)
    assert data.keys == [("n1", "C"), ("n2", "D"), ("n3", "E")]
    assert data.dropped_before_cutoff == 2 and data.dropped_no_outcome == 1
    assert data.features[0][0] == 0.5  # two samples averaged
    assert abs(sum(data.target)) < 1e-12  # residual of an OLS fit with intercept


def test_fit_recovers_the_signal_and_rescore_feeds_replay_score(tmp_path: Path) -> None:
    archive_path = write_timed_archive(tmp_path / "a.jsonl.gz", n=160)
    run = tmp_path / "queue-37__train.jsonl"
    _write_run(run, archive_path)
    result = sr.fit([archive_path], [run], alpha=1.0)
    assert result["n_train"] == 160 and result["cutoff"] == sr.CUTOFF_DATE
    assert result["weights"]["guidance"] > 0.05 and abs(result["weights"]["tone"]) < 1e-12

    out = tmp_path / "queue-37b__train.jsonl"
    assert sr.rescore(run, result, out) == 160
    scored = replay_score.load_run(out)
    assert len(scored) == 160  # the error row and the cardless trace leave the LLM path
    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert rows[-1]["traces"][0]["source"] == "no_scorecard"
    assert "p_final" not in rows[0]["traces"][0]
    lines = replay_score.score(archive_path, [("b", scored)], n_boot=50)
    assert lines[0].startswith("Felles events med utfall: 160")


def test_fit_refuses_too_few_events(tmp_path: Path) -> None:
    archive_path = write_timed_archive(tmp_path / "a.jsonl.gz", n=40)
    run = tmp_path / "r.jsonl"
    _write_run(run, archive_path)
    with pytest.raises(ValueError, match="need 100"):
        sr.fit([archive_path], [run])
    assert sr.main(["fit", "--archive", str(archive_path), "--run", str(run), "--out", str(tmp_path / "w.json")]) == 2


def test_combine_halves_the_tilt_when_samples_disagree() -> None:
    assert sr.combine([0.6, 0.7]) == pytest.approx(0.65)
    assert sr.combine([0.3, 0.9]) == pytest.approx(0.55)
    assert sr.to_percentile([2.0] * len(sr.FIELD_NAMES), 0.0, {n: 0.1 for n in sr.FIELD_NAMES}) == sr.P_MAX


def test_cli_fit_and_rescore(tmp_path: Path, capsys) -> None:
    archive_path = write_timed_archive(tmp_path / "a.jsonl.gz", n=120)
    run = tmp_path / "r.jsonl"
    _write_run(run, archive_path)
    weights = tmp_path / "w.json"
    assert sr.main(["fit", "--archive", str(archive_path), "--run", str(run), "--out", str(weights)]) == 0
    assert "SCORECARD_WEIGHTS=" in capsys.readouterr().out
    assert sr.main(["rescore", "--weights", str(weights), str(run), str(tmp_path / "o.jsonl")]) == 0
    assert "rescored=120" in capsys.readouterr().out
