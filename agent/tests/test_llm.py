"""The model call: parameter forms, reasoning effort, truncation."""

from __future__ import annotations

import pytest

from explaining_markets import llm


@pytest.fixture(autouse=True)
def _openai_provider(monkeypatch) -> None:
    """Most tests here exercise the OpenAI path; the Claude tests set LLM_PROVIDER themselves."""
    monkeypatch.setenv("LLM_PROVIDER", "openai")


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


def _reply(content: str | None, finish: str = "stop"):
    class _Message:
        pass

    message = _Message()
    message.content = content

    class _Choice:
        pass

    choice = _Choice()
    choice.message, choice.finish_reason = message, finish

    class _Response:
        choices = [choice]

    return _Response()


class _ScriptedClient:
    """Answers each create() with the next scripted item (an exception is raised)."""

    def __init__(self, *script) -> None:
        self.script, self.calls = list(script), []
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _bad_request(message: str):
    import httpx
    from openai import BadRequestError

    response = httpx.Response(400, request=httpx.Request("POST", "https://api.test/chat"))
    return BadRequestError(message, response=response, body=None)


def _ask(monkeypatch, client, materials: str = "facts") -> float | None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.delenv("OPENAI_REASONING_EFFORT", raising=False)
    monkeypatch.setattr(llm, "_client", client)
    return llm.ask_llm(ticker="AAPL", event_type="EARNINGS_RELEASE", materials=materials, option_signal="s")


def test_no_key_means_no_call(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert llm.ask_llm(ticker="A", event_type="E", materials="m", option_signal="s") is None


def test_an_unsupported_parameter_form_falls_through_to_the_next(monkeypatch, capsys) -> None:
    client = _ScriptedClient(
        _bad_request("Unsupported parameter: temperature"), _reply('{"predicted_percentile": 0.4}')
    )
    assert _ask(monkeypatch, client) == 0.4
    assert "temperature" in client.calls[0] and "temperature" not in client.calls[1]
    assert "parameter form rejected" in capsys.readouterr().out


def test_other_bad_requests_reach_the_fallback_chain(monkeypatch) -> None:
    with pytest.raises(Exception, match="context length"):
        _ask(monkeypatch, _ScriptedClient(_bad_request("context length exceeded")))


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ('noise {"predicted_percentile": 1.7, "reason": "x"} noise', 1.0),
        ('{"predicted_percentile": -0.2}', 0.0),
        ('{"reason": "no number"}', None),
        ("no json at all", None),
        (None, None),
    ],
)
def test_responses_are_parsed_defensively(monkeypatch, content, expected) -> None:
    assert _ask(monkeypatch, _ScriptedClient(_reply(content))) == expected


def test_unrecognised_materials_are_named_in_the_prompt(monkeypatch) -> None:
    client = _ScriptedClient(_reply('{"predicted_percentile": 0.5}'))
    _ask(monkeypatch, client, materials="")
    assert "no recognizable materials" in client.calls[0]["messages"][1]["content"]


class _ClaudeMessages:
    def __init__(self, *replies) -> None:
        self.replies, self.calls = list(replies), []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.replies.pop(0)


def _claude(text: str | None, stop: str = "end_turn", category: str | None = None):
    from types import SimpleNamespace

    content = [SimpleNamespace(type="thinking", thinking="")]
    if text is not None:
        content.append(SimpleNamespace(type="text", text=text))
    usage = SimpleNamespace(
        input_tokens=1200, output_tokens=800, cache_read_input_tokens=0, cache_creation_input_tokens=0
    )
    return SimpleNamespace(
        stop_reason=stop,
        content=content,
        stop_details=SimpleNamespace(category=category),
        model="claude-opus-5-5",
        usage=usage,
    )


def _claude_client(*replies):
    from types import SimpleNamespace

    messages = _ClaudeMessages(*replies)
    return SimpleNamespace(beta=SimpleNamespace(messages=messages)), messages


def _ask_claude(monkeypatch, client) -> float | None:
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    monkeypatch.delenv("ANTHROPIC_EFFORT", raising=False)
    monkeypatch.setattr(llm, "_anthropic_client", client)
    return llm.ask_llm(ticker="AAPL", event_type="EARNINGS_RELEASE", materials="facts", option_signal="skew")


def test_claude_gets_structured_output_effort_and_fallback(monkeypatch) -> None:
    client, messages = _claude_client(_claude('{"predicted_percentile": 0.73, "reason": "guidance raised"}'))
    assert _ask_claude(monkeypatch, client) == 0.73
    sent = messages.calls[0]
    assert sent["model"] == "claude-opus-5-5" and sent["system"] == llm.SYSTEM_PROMPT
    assert sent["output_config"]["effort"] == "high"
    assert sent["output_config"]["format"]["schema"]["required"] == ["predicted_percentile", "reason"]
    assert sent["fallbacks"] == "default" and sent["betas"] == ["server-side-fallback-2026-07-01"]
    assert "temperature" not in sent and "thinking" not in sent
    prompt = sent["messages"][0]["content"]
    assert prompt == llm.user_prompt(
        event_type="EARNINGS_RELEASE", ticker="AAPL", materials="facts", option_signal="skew"
    )


def test_claude_usage_is_logged_for_cost(monkeypatch) -> None:
    monkeypatch.setattr(llm, "USAGE_LOG", [])
    client, _ = _claude_client(_claude('{"predicted_percentile": 0.5, "reason": "x"}'), _claude(None, stop="refusal"))
    _ask_claude(monkeypatch, client)
    _ask_claude(monkeypatch, client)  # a refused call is billed too
    assert [u["output_tokens"] for u in llm.USAGE_LOG] == [800, 800]
    assert llm.USAGE_LOG[0] == {
        "model": "claude-opus-5-5",
        "input_tokens": 1200,
        "output_tokens": 800,
        "cache_read_input_tokens": 0,
        "cache_creation_input_tokens": 0,
    }


@pytest.mark.parametrize(
    ("reply", "expected", "warning"),
    [
        (lambda: _claude(None, stop="refusal", category="cyber"), None, "refused for AAPL (category=cyber"),
        (lambda: _claude('{"predicted_percentile": 0.6', stop="max_tokens"), None, "truncated for AAPL"),
        (lambda: _claude('{"predicted_percentile": 1.4, "reason": "x"}'), 1.0, None),
        (lambda: _claude("not json"), None, None),
    ],
)
def test_claude_answers_are_handled_defensively(monkeypatch, capsys, reply, expected, warning) -> None:
    client, _ = _claude_client(reply())
    assert _ask_claude(monkeypatch, client) == expected
    if warning:
        assert warning in capsys.readouterr().out


def test_provider_choice_and_keys(monkeypatch) -> None:
    from explaining_markets import config

    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert config.llm_provider() == "anthropic"  # Claude is live since queue 38A
    monkeypatch.setenv("LLM_PROVIDER", "OpenAI")
    assert config.llm_provider() == "openai"
    monkeypatch.setenv("LLM_PROVIDER", "mystery")
    assert config.llm_provider() == "anthropic"
    monkeypatch.delenv("PREDICTION_SAMPLES", raising=False)
    assert config.prediction_samples() == 1
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert not llm.llm_available()  # the anthropic provider needs its own key; no silent OpenAI call
    monkeypatch.setenv("ANTHROPIC_EFFORT", "turbo")
    assert config.anthropic_effort() == "high"
    monkeypatch.setenv("ANTHROPIC_EFFORT", "MAX")
    assert config.anthropic_effort() == "max"
    monkeypatch.setenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
    assert config.anthropic_model() == "claude-sonnet-5-5"


def test_run_context_names_the_provider(monkeypatch) -> None:
    from explaining_markets import prediction_log

    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    context = prediction_log.run_context(llm.SYSTEM_PROMPT)
    assert context["provider"] == "anthropic" and context["model"] == "claude-opus-5-5"
