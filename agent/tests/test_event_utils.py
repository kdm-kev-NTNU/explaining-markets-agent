"""Event helpers: tickers, neutral TEST predictions, submission body, deadline logging."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from explaining_markets import event_utils

EVENT = {
    "event_id": "e1",
    "event_type": "EARNINGS_RELEASE",
    "focal_assets": [{"identifier_value": "AAPL"}, {"identifier_value": "MSFT"}],
}


def test_tickers_and_neutral_predictions() -> None:
    assert event_utils.tickers(EVENT) == ["AAPL", "MSFT"]
    assert event_utils.tickers({}) == []
    assert event_utils.neutral_predictions(EVENT) == [
        {"identifier_value": "AAPL", "predicted_percentile": 0.5},
        {"identifier_value": "MSFT", "predicted_percentile": 0.5},
    ]
    assert event_utils.to_submission("e1", []) == {"event_id": "e1", "predictions": []}


def test_test_deliveries_are_recognised() -> None:
    assert event_utils.is_test({**EVENT, "event_type": "TEST"})
    assert not event_utils.is_test(EVENT)


def test_deadline_logging_is_best_effort(capsys) -> None:
    soon = (datetime.now(UTC) + timedelta(minutes=5)).isoformat().replace("+00:00", "Z")
    event_utils.log_deadline({**EVENT, "prediction_deadline": soon})
    event_utils.log_deadline({**EVENT, "prediction_deadline": "not a date"})
    event_utils.log_deadline(EVENT)
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 2 and "s left)" in out[0] and out[1] == "[event e1] deadline not a date"
