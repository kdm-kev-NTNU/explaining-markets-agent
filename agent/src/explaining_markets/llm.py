"""The model call: system prompt, parameter forms and response parsing.

One OpenAI-compatible chat call per sample (OPENAI_BASE_URL + OPENAI_API_KEY),
returning JSON {"predicted_percentile": x, "reason": "..."}. GPT-6 reasoning
models get their own parameter form with OPENAI_REASONING_EFFORT; older
endpoints fall through to legacy forms on a 400 "Unsupported".
"""

from __future__ import annotations

import json
import os
import re

from openai import BadRequestError, OpenAI

from explaining_markets import scorecard
from explaining_markets.config import (
    anthropic_effort,
    anthropic_model,
    llm_output_mode,
    llm_provider,
    openai_model,
    openai_reasoning_effort,
)
from explaining_markets.materials import PREVIEW_MAX_CHARS

_client: OpenAI | None = None  # lazy: importing this file must not require a key
_anthropic_client = None  # lazy, like _client
# Token usage of every Claude call in this process, for cost measurement (replay_ab.py clears and
# reads it per event). Appends from parallel samples are safe: list.append is atomic.
USAGE_LOG: list[dict] = []
# Fields of every scorecard answer in this process (research queue 37, LLM_OUTPUT_MODE=scorecard).
# replay_ab.py clears and stores it per event: the replayed cards are the regression's training data.
SCORECARD_LOG: list[dict] = []

# Claude (research queue 38): official Anthropic SDK, structured output so the answer is always
# valid JSON, server-side refusal fallback. Thinking is adaptive and always on; effort sets depth.
ANTHROPIC_MAX_TOKENS = 16000
ANTHROPIC_BETAS = ["server-side-fallback-2026-07-01"]
PREDICTION_SCHEMA = {
    "type": "object",
    "properties": {"predicted_percentile": {"type": "number"}, "reason": {"type": "string"}},
    "required": ["predicted_percentile", "reason"],
    "additionalProperties": False,
}

LLM_TIMEOUT_SECONDS = 150.0
LLM_MAX_RETRIES = 1
LLM_MAX_TOKENS = 3000  # reasoning models need headroom for the chain of thought
# With OPENAI_REASONING_EFFORT set, reasoning tokens count against the cap. Luna
# at xhigh used up to ~3 750 tokens on replayed Q4 events, so 3 000 cut off
# about one call in twenty and lost that sample. 12 000 is ~3x the largest
# seen; at ~130 tokens/s a call that used all of it would take ~95 s, inside
# LLM_TIMEOUT_SECONDS. Unused headroom costs nothing.
LLM_MAX_REASONING_TOKENS = 12000

# Parameter forms for chat.completions.create, newest first. GPT-5.5+/GPT-6
# reasoning models accept ONLY max_completion_tokens and the default
# temperature; older OpenAI-compatible endpoints (e.g. the idun GLM proxy)
# accept only legacy max_tokens. A 400 "Unsupported parameter/value" falls
# through to the next form; any other error propagates to the fallback chain.
# Rejected forms answer in well under a second, so this never eats the budget.
COMPLETION_PARAM_SETS = (
    {"max_completion_tokens": LLM_MAX_TOKENS, "temperature": 0.3},
    {"max_completion_tokens": LLM_MAX_TOKENS},  # temperature unsupported (GPT-6)
    {"max_tokens": LLM_MAX_TOKENS, "temperature": 0.3},  # legacy endpoint
    {"max_tokens": LLM_MAX_TOKENS},  # legacy endpoint, temperature unsupported
)


def completion_param_sets() -> tuple[dict, ...]:
    """Parameter forms, newest first.

    GPT-6 rejects temperature, so a reasoning-effort call is its own first
    form: max_completion_tokens plus OPENAI_REASONING_EFFORT, no temperature.
    A 400 "Unsupported parameter/value" falls through to the forms above.
    """
    effort = openai_reasoning_effort()
    if not effort:
        return COMPLETION_PARAM_SETS
    return (
        {"max_completion_tokens": LLM_MAX_REASONING_TOKENS, "reasoning_effort": effort},
        *COMPLETION_PARAM_SETS,
    )


SYSTEM_PROMPT = """\
Rank the residual equity reaction given a priced earnings surprise and a
pre-release option-implied distribution.

Predict a single percentile in [0, 1] for how the focal asset's next-day
abnormal (market-adjusted) return will rank across ALL of the quarter's
earnings events: 0 = the quarter's most negative reaction, 0.50 = median,
1 = its most positive. A great-but-fully-priced-in beat is NOT a top-decile
event — the benchmark already captures the raw earnings surprise. Your value
is in what the surprise does NOT capture: guidance shifts vs the prior
trajectory, forward-looking call content, strategic changes, expectations vs.
realized results, and divergence from option-market positioning.

Weigh, in roughly this order:
  1. Guidance / outlook — raises, holds, cuts vs the prior trajectory, and
     any quantified forward-quarter or full-year numbers in the call facts.
  2. Scenario placement — the preview carries a bull / base / bear grid with
     an estimated stock reaction per scenario. Map the realized facts onto
     that grid; where the print lands in it is your central anchor.
  3. The buy-side bar — the preview's whisper / buy-side numbers, not
     sell-side consensus, are what the market trades against. A beat of
     consensus that misses the whisper is a priced-in beat.
  4. Forward-looking call content that is novel vs restating the surprise.
  5. Reaction history — if the preview documents how this stock reacted to
     recent prints (e.g. beats repeatedly sold, drift after misses), let
     that pattern temper a consensus-line result.
  6. Strategic shifts — product launches, M&A, capital allocation, leadership.
  7. Option-market positioning — skew direction; treat implied move as size/
     confidence (do not double-count it if the preview already embeds it).
  8. Quantitative surprise vs expectations — only the part not already
     implied. Tone (small weight) and called-out risks go last.

If preview or option stats are missing, say so in the reason and rely on call
facts alone — do not invent a ticker prior.

Calibration discipline:
- Long-run base rates: about 25% of events land "up" (>0.75), 50% "neutral"
  (0.25-0.75), 25% "down" (<0.25). Default toward 0.40-0.60 when signals are
  mixed or modest.
- Reserve values above 0.80 or below 0.20 for unambiguous, multi-signal
  evidence. Do not exceed 0.90 or fall below 0.10 without overwhelming,
  lopsided evidence.
- Your number MUST vary between events — a constant answer scores exactly zero.
- Tone alone (confident vs hedging language) should move you no more than
  ~0.03 absent quantitative confirmation.

Respond with STRICT JSON only, no markdown fence, no extra text:
{"predicted_percentile": <float 0..1>, "reason": "<one short sentence>"}
"""


def active_system_prompt() -> str:
    """The system prompt the next call uses: the scorecard prompt in scorecard mode."""
    return scorecard.SCORECARD_SYSTEM_PROMPT if llm_output_mode() == "scorecard" else SYSTEM_PROMPT


def llm_available() -> bool:
    key = "ANTHROPIC_API_KEY" if llm_provider() == "anthropic" else "OPENAI_API_KEY"
    return bool(os.environ.get(key))


def ask_llm(*, ticker: str, event_type: str, materials: str, option_signal: str) -> float | None:
    """One model call (OpenAI or Claude, per LLM_PROVIDER). None on failure."""
    global _client
    if not llm_available():
        return None
    if llm_provider() == "anthropic":
        return _ask_anthropic(
            ticker, user_prompt(event_type=event_type, ticker=ticker, materials=materials, option_signal=option_signal)
        )
    if _client is None:
        # OPENAI_BASE_URL + OPENAI_API_KEY select the endpoint; OpenAI client protocol.
        _client = OpenAI(timeout=LLM_TIMEOUT_SECONDS, max_retries=LLM_MAX_RETRIES)

    messages = [
        {"role": "system", "content": active_system_prompt()},
        {
            "role": "user",
            "content": user_prompt(
                event_type=event_type, ticker=ticker, materials=materials, option_signal=option_signal
            ),
        },
    ]
    return _ask_openai(ticker, messages)


def user_prompt(*, event_type: str, ticker: str, materials: str, option_signal: str) -> str:
    """The per-event user message, identical for both providers."""
    if not materials:
        # Not a bundle this code recognises. Show the model what arrived rather
        # than nothing.
        materials = json.dumps({"note": "no recognizable materials"})[:PREVIEW_MAX_CHARS]

    if llm_output_mode() == "scorecard":
        ask = f"Fill the scorecard for {ticker}. Strict JSON with every field as an integer from -2 to 2."
    else:
        ask = (
            f"Predict the next-day abnormal-return percentile for {ticker}. "
            'Strict JSON: {"predicted_percentile": <float>, "reason": "..."}'
        )
    return f"Event type: {event_type}\nTicker: {ticker}\n\n{option_signal}\n\nEvent materials:\n{materials}\n\n{ask}"


def value_from_answer(ticker: str, text: str) -> float | None:
    """The percentile in one JSON answer: read directly, or mapped from the scorecard fields."""
    if llm_output_mode() == "scorecard":
        card = scorecard.parse_card(text)
        if card is None:
            print(f"[WARN] Scorecard answer for {ticker} is missing fields")
            return None
        intercept, weights = scorecard.load_weights()
        SCORECARD_LOG.append({"ticker": ticker, **card})
        del SCORECARD_LOG[:-1000]  # bounded, like USAGE_LOG
        return scorecard.to_percentile(card, intercept, weights)
    try:
        p = float(json.loads(text)["predicted_percentile"])
    except Exception:
        return None
    return min(1.0, max(0.0, p))  # clamp: a valid but out-of-range number still carries the ranking


def _ask_openai(ticker: str, messages: list[dict]) -> float | None:
    resp = None
    last_exc: Exception | None = None
    print(
        f"[INFO] LLM call for {ticker}: model={openai_model()} "
        f"reasoning_effort={openai_reasoning_effort() or 'default'}"
    )
    for extra in completion_param_sets():
        try:
            resp = _client.chat.completions.create(  # pyright: ignore[reportCallIssue, reportArgumentType]
                model=openai_model(), messages=messages, **extra
            )
            break
        except BadRequestError as exc:
            if "Unsupported" not in str(exc):
                raise  # a real failure — let the fallback chain handle it
            print(f"[WARN] LLM parameter form rejected for {ticker}: {exc}")
            last_exc = exc
    if resp is None:
        raise last_exc  # every parameter form rejected — never seen, but don't loop
    try:
        choice = resp.choices[0]
        content = (choice.message.content or "").strip()
    except Exception:
        return None
    if getattr(choice, "finish_reason", None) == "length":
        print(
            f"[WARN] LLM output truncated for {ticker} at "
            f"{extra.get('max_completion_tokens') or extra.get('max_tokens')} tokens "
            f"(model={openai_model()})"
        )
    m = re.search(r"\{[^{}]*\}", content, re.DOTALL)
    if not m:
        return None
    return value_from_answer(ticker, m.group(0))


def _ask_anthropic(ticker: str, prompt: str) -> float | None:
    """One Claude call with structured output. None on refusal, truncation or an unusable answer."""
    global _anthropic_client
    import anthropic

    if _anthropic_client is None:
        _anthropic_client = anthropic.Anthropic(timeout=LLM_TIMEOUT_SECONDS, max_retries=LLM_MAX_RETRIES)
    model, effort = anthropic_model(), anthropic_effort()
    schema = scorecard.SCORECARD_SCHEMA if llm_output_mode() == "scorecard" else PREDICTION_SCHEMA
    print(f"[INFO] LLM call for {ticker}: provider=anthropic model={model} effort={effort}")
    resp = _anthropic_client.beta.messages.create(
        model=model,
        max_tokens=ANTHROPIC_MAX_TOKENS,
        system=active_system_prompt(),
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        betas=ANTHROPIC_BETAS,
        fallbacks="default",
    )
    usage = getattr(resp, "usage", None)
    if usage is not None:
        USAGE_LOG.append(
            {
                "model": getattr(resp, "model", model),
                "input_tokens": getattr(usage, "input_tokens", 0) or 0,
                "output_tokens": getattr(usage, "output_tokens", 0) or 0,
                "cache_read_input_tokens": getattr(usage, "cache_read_input_tokens", 0) or 0,
                "cache_creation_input_tokens": getattr(usage, "cache_creation_input_tokens", 0) or 0,
            }
        )
        del USAGE_LOG[:-1000]  # bounded: a live container runs for weeks
    if resp.stop_reason == "refusal":
        category = getattr(getattr(resp, "stop_details", None), "category", None)
        print(f"[WARN] LLM refused for {ticker} (category={category}, model={model})")
        return None
    if resp.stop_reason == "max_tokens":
        print(f"[WARN] LLM output truncated for {ticker} at {ANTHROPIC_MAX_TOKENS} tokens (model={model})")
        return None
    text = next((block.text for block in resp.content if getattr(block, "type", None) == "text"), "")
    return value_from_answer(ticker, text)
