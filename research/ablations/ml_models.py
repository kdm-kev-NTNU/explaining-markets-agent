"""Queue 21B, 26, 27, 28, 29: fitted models, walk-forward by quarter.

Research-only: needs research/.venv (numpy, scikit-learn, lightgbm, shap).

Design (frozen in ml_models_plan.md before any archive run):
- Walk-forward: train on every quarter before the test quarter, test on it.
  Quarters do not overlap, so purging is trivial; hyperparameters are frozen,
  so no nested tuning is needed.
- Target: per training quarter, y (car1 rank in the quarter) minus its OLS fit
  on the surprise rank. That residual is what ΔR² rewards.
- Features: tone, guidance tone and topic shares from the facts (queue 20/21),
  implied vol and 25-delta skew (implied move is vol·sqrt(2/pi), so dropped),
  log market cap and 52-week position from the preview (queue 23), the
  surprise rank (so nonlinear surprise shapes can be learned), and for 21B/26A
  the LDA topic shares fitted on the training facts only.
- Linear models get median imputation, missing indicators, and winsorized,
  standardized features, all fitted on the training rows (queue 18).

Trials:
- 21B: LDA (k = 8) topic shares → ridge on the residual target.
- 26A: LightGBM on all features.
- 29A: Bayesian ridge; prediction = rank(mean / predictive sd).
- 29B: Gaussian process on ≤ 1500 training rows; rank(mean / sd).
Diagnostics (not trials): 27 feature importance (MDA, clustered MDA, SFI,
SHAP) and 28 per-event explanations for 26A.
"""

from __future__ import annotations

import argparse
import sys
import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import archive as archive_mod
import preview_factors
import text_features
import trial_ledger as ledger
import validation_hygiene as hygiene

FAMILY = "21B-26-29"
PLAN = "research/ablations/ml_models_plan.md"
TRIALS = ("21B", "26A", "29A", "29B")
QUARTERS = ("2025Q4", "2026Q1", "2026Q2", "2026Q3", "2026Q4")
SEED = 0
LDA_TOPICS = 8
GP_MAX_TRAIN = 1500
WINSOR = (0.01, 0.99)
LGBM_PARAMS = dict(
    n_estimators=300,
    learning_rate=0.03,
    num_leaves=15,
    min_child_samples=50,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.8,
    reg_lambda=1.0,
    random_state=SEED,
    verbose=-1,
)
BASE_FEATURES = (
    "surprise_rank",
    "tone",
    "guidance_tone",
    "guidance_share",
    "margin_share",
    "demand_share",
    "n_facts",
    "implied_vol",
    "skew_25d",
    "log_market_cap",
    "position_52w",
)
CLUSTERS = {
    "surprise": ("surprise_rank",),
    "tone": ("tone", "guidance_tone"),
    "topic_shares": ("guidance_share", "margin_share", "demand_share", "n_facts"),
    "options": ("implied_vol", "skew_25d"),
    "size_momentum": ("log_market_cap", "position_52w"),
    "lda": tuple(f"lda_{k}" for k in range(LDA_TOPICS)),
}


@dataclass
class QuarterData:
    quarter: str
    path: Path
    rows: list
    y: np.ndarray
    surprise: np.ndarray
    times: list
    texts: list[str]
    base: np.ndarray  # (n, len(BASE_FEATURES)), NaN for missing


def _nan(value: float | None) -> float:
    return float("nan") if value is None else float(value)


def load_quarter(path: Path, quarter: str) -> QuarterData:
    rows = archive_mod.load_rows(path)
    y, surprise, rows = archive_mod.with_percentiles(rows)
    facts = text_features.load_facts(path)
    tone = {k: text_features.features(v) for k, v in facts.items()}
    factors = {k: preview_factors.extract(v) for k, v in preview_factors.load_previews(path).items()}
    base = []
    texts = []
    for row, s in zip(rows, surprise, strict=True):
        t = tone.get(row.event_id)
        f = factors.get(row.event_id)
        cap = f.market_cap if f else None
        base.append(
            [
                s,
                _nan(t.tone if t else None),
                _nan(t.guidance_tone if t else None),
                _nan(t.guidance_share if t else None),
                _nan(t.margin_share if t else None),
                _nan(t.demand_share if t else None),
                _nan(t.n_facts if t else None),
                _nan(row.implied_vol),
                _nan(row.skew_25d),
                math.log10(cap) if cap else float("nan"),
                _nan(f.position_52w if f else None),
            ]
        )
        texts.append(" ".join(facts.get(row.event_id, [])))
    return QuarterData(
        quarter=quarter,
        path=path,
        rows=rows,
        y=np.asarray(y, dtype=float),
        surprise=np.asarray(surprise, dtype=float),
        times=[archive_mod.parse_datetime(r.event_datetime) for r in rows],
        texts=texts,
        base=np.asarray(base, dtype=float),
    )


def residual_target(y: np.ndarray, surprise: np.ndarray) -> np.ndarray:
    """y minus its OLS fit on surprise, within one quarter."""
    design = np.column_stack([np.ones_like(surprise), surprise])
    beta, *_ = np.linalg.lstsq(design, y, rcond=None)
    return y - design @ beta


def rank01(values: np.ndarray) -> list[float]:
    return archive_mod.percentile_ranks([float(v) for v in values])


def fit_lda(train_texts: Sequence[str], test_texts: Sequence[str]) -> tuple[np.ndarray, np.ndarray]:
    from sklearn.decomposition import LatentDirichletAllocation
    from sklearn.feature_extraction.text import CountVectorizer

    vectorizer = CountVectorizer(min_df=5, max_df=0.5, stop_words="english", max_features=5000)
    train_counts = vectorizer.fit_transform(train_texts)
    lda = LatentDirichletAllocation(
        n_components=LDA_TOPICS, learning_method="batch", max_iter=20, random_state=SEED
    )
    train_topics = lda.fit_transform(train_counts)
    test_topics = lda.transform(vectorizer.transform(test_texts))
    return train_topics, test_topics


class LinearPrep:
    """Median impute + missing indicators + winsorize + standardize, fitted on train."""

    def fit(self, x: np.ndarray) -> "LinearPrep":
        self.median = np.nanmedian(x, axis=0)
        self.median = np.where(np.isnan(self.median), 0.0, self.median)
        self.has_missing = np.isnan(x).any(axis=0)
        filled = np.where(np.isnan(x), self.median, x)
        self.low = np.quantile(filled, WINSOR[0], axis=0)
        self.high = np.quantile(filled, WINSOR[1], axis=0)
        clipped = np.clip(filled, self.low, self.high)
        self.mean = clipped.mean(axis=0)
        self.sd = clipped.std(axis=0)
        self.sd = np.where(self.sd == 0, 1.0, self.sd)
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        filled = np.where(np.isnan(x), self.median, x)
        scaled = (np.clip(filled, self.low, self.high) - self.mean) / self.sd
        indicators = np.isnan(x[:, self.has_missing]).astype(float)
        return np.column_stack([scaled, indicators])


@dataclass
class FoldOutput:
    predictions: dict[str, list[float]]
    feature_names: list[str]
    x_test: np.ndarray
    lgbm: object
    target_test: np.ndarray


def walk_forward_fold(train: Sequence[QuarterData], test: QuarterData) -> FoldOutput:
    from lightgbm import LGBMRegressor
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
    from sklearn.linear_model import BayesianRidge, Ridge

    target = np.concatenate([residual_target(q.y, q.surprise) for q in train])
    train_base = np.vstack([q.base for q in train])
    train_texts = [t for q in train for t in q.texts]
    lda_train, lda_test = fit_lda(train_texts, test.texts)
    names = list(BASE_FEATURES) + [f"lda_{k}" for k in range(LDA_TOPICS)]
    x_train = np.column_stack([train_base, lda_train])
    x_test = np.column_stack([test.base, lda_test])
    out: dict[str, list[float]] = {}

    ridge = Ridge(alpha=10.0).fit(lda_train, target)
    out["21B"] = rank01(ridge.predict(lda_test))

    lgbm = LGBMRegressor(**LGBM_PARAMS).fit(x_train, target, feature_name=names)
    out["26A"] = rank01(lgbm.predict(x_test))

    prep = LinearPrep().fit(x_train)
    z_train, z_test = prep.transform(x_train), prep.transform(x_test)
    bayes = BayesianRidge().fit(z_train, target)
    mean, sd = bayes.predict(z_test, return_std=True)
    out["29A"] = rank01(mean / np.maximum(sd, 1e-9))

    rng = np.random.default_rng(SEED)
    take = rng.choice(len(target), size=min(GP_MAX_TRAIN, len(target)), replace=False)
    # Isotropic RBF: one length scale keeps the O(n³) fit to seconds at n ≤ 1500.
    kernel = ConstantKernel(0.01) * RBF(length_scale=3.0) + WhiteKernel(0.05)
    gp = GaussianProcessRegressor(kernel=kernel, normalize_y=True, random_state=SEED)
    gp.fit(z_train[take], target[take])
    gmean, gsd = gp.predict(z_test, return_std=True)
    out["29B"] = rank01(gmean / np.maximum(gsd, 1e-9))

    return FoldOutput(out, names, x_test, lgbm, residual_target(test.y, test.surprise))


def _delta(y: np.ndarray, s: np.ndarray, pred: Sequence[float]) -> float:
    return hygiene.delta_r_squared(list(map(float, y)), list(map(float, s)), list(pred))


def importance(test: QuarterData, fold: FoldOutput, repeats: int = 5) -> list[str]:
    """Queue 27: MDA, clustered MDA, SFI, SHAP for 26A on the test quarter."""
    import shap
    from lightgbm import LGBMRegressor

    rng = np.random.default_rng(SEED)
    base = _delta(test.y, test.surprise, rank01(fold.lgbm.predict(fold.x_test)))
    lines = [f"26A test ΔR²={base:.5f} on {test.quarter}", "", "| Feature | MDA | SHAP mean abs |", "|---|---|---|"]
    explainer = shap.TreeExplainer(fold.lgbm)
    shap_values = explainer.shap_values(fold.x_test)
    mean_abs = np.abs(shap_values).mean(axis=0)
    for j, name in enumerate(fold.feature_names):
        drops = []
        for _ in range(repeats):
            shuffled = fold.x_test.copy()
            shuffled[:, j] = rng.permutation(shuffled[:, j])
            drops.append(base - _delta(test.y, test.surprise, rank01(fold.lgbm.predict(shuffled))))
        lines.append(f"| {name} | {np.mean(drops):+.5f} | {mean_abs[j]:.5f} |")
    lines += ["", "| Cluster | Clustered MDA |", "|---|---|"]
    index = {name: j for j, name in enumerate(fold.feature_names)}
    for cluster, members in CLUSTERS.items():
        cols = [index[m] for m in members if m in index]
        drops = []
        for _ in range(repeats):
            shuffled = fold.x_test.copy()
            perm = rng.permutation(len(shuffled))
            shuffled[:, cols] = shuffled[perm][:, cols]
            drops.append(base - _delta(test.y, test.surprise, rank01(fold.lgbm.predict(shuffled))))
        lines.append(f"| {cluster} | {np.mean(drops):+.5f} |")
    return lines


def explanations(test: QuarterData, fold: FoldOutput, top: int = 3) -> list[dict]:
    """Queue 28: top SHAP contributions per event for 26A."""
    import shap

    values = shap.TreeExplainer(fold.lgbm).shap_values(fold.x_test)
    out = []
    for i, row in enumerate(test.rows):
        order = np.argsort(-np.abs(values[i]))[:top]
        out.append(
            {
                "event_id": row.event_id,
                "ticker": row.ticker,
                "prediction": fold.predictions["26A"][i],
                "top": [
                    {"feature": fold.feature_names[j], "shap": round(float(values[i][j]), 5)}
                    for j in order
                ],
            }
        )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 21B/26/27/28/29 walk-forward models.")
    parser.add_argument("--archive-dir", type=Path, required=False)
    parser.add_argument("--test", action="append", choices=QUARTERS[1:], help="Test quarter(s)")
    parser.add_argument("--record", action="store_true")
    parser.add_argument(
        "--diagnostics-only",
        action="store_true",
        help="Refit (seeded, identical) and write queue 27/28 outputs; no scoring, no ledger",
    )
    parser.add_argument("--n-boot", type=int, default=hygiene.DEFAULT_BOOTSTRAP)
    parser.add_argument("--ledger", type=Path, default=ledger.LEDGER_PATH)
    parser.add_argument("--cache-dir", type=Path, default=ledger.PREDICTIONS_DIR)
    parser.add_argument("--report-dir", type=Path, default=Path(__file__).resolve().parent / "results")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    if args.archive_dir is None:
        print(f"trials={','.join(TRIALS)} lda_topics={LDA_TOPICS} lgbm={json.dumps(LGBM_PARAMS)}")
        return 0
    tests = args.test or list(QUARTERS[1:])
    data = {
        q: load_quarter(args.archive_dir / f"EARNINGS_RELEASE_{q}.jsonl.gz", q)
        for q in QUARTERS
        if (args.archive_dir / f"EARNINGS_RELEASE_{q}.jsonl.gz").exists()
    }
    for quarter in tests:
        position = QUARTERS.index(quarter)
        train = [data[q] for q in QUARTERS[:position] if q in data]
        test = data[quarter]
        print(f"test={quarter} train={','.join(q.quarter for q in train)} n_test={len(test.rows)}")
        fold = walk_forward_fold(train, test)
        if args.diagnostics_only:
            if quarter == QUARTERS[-1]:
                _write_diagnostics(test, fold, args.report_dir)
            continue
        ledger.run_and_record(
            archive_path=test.path,
            event_ids=[r.event_id for r in test.rows],
            tickers=[r.ticker for r in test.rows],
            times=test.times,
            y=list(map(float, test.y)),
            surprise=list(map(float, test.surprise)),
            predictions_by_trial=fold.predictions,
            family=FAMILY,
            plan=PLAN,
            n_boot=args.n_boot,
            record=args.record,
            ledger_path=args.ledger,
            cache_dir=args.cache_dir,
        )
        if quarter == QUARTERS[-1] and args.record:
            _write_diagnostics(test, fold, args.report_dir)
    return 0


def _write_diagnostics(test: QuarterData, fold: FoldOutput, report_dir: Path) -> None:
    lines = importance(test, fold)
    print("\n".join(lines))
    report = report_dir / f"feature_importance_{test.quarter}.md"
    report.write_text("# Kø 27 — feature importance (26A)\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    explained = explanations(test, fold)
    folder = report_dir / "explanations"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / f"26A_{test.quarter}.jsonl").open("w", encoding="utf-8") as handle:
        for item in explained:
            handle.write(json.dumps(item) + "\n")
    print(f"explanations={len(explained)} report={report.name}")


if __name__ == "__main__":
    raise SystemExit(main())
