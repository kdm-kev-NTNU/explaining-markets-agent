"""Queue 24: surprise scaled by the implied-move rank, frozen before any run."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import archive as archive_mod
import implied_move
import validation_hygiene as hygiene


def test_trial_is_registered_and_check_mode_does_not_run() -> None:
    assert "24A" in [trial.trial_id for trial in hygiene.FROZEN_TRIALS]
    assert implied_move.main(["--check"]) == 0
    assert implied_move.main(["--run"]) == 2
    assert implied_move.main(["--record"]) == 2
    with pytest.raises(ValueError):
        implied_move.predictions("24Z", [0.5], [])


def test_move_rank_is_cross_sectional_and_missing_is_the_midpoint() -> None:
    ranks = implied_move.move_rank([0.02, None, 0.08, 0.05, 0.0])
    assert ranks[1] == 0.5 and ranks[4] == 0.5
    assert ranks[0] == 0.0 and ranks[2] == 1.0
    assert ranks[0] < ranks[3] < ranks[2]
    assert implied_move.move_rank([None, None]) == [0.5, 0.5]


def test_scaling_keeps_the_median_and_widens_with_the_move() -> None:
    assert implied_move.scaled_surprise(0.5, 1.0) == 0.5
    assert implied_move.scaled_surprise(0.9, 0.0) == 0.5
    assert implied_move.scaled_surprise(0.9, 1.0) == pytest.approx(0.9)
    assert implied_move.scaled_surprise(0.9, 0.5) == pytest.approx(0.7)
    assert implied_move.scaled_surprise(0.1, 1.0) < implied_move.scaled_surprise(0.1, 0.5)
    for s in (0.0, 0.3, 1.0):
        for m in (0.0, 0.4, 1.0):
            assert 0.0 <= implied_move.scaled_surprise(s, m) <= 1.0


def test_uniform_move_scores_zero_delta_r2() -> None:
    rows = [
        archive_mod.ArchiveRow(f"e{i}", f"T{i}", car1, surprise, None, None)
        for i, (car1, surprise) in enumerate(
            [(0.01, 0.001), (-0.02, -0.002), (0.03, 0.004), (0.0, 0.0), (0.05, 0.006)]
        )
    ]
    y, surprise_pct, rows = archive_mod.with_percentiles(rows)
    prediction = implied_move.predictions("24A", surprise_pct, rows)
    # Every move is missing, so m = 0.5 everywhere: an affine map of surprise.
    assert abs(hygiene.delta_r_squared(y, surprise_pct, prediction)) < 1e-9


def test_record_includes_every_offline_arm_in_pbo(tmp_path: Path, timed_archive: Path) -> None:
    import trial_ledger as ledger

    archive_path = timed_archive
    ledger_path = tmp_path / "trials.jsonl"
    code = implied_move.main(
        ["--run", "--record", "--archive", str(archive_path), "--n-boot", "20", "--ledger", str(ledger_path)]
    )
    assert code == 0
    entries = ledger.read_ledger(ledger_path)
    assert [e.trial_id for e in entries] == ["24A"]
    assert entries[0].family == "24"
    assert entries[0].diagnostics["pbo_arms"] == 4.0
    assert entries[0].p_method == "f_test"
