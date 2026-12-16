"""Shared synthetic events and bundles for the agent tests."""

from __future__ import annotations

SAMPLE_EVENT = {
    "id": "evt_test_1",
    "event_id": "11111111-1111-1111-1111-111111111111",
    "event_type": "EARNINGS_RELEASE",
    "timing_category": "SCHEDULED",
    "event_datetime": "2026-01-15T21:00:00Z",
    "focal_assets": [
        {"identifier_type": "TICKER", "identifier_value": "AAPL"},
        {"identifier_type": "TICKER", "identifier_value": "MSFT"},
    ],
    "information_url": "https://example.test/disclosure",
    "prediction_deadline": "2026-01-15T21:05:00Z",
}


PREVIEW = "# Acme (ACME) — Q3 FY2026 Earnings Preview\n\n## Consensus Estimates\nEPS $1.20\n"
STATS = {
    "as_of": "2026-10-05T19:36:12Z",
    "methodology": "v1",
    "implied_earnings_volatility": {"value": 0.0847, "status": "ok"},
    "implied_absolute_earnings_move": {"value": 0.0676, "status": "ok"},
    "skew_25_delta": {"value": -0.0412, "status": "ok"},
}
FACTS_ITEM = {
    "id": "earnings-call-facts",
    "kind": "facts",
    "source": "earnings_call",
    "media_type": "application/json",
    "content": ["Revenue rose 12% year over year.", "Full-year guidance was raised."],
}
PREVIEW_ITEM = {
    "id": "earnings-preview",
    "kind": "text",
    "source": "claude_code_web_research",
    "media_type": "text/markdown",
    "content": PREVIEW,
}
STATS_ITEM = {
    "id": "option-implied-stats",
    "kind": "stats",
    "source": "option_market",
    "media_type": "application/json",
    "content": STATS,
}
# The real shape behind `information_url`.
BUNDLE = {
    "schema_version": "1.0",
    "event_id": "11111111-1111-1111-1111-111111111111",
    "generated_at": "2026-10-05T21:30:00Z",
    "items": [FACTS_ITEM, PREVIEW_ITEM, STATS_ITEM],
}


def make_bundle(*items) -> dict:
    return {**BUNDLE, "items": list(items)}


class FakeResponse:
    def __init__(self, json_value: dict | None = None) -> None:
        self._json = json_value if json_value is not None else BUNDLE

    def raise_for_status(self) -> None:  # noqa: D401 - stub
        return None

    def json(self) -> dict:
        return self._json
