"""Readiness-check helpers: outcome-free payloads, spread sample, verdict."""

from __future__ import annotations

from explaining_markets import readiness


def _record(i: int, ids: tuple[str, ...]) -> dict:
    return {
        "event_id": f"ea_{i}",
        "event_type": "EARNINGS_RELEASE",
        "event_datetime": "2026-11-02T21:00:00Z",
        "focal_assets": [{"identifier_type": "TICKER", "identifier_value": f"T{i}"}],
        "disclosure": {"items": [{"id": item, "content": []} for item in ids]},
        "event_returns": {f"T{i}": {"car1": 0.05}},
        "metrics": {"earnings_surprise": {"surprise": 0.01}},
        "baseline_predictions": {"openai/x": {f"T{i}": 0.7}},
    }


FULL = ("earnings-call-facts", "earnings-preview", "option-implied-stats")
PREVIEW = ("earnings-call-facts", "earnings-preview")
FACTS = ("earnings-call-facts",)


def test_payload_carries_no_outcome() -> None:
    event = readiness.event_from_record(_record(1, FULL))
    assert set(event) == {"event_id", "event_type", "event_datetime", "focal_assets", "information_url"}
    assert "car1" not in str(event) and "0.7" not in str(event)


def test_selection_is_deterministic_and_covers_every_kind() -> None:
    records = (
        [_record(i, FULL) for i in range(30)]
        + [_record(100 + i, PREVIEW) for i in range(30)]
        + [_record(200 + i, FACTS) for i in range(3)]
        + [_record(300, ("earnings-preview",))]  # no call facts: never picked
    )
    first = readiness.select_records(records, n=9, seed=1)
    assert [r["event_id"] for r in first] == [r["event_id"] for r in readiness.select_records(records, n=9, seed=1)]
    kinds = [readiness.bundle_kind(r) for r in first]
    assert kinds.count("preview+stats") == kinds.count("preview") == kinds.count("facts") == 3
    assert "ea_300" not in {r["event_id"] for r in readiness.select_records(records, n=64)}


def _clean(**overrides) -> dict:
    trace = {
        "ticker": "T1",
        "source": "llm",
        "samples": [0.6, 0.62],
        "n_samples": 2,
        "stacker_weight": 0.1,
        "stacker": {"percentile": 0.5, "weight": 0.1},
    }
    result = {
        "event_id": "ea_1",
        "has_facts": True,
        "seconds": 40.0,
        "traces": [trace],
        "log_lines": ["[INFO] LLM call for T1", "[STACKER] T1: stacker=0.500"],
    }
    trace.update(overrides.pop("trace", {}))
    result.update(overrides)
    return result


def test_verdict_passes_a_clean_run_and_flags_each_failure() -> None:
    assert readiness.verdict([_clean()]) == (True, [])
    cases = {
        "source": _clean(trace={"source": "neutral"}),
        "samples": _clean(trace={"samples": [0.6]}),
        "stacker": _clean(trace={"stacker": {"skipped": "FileNotFoundError", "weight": 0.1}}),
        "latency": _clean(seconds=251.0),
        "[WARN]": _clean(log_lines=["[WARN] LLM call failed for T1: timeout"]),
        "error": _clean(error="HTTPError: 500", traces=[]),
        "no prediction": _clean(traces=[]),
    }
    for word, result in cases.items():
        ok, flags = readiness.verdict([result])
        assert not ok and any(word in flag for flag in flags), word
    assert readiness.verdict([_clean(trace={"stacker": None, "stacker_weight": 0.0})])[0]  # stacker off on purpose


def test_uniform_sample_is_seeded_and_scored_only() -> None:
    records = [{**_record(i, PREVIEW), "return_status": "ok"} for i in range(50)]
    records += [{**_record(99, PREVIEW), "return_status": "pending"}, _record(98, ("earnings-preview",))]
    first = readiness.sample_records(records, n=10, seed=3)
    assert [r["event_id"] for r in first] == [r["event_id"] for r in readiness.sample_records(records, n=10, seed=3)]
    assert len(first) == 10 and {"ea_99", "ea_98"}.isdisjoint(
        r["event_id"] for r in readiness.sample_records(records, 60)
    )
