"""Durable prediction log: traces, records, files and the worker hook."""

from __future__ import annotations

import json
from pathlib import Path

import modal_app
import predict as predict_module
import pytest
from test_stacker import FACTS_UP, _bundle, tiny_model  # noqa: F401  (fixture)

from explaining_markets import ensemble, llm, pipeline
from explaining_markets import prediction_log as plog

EVENT = {
    "event_id": "evt-log",
    "event_type": "EARNINGS_RELEASE",
    "event_datetime": "2027-01-20T21:00:00Z",
    "information_url": "https://example.test/materials",
    "focal_assets": [{"identifier_type": "TICKER", "identifier_value": "AAA"}],
}


class _Response:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


class _Volume:
    def __init__(self) -> None:
        self.commits = 0

    def commit(self) -> None:
        self.commits += 1


@pytest.fixture
def fake_llm(monkeypatch):
    samples = iter([0.62, 0.58, 0.62, 0.58])
    monkeypatch.setenv("PREDICTION_SAMPLES", "2")
    monkeypatch.delenv("STACKER_WEIGHT", raising=False)
    monkeypatch.setattr(pipeline.httpx, "get", lambda *a, **k: _Response(_bundle(FACTS_UP)))
    monkeypatch.setattr(llm, "ask_llm", lambda **_: next(samples))


def test_trace_matches_the_submitted_prediction(tiny_model, fake_llm) -> None:  # noqa: F811
    predictions, traces = pipeline.predict_with_trace(EVENT)
    trace = traces[0]
    assert trace["ticker"] == "AAA" and trace["source"] == "llm"
    assert sorted(trace["samples"]) == [0.58, 0.62] and trace["n_samples"] == 2
    assert trace["p_llm"] == pytest.approx(0.60)
    assert trace["stacker"]["weight"] == pytest.approx(0.3)
    assert len(trace["stacker"]["top"]) == 3
    assert trace["p_final"] == predictions[0]["predicted_percentile"]
    expected = 0.7 * 0.60 + 0.3 * trace["stacker"]["percentile"]
    assert trace["p_final"] == pytest.approx(expected)
    assert predict_module.predict(EVENT) == predictions  # same number with or without the trace


def test_fallback_paths_are_traced(monkeypatch) -> None:
    monkeypatch.setattr(llm, "ask_llm", lambda **_: None)
    trace: dict = {}
    p = ensemble.predict_one(
        ticker="AAA",
        event_type="EARNINGS_RELEASE",
        materials="m",
        option_signal="s",
        bundle={"items": []},
        trace=trace,
    )
    assert p == 0.5 and trace["source"] == "neutral" and trace["p_final"] == 0.5
    test_trace: dict = {}
    ensemble.predict_one(ticker="T", event_type="TEST", materials="", option_signal="", trace=test_trace)
    assert test_trace["source"] == "test"


def test_record_holds_numbers_not_materials(tiny_model, fake_llm, tmp_path: Path) -> None:  # noqa: F811
    _, traces = pipeline.predict_with_trace(EVENT)
    context = plog.run_context(llm.SYSTEM_PROMPT)
    record = plog.build_record(EVENT, traces[0], accepted_at="2027-01-20T21:01:00+00:00", context=context)
    assert record["schema_version"] == 1 and record["quarter"] == "2027Q1"
    assert record["model"] and len(record["prompt_sha"]) == 12
    path = plog.write_record(tmp_path, record)
    assert path == tmp_path / "2027Q1" / "evt-log__AAA.json"
    text = path.read_text(encoding="utf-8")
    assert json.loads(text)["p_final"] == record["p_final"]
    assert all(fact not in text for fact in FACTS_UP)
    assert "Market cap" not in text
    assert plog.log_line(record).startswith("[PRED] {")


def test_rewrite_replaces_and_assets_get_separate_files(tmp_path: Path) -> None:
    base = {"event_id": "e/1", "quarter": "2027Q1", "p_final": 0.4}
    plog.write_record(tmp_path, {**base, "ticker": "AAA"})
    plog.write_record(tmp_path, {**base, "ticker": "AAA", "p_final": 0.6})
    plog.write_record(tmp_path, {**base, "ticker": "BBB"})
    files = sorted(p.name for p in (tmp_path / "2027Q1").iterdir())
    assert files == ["e_1__AAA.json", "e_1__BBB.json"]  # no stray tmp files, no path escape
    assert json.loads((tmp_path / "2027Q1" / "e_1__AAA.json").read_text())["p_final"] == 0.6


def test_worker_hook_writes_commits_and_skips_tests(monkeypatch, tmp_path: Path, capsys) -> None:
    volume = _Volume()
    monkeypatch.setattr(modal_app, "prediction_log", volume)
    monkeypatch.setattr(modal_app, "PREDICTION_LOG_ROOT", str(tmp_path))
    trace = {"ticker": "AAA", "source": "llm", "samples": [0.6], "p_llm": 0.6, "p_final": 0.6}
    modal_app._record_predictions(EVENT, [trace])
    assert (tmp_path / "2027Q1" / "evt-log__AAA.json").exists() and volume.commits == 1
    assert "[PRED]" in capsys.readouterr().out
    modal_app._record_predictions({**EVENT, "event_type": "TEST"}, [trace])
    assert volume.commits == 1


def test_worker_hook_never_raises(monkeypatch, capsys) -> None:
    def boom(*_a, **_k):
        raise RuntimeError("disk full")

    monkeypatch.setattr(plog, "build_record", boom)
    modal_app._record_predictions(EVENT, [{"ticker": "AAA"}])
    assert "[WARN] prediction log failed" in capsys.readouterr().out
