"""Per-archive prediction cache for the PBO family diagnostics (queue 17)."""

from __future__ import annotations

from pathlib import Path

from em_research import archive as archive_mod
from em_research import cache_arms, implied_move, preview_factors
from em_research import surprise_convexity as convexity
from em_research import trial_ledger as ledger
from tests.helpers import write_timed_archive


def test_every_offline_arm_is_cached_and_readable(tmp_path: Path) -> None:
    archive = write_timed_archive(tmp_path / "EARNINGS_RELEASE_2026Q3.jsonl.gz", n=80)
    cached = cache_arms.cache_archive(archive, tmp_path / "cache")
    expected = {*convexity.TRIALS, *implied_move.TRIALS, *preview_factors.TRIALS}
    assert set(cached) == expected
    _, _, rows = archive_mod.with_percentiles(archive_mod.load_rows(archive))
    keys = ledger.row_keys([r.event_id for r in rows], [r.ticker for r in rows])
    arms = ledger.load_arms(archive.name, keys, tmp_path / "cache")
    assert set(arms) >= expected
    assert all(len(values) == 80 for values in arms.values())


def test_cli_caches_each_archive(tmp_path: Path, capsys) -> None:
    archive = write_timed_archive(tmp_path / "x.jsonl.gz", n=40)
    assert cache_arms.main(["--archive", str(archive), "--cache-dir", str(tmp_path / "c")]) == 0
    assert "x.jsonl.gz" in capsys.readouterr().out
