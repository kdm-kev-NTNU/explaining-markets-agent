"""predict() end to end: fetch the bundle, fall back without a model key."""

from __future__ import annotations

from bundles import SAMPLE_EVENT, FakeResponse

from explaining_markets import pipeline


def test_predict_fallback_shape(monkeypatch) -> None:
    """Without an LLM key the deterministic option-stats fallback fires
    (a VARYING signal — a constant 0.5 scores exactly ΔR² 0).
    With no option stats either, the flat 0.5 delivery fallback applies."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(pipeline.httpx, "get", lambda *a, **k: FakeResponse())

    preds = pipeline.predict(SAMPLE_EVENT)

    assert isinstance(preds, list)
    assert len(preds) == len(SAMPLE_EVENT["focal_assets"])
    returned = {p["identifier_value"] for p in preds}
    assert returned == {"AAPL", "MSFT"}
    for p in preds:
        assert set(p) == {"identifier_value", "predicted_percentile"}
        assert 0.0 <= p["predicted_percentile"] <= 1.0
        # STATS carries skew_25_delta = -0.0412 → fallback = 0.5 - (-0.0412)*1.5 ≈ 0.562
        assert abs(p["predicted_percentile"] - 0.5618) < 1e-3

    # No option stats at all → flat 0.5 delivery fallback (avoids imputation).
    monkeypatch.setattr(
        pipeline.httpx, "get", lambda *a, **k: FakeResponse(json_value={"items": []})
    )
    preds2 = pipeline.predict(SAMPLE_EVENT)
    assert all(p["predicted_percentile"] == 0.5 for p in preds2)
