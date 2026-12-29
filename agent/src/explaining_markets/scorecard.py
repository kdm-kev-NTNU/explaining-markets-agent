"""Structured scorecard and linear map to a percentile (research queue 37).

Off by default. With LLM_OUTPUT_MODE=scorecard the model fills a fixed set of
directional fields (each an integer from -2 to +2) instead of writing a
percentile, and a linear map turns the fields into the percentile:

    p = clip(0.5 + intercept + sum(weight_f * field_f), P_MIN, P_MAX)

Only the ranking is scored (docs/APPROACH.md), so the map only has to order
events. The prior weights below follow the priority order of the live system
prompt; trained weights come from em_research.scorecard_regression, fitted
only on events after the model's knowledge cutoff (research/plans/scorecard_plan.md),
and are passed in SCORECARD_WEIGHTS as JSON.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping

FIELD_MIN, FIELD_MAX = -2, 2
P_MIN, P_MAX = 0.02, 0.98

# (field, what -2 .. +2 means). Order follows the live prompt's weighing order.
FIELDS: tuple[tuple[str, str], ...] = (
    ("guidance", "outlook vs the prior trajectory: -2 clear cut, 0 held or none given, +2 clear raise"),
    (
        "scenario_placement",
        "where the print lands on the preview's bull/base/bear grid: -2 bear, 0 base or no grid, +2 bull",
    ),
    ("vs_buyside_bar", "result vs the whisper / buy-side bar (not sell-side consensus): -2 well below, +2 well above"),
    (
        "forward_content",
        "novel forward-looking call content beyond the surprise: -2 clearly negative, +2 clearly positive",
    ),
    ("reaction_history", "documented reaction pattern of this stock to recent prints: -2 pushes down, +2 pushes up"),
    ("strategic", "strategic shifts (launches, M&A, capital allocation, leadership): -2 negative, +2 positive"),
    (
        "option_positioning",
        "option-market positioning vs the outcome (skew direction): -2 bearish read, +2 bullish read",
    ),
    (
        "residual_surprise",
        "the part of the quantitative surprise NOT already implied or priced: -2 negative, +2 positive",
    ),
    ("tone", "management tone and called-out risks, small weight: -2 hedging or alarmed, +2 confident"),
)
FIELD_NAMES: tuple[str, ...] = tuple(name for name, _ in FIELDS)

# Prior weights per unit of field, frozen in research/plans/scorecard_plan.md (trial 37A).
# Declining with the prompt's order; tone gets ~0.03 at most, as the prompt says.
PRIOR_WEIGHTS: dict[str, float] = {
    "guidance": 0.060,
    "scenario_placement": 0.050,
    "vs_buyside_bar": 0.040,
    "forward_content": 0.030,
    "reaction_history": 0.020,
    "strategic": 0.020,
    "option_positioning": 0.015,
    "residual_surprise": 0.015,
    "tone": 0.005,
}
PRIOR_INTERCEPT = 0.0

SCORECARD_SCHEMA = {
    "type": "object",
    "properties": {
        **{name: {"type": "integer", "enum": list(range(FIELD_MIN, FIELD_MAX + 1))} for name in FIELD_NAMES},
        "reason": {"type": "string"},
    },
    "required": [*FIELD_NAMES, "reason"],
    "additionalProperties": False,
}

_FIELD_LINES = "\n".join(f'  "{name}": {meaning}' for name, meaning in FIELDS)
_JSON_SHAPE = "{" + ", ".join(f'"{name}": <int>' for name in FIELD_NAMES) + ', "reason": "<one short sentence>"}'

SCORECARD_SYSTEM_PROMPT = f"""\
Score an earnings event on a fixed scorecard. A separate model turns your
scores into a percentile for how the focal asset's next-day abnormal
(market-adjusted) return will rank across ALL of the quarter's earnings events.

The benchmark already captures the raw earnings surprise. A great-but-fully-
priced-in beat is NOT a strong event. Score what the surprise does NOT capture:
guidance shifts vs the prior trajectory, forward-looking call content,
strategic changes, expectations vs. realized results, and divergence from
option-market positioning.

Give every field an integer from -2 to +2:
{_FIELD_LINES}

Rules:
- 0 means neutral OR not covered by the materials. Never invent a value for
  something the materials do not show; if preview or option stats are
  missing, score their fields 0 and say so in the reason.
- Use +-2 only for clear, quantified evidence; +-1 for a lean.
- Score each field on its own evidence; do not copy one judgment into all fields.
- Do not double-count: an implied move the preview already embeds belongs in
  scenario_placement, not again in option_positioning.

Respond with STRICT JSON only, no markdown fence, no extra text:
{_JSON_SHAPE}
"""


def parse_card(text: str) -> dict[str, int] | None:
    """The fields of one answer, clamped to [-2, 2]. None if any field is missing or not a number."""
    try:
        obj = json.loads(text)
    except (TypeError, ValueError):
        return None
    if not isinstance(obj, Mapping):
        return None
    card: dict[str, int] = {}
    for name in FIELD_NAMES:
        value = obj.get(name)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        card[name] = max(FIELD_MIN, min(FIELD_MAX, round(value)))
    return card


def load_weights(raw: str | None = None) -> tuple[float, dict[str, float]]:
    """(intercept, weights) from SCORECARD_WEIGHTS JSON; the prior on anything missing or invalid.

    Accepted shape (what em_research.scorecard_regression writes):
        {"intercept": 0.0, "weights": {"guidance": 0.05, ...}, ...}
    Every field must be present and numeric, or the whole prior is used.
    """
    raw = os.environ.get("SCORECARD_WEIGHTS", "") if raw is None else raw
    if raw.strip():
        try:
            obj = json.loads(raw)
            intercept = float(obj.get("intercept", 0.0))
            weights = {name: float(obj["weights"][name]) for name in FIELD_NAMES}
            return intercept, weights
        except (TypeError, ValueError, KeyError, AttributeError):
            print("[WARN] SCORECARD_WEIGHTS is not valid; using the prior weights")
    return PRIOR_INTERCEPT, dict(PRIOR_WEIGHTS)


def to_percentile(card: Mapping[str, float], intercept: float, weights: Mapping[str, float]) -> float:
    """Linear map from fields to a percentile in [P_MIN, P_MAX]."""
    p = 0.5 + intercept + sum(weights[name] * float(card.get(name, 0)) for name in FIELD_NAMES)
    return min(P_MAX, max(P_MIN, p))
