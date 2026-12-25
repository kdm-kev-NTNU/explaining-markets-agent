"""Research queue 37: scorecard prompt, parsing and the linear map. Off unless LLM_OUTPUT_MODE=scorecard."""

from __future__ import annotations

import json

import pytest
from test_llm import _ask_claude, _claude, _claude_client

from explaining_markets import config, llm, prediction_log, scorecard

NEUTRAL = {name: 0 for name in scorecard.FIELD_NAMES}


def _answer(**fields) -> str:
    return json.dumps({**NEUTRAL, **fields, "reason": "x"})


def test_mode_is_off_by_default(monkeypatch) -> None:
    monkeypatch.delenv("LLM_OUTPUT_MODE", raising=False)
    assert config.llm_output_mode() == "percentile"
    assert llm.active_system_prompt() is llm.SYSTEM_PROMPT
    monkeypatch.setenv("LLM_OUTPUT_MODE", "mystery")
    assert config.llm_output_mode() == "percentile"
    monkeypatch.setenv("LLM_OUTPUT_MODE", " Scorecard ")
    assert config.llm_output_mode() == "scorecard"
    assert llm.active_system_prompt() is scorecard.SCORECARD_SYSTEM_PROMPT


def test_prompt_schema_and_prior_cover_the_same_fields() -> None:
    names = set(scorecard.FIELD_NAMES)
    assert set(scorecard.PRIOR_WEIGHTS) == names
    assert set(scorecard.SCORECARD_SCHEMA["required"]) == names | {"reason"}
    assert all(f'"{name}"' in scorecard.SCORECARD_SYSTEM_PROMPT for name in names)
    weights = [scorecard.PRIOR_WEIGHTS[name] for name in scorecard.FIELD_NAMES]
    assert weights == sorted(weights, reverse=True)  # the prompt's priority order
    assert 2 * scorecard.PRIOR_WEIGHTS["tone"] <= 0.03  # tone alone moves at most ~0.03


def test_parse_card_clamps_and_rejects_incomplete_answers() -> None:
    card = scorecard.parse_card(_answer(guidance=5, tone=-1.4))
    assert card is not None and card["guidance"] == 2 and card["tone"] == -1
    assert scorecard.parse_card(json.dumps({"guidance": 1})) is None
    assert scorecard.parse_card(_answer(guidance="up")) is None
    assert scorecard.parse_card(_answer(guidance=True)) is None
    assert scorecard.parse_card("not json") is None
    assert scorecard.parse_card("[1, 2]") is None


def test_map_orders_events_and_stays_inside_the_band() -> None:
    intercept, weights = scorecard.PRIOR_INTERCEPT, scorecard.PRIOR_WEIGHTS
    assert scorecard.to_percentile(NEUTRAL, intercept, weights) == 0.5
    up = scorecard.to_percentile({**NEUTRAL, "guidance": 2}, intercept, weights)
    lean = scorecard.to_percentile({**NEUTRAL, "guidance": 1}, intercept, weights)
    assert up == pytest.approx(0.62) and 0.5 < lean < up
    every_max = {name: 2 for name in scorecard.FIELD_NAMES}
    every_min = {name: -2 for name in scorecard.FIELD_NAMES}
    assert scorecard.to_percentile(every_max, intercept, weights) == scorecard.P_MAX
    assert scorecard.to_percentile(every_min, intercept, weights) == scorecard.P_MIN


def test_weights_from_env_or_prior(monkeypatch, capsys) -> None:
    trained = {"intercept": 0.01, "weights": {name: 0.02 for name in scorecard.FIELD_NAMES}, "cutoff": "2026-06-30"}
    monkeypatch.setenv("SCORECARD_WEIGHTS", json.dumps(trained))
    intercept, weights = scorecard.load_weights()
    assert intercept == 0.01 and weights["tone"] == 0.02
    monkeypatch.delenv("SCORECARD_WEIGHTS")
    assert scorecard.load_weights() == (0.0, scorecard.PRIOR_WEIGHTS)
    partial = {"weights": {"guidance": 0.1}}
    assert scorecard.load_weights(json.dumps(partial)) == (0.0, scorecard.PRIOR_WEIGHTS)
    assert scorecard.load_weights("{broken") == (0.0, scorecard.PRIOR_WEIGHTS)
    assert "not valid" in capsys.readouterr().out


def test_claude_scorecard_call_uses_its_prompt_schema_and_log(monkeypatch) -> None:
    monkeypatch.setenv("LLM_OUTPUT_MODE", "scorecard")
    monkeypatch.delenv("SCORECARD_WEIGHTS", raising=False)
    monkeypatch.setattr(llm, "SCORECARD_LOG", [])
    client, messages = _claude_client(_claude(_answer(guidance=2, scenario_placement=1)))
    assert _ask_claude(monkeypatch, client) == pytest.approx(0.5 + 0.12 + 0.05)
    sent = messages.calls[0]
    assert sent["system"] == scorecard.SCORECARD_SYSTEM_PROMPT
    assert sent["output_config"]["format"]["schema"] is scorecard.SCORECARD_SCHEMA
    assert "Fill the scorecard for AAPL" in sent["messages"][0]["content"]
    assert llm.SCORECARD_LOG == [{"ticker": "AAPL", **NEUTRAL, "guidance": 2, "scenario_placement": 1}]


def test_incomplete_scorecard_is_a_failed_sample(monkeypatch, capsys) -> None:
    monkeypatch.setenv("LLM_OUTPUT_MODE", "scorecard")
    monkeypatch.setattr(llm, "SCORECARD_LOG", [])
    client, _ = _claude_client(_claude(json.dumps({"guidance": 1, "reason": "x"})))
    assert _ask_claude(monkeypatch, client) is None
    assert llm.SCORECARD_LOG == [] and "missing fields" in capsys.readouterr().out


def test_openai_scorecard_answer_is_mapped(monkeypatch) -> None:
    from types import SimpleNamespace

    monkeypatch.setenv("LLM_OUTPUT_MODE", "scorecard")
    monkeypatch.setattr(llm, "SCORECARD_LOG", [])
    message = SimpleNamespace(content="Here: " + _answer(vs_buyside_bar=-2))
    resp = SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")])
    sent: list[dict] = []

    def create(**kwargs):
        sent.append(kwargs)
        return resp

    monkeypatch.setattr(
        llm, "_client", SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    )
    assert llm._ask_openai("MSFT", [{"role": "system", "content": llm.active_system_prompt()}]) == pytest.approx(0.42)
    assert sent[0]["messages"][0]["content"] == scorecard.SCORECARD_SYSTEM_PROMPT


def test_run_context_records_the_output_mode(monkeypatch) -> None:
    monkeypatch.setenv("LLM_OUTPUT_MODE", "scorecard")
    context = prediction_log.run_context(llm.active_system_prompt())
    assert context["output_mode"] == "scorecard"
    monkeypatch.delenv("LLM_OUTPUT_MODE")
    assert prediction_log.run_context(llm.active_system_prompt())["output_mode"] == "percentile"
