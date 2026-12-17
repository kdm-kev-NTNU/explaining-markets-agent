"""Queue 22/26B/26L/32: stacker with embeddings, live variant, blend weight, export.

Research-only (the `ml` extra). Plan frozen in stacker_live_plan.md.

Stages:
  --stage emb    26B walk-forward (26A + embedding features); prints the frozen
                 embeddings-live decision (paired 26B vs 26A on Q4, and gain
                 beyond the LLM baselines).
  --stage live   26L walk-forward: live-available features only (no surprise
                 rank), with or without embeddings per the decision.
  --stage blend  choose w on 2026Q3 (stacker trained ≤ Q2, baselines as the
                 LLM), validate on 2026Q4 (stacker trained ≤ Q3).
  --stage export train on all quarters, write the live artefacts.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from em_research import edge_decay
from em_research import embeddings as emb
from em_research import history_features as hist
from em_research import ml_models as ml
from em_research import trial_ledger as ledger
from em_research import validation_hygiene as hygiene

PCA_COMPONENTS = 16
BLEND_GRID = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)
FAMILY = "22-26B-26L"
PLAN = "research/plans/stacker_live_plan.md"
LIVE_BASE = tuple(f for f in ml.BASE_FEATURES if f != "surprise_rank")


def _quarter_emb(data: ml.QuarterData, archive_dir: Path) -> tuple[np.ndarray, np.ndarray]:
    """(cos features n×2 with NaN, facts embeddings n×DIM with NaN rows)."""
    facts, preview = emb.load_cache(data.quarter)
    prev_q = emb.previous_quarter(data.quarter)
    prior = emb.ticker_facts(archive_dir, prev_q, emb.load_cache(prev_q)[0]) if prev_q else {}
    a, b = emb.cos_features(data.rows, facts, preview, prior)
    cos = np.array([[np.nan if x is None else x, np.nan if y is None else y] for x, y in zip(a, b)])
    vecs = np.full((len(data.rows), emb.DIM), np.nan, dtype=np.float32)
    for i, row in enumerate(data.rows):
        if row.event_id in facts:
            vecs[i] = facts[row.event_id]
    return cos, vecs


def design(
    train: Sequence[ml.QuarterData],
    test: ml.QuarterData,
    archive_dir: Path,
    *,
    include_surprise: bool,
    include_emb: bool,
    history: dict[str, np.ndarray] | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[str], dict]:
    """(x_train, target, x_test, feature names, fitted transforms)."""
    columns = list(ml.BASE_FEATURES) if include_surprise else list(LIVE_BASE)
    keep = [ml.BASE_FEATURES.index(c) for c in columns]
    target = np.concatenate([ml.residual_target(q.y, q.surprise) for q in train])
    lda_train, lda_test = ml.fit_lda([t for q in train for t in q.texts], test.texts)
    x_train = np.column_stack([np.vstack([q.base for q in train])[:, keep], lda_train])
    x_test = np.column_stack([test.base[:, keep], lda_test])
    names = columns + [f"lda_{k}" for k in range(ml.LDA_TOPICS)]
    fitted: dict = {}
    if include_emb:
        from sklearn.decomposition import PCA

        train_parts = [_quarter_emb(q, archive_dir) for q in train]
        test_cos, test_vecs = _quarter_emb(test, archive_dir)
        train_vecs = np.vstack([v for _, v in train_parts])
        ok = ~np.isnan(train_vecs).any(axis=1)
        pca = PCA(n_components=PCA_COMPONENTS, random_state=ml.SEED).fit(train_vecs[ok])

        def project(vecs: np.ndarray) -> np.ndarray:
            out = np.full((len(vecs), PCA_COMPONENTS), np.nan)
            good = ~np.isnan(vecs).any(axis=1)
            if good.any():
                out[good] = pca.transform(vecs[good])
            return out

        x_train = np.column_stack([x_train, np.vstack([c for c, _ in train_parts]), project(train_vecs)])
        x_test = np.column_stack([x_test, test_cos, project(test_vecs)])
        names += ["cos_facts_preview", "cos_prev_quarter"] + [f"emb_pc{k}" for k in range(PCA_COMPONENTS)]
        fitted["pca"] = pca
    if history is not None:  # queue 36: per-quarter rows built from earlier quarters only
        x_train = np.column_stack([x_train, np.vstack([history[q.quarter] for q in train])])
        x_test = np.column_stack([x_test, history[test.quarter]])
        names += list(hist.HISTORY_FEATURES)
    return x_train, target, x_test, names, fitted


def fit_score(x_train, target, x_test, names):
    from lightgbm import LGBMRegressor

    model = LGBMRegressor(**ml.LGBM_PARAMS).fit(x_train, target, feature_name=names)
    return model, model.predict(x_train), model.predict(x_test)


def score_percentile(scores: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """Percentile of each score inside the 101 quantiles of the reference scores."""
    quantiles = np.quantile(reference, np.linspace(0, 1, 101))
    return np.interp(scores, quantiles, np.linspace(0, 1, 101))


def _load_all(archive_dir: Path) -> dict[str, ml.QuarterData]:
    return {q: ml.load_quarter(archive_dir / f"EARNINGS_RELEASE_{q}.jsonl.gz", q) for q in ml.QUARTERS}


def _increment_beyond_baselines(test: ml.QuarterData, prediction: Sequence[float]) -> float:
    y, s = list(map(float, test.y)), list(map(float, test.surprise))
    gains = []
    for preds in edge_decay.baseline_predictions(test.path).values():
        idx = [i for i, r in enumerate(test.rows) if (r.event_id, r.ticker) in preds]
        if len(idx) < 100:
            continue
        yy = [y[i] for i in idx]
        ss = [s[i] for i in idx]
        bb = [preds[(test.rows[i].event_id, test.rows[i].ticker)] for i in idx]
        pp = [prediction[i] for i in idx]
        gains.append(hygiene._r2(yy, [ss, bb, pp]) - hygiene._r2(yy, [ss, bb]))
    return sum(gains) / len(gains)


def walk_forward(
    data, archive_dir, trial_id, *, include_surprise, include_emb, record, args, history=None
) -> dict[str, list[float]]:
    out = {}
    for quarter in ml.QUARTERS[1:]:
        pos = ml.QUARTERS.index(quarter)
        train, test = [data[q] for q in ml.QUARTERS[:pos]], data[quarter]
        xtr, target, xte, names, _ = design(
            train, test, archive_dir, include_surprise=include_surprise, include_emb=include_emb, history=history
        )
        _, _, scores = fit_score(xtr, target, xte, names)
        pred = ml.rank01(scores)
        out[quarter] = pred
        print(f"test={quarter} trial={trial_id} features={len(names)}")
        ledger.run_and_record(
            archive_path=test.path,
            event_ids=[r.event_id for r in test.rows],
            tickers=[r.ticker for r in test.rows],
            times=test.times,
            y=list(map(float, test.y)),
            surprise=list(map(float, test.surprise)),
            predictions_by_trial={trial_id: pred},
            family=FAMILY,
            plan=PLAN,
            n_boot=args.n_boot,
            record=record,
            ledger_path=args.ledger,
            cache_dir=args.cache_dir,
        )
    return out


def stage_history(data, archive_dir, args) -> dict[str, dict]:
    """Queue 36: 26L vs 26L + ticker history (36A), paired per test quarter, frozen rule."""
    history = hist.all_history(data, list(ml.QUARTERS))
    base = walk_forward(data, archive_dir, "26L", include_surprise=False, include_emb=False, record=False, args=args)
    with_hist = walk_forward(
        data,
        archive_dir,
        "36A",
        include_surprise=False,
        include_emb=False,
        record=args.record,
        args=args,
        history=history,
    )
    results: dict[str, dict] = {}
    for quarter in ml.QUARTERS[1:]:
        test = data[quarter]
        y, s = list(map(float, test.y)), list(map(float, test.surprise))
        pd = hygiene.paired_delta_delta(y, s, list(with_hist[quarter]), list(base[quarter]), n_boot=args.n_boot, seed=0)
        coverage = float(np.mean(history[quarter][:, -1] > 0))
        results[quarter] = {"pd": pd, "coverage": coverage}
    adjusted = ledger.holm([results[q]["pd"].p_value for q in ml.QUARTERS[1:]])
    print("| Kvartal | Dekning | 26L | 36A | ΔΔR² | 95 % KI | p | Holm |")
    print("|---|---|---|---|---|---|---|---|")
    for quarter, holm_p in zip(ml.QUARTERS[1:], adjusted, strict=True):
        r = results[quarter]
        r["holm"] = holm_p
        pd = r["pd"]
        print(
            f"| {quarter} | {r['coverage']:.0%} | {pd.delta_r2_b:.4f} | {pd.delta_r2_a:.4f} | {pd.delta_delta:+.4f} | "
            f"[{pd.ci_low:+.4f}, {pd.ci_high:+.4f}] | {pd.p_value:.3f} | {holm_p:.3f} |"
        )
    positive = sum(results[q]["pd"].delta_delta > 0 for q in ml.QUARTERS[1:])
    last = results[ml.QUARTERS[-1]]
    ok = positive >= 3 and last["pd"].ci_low > 0 and last["holm"] < 0.05
    print(
        f"Positiv i {positive} av {len(ml.QUARTERS) - 1} kvartaler. VERDICT 36A: {'GODKJENT' if ok else 'IKKE GODKJENT'}"
    )
    return results


def stage_emb(data, archive_dir, args) -> None:
    preds = walk_forward(
        data, archive_dir, "26B", include_surprise=True, include_emb=True, record=args.record, args=args
    )
    q4 = data["2026Q4"]
    keys = ledger.row_keys([r.event_id for r in q4.rows], [r.ticker for r in q4.rows])
    cached = ledger.load_arms(q4.path.name, keys, args.cache_dir)
    pred_a = cached["26A"]
    y, s = list(map(float, q4.y)), list(map(float, q4.surprise))
    paired = hygiene.paired_delta_delta(y, s, preds["2026Q4"], pred_a, n_boot=args.n_boot, seed=0)
    gain_b = _increment_beyond_baselines(q4, preds["2026Q4"])
    gain_a = _increment_beyond_baselines(q4, pred_a)
    use = paired.p_value < 0.05 and gain_b > gain_a
    print(
        f"decision: 26B vs 26A on Q4 ΔΔR²={paired.delta_delta:+.5f} p={paired.p_value:.4f} ({paired.p_method}); "
        f"mean gain beyond LLM baselines 26B={gain_b:.5f} 26A={gain_a:.5f} → embeddings_live={'yes' if use else 'no'}"
    )


def _history_or_none(data, args) -> dict[str, np.ndarray] | None:
    """Per-quarter ticker history (queue 36) when --history yes, else None (the 26L features)."""
    return hist.all_history(data, list(ml.QUARTERS)) if getattr(args, "history", "no") == "yes" else None


def stage_blend(data, archive_dir, args) -> None:
    chosen = None
    history = _history_or_none(data, args)
    for test_q, label in (("2026Q3", "selection"), ("2026Q4", "validation")):
        pos = ml.QUARTERS.index(test_q)
        train, test = [data[q] for q in ml.QUARTERS[:pos]], data[test_q]
        xtr, target, xte, names, _ = design(
            train, test, archive_dir, include_surprise=False, include_emb=args.emb == "yes", history=history
        )
        _, train_scores, scores = fit_score(xtr, target, xte, names)
        s_pct = score_percentile(scores, train_scores)
        y, s = list(map(float, test.y)), list(map(float, test.surprise))
        means = {w: [] for w in BLEND_GRID}
        for preds in edge_decay.baseline_predictions(test.path).values():
            idx = [i for i, r in enumerate(test.rows) if (r.event_id, r.ticker) in preds]
            if len(idx) < 100:
                continue
            yy, ss = [y[i] for i in idx], [s[i] for i in idx]
            bb = np.array([preds[(test.rows[i].event_id, test.rows[i].ticker)] for i in idx])
            for w in BLEND_GRID:
                means[w].append(hygiene.delta_r_squared(yy, ss, list((1 - w) * bb + w * s_pct[idx])))
        avg = {w: sum(v) / len(v) for w, v in means.items()}
        print(f"{test_q} ({label}), baselines={len(means[0.0])}")
        for w in BLEND_GRID:
            print(f"  w={w:.1f} mean_delta_r2={avg[w]:.5f} gain_vs_w0={avg[w] - avg[0.0]:+.5f}")
        if chosen is None:
            chosen = max(BLEND_GRID, key=lambda w: (avg[w], -w))
            print(f"  chosen_w={chosen:.1f}")
        else:
            print(
                f"  q4_gain_at_chosen={avg[chosen] - avg[0.0]:+.5f} q4_best_w={max(BLEND_GRID, key=lambda w: avg[w]):.1f}"
            )


def stage_export(data, archive_dir, args) -> None:
    """Train on all quarters (live features) and write artefacts for the agent."""
    import joblib
    import lightgbm
    import sklearn
    from sklearn.decomposition import LatentDirichletAllocation
    from sklearn.feature_extraction.text import CountVectorizer

    if args.emb == "yes":
        raise SystemExit("export with embeddings is not implemented: the frozen rule decides first")
    quarters = [data[q] for q in ml.QUARTERS]
    keep = [ml.BASE_FEATURES.index(c) for c in LIVE_BASE]
    history = _history_or_none(data, args)
    texts = [t for q in quarters for t in q.texts]
    vectorizer = CountVectorizer(min_df=5, max_df=0.5, stop_words="english", max_features=5000)
    counts = vectorizer.fit_transform(texts)
    lda = LatentDirichletAllocation(
        n_components=ml.LDA_TOPICS, learning_method="batch", max_iter=20, random_state=ml.SEED
    )
    topics = lda.fit_transform(counts)
    x = np.column_stack([np.vstack([q.base for q in quarters])[:, keep], topics])
    if history is not None:
        x = np.column_stack([x, np.vstack([history[q] for q in ml.QUARTERS])])
    target = np.concatenate([ml.residual_target(q.y, q.surprise) for q in quarters])
    names = list(LIVE_BASE) + [f"lda_{k}" for k in range(ml.LDA_TOPICS)]
    if history is not None:
        names += list(hist.HISTORY_FEATURES)
    model, train_scores, _ = fit_score(x, target, x[:1], names)
    out = args.export_dir
    out.mkdir(parents=True, exist_ok=True)
    model.booster_.save_model(str(out / "lgbm.txt"))
    joblib.dump({"vectorizer": vectorizer, "lda": lda}, out / "lda.joblib", compress=3)
    meta = {
        "features": names,
        "score_quantiles": np.quantile(train_scores, np.linspace(0, 1, 101)).round(6).tolist(),
        "blend_weight": args.w,
        "trained_on": list(ml.QUARTERS),
        "n_train": int(len(target)),
        "versions": {"lightgbm": lightgbm.__version__, "scikit-learn": sklearn.__version__, "numpy": np.__version__},
    }
    if history is not None:
        # Live lookup: every ticker's history from all archived quarters (the next quarter's "earlier").
        # Realised outcomes from the competition archive: kept out of git (gitignored) and shipped
        # to the agent through a private Modal Volume (agent/DEPLOY_AUTOMATION.md).
        table = hist.history_table(quarters)
        clean = {t: [None if np.isnan(v) else round(float(v), 6) for v in vals] for t, vals in sorted(table.items())}
        (out / "history.json").write_text(json.dumps(clean, separators=(",", ":")), encoding="utf-8")
        meta["history_features"] = list(hist.HISTORY_FEATURES)
        meta["history_through"] = ml.QUARTERS[-1]
        meta["history_tickers"] = len(clean)
    (out / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    # Parity fixture: features and scores for 200 Q4 rows, checked by the agent's tests.
    q4 = data["2026Q4"]
    sample = list(range(0, len(q4.rows), max(1, len(q4.rows) // 200)))[:200]
    x_q4 = np.column_stack([q4.base[:, keep], lda.transform(vectorizer.transform(q4.texts))])
    if history is not None:
        # The committed fixture holds no outcome-derived numbers: history columns are left missing.
        x_q4 = np.column_stack([x_q4, np.full((len(q4.rows), len(hist.HISTORY_FEATURES)), np.nan)])
    fixture = {
        "event_ids": [q4.rows[i].event_id for i in sample],
        "features": np.where(np.isnan(x_q4[sample]), None, x_q4[sample]).tolist(),
        "scores": model.predict(x_q4[sample]).round(8).tolist(),
    }
    (out / "parity_fixture.json").write_text(json.dumps(fixture), encoding="utf-8")
    print(f"exported to {out}: n_train={len(target)} features={len(names)} w={args.w}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 22/26B/26L/32 stacker stages.")
    parser.add_argument("--archive-dir", type=Path, default=emb.REPO / "data" / "archive")
    parser.add_argument("--stage", choices=("emb", "live", "blend", "export", "history"), required=True)
    parser.add_argument("--emb", choices=("yes", "no"), default="no")
    parser.add_argument("--history", choices=("yes", "no"), default="no", help="Queue 36 ticker history features")
    parser.add_argument("--w", type=float, default=0.0)
    parser.add_argument("--export-dir", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--n-boot", type=int, default=hygiene.DEFAULT_BOOTSTRAP)
    parser.add_argument("--ledger", type=Path, default=ledger.LEDGER_PATH)
    parser.add_argument("--cache-dir", type=Path, default=ledger.PREDICTIONS_DIR)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    data = _load_all(args.archive_dir)
    if args.stage == "emb":
        stage_emb(data, args.archive_dir, args)
    elif args.stage == "live":
        walk_forward(
            data,
            args.archive_dir,
            "26L",
            include_surprise=False,
            include_emb=args.emb == "yes",
            record=args.record,
            args=args,
        )
    elif args.stage == "blend":
        stage_blend(data, args.archive_dir, args)
    elif args.stage == "history":
        stage_history(data, args.archive_dir, args)
    else:
        if args.export_dir is None:
            parser.error("--export-dir is required for export")
        stage_export(data, args.archive_dir, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
