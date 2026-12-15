"""Queue 17: append-only ledger, Holm/Bonferroni, deflation, and PBO by CSCV."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from statistics import NormalDist

import pytest

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import trial_ledger as ledger
import validation_hygiene as hygiene


def _result(p: float = 0.01, z: float = 2.5) -> hygiene.PairedDelta:
    return hygiene.PairedDelta(
        delta_r2_a=0.003,
        delta_r2_b=0.0,
        delta_delta=0.003,
        n=2275,
        n_boot=1000,
        ci_low=0.0002,
        ci_high=0.008,
        trials=5,
        cutoff_assumption="unknown",
        p_value=p,
        z_stat=z,
        p_method="f_test",
    )


def _entry(trial_id: str = "13A", **kwargs) -> ledger.LedgerEntry:
    return ledger.make_entry(
        _result(**kwargs),
        trial_id=trial_id,
        family="13",
        seed=0,
        plan="plan.md",
        archive="Q3.jsonl.gz",
        archive_sha256="abc",
        commit="deadbee",
        recorded_at="2026-12-15T00:00:00+00:00",
    )


def test_holm_and_bonferroni() -> None:
    assert ledger.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert ledger.holm([0.5]) == [0.5]
    assert ledger.bonferroni([0.01, 0.2], n_tests=5) == pytest.approx([0.05, 1.0])
    with pytest.raises(ValueError):
        ledger.bonferroni([0.1, 0.2, 0.3], n_tests=2)


def test_expected_max_and_deflation_grow_with_trials() -> None:
    assert ledger.expected_max_z(1) == 0.0
    assert 0.4 < ledger.expected_max_z(2) < 0.7
    assert ledger.expected_max_z(10) > ledger.expected_max_z(5) > ledger.expected_max_z(2)
    single = ledger.deflated_probability(2.0, 1)
    many = ledger.deflated_probability(2.0, 20)
    assert single == pytest.approx(NormalDist().cdf(2.0))
    assert many < single


def test_pbo_is_low_for_a_dominant_arm_and_near_half_for_noise() -> None:
    dominant = [[0.0, 0.5, 1.0] for _ in range(8)]
    assert ledger.pbo_cscv(dominant).pbo == 0.0
    rng = random.Random(7)
    pbos = []
    for _ in range(30):
        noise = [[rng.gauss(0, 1) for _ in range(6)] for _ in range(8)]
        result = ledger.pbo_cscv(noise)
        assert result.n_splits == 70
        pbos.append(result.pbo)
    assert 0.3 < sum(pbos) / len(pbos) < 0.7
    with pytest.raises(ValueError):
        ledger.pbo_cscv([[1.0, 2.0]] * 3)


def test_ledger_is_append_only_and_refuses_unregistered_trials(tmp_path: Path) -> None:
    path = tmp_path / "trials.jsonl"
    ledger.append(_entry("13A"), path)
    ledger.append(_entry("13B", p=0.06, z=1.9), path)
    ledger.append(_entry("13A", p=0.02, z=2.3), path)  # a re-run, not a new trial
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    assert json.loads(lines[0])["arm"] == "surprise_convexity_vol_over_move"
    entries = ledger.read_ledger(path)
    latest = ledger.latest_by_trial(entries)
    assert [e.trial_id for e in latest] == ["13A", "13B"]
    assert latest[0].p_value == 0.02
    with pytest.raises(ValueError, match="FROZEN_TRIALS"):
        ledger.make_entry(
            _result(),
            trial_id="99Z",
            family="99",
            seed=0,
            plan="",
            archive="",
            archive_sha256="",
            commit="",
        )


def test_same_trial_on_another_archive_is_kept_and_adjusted_separately(tmp_path: Path) -> None:
    path = tmp_path / "trials.jsonl"
    ledger.append(_entry("13A", p=0.01, z=2.6), path)
    ledger.append(_entry("13B", p=0.04, z=2.0), path)
    oos = ledger.make_entry(
        _result(p=0.02, z=2.3),
        trial_id="13A",
        family="13",
        seed=0,
        plan="plan.md",
        archive="Q4.jsonl.gz",
        archive_sha256="def",
        commit="c",
    )
    ledger.append(oos, path)
    latest = ledger.latest_by_trial(ledger.read_ledger(path))
    assert [(e.trial_id, e.archive) for e in latest] == [
        ("13A", "Q3.jsonl.gz"),
        ("13B", "Q3.jsonl.gz"),
        ("13A", "Q4.jsonl.gz"),
    ]
    rows = ledger.report_rows(ledger.read_ledger(path))
    q4 = [r for r in rows if r.entry.archive == "Q4.jsonl.gz"]
    assert len(q4) == 1 and q4[0].holm_p == pytest.approx(0.02)  # one test on Q4
    q3 = {r.entry.trial_id: r.holm_p for r in rows if r.entry.archive == "Q3.jsonl.gz"}
    assert q3 == pytest.approx({"13A": 0.02, "13B": 0.04})


def test_report_and_gate(tmp_path: Path) -> None:
    path = tmp_path / "trials.jsonl"
    strong = ledger.make_entry(
        _result(p=0.0001, z=4.0),
        trial_id="13A",
        family="13",
        seed=0,
        plan="p",
        archive="Q3.jsonl.gz",  # same archive as `weak`, so one Holm family
        archive_sha256="s",
        commit="c",
        diagnostics={"pbo": 0.1, "pbo_arms": 3.0, "fm_week_same_sign": 0.8},
    )
    weak = _entry("13B", p=0.2, z=0.8)
    ledger.append(strong, path)
    ledger.append(weak, path)
    rows = ledger.report_rows(ledger.read_ledger(path))
    assert rows[0].gate.startswith("pass")
    assert "fm_beta<0" not in rows[0].gate
    assert rows[1].gate.startswith("fail")
    assert "pbo=missing" in rows[1].gate
    reversed_entry = ledger.make_entry(
        _result(p=0.0001, z=4.0),
        trial_id="13A",
        family="13",
        seed=0,
        plan="p",
        archive="a",
        archive_sha256="s",
        commit="c",
        diagnostics={
            "pbo": 0.1,
            "pbo_arms": 3.0,
            "fm_week_same_sign": 0.9,
            "fm_week_mean_beta": -1.4,
        },
    )
    verdict = ledger.gate_verdict(reversed_entry, 0.001, 0.99)
    assert verdict.startswith("pass") and "fm_beta<0" in verdict
    assert rows[0].holm_p == pytest.approx(0.0002)
    assert ledger.main(["--report", "--ledger", str(path)]) == 0


def test_block_matrix_uses_adjusted_delta() -> None:
    rng = random.Random(1)
    n = 80
    y = [rng.random() for _ in range(n)]
    surprise = [rng.random() for _ in range(n)]
    arms = {"surprise_only": surprise, "oracle": y}
    names, matrix = ledger.block_matrix(list(range(n)), arms, y, surprise, n_blocks=4)
    assert names == ["surprise_only", "oracle"]
    assert len(matrix) == 4
    assert all(row[0] == 0.0 and row[1] > 0.5 for row in matrix)
