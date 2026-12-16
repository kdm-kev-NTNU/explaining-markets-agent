"""Queue 22/26L/32 stacker stages on synthetic quarters, including the live export."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest

from em_research import ml_models as ml
from em_research import stacker
from tests.helpers import add_baselines, write_quarter

STARTS = {
    "2025Q4": datetime(2025, 10, 6, tzinfo=UTC),
    "2026Q1": datetime(2026, 1, 6, tzinfo=UTC),
    "2026Q2": datetime(2026, 4, 6, tzinfo=UTC),
    "2026Q3": datetime(2026, 7, 6, tzinfo=UTC),
    "2026Q4": datetime(2026, 10, 6, tzinfo=UTC),
}


@pytest.fixture(scope="module")
def five_quarters(tmp_path_factory) -> Path:
    folder = tmp_path_factory.mktemp("archive")
    for k, (quarter, start) in enumerate(STARTS.items()):
        path = write_quarter(folder / f"EARNINGS_RELEASE_{quarter}.jsonl.gz", start, 140, seed=k)
        if quarter in ("2026Q3", "2026Q4"):
            add_baselines(path, models=("org/a", "org/b"), seed=k)
    return folder


def test_score_percentile_is_monotone_and_bounded() -> None:
    reference = np.linspace(-1, 1, 500)
    scores = np.array([-5.0, -0.5, 0.0, 0.5, 5.0])
    pct = stacker.score_percentile(scores, reference)
    assert pct[0] == 0.0 and pct[-1] == 1.0
    assert np.all(np.diff(pct) > 0)


def test_live_design_has_no_surprise_rank(five_quarters: Path) -> None:
    data = {q: ml.load_quarter(five_quarters / f"EARNINGS_RELEASE_{q}.jsonl.gz", q) for q in ("2025Q4", "2026Q1")}
    x_train, target, x_test, names, fitted = stacker.design(
        [data["2025Q4"]], data["2026Q1"], five_quarters, include_surprise=False, include_emb=False
    )
    assert "surprise_rank" not in names and len(names) == len(stacker.LIVE_BASE) + ml.LDA_TOPICS
    assert x_train.shape == (140, len(names)) and x_test.shape == (140, len(names))
    assert len(target) == 140 and fitted == {}


def test_live_stage_reports_every_test_quarter(five_quarters: Path, capsys) -> None:
    assert stacker.main(["--archive-dir", str(five_quarters), "--stage", "live", "--n-boot", "50"]) == 0
    out = capsys.readouterr().out
    assert all(f"test={q} trial=26L" in out for q in ("2026Q1", "2026Q2", "2026Q3", "2026Q4"))


def test_blend_stage_chooses_on_q3_and_validates_on_q4(five_quarters: Path, capsys) -> None:
    assert stacker.main(["--archive-dir", str(five_quarters), "--stage", "blend"]) == 0
    out = capsys.readouterr().out
    assert "chosen_w=" in out and "2026Q4" in out


def test_export_writes_artefacts_the_agent_reproduces(five_quarters: Path, tmp_path: Path) -> None:
    import lightgbm

    out = tmp_path / "model"
    args = ["--archive-dir", str(five_quarters), "--stage", "export", "--w", "0.1", "--export-dir", str(out)]
    assert stacker.main(args) == 0
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["blend_weight"] == 0.1 and meta["n_train"] == 5 * 140
    assert meta["features"] == list(stacker.LIVE_BASE) + [f"lda_{k}" for k in range(ml.LDA_TOPICS)]
    assert meta["score_quantiles"] == sorted(meta["score_quantiles"]) and len(meta["score_quantiles"]) == 101
    assert (out / "lda.joblib").exists()
    fixture = json.loads((out / "parity_fixture.json").read_text(encoding="utf-8"))
    booster = lightgbm.Booster(model_file=str(out / "lgbm.txt"))
    rows = np.array([[np.nan if v is None else v for v in row] for row in fixture["features"]], dtype=float)
    assert np.allclose(booster.predict(rows), fixture["scores"], atol=1e-6)


def test_export_refuses_embeddings(five_quarters: Path, tmp_path: Path) -> None:
    args = ["--archive-dir", str(five_quarters), "--stage", "export", "--emb", "yes", "--export-dir", str(tmp_path)]
    with pytest.raises(SystemExit):
        stacker.main(args)
