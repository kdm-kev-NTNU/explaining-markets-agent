"""Explaining Markets strategy entry point: ``predict(event)`` → cross-sectional percentiles.

The strategy lives in the ``explaining_markets`` package:

  pipeline.py   fetch the event's materials, predict each focal asset
  materials.py  format facts, preview and option statistics for the model
  llm.py        system prompt, model call and response parsing
  ensemble.py   parallel samples → average → stacker blend → fallbacks
  stacker.py    archive-trained gradient-boosted model blended with the LLM

Per focal asset:
  1. Fetch the materials bundle from information_url (facts, preview, option stats).
  2. Deterministic option signal (skew + vol) as prompt context and fallback.
  3. PREDICTION_SAMPLES parallel LLM calls, each returning
     {"predicted_percentile": x, "reason": "..."}; averaged, with the tilt
     halved when the samples disagree, then blended with the stacker.
  4. On LLM failure: option signal alone; then 0.5 (delivery beats imputation;
     constant baselines earn nothing — last resort).

This module only re-exports the public entry points, so the Modal app and the
starter convention ("edit predict.py") keep one obvious place to look.
"""

from __future__ import annotations

from explaining_markets.llm import SYSTEM_PROMPT
from explaining_markets.pipeline import predict, predict_with_trace

__all__ = ["SYSTEM_PROMPT", "predict", "predict_with_trace"]
