"""Entry point for one event: fetch the materials, predict every focal asset.

Scoring: ΔR² beyond the earnings-surprise benchmark; only the ranking counts
(see ../docs/APPROACH.md). Time budgets against the 5-minute window: fetch
15 s, each model call 150 s plus one retry.
"""

from __future__ import annotations

import httpx

from explaining_markets import ensemble
from explaining_markets.materials import format_materials, materials_coverage, option_stats_signal

SUMMARY_TIMEOUT_SECONDS = 15.0


def predict(event: dict) -> list[dict]:
    """Return predictions for one Explaining Markets event (see `predict_with_trace`)."""
    return predict_with_trace(event)[0]


def predict_with_trace(event: dict) -> tuple[list[dict], list[dict]]:
    """Return predictions for one Explaining Markets event, and one trace per asset.

    The trace records what went into each submitted number (LLM samples, their
    average, the stacker's part, the path taken) for the prediction log. It
    never changes the predictions.

    `event` is the verified webhook payload. Useful fields:
      event["event_type"]          e.g. "EARNINGS_RELEASE"
      event["focal_assets"]        list of {"identifier_type", "identifier_value"}
      event["information_url"]     short-lived signed URL to the event's materials
                                   (a JSON bundle of items; see `format_materials`)
      event["prediction_deadline"] ISO timestamp; submit before this fires

    Required return: a list of dicts, one per focal asset:
      [{"identifier_value": "AAPL", "predicted_percentile": 0.71}, ...]

    `predicted_percentile` is a float in [0, 1] — where you predict the asset's
    next-day abnormal (market-adjusted) return will rank across all of the
    quarter's event outcomes: 0 = the quarter's most negative reaction,
    0.50 = median, 1 = its most positive. It's a cross-sectional rank across
    the quarter's events, not a percentile within the asset's own history.
    """
    summary = httpx.get(event["information_url"], timeout=SUMMARY_TIMEOUT_SECONDS)
    summary.raise_for_status()
    bundle = summary.json()

    materials = format_materials(bundle)
    option_signal = option_stats_signal(bundle) + "\n" + materials_coverage(bundle)

    # One model call per focal asset, in series — so the LLM budget below is
    # per asset, not per event. Today every event carries a single asset; if
    # that changes and you need several, run them concurrently rather than
    # raising the timeout.
    predictions: list[dict] = []
    traces: list[dict] = []
    for asset in event.get("focal_assets", []):
        trace: dict = {"ticker": asset["identifier_value"]}
        p = ensemble.predict_one(
            ticker=asset["identifier_value"],
            event_type=event.get("event_type", ""),
            materials=materials,
            option_signal=option_signal,
            bundle=bundle,
            trace=trace,
        )
        predictions.append({"identifier_value": asset["identifier_value"], "predicted_percentile": p})
        traces.append(trace)
    return predictions, traces
