"""Queue 31 (rejected): size tilt on baseline predictions, kept reproducible."""

from __future__ import annotations

from pathlib import Path

import pytest

from em_research import size_tilt_weight as size
from tests.helpers import add_baselines, write_timed_archive


def test_size_percentile_is_a_mid_rank_in_the_reference() -> None:
    reference = [1.0, 2.0, 2.0, 3.0]
    assert size.size_percentile(2.0, reference) == pytest.approx(0.5)
    assert size.size_percentile(0.0, reference) == 0.0
    assert size.size_percentile(9.0, reference) == 1.0
    assert size.size_percentile(2.0, []) == 0.5


def test_tilt_is_bounded_and_skips_missing_size() -> None:
    assert size.tilt(0.6, None, 0.1) == 0.6
    assert size.tilt(0.6, 0.9, 0.0) == 0.6
    assert size.tilt(0.6, 1.0, 0.1) == pytest.approx(0.65)
    assert size.tilt(0.99, 1.0, 0.1) == 1.0
    assert size.tilt(0.01, 0.0, 0.1) == 0.0


def test_grid_scores_tilt_each_baseline_over_the_frozen_grid(tmp_path: Path) -> None:
    archive = add_baselines(write_timed_archive(tmp_path / "a.jsonl.gz", n=160), models=("m/a", "m/b"))
    reference = size.reference_log_caps([archive])
    assert len(reference) == 160 and reference == sorted(reference)
    scores = size.grid_scores(archive, reference)
    assert set(scores) == {"m/a", "m/b"}
    assert all(set(by_w) == set(size.GRID) for by_w in scores.values())
    means = size.mean_by_w(scores)
    assert means[0.0] == pytest.approx((scores["m/a"][0.0] + scores["m/b"][0.0]) / 2)


def test_cli_selects_on_q3_and_reports_q4(tmp_path: Path, capsys) -> None:
    for quarter, seed in (("2026Q3", 1), ("2026Q4", 2)):
        path = tmp_path / f"EARNINGS_RELEASE_{quarter}.jsonl.gz"
        add_baselines(write_timed_archive(path, n=140, seed=seed))
    assert size.main(["--archive-dir", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "chosen_w=" in out and "q4_best_w=" in out
