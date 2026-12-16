"""The model call: parameter forms, reasoning effort, truncation."""

from __future__ import annotations

from explaining_markets import llm


def test_reasoning_effort_is_a_separate_first_form(monkeypatch) -> None:
    """Unset effort leaves the existing chain untouched. Set effort is the
    first GPT-6 form: max_completion_tokens plus that effort, no temperature,
    and the old forms stay behind it so an unsupported effort still falls through."""
    monkeypatch.delenv("OPENAI_REASONING_EFFORT", raising=False)
    assert llm.completion_param_sets() == llm.COMPLETION_PARAM_SETS

    monkeypatch.setenv("OPENAI_REASONING_EFFORT", "max")
    sets = llm.completion_param_sets()
    assert sets[0] == {
        "max_completion_tokens": llm.LLM_MAX_REASONING_TOKENS,
        "reasoning_effort": "max",
    }
    assert "temperature" not in sets[0]
    assert sets[1:] == llm.COMPLETION_PARAM_SETS


class _CapturingCompletions:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)

        class _Message:
            content = '{"predicted_percentile": 0.61, "reason": "guidance raised"}'

        class _Choice:
            message = _Message()

        class _Response:
            choices = [_Choice()]

        return _Response()


class _CapturingClient:
    def __init__(self) -> None:
        self.completions = _CapturingCompletions()
        self.chat = self


def test_ask_llm_sends_luna_max_without_temperature(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-6-luna")
    monkeypatch.setenv("OPENAI_REASONING_EFFORT", "max")
    client = _CapturingClient()
    monkeypatch.setattr(llm, "_client", client)

    value = llm.ask_llm(
        ticker="AAPL",
        event_type="EARNINGS_RELEASE",
        materials="facts",
        option_signal="skew",
    )

    assert value == 0.61
    sent = client.completions.calls[0]
    assert sent["model"] == "gpt-6-luna"
    assert sent["reasoning_effort"] == "max"
    assert sent["max_completion_tokens"] == llm.LLM_MAX_REASONING_TOKENS
    assert "temperature" not in sent
    # Reasoning tokens count against the cap: Luna xhigh used ~3 750 on Q4 replays.
    assert llm.LLM_MAX_REASONING_TOKENS >= 3 * 3750 > llm.LLM_MAX_TOKENS


def test_truncated_output_is_logged(monkeypatch, capsys) -> None:
    """Queue 8: finish_reason=length is visible in the logs."""

    class _Truncated:
        def create(self, **_):
            class _Choice:
                finish_reason = "length"

                class message:
                    content = '{"predicted_percentile": 0.5'

            class _Response:
                choices = [_Choice()]

            return _Response()

    client = _CapturingClient()
    client.completions = _Truncated()
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "_client", client)
    llm.ask_llm(ticker="AAPL", event_type="EARNINGS_RELEASE", materials="f", option_signal="s")
    assert "truncated for AAPL" in capsys.readouterr().out
