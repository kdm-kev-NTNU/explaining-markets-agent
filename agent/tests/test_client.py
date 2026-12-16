"""Submitting predictions: one authenticated POST, errors raised, nothing retried."""

from __future__ import annotations

import pytest

from explaining_markets import client
from explaining_markets.config import Config

CONFIG = Config(api_key="key-1", webhook_secret="whsec_x", api_base_url="https://api.test/v1")


class _Response:
    def __init__(self, status: int, body: dict | None = None, text: str = "") -> None:
        self.status_code, self._body, self.text = status, body or {}, text

    def json(self) -> dict:
        return self._body


def test_submit_posts_the_event_with_the_api_key(monkeypatch) -> None:
    seen = {}

    def fake_post(url, *, json, headers, timeout):
        seen.update(url=url, json=json, headers=headers, timeout=timeout)
        return _Response(201, {"accepted": True})

    monkeypatch.setattr(client.httpx, "post", fake_post)
    predictions = [{"identifier_value": "AAPL", "predicted_percentile": 0.7}]
    assert client.submit_predictions(event_id="e1", predictions=predictions, config=CONFIG) == {"accepted": True}
    assert seen["url"] == "https://api.test/v1/predictions"
    assert seen["json"] == {"event_id": "e1", "predictions": predictions}
    assert seen["headers"]["X-API-Key"] == "key-1" and seen["timeout"] == 15.0


def test_a_rejected_submission_raises(monkeypatch) -> None:
    monkeypatch.setattr(client.httpx, "post", lambda *a, **k: _Response(403, text="SUBMISSION_DISABLED"))
    with pytest.raises(client.PredictionSubmissionError, match="403 SUBMISSION_DISABLED"):
        client.submit_predictions(event_id="e1", predictions=[], config=CONFIG)
