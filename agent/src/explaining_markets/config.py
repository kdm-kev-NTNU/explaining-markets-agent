"""Configuration read from the environment.

In deployment these come from your local ``.env`` file, which Modal loads at
deploy time (see ``.env.example`` and ``modal_app.py``).

Required:
  EM_API_KEY         your submission's API key; sent as the X-API-Key header
  EM_WEBHOOK_SECRET  your signing secret (whsec_...); verifies incoming webhooks

Optional:
  EM_API_BASE_URL    API base URL (default: production)
  OPENAI_API_KEY     when set, predict.py makes real LLM calls; otherwise it
                     falls back to a 0.5 baseline so the round-trip still works
  OPENAI_MODEL       model name for predict.py (default: gpt-5.4-nano)
  LLM_PROVIDER       "openai" (default) or "anthropic": which SDK answers the
                     model calls. Anthropic needs ANTHROPIC_API_KEY.
  ANTHROPIC_MODEL    Claude model for the anthropic provider (default: claude-opus-5-5)
  ANTHROPIC_EFFORT   output_config.effort for Claude (default: high; low..max)
  OPENAI_REASONING_EFFORT
                     when set (e.g. xhigh), sent as reasoning_effort on the
                     GPT-6 request. Unset means the parameter is omitted.
  PREDICTION_SAMPLES independent LLM calls per asset, run in parallel and
                     averaged (default 2, range 1..5; invalid values use 2)
  LLM_OUTPUT_MODE    "percentile" (default): the model writes the percentile.
                     "scorecard": the model fills fixed fields that a linear
                     map turns into the percentile (research queue 37, not live)
  SCORECARD_WEIGHTS  JSON weights for the scorecard map (default: the prior
                     weights in scorecard.py; invalid values use the prior)
  STACKER_WEIGHT     blend weight of the archive-trained stacker after the LLM
                     average (default: the weight stored with the model;
                     range 0..0.8; 0 turns it off; invalid values use the default)
"""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_API_BASE_URL = "https://api.explainingmarkets.ai/v1"
DEFAULT_OPENAI_MODEL = "gpt-5.4-nano"
DEFAULT_PREDICTION_SAMPLES = 1  # one Claude call (research queue 38A); Luna used two
MAX_PREDICTION_SAMPLES = 5
MAX_STACKER_WEIGHT = 0.8


@dataclass(frozen=True)
class Config:
    api_key: str
    webhook_secret: str
    api_base_url: str

    @classmethod
    def from_env(cls) -> Config:
        """Load and validate required config. Raises if a required var is missing."""
        return cls(
            api_key=_require("EM_API_KEY"),
            webhook_secret=_require("EM_WEBHOOK_SECRET"),
            api_base_url=os.environ.get("EM_API_BASE_URL", DEFAULT_API_BASE_URL).rstrip("/"),
        )


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"{name} is not set. Add it to your .env file (copy .env.example to .env), then re-deploy. See the README."
        )
    return value


def openai_model() -> str:
    return os.environ.get("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)


def openai_reasoning_effort() -> str | None:
    """Reasoning effort for GPT-6 calls. None omits the parameter."""
    value = os.environ.get("OPENAI_REASONING_EFFORT", "").strip()
    return value or None


DEFAULT_ANTHROPIC_MODEL = "claude-opus-5-5"
DEFAULT_ANTHROPIC_EFFORT = "high"
ANTHROPIC_EFFORTS = ("low", "medium", "high", "xhigh", "max")


def llm_provider() -> str:
    """Which SDK answers model calls: "anthropic" (default since queue 38A) or "openai" (LLM_PROVIDER=openai)."""
    value = os.environ.get("LLM_PROVIDER", "").strip().lower()
    return "openai" if value == "openai" else "anthropic"


def anthropic_model() -> str:
    return os.environ.get("ANTHROPIC_MODEL", "").strip() or DEFAULT_ANTHROPIC_MODEL


def anthropic_effort() -> str:
    """Claude effort level; invalid values use the default."""
    value = os.environ.get("ANTHROPIC_EFFORT", "").strip().lower()
    return value if value in ANTHROPIC_EFFORTS else DEFAULT_ANTHROPIC_EFFORT


def llm_output_mode() -> str:
    """ "scorecard" (research queue 37, only with LLM_OUTPUT_MODE=scorecard) or "percentile" (default)."""
    value = os.environ.get("LLM_OUTPUT_MODE", "").strip().lower()
    return "scorecard" if value == "scorecard" else "percentile"


def prediction_samples() -> int:
    """LLM samples per asset. Out-of-range or non-integer values use the default."""
    raw = os.environ.get("PREDICTION_SAMPLES", "").strip()
    try:
        value = int(raw)
    except ValueError:
        return DEFAULT_PREDICTION_SAMPLES
    return value if 1 <= value <= MAX_PREDICTION_SAMPLES else DEFAULT_PREDICTION_SAMPLES


def stacker_weight(default: float) -> float:
    """Stacker blend weight. Empty, non-numeric or out-of-range values use the default."""
    raw = os.environ.get("STACKER_WEIGHT", "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return value if 0.0 <= value <= MAX_STACKER_WEIGHT else default
