"""Queue 23: size and 52-week momentum parsed from the preview text."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import archive as archive_mod
import preview_factors as pf
import validation_hygiene as hygiene


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("**Last price:** $91.55. Market cap ≈ $5.70B. 52-wk", 5.70e9),
        ("**Stock:** ~$751 | **Mkt cap:** ~$27.7B | **52-wk range:**", 27.7e9),
        ("Market cap is ~$296B, with a forward P/E", 296e9),
        ("**Mkt cap:** ~$1.04T · **Beta:** 1.1", 1.04e12),
        ("Nuwellis is a ~$4.5M market cap medical device company", 4.5e6),
        ("a ~$18M market cap company with $0.1M of quarterly revenue", 18e6),
        ("**Market cap:** $1,150M as of July 31", 1.15e9),
        ("No size information here, revenue $12.3B.", None),
    ],
)
def test_market_cap_formats(text: str, expected: float | None) -> None:
    value = pf.parse_market_cap(text)
    if expected is None:
        assert value is None
    else:
        assert value == pytest.approx(expected)


def test_52_week_range_formats() -> None:
    assert pf.parse_52w_range("52-wk range $23.30–$105.47.") == (23.30, 105.47)
    assert pf.parse_52w_range("its 52‑week range of $11.37–$30.44 after") == (11.37, 30.44)
    assert pf.parse_52w_range("**52-wk:** $1.77–$6.67") == (1.77, 6.67)
    assert pf.parse_52w_range("52-week range: $464.91 – $808.16") == (464.91, 808.16)
    assert pf.parse_52w_range("52-week range $90 to $40") is None
    assert pf.parse_52w_range("no range") is None


def test_last_price_ignores_price_targets_and_reads_the_header_only() -> None:
    assert pf.parse_last_price("**Last price:** $91.55 (close)") == 91.55
    assert pf.parse_last_price("**Stock:** ~$751 (Aug 5)") == 751.0
    assert pf.parse_last_price("Consensus price target $45 (+12%)") is None
    late = "\n" * pf.HEAD_LINES + "**Last price:** $10"
    assert pf.parse_last_price(late) is None


def test_range_position_and_plausibility() -> None:
    assert pf.range_position(55.0, 10.0, 100.0) == pytest.approx(0.5)
    assert pf.range_position(105.0, 10.0, 100.0) == 1.0  # within the 15 % slack
    assert pf.range_position(0.59, 61.64, 107.54) is None  # a misread price
    assert pf.range_position(None, 10.0, 100.0) is None
    factors = pf.extract("**Last price:** $55 · Market cap ≈ $2B · 52-wk range $10–$100")
    assert factors.market_cap == pytest.approx(2e9)
    assert factors.position_52w == pytest.approx(0.5)
    assert pf.extract(None) == pf.PreviewFactors(None, None, None, None, None)


def test_predictions_rank_and_fill_missing_with_the_midpoint() -> None:
    rows = [archive_mod.ArchiveRow(f"e{i}", f"T{i}", 0.0, 0.0, None, None) for i in range(4)]
    factors = {
        "e0": pf.PreviewFactors(1e9, 50.0, 10.0, 100.0, 0.9),
        "e1": pf.PreviewFactors(5e9, 20.0, 10.0, 100.0, 0.1),
        "e2": pf.PreviewFactors(None, None, None, None, None),
    }
    size = pf.predictions("23A", rows, factors)
    assert size == [1.0, 0.0, 0.5, 0.5]  # smallest cap -> highest prediction
    momentum = pf.predictions("23B", rows, factors)
    assert momentum == [1.0, 0.0, 0.5, 0.5]
    with pytest.raises(ValueError):
        pf.predictions("23Z", rows, factors)


def test_trials_registered_and_cli_guards() -> None:
    ids = [trial.trial_id for trial in hygiene.FROZEN_TRIALS]
    assert "23A" in ids and "23B" in ids
    assert pf.main([]) == 0
    assert pf.main(["--run"]) == 2
    assert pf.main(["--record"]) == 2


def test_record_logs_both_trials_with_all_offline_arms(tmp_path: Path, timed_archive: Path) -> None:
    import trial_ledger as ledger

    ledger_path = tmp_path / "trials.jsonl"
    code = pf.main(
        [
            "--run",
            "--record",
            "--archive",
            str(timed_archive),
            "--n-boot",
            "20",
            "--ledger",
            str(ledger_path),
        ]
    )
    assert code == 0
    entries = ledger.read_ledger(ledger_path)
    assert [e.trial_id for e in entries] == ["23A", "23B"]
    for entry in entries:
        assert entry.family == "23"
        assert entry.diagnostics["pbo_arms"] == 6.0
