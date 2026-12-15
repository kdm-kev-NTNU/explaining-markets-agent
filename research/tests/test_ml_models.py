"""Queue 21B/26/27/28/29 walk-forward models. Run with research/.venv:

    research/.venv/Scripts/python -m pytest research/tests -q
"""

from __future__ import annotations

import gzip
import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

ABLATIONS = Path(__file__).resolve().parents[1] / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import ml_models as ml
import trial_ledger as ledger

WORDS_UP = ["Revenue grew and beat estimates on strong demand.", "The company raised guidance."]
WORDS_DOWN = ["Revenue declined on weak demand.", "The company lowered guidance on headwinds."]


def _write_quarter(path: Path, quarter_start: datetime, n: int, seed: int) -> Path:
    rng = random.Random(seed)
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        for i in range(n):
            up = rng.random() > 0.5
            tone_effect = 0.02 if up else -0.02
            ticker = f"T{seed}_{i}"
            cap = 10 ** rng.uniform(8, 12)
            record = {
                "event_id": f"ea_{seed}_{i}",
                "event_datetime": (quarter_start + timedelta(days=i % 60, hours=i % 3)).isoformat(),
                "focal_assets": [{"identifier_value": ticker}],
                "event_returns": {ticker: {"car1": tone_effect + rng.gauss(0.0, 0.03)}},
                "metrics": {"earnings_surprise": {"surprise": rng.gauss(0, 0.01), "surprise_status": "ok"}},
                "disclosure": {
                    "items": [
                        {"id": "earnings-call-facts", "kind": "facts", "content": WORDS_UP if up else WORDS_DOWN},
                        {
                            "id": "earnings-preview",
                            "kind": "text",
                            "content": f"**Last price:** $50 · Market cap ≈ ${cap / 1e9:.2f}B · 52-wk range $20–$80",
                        },
                    ]
                },
            }
            handle.write(json.dumps(record) + "\n")
    return path


@pytest.fixture
def archive_dir(tmp_path: Path) -> Path:
    starts = {
        "2025Q4": datetime(2025, 10, 6, tzinfo=timezone.utc),
        "2026Q1": datetime(2026, 1, 6, tzinfo=timezone.utc),
        "2026Q2": datetime(2026, 4, 6, tzinfo=timezone.utc),
    }
    for k, (quarter, start) in enumerate(starts.items()):
        _write_quarter(tmp_path / f"EARNINGS_RELEASE_{quarter}.jsonl.gz", start, 160, seed=k)
    return tmp_path


def test_residual_target_removes_the_linear_surprise_part() -> None:
    s = np.linspace(0, 1, 50)
    y = 0.2 + 0.5 * s + np.sin(np.arange(50))
    r = ml.residual_target(y, s)
    assert abs(np.corrcoef(r, s)[0, 1]) < 1e-9
    assert abs(r.mean()) < 1e-9


def test_linear_prep_is_fitted_on_train_only() -> None:
    train = np.array([[1.0, np.nan], [2.0, 4.0], [3.0, 6.0], [100.0, 5.0]])
    prep = ml.LinearPrep().fit(train)
    out = prep.transform(np.array([[np.nan, 1000.0]]))
    assert out.shape == (1, 3)  # two scaled columns + one missing indicator
    assert np.isfinite(out).all()


def test_walk_forward_trains_only_on_earlier_quarters(archive_dir: Path) -> None:
    data = {q: ml.load_quarter(archive_dir / f"EARNINGS_RELEASE_{q}.jsonl.gz", q) for q in ("2025Q4", "2026Q1", "2026Q2")}
    fold = ml.walk_forward_fold([data["2025Q4"], data["2026Q1"]], data["2026Q2"])
    assert set(fold.predictions) == set(ml.TRIALS)
    for values in fold.predictions.values():
        assert len(values) == len(data["2026Q2"].rows)
        assert min(values) >= 0.0 and max(values) <= 1.0
    # Tone drives car1 in the synthetic data, so the models should pick it up.
    delta = ml._delta(data["2026Q2"].y, data["2026Q2"].surprise, fold.predictions["26A"])
    assert delta > 0.05
    lines = ml.importance(data["2026Q2"], fold, repeats=1)
    assert any(line.startswith("| tone |") for line in lines)
    explained = ml.explanations(data["2026Q2"], fold)
    assert len(explained) == len(data["2026Q2"].rows) and len(explained[0]["top"]) == 3


def test_cli_records_each_test_quarter(archive_dir: Path, tmp_path: Path) -> None:
    ledger_path = tmp_path / "trials.jsonl"
    code = ml.main(
        [
            "--archive-dir",
            str(archive_dir),
            "--test",
            "2026Q2",
            "--record",
            "--n-boot",
            "10",
            "--ledger",
            str(ledger_path),
            "--cache-dir",
            str(tmp_path / "cache"),
            "--report-dir",
            str(tmp_path),
        ]
    )
    assert code == 0
    entries = ledger.read_ledger(ledger_path)
    assert sorted(e.trial_id for e in entries) == sorted(ml.TRIALS)
    assert all(e.archive == "EARNINGS_RELEASE_2026Q2.jsonl.gz" for e in entries)
