"""Stacker blended with the LLM average (research queue 32)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import predict as predict_module
import pytest

from explaining_markets import stacker
from explaining_markets.config import stacker_weight

FACTS_UP = ["Revenue grew 12% to a record and beat estimates.", "The company raised full-year guidance on strong demand."]
FACTS_DOWN = ["Revenue declined on weak demand.", "The company lowered guidance amid headwinds."]
PREVIEW = "**Last price:** $55.00 · Market cap ≈ $2.0B · 52-wk range $10.00–$100.00\n"
STATS = {
    "implied_earnings_volatility": {"value": 0.08, "status": "ok"},
    "implied_absolute_earnings_move": {"value": 0.064, "status": "ok"},
    "skew_25_delta": {"value": -0.03, "status": "ok"},
}


def _bundle(facts=FACTS_UP, preview=PREVIEW, stats=STATS) -> dict:
    items = [{"id": "earnings-call-facts", "kind": "facts", "content": facts}]
    if preview is not None:
        items.append({"id": "earnings-preview", "kind": "text", "content": preview})
    if stats is not None:
        items.append({"id": "option-implied-stats", "kind": "stats", "content": stats})
    return {"items": items}


@pytest.fixture
def tiny_model(tmp_path: Path, monkeypatch):
    """A small model with the live feature layout, trained on synthetic bundles."""
    import joblib
    import lightgbm
    from sklearn.decomposition import LatentDirichletAllocation
    from sklearn.feature_extraction.text import CountVectorizer

    rng = np.random.default_rng(0)
    bundles = [_bundle(FACTS_UP if i % 2 else FACTS_DOWN) for i in range(200)]
    texts = [stacker.base_features(b)[1] for b in bundles]
    vectorizer = CountVectorizer(min_df=1)
    lda = LatentDirichletAllocation(n_components=8, random_state=0).fit(vectorizer.fit_transform(texts))
    rows = [stacker.base_features(b)[0] for b in bundles]
    x = np.column_stack([np.array(rows, dtype=float), lda.transform(vectorizer.transform(texts))])
    y = x[:, 0] + rng.normal(0, 0.01, len(x))  # tone drives the target
    model = lightgbm.LGBMRegressor(n_estimators=20, min_child_samples=5, verbose=-1).fit(x, y)
    model.booster_.save_model(str(tmp_path / "lgbm.txt"))
    joblib.dump({"vectorizer": vectorizer, "lda": lda}, tmp_path / "lda.joblib")
    names = [f"f{i}" for i in range(x.shape[1])]
    meta = {"features": names, "score_quantiles": np.quantile(model.predict(x), np.linspace(0, 1, 101)).tolist(), "blend_weight": 0.3}
    (tmp_path / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    monkeypatch.setattr(stacker, "MODEL_DIRS", (tmp_path,))
    stacker._model.cache_clear()
    yield tmp_path
    stacker._model.cache_clear()


def test_text_features_match_the_research_definition() -> None:
    tone, guidance_tone, g_share, m_share, d_share, n = stacker.text_features(FACTS_UP)
    assert tone == pytest.approx(5 / 6)  # grew, record, beat, raised, strong: 5 positive, 0 negative
    assert guidance_tone > 0 and g_share == pytest.approx(0.5)
    assert d_share == pytest.approx(0.5) and m_share == 0.0 and n == 2.0
    assert all(math.isnan(v) for v in stacker.text_features([]))


def test_preview_and_option_features() -> None:
    row, text = stacker.base_features(_bundle())
    assert row[6] == pytest.approx(0.08) and row[7] == pytest.approx(-0.03)
    assert row[8] == pytest.approx(math.log10(2.0e9))
    assert row[9] == pytest.approx(0.5)
    assert "guidance" in text
    missing, _ = stacker.base_features(_bundle(preview=None, stats=None))
    assert all(math.isnan(v) for v in missing[6:])


def test_blend_moves_toward_the_stacker_and_is_bounded(tiny_model) -> None:
    up, note = stacker.blend(0.5, _bundle(FACTS_UP), 0.3)
    down, _ = stacker.blend(0.5, _bundle(FACTS_DOWN), 0.3)
    assert up > down
    assert 0.35 <= down <= up <= 0.65
    assert note and "stacker=" in note
    assert stacker.default_weight() == pytest.approx(0.3)
    assert stacker.blend(0.7, _bundle(), 0.0) == (0.7, None)
    assert stacker.blend(0.7, _bundle(facts=[]), 0.3) == (0.7, None)
    assert stacker.blend(0.7, {}, 0.3) == (0.7, None)


def test_contributions_explain_the_score_without_changing_it(tiny_model) -> None:
    values = stacker.features(_bundle(FACTS_UP))
    top = stacker.contributions(values)
    assert len(top) == 3
    assert [abs(v) for _, v in top] == sorted((abs(v) for _, v in top), reverse=True)
    assert top[0][0] == "f0"  # tone drives the synthetic target
    _, booster, _ = stacker._model()
    full = booster.predict(np.asarray([values]), pred_contrib=True)[0]
    assert full.sum() == pytest.approx(stacker.score(values), abs=1e-9)
    p, note = stacker.blend(0.5, _bundle(FACTS_UP), 0.3)
    assert " top=f0" in note
    assert p == pytest.approx(0.7 * 0.5 + 0.3 * stacker.percentile(stacker.score(values)))


def test_blend_keeps_the_prediction_when_explanation_fails(tiny_model, monkeypatch) -> None:
    expected, _ = stacker.blend(0.5, _bundle(FACTS_UP), 0.3)
    monkeypatch.setattr(stacker, "contributions", lambda *_: 1 / 0)
    p, note = stacker.blend(0.5, _bundle(FACTS_UP), 0.3)
    assert p == expected and "top=" not in note


def test_blend_never_fails_an_event(monkeypatch) -> None:
    monkeypatch.setattr(stacker, "MODEL_DIRS", (Path("/nonexistent"),))
    stacker._model.cache_clear()
    p, note = stacker.blend(0.6, _bundle(), 0.3)
    assert p == 0.6 and note.startswith("skipped")
    assert stacker.default_weight() == 0.0
    stacker._model.cache_clear()


@pytest.mark.parametrize(("raw", "expected"), [("", 0.3), ("0", 0.0), ("0.5", 0.5), ("0.9", 0.3), ("x", 0.3)])
def test_stacker_weight_is_bounded(monkeypatch, raw, expected) -> None:
    monkeypatch.setenv("STACKER_WEIGHT", raw)
    assert stacker_weight(0.3) == pytest.approx(expected)


def test_predict_one_blends_only_the_llm_path(tiny_model, monkeypatch, capsys) -> None:
    monkeypatch.setenv("PREDICTION_SAMPLES", "1")
    monkeypatch.delenv("STACKER_WEIGHT", raising=False)
    monkeypatch.setattr(predict_module, "_ask_llm", lambda **_: 0.6)
    p = predict_module._predict_one(ticker="AAA", event_type="EARNINGS_RELEASE", materials="m", option_signal="s", bundle=_bundle())
    assert p != 0.6 and "[STACKER] AAA" in capsys.readouterr().out
    monkeypatch.setattr(predict_module, "_ask_llm", lambda **_: None)
    fallback = predict_module._predict_one(
        ticker="AAA", event_type="EARNINGS_RELEASE", materials="m", option_signal="s", bundle=_bundle(stats=None)
    )
    assert fallback == 0.5


def test_shipped_model_reproduces_research_scores() -> None:
    """Parity with research/src/em_research/stacker.py export (numbers only, no text)."""
    folder = Path(stacker.__file__).resolve().parent / "stacker_model"
    if not (folder / "parity_fixture.json").exists():
        pytest.skip("no shipped model")
    stacker._model.cache_clear()
    fixture = json.loads((folder / "parity_fixture.json").read_text(encoding="utf-8"))
    for values, expected in zip(fixture["features"], fixture["scores"]):
        row = [math.nan if v is None else v for v in values]
        assert stacker.score(row) == pytest.approx(expected, abs=1e-6)
