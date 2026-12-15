"""Queue 20/21A: tone from the call facts, and the per-archive arm cache."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import archive as archive_mod
import text_features as tf
import trial_ledger as ledger
import validation_hygiene as hygiene


def test_net_tone_is_bounded_and_signed() -> None:
    assert tf.net_tone(tf.tokens("Revenue beat estimates with record growth")) > 0
    assert tf.net_tone(tf.tokens("Margins declined on weak demand and headwinds")) < 0
    assert tf.net_tone([]) == 0.0
    value = tf.net_tone(["strong"] * 50)
    assert 0 < value < 1


def test_features_split_guidance_and_topics() -> None:
    facts = [
        "Revenue grew 12% to a record $4.1 billion.",
        "The company raised full-year guidance on strong demand.",
        "Gross margin declined 50 bps on higher costs.",
    ]
    f = tf.features(facts)
    assert f is not None
    assert f.n_facts == 3
    assert f.guidance_tone is not None and f.guidance_tone > 0
    assert f.guidance_share == pytest.approx(1 / 3)
    assert f.margin_share == pytest.approx(1 / 3)
    assert f.demand_share == pytest.approx(1 / 3)
    assert tf.features([]) is None
    assert tf.features(["Revenue grew 5% in the quarter."]).guidance_tone is None


def test_predictions_rank_and_fill_missing() -> None:
    rows = [archive_mod.ArchiveRow(f"e{i}", f"T{i}", 0.0, 0.0, None, None) for i in range(3)]
    by_event = {
        "e0": tf.features(["Strong record beat."]),
        "e1": tf.features(["Weak decline and losses."]),
    }
    assert tf.predictions("20A", rows, by_event) == [1.0, 0.0, 0.5]
    assert tf.predictions("21A", rows, by_event) == [0.5, 0.5, 0.5]
    with pytest.raises(ValueError):
        tf.predictions("20Z", rows, by_event)


def test_trials_registered() -> None:
    ids = [t.trial_id for t in hygiene.FROZEN_TRIALS]
    assert "20A" in ids and "21A" in ids
    assert tf.main([]) == 0
    assert tf.main(["--run"]) == 2


def test_arm_cache_round_trip(tmp_path: Path) -> None:
    keys = ["e1:A", "e2:B"]
    ledger.save_arm("X_2026Q4.jsonl.gz", "20A", keys, [0.1, 0.9], tmp_path)
    arms = ledger.load_arms("X_2026Q4.jsonl.gz", ["e2:B", "e3:C"], tmp_path)
    assert arms == {"20A": [0.9, 0.5]}
    assert ledger.load_arms("other.jsonl.gz", keys, tmp_path) == {}
    with pytest.raises(ValueError):
        ledger.save_arm("X.jsonl.gz", "99Z", keys, [0.1, 0.9], tmp_path)


def test_record_uses_cached_arms_for_pbo(tmp_path: Path, timed_archive: Path) -> None:
    ledger_path = tmp_path / "trials.jsonl"
    cache = tmp_path / "cache"
    code = tf.main(
        [
            "--run",
            "--record",
            "--archive",
            str(timed_archive),
            "--n-boot",
            "20",
            "--ledger",
            str(ledger_path),
            "--cache-dir",
            str(cache),
        ]
    )
    assert code == 0
    entries = ledger.read_ledger(ledger_path)
    assert [e.trial_id for e in entries] == ["20A", "21A"]
    assert entries[0].diagnostics["pbo_arms"] == 3.0  # surprise-only + 20A + 21A
    assert (cache / "timed" / "20A.json").exists()
