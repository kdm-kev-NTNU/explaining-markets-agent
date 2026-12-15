"""Size tilt after the LLM average (research queue 31)."""

from __future__ import annotations

import pytest

import predict as predict_module
from explaining_markets import size_tilt
from explaining_markets.config import DEFAULT_SIZE_TILT_WEIGHT, size_tilt_weight


def _bundle(preview: str | None) -> dict:
    items = [{"id": "earnings-call-facts", "kind": "facts", "content": ["Revenue grew."]}]
    if preview is not None:
        items.append({"id": "earnings-preview", "kind": "text", "content": preview})
    return {"items": items}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("**Last price:** $91.55. Market cap ≈ $5.70B.", 5.70e9),
        ("**Mkt cap:** ~$1.04T · **Beta:** 1.1", 1.04e12),
        ("a ~$18M market cap company with $0.1M of revenue", 18e6),
        ("Market cap is ~$296B, with a forward P/E", 296e9),
        ("No size here, revenue $12.3B.", None),
    ],
)
def test_parse_market_cap(text: str, expected: float | None) -> None:
    value = size_tilt.parse_market_cap(text)
    assert value == (pytest.approx(expected) if expected is not None else None)


def test_size_rank_is_monotone_and_bounded() -> None:
    caps = [1e5, 1e7, 1e8, 1e9, 1e10, 1e11, 1e13]
    ranks = [size_tilt.size_rank(c) for c in caps]
    assert ranks == sorted(ranks)
    assert ranks[0] == 0.0 and ranks[-1] == 1.0
    median_cap = 10 ** size_tilt.REFERENCE_LOG10_CAP_QUANTILES[50]
    assert size_tilt.size_rank(median_cap) == pytest.approx(0.5)


def test_apply_tilts_large_up_small_down_and_skips_missing() -> None:
    large, note = size_tilt.apply(0.5, _bundle("Market cap ≈ $500B"), 0.06)
    small, _ = size_tilt.apply(0.5, _bundle("Market cap ≈ $20M"), 0.06)
    assert large > 0.5 > small
    assert large - 0.5 <= 0.03 + 1e-12 and 0.5 - small <= 0.03 + 1e-12
    assert note and "size_rank" in note
    assert size_tilt.apply(0.7, _bundle(None), 0.06) == (0.7, None)
    assert size_tilt.apply(0.7, _bundle("No cap here"), 0.06) == (0.7, None)
    assert size_tilt.apply(0.7, _bundle("Market cap ≈ $500B"), 0.0) == (0.7, None)
    assert size_tilt.apply(0.99, _bundle("Market cap ≈ $5T"), 0.2)[0] == 1.0


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("", DEFAULT_SIZE_TILT_WEIGHT), ("0", 0.0), ("0.1", 0.1), ("0.5", DEFAULT_SIZE_TILT_WEIGHT), ("x", DEFAULT_SIZE_TILT_WEIGHT)],
)
def test_size_tilt_weight_is_bounded(monkeypatch, raw: str, expected: float) -> None:
    monkeypatch.setenv("SIZE_TILT_WEIGHT", raw)
    assert size_tilt_weight() == pytest.approx(expected)


def test_predict_one_tilts_only_the_llm_path(monkeypatch, capsys) -> None:
    monkeypatch.setenv("PREDICTION_SAMPLES", "1")
    monkeypatch.delenv("SIZE_TILT_WEIGHT", raising=False)
    monkeypatch.setattr(predict_module, "_ask_llm", lambda **_: 0.6)
    p = predict_module._predict_one(
        ticker="AAPL",
        event_type="EARNINGS_RELEASE",
        materials="m",
        option_signal="s",
        bundle=_bundle("Market cap ≈ $3.5T"),
    )
    assert p > 0.6
    assert "[SIZE_TILT] AAPL" in capsys.readouterr().out

    monkeypatch.setenv("SIZE_TILT_WEIGHT", "0")
    off = predict_module._predict_one(
        ticker="AAPL",
        event_type="EARNINGS_RELEASE",
        materials="m",
        option_signal="s",
        bundle=_bundle("Market cap ≈ $3.5T"),
    )
    assert off == 0.6

    monkeypatch.setattr(predict_module, "_ask_llm", lambda **_: None)
    neutral = predict_module._predict_one(
        ticker="AAPL",
        event_type="EARNINGS_RELEASE",
        materials="m",
        option_signal="s",
        bundle=_bundle("Market cap ≈ $3.5T"),
    )
    assert neutral == 0.5  # no LLM and no option stats: neutral, never tilted
