"""Queue 30: edge-decay monitor over the organisers' LLM baselines."""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import edge_decay as ed


def test_rolling_alarm_needs_consecutive_windows_covering_zero() -> None:
    strong = [0.02, 0.03, 0.025, 0.02, 0.03, 0.028, 0.022]
    _, alarm = ed.rolling_alarm(strong, window=4, consecutive=3)
    assert not alarm
    fading = [0.03, 0.02, 0.01, 0.0, -0.01, 0.005, -0.02, 0.0, -0.01]
    windows, alarm = ed.rolling_alarm(fading, window=4, consecutive=3)
    assert alarm
    assert len(windows) == len(fading) - 4 + 1


def test_default_rule_is_calibrated_on_a_no_decay_placebo() -> None:
    # Weekly mean and spread like the gemini baseline over five quarters.
    assert ed.placebo_alarm_rate(0.056, 0.046, 43, trials=300) <= 0.10
    assert ed.placebo_alarm_rate(0.056, 0.046, 43, window=4, consecutive=3, trials=300) >= 0.8


def test_falling_quarters() -> None:
    assert ed.falling([0.05, 0.04, 0.03, 0.02])
    assert not ed.falling([0.05, 0.04, 0.045, 0.02])
    assert not ed.falling([0.05, 0.04])


def test_baseline_predictions_are_read_per_model_and_ticker(tmp_path: Path) -> None:
    path = tmp_path / "x.jsonl.gz"
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write(
            json.dumps(
                {
                    "event_id": "e1",
                    "baseline_predictions": {"gemini/a": {"AAA": 0.7}, "openai/a": {"AAA": 0.4, "BBB": True}},
                }
            )
            + "\n"
        )
    preds = ed.baseline_predictions(path)
    assert preds == {"gemini/a": {("e1", "AAA"): 0.7}, "openai/a": {("e1", "AAA"): 0.4}}


def test_leaderboard_summary_reads_the_q4_rows(tmp_path: Path) -> None:
    csv_path = tmp_path / "lb.csv"
    csv_path.write_text(
        "captured_at,period,rank,total,score\n"
        "2026-11-27T00:00:00+00:00,2026Q4,170,390,0.046\n"
        "2026-11-27T00:00:00+00:00,2026Q4-CONTEST,170,371,0.047\n"
        "2026-12-08T00:00:00+00:00,2026Q4,164,392,0.052\n",
        encoding="utf-8",
    )
    line = ed.leaderboard_summary(csv_path)[0]
    assert "0.0460" in line and "0.0520" in line and "170 → 164 av 392" in line
    assert ed.leaderboard_summary(tmp_path / "missing.csv") == ["(ingen leaderboard-historikk)"]
