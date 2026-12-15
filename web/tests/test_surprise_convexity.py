"""Queue 13: monotone surprise map, frozen trials, and archive paired contrast."""

from __future__ import annotations

import sys
from pathlib import Path

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import archive as archive_mod
import surprise_convexity as convexity
import validation_hygiene as hygiene

GRID = [i / 20 for i in range(21)]


def test_trials_are_frozen_and_run_needs_archive() -> None:
    assert convexity.TRIAL_ID == "13A"
    assert convexity.CURVATURE_K == 2.0
    assert convexity.CUTOFF_ASSUMPTION == "unknown"
    assert convexity.main(["--check"]) == 0
    assert convexity.main(["--run"]) == 2


def test_missing_option_stats_are_linear() -> None:
    assert convexity.uncertainty(None, 0.08) == 0.0
    assert convexity.uncertainty(0.08, 0.0) == 0.0
    assert convexity.uncertainty(0.08, 0.08) == 0.0
    assert convexity.uncertainty(0.16, 0.08) == 1.0
    assert convexity.uncertainty(0.12, 0.08) == 0.5
    for s in GRID:
        assert convexity.surprise_reaction(s, 0.0) == s


def test_high_uncertainty_is_steeper_at_the_median_and_flatter_in_the_tail() -> None:
    steep = (convexity.surprise_reaction(0.55, 1.0) - 0.5) / 0.05
    flat = (1.0 - convexity.surprise_reaction(0.95, 1.0)) / 0.05
    assert steep > 1.0
    assert flat < 1.0
    assert convexity.surprise_reaction(0.6, 1.0) > 0.6


def test_map_stays_in_unit_interval_and_is_monotone() -> None:
    for u in (0.0, 0.5, 1.0):
        values = [convexity.surprise_reaction(s, u) for s in GRID]
        assert values[0] == 0.0
        assert values[-1] == 1.0
        assert abs(convexity.surprise_reaction(0.5, u) - 0.5) < 1e-12
        assert values == sorted(values)
        assert all(0.0 <= value <= 1.0 for value in values)


def test_vol_rank_uncertainty_is_cross_sectional() -> None:
    ranks = convexity.uncertainty_vol_rank([0.02, None, 0.08, 0.05])
    assert ranks[1] == 0.0
    assert ranks[0] < ranks[3] < ranks[2]
    assert ranks[0] == 0.0
    assert ranks[2] == 1.0


def test_record_appends_both_trials_with_family_diagnostics(
    tmp_path: Path, timed_archive: Path
) -> None:
    import trial_ledger as ledger

    archive_path = timed_archive
    ledger_path = tmp_path / "trials.jsonl"
    assert convexity.main(["--record"]) == 2
    code = convexity.main(
        [
            "--run",
            "--record",
            "--archive",
            str(archive_path),
            "--n-boot",
            "20",
            "--ledger",
            str(ledger_path),
        ]
    )
    assert code == 0
    entries = ledger.read_ledger(ledger_path)
    assert [e.trial_id for e in entries] == ["13A", "13B"]
    for entry in entries:
        assert entry.family == "13"
        assert entry.p_method == "f_test"
        assert 0.0 <= entry.diagnostics["pbo"] <= 1.0
        assert entry.diagnostics["pbo_arms"] == 3.0
        assert entry.diagnostics["pbo_blocks"] == 8.0
        assert "fm_week_same_sign" in entry.diagnostics
        assert len(entry.archive_sha256) == 64


def test_zero_uncertainty_transform_scores_zero_delta_r2() -> None:
    rows = [
        archive_mod.ArchiveRow("e1", "A", 0.01, 0.001, None, None),
        archive_mod.ArchiveRow("e2", "B", -0.02, -0.002, None, None),
        archive_mod.ArchiveRow("e3", "C", 0.03, 0.004, None, None),
        archive_mod.ArchiveRow("e4", "D", 0.00, 0.000, None, None),
        archive_mod.ArchiveRow("e5", "E", 0.05, 0.006, None, None),
    ]
    y, surprise_pct, rows = archive_mod.with_percentiles(rows)
    result = convexity.run_trial("13A", y, surprise_pct, rows, n_boot=20, seed=0)
    assert abs(result.delta_r2_a) < 1e-9
    assert abs(result.delta_delta) < 1e-9
    assert result.trials == hygiene.trial_count() == 10
