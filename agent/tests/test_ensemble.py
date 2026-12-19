"""Samples → average → fallbacks."""

from __future__ import annotations

import pytest
from bundles import STATS_ITEM, make_bundle

from explaining_markets import ensemble, llm


def test_samples_are_averaged_and_disagreement_halves_the_tilt() -> None:
    """Queue 15a and 11: mean of samples; wide spread pulls toward 0.5."""
    assert ensemble.combine_samples([]) is None
    assert ensemble.combine_samples([0.7]) == 0.7
    assert ensemble.combine_samples([0.6, 0.7]) == pytest.approx(0.65)
    assert ensemble.combine_samples([0.4, 0.9]) == pytest.approx(0.575)
    a, b = ensemble.combine_samples([0.8, 0.85]), ensemble.combine_samples([0.5, 0.95])
    assert a > b > 0.5


def test_predict_one_runs_parallel_samples_and_drops_failures(monkeypatch) -> None:
    monkeypatch.setenv("PREDICTION_SAMPLES", "3")
    answers = iter([0.6, None, RuntimeError("boom")])
    calls = []

    def fake_ask(**kwargs):
        calls.append(kwargs["ticker"])
        answer = next(answers)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(llm, "ask_llm", fake_ask)
    p = ensemble.predict_one(ticker="AAPL", event_type="EARNINGS_RELEASE", materials="m", option_signal="s")
    assert calls == ["AAPL"] * 3
    assert p == 0.6


def test_all_samples_failing_falls_back_to_option_stats(monkeypatch) -> None:
    monkeypatch.setattr(llm, "ask_llm", lambda **_: None)
    p = ensemble.predict_one(
        ticker="AAPL",
        event_type="EARNINGS_RELEASE",
        materials="m",
        option_signal="s",
        bundle=make_bundle(STATS_ITEM),
    )
    assert p == pytest.approx(0.5 + 0.0412 * 1.5)


@pytest.mark.parametrize("raw,expected", [("", 1), ("2", 2), ("5", 5), ("0", 1), ("9", 1), ("x", 1)])
def test_prediction_samples_is_bounded(monkeypatch, raw, expected) -> None:
    from explaining_markets.config import prediction_samples

    monkeypatch.setenv("PREDICTION_SAMPLES", raw)
    assert prediction_samples() == expected
