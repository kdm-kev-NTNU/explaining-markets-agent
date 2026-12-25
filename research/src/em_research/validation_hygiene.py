"""Queue 12: frozen trial list, cutoff statement, and paired ΔΔR².

The statistic can be computed on arrays the caller already has. This module
does not load an archive, does not call a model, and does not interpret arm B
while the Astra cutoff assumption is unknown.

Queue 17 addition: in-sample ΔR² of an added regressor is never negative, so a
bootstrap interval of ΔR²(A) − 0 cannot cross zero and is not evidence on its
own. When arm B is the surprise benchmark itself (ΔR²(B) = 0 exactly), the
p-value comes from the partial F-test of the added regressor instead.
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from dataclasses import dataclass
from statistics import NormalDist

CUTOFF_ASSUMPTION = "unknown"
DEFAULT_BOOTSTRAP = 1000
_NORMAL = NormalDist()


@dataclass(frozen=True)
class Trial:
    trial_id: str
    arm: str
    description: str


# Pre-registered before any archive run. A new arm is a new entry.
FROZEN_TRIALS: tuple[Trial, ...] = (
    Trial("10A", "A_full", "full materials"),
    Trial("10B", "B_ticker_date", "ticker, quarter, and event date only"),
    Trial("10C", "C_materials_only", "full materials plus a materials-only instruction"),
    Trial(
        "13A",
        "surprise_convexity_vol_over_move",
        "monotone surprise map with u = clip(vol/abs_move - 1, 0, 1)",
    ),
    Trial(
        "13B",
        "surprise_convexity_vol_rank",
        "monotone surprise map with u = cross-sectional rank of implied vol",
    ),
    Trial(
        "24A",
        "implied_move_scaled_surprise",
        "0.5 + (s - 0.5) * m, m = cross-sectional rank of implied abs move, missing -> 0.5",
    ),
    Trial(
        "23A",
        "preview_size",
        "1 - rank(market cap from the preview), missing -> 0.5",
    ),
    Trial(
        "23B",
        "preview_52w_momentum",
        "rank((price - 52w low) / (52w high - 52w low)) from the preview, missing -> 0.5",
    ),
    Trial("20A", "facts_net_tone", "rank(net tone of all call facts, own word lists), missing -> 0.5"),
    Trial(
        "21A",
        "facts_guidance_tone",
        "rank(net tone of facts that mention guidance or outlook), missing -> 0.5",
    ),
    Trial("21B", "lda8_ridge", "walk-forward LDA(8) topic shares -> ridge on the surprise-residual target"),
    Trial("26A", "lgbm_stacker", "walk-forward LightGBM on text, option, size and LDA features"),
    Trial("29A", "bayes_ridge_t", "walk-forward Bayesian ridge, rank(mean / predictive sd)"),
    Trial("29B", "gp_t", "walk-forward Gaussian process on <=1500 rows, rank(mean / sd)"),
    Trial("22A", "emb_facts_preview_cos", "rank(cosine(facts, preview) embeddings), missing -> 0.5"),
    Trial("22B", "emb_facts_prev_quarter_cos", "rank(cosine(facts now, same ticker prior quarter)), missing -> 0.5"),
    Trial("26B", "lgbm_stacker_emb", "26A plus embedding cosines and 16 facts-embedding PCA components"),
    Trial("26L", "lgbm_stacker_live", "26A or 26B per frozen rule, without surprise rank (live features only)"),
    Trial("34A", "full_preview", "live agent with the preview passed uncompressed (preview_max_chars 200000)"),
    Trial("34B", "full_preview_confirm", "34A repeated on 400 new Q4 events (seeded order, events 201-600)"),
    Trial(
        "36A",
        "lgbm_stacker_live_history",
        "26L plus ticker history from earlier quarters (prior reaction, surprise, mean, count)",
    ),
    Trial(
        "38A",
        "claude_opus",
        "live agent with Claude Opus 5.5 (effort high, one call per event) instead of GPT-6 Luna, same prompt",
    ),
    Trial(
        "37A",
        "scorecard_prior",
        "live Claude agent filling nine -2..2 scorecard fields, mapped by the frozen prior weights",
    ),
    Trial(
        "37B",
        "scorecard_ridge",
        "37A cards remapped by ridge weights fitted only on events after the 2026-06-30 cutoff",
    ),
)


@dataclass(frozen=True)
class PairedDelta:
    """Paired contrast of two arms, with the frozen trial count and cutoff.

    p_value tests "A explains more than B". p_method says how:
    - "f_test": B is the surprise benchmark (ΔR²(B) = 0), so the partial F-test
      of A's regressor is used (two-sided, normal approximation to t).
    - "bootstrap": one-sided share of paired resamples with ΔΔR² ≤ 0.
    z_stat is the matching standard-normal statistic, used for deflation.
    """

    delta_r2_a: float
    delta_r2_b: float
    delta_delta: float
    n: int
    n_boot: int
    ci_low: float
    ci_high: float
    trials: int
    cutoff_assumption: str
    p_value: float = float("nan")
    z_stat: float = float("nan")
    p_method: str = ""


@dataclass(frozen=True)
class OlsFit:
    """OLS of y on an intercept plus features.

    beta is aligned to [intercept] + features. A feature dropped for not adding
    rank gets coefficient 0.0. n_params counts the accepted columns.
    """

    beta: tuple[float, ...]
    r2: float
    n: int
    n_params: int


@dataclass(frozen=True)
class AddedRegressorTest:
    """Partial F-test of the prediction column given intercept and surprise."""

    t_stat: float
    p_value: float
    noise_floor: float


def trial_count() -> int:
    return len(FROZEN_TRIALS)


def _solve(matrix: list[list[float]], rhs: list[float]) -> list[float]:
    """Solve a square system. Raises ValueError when a pivot vanishes."""
    size = len(rhs)
    augmented = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(size):
        pivot = max(range(col, size), key=lambda row: abs(augmented[row][col]))
        if abs(augmented[pivot][col]) < 1e-10:
            raise ValueError("singular design")
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        scale = augmented[col][col]
        for j in range(col, size + 1):
            augmented[col][j] /= scale
        for row in range(size):
            if row == col:
                continue
            factor = augmented[row][col]
            for j in range(col, size + 1):
                augmented[row][j] -= factor * augmented[col][j]
    return [augmented[i][size] for i in range(size)]


def _is_full_rank(columns: list[list[float]]) -> bool:
    width = len(columns)
    height = len(columns[0])
    gram = [[0.0] * width for _ in range(width)]
    for i in range(width):
        for j in range(i, width):
            dot = sum(columns[i][k] * columns[j][k] for k in range(height))
            gram[i][j] = gram[j][i] = dot
    try:
        _solve(gram, [1.0] + [0.0] * (width - 1))
    except ValueError:
        return False
    return True


def _ols(y: list[float], features: list[list[float]]) -> OlsFit:
    """OLS of y on an intercept plus whichever features increase rank, in order."""
    n = len(y)
    accepted: list[list[float]] = [[1.0] * n]
    positions: list[int] = [0]
    for position, feature in enumerate(features, start=1):
        trial = accepted + [feature]
        if _is_full_rank(trial):
            accepted = trial
            positions.append(position)
    width = len(accepted)
    gram = [[0.0] * width for _ in range(width)]
    xty = [0.0] * width
    for i in range(width):
        xty[i] = sum(accepted[i][k] * y[k] for k in range(n))
        for j in range(i, width):
            dot = sum(accepted[i][k] * accepted[j][k] for k in range(n))
            gram[i][j] = gram[j][i] = dot
    solved = _solve(gram, xty)
    beta = [0.0] * (len(features) + 1)
    for position, value in zip(positions, solved, strict=True):
        beta[position] = value
    fitted = [sum(solved[j] * accepted[j][i] for j in range(width)) for i in range(n)]
    mean = sum(y) / n
    ss_tot = sum((value - mean) ** 2 for value in y)
    if ss_tot == 0.0:
        r2 = 0.0
    else:
        ss_res = sum((y[i] - fitted[i]) ** 2 for i in range(n))
        r2 = 1.0 - ss_res / ss_tot
        if abs(r2) < 1e-12:
            r2 = 0.0
    return OlsFit(beta=tuple(beta), r2=r2, n=n, n_params=width)


def _r2(y: list[float], features: list[list[float]]) -> float:
    """R² of y on an intercept plus whichever features increase rank, in order."""
    return _ols(y, features).r2


def adjusted_r2(r2: float, n: int, n_params: int) -> float:
    """Adjusted R². n_params counts the intercept. Needs n > n_params."""
    if n <= n_params:
        raise ValueError("adjusted R² needs more events than parameters")
    return 1.0 - (1.0 - r2) * (n - 1) / (n - n_params)


def _as_floats(name: str, values: list[float], n: int) -> list[float]:
    if len(values) != n:
        raise ValueError(f"{name} must have length {n}")
    return [float(value) for value in values]


def delta_r_squared(y: list[float], surprise: list[float], prediction: list[float]) -> float:
    """ΔR² of one prediction beyond the surprise benchmark. Constant predictions score 0."""
    if len(y) < 3:
        raise ValueError("need at least 3 aligned events")
    outcome = _as_floats("y", y, len(y))
    benchmark = _as_floats("surprise", surprise, len(y))
    forecast = _as_floats("prediction", prediction, len(y))
    return _r2(outcome, [benchmark, forecast]) - _r2(outcome, [benchmark])


def delta_adj_r_squared(y: list[float], surprise: list[float], prediction: list[float]) -> float:
    """Adjusted-R² version of ΔR². A pure-noise regressor scores about 0, not 1/n.

    Constant and affine predictions add no column and score exactly 0.
    """
    if len(y) < 4:
        raise ValueError("need at least 4 aligned events")
    outcome = _as_floats("y", y, len(y))
    benchmark = _as_floats("surprise", surprise, len(y))
    forecast = _as_floats("prediction", prediction, len(y))
    full = _ols(outcome, [benchmark, forecast])
    reduced = _ols(outcome, [benchmark])
    if full.n_params == reduced.n_params:
        return 0.0
    return adjusted_r2(full.r2, full.n, full.n_params) - adjusted_r2(reduced.r2, reduced.n, reduced.n_params)


def added_regressor_test(y: list[float], surprise: list[float], prediction: list[float]) -> AddedRegressorTest:
    """Partial F-test that the prediction adds nothing beyond surprise.

    t² = F = ΔR² / ((1 − R²_full) / (n − k_full)). The p-value is two-sided and
    uses the normal approximation to t, which is close for n in the hundreds.
    The sign of t follows the prediction coefficient; the metric ignores sign.
    noise_floor = 1 / (n − k_full) is the expected ΔR² of a pure-noise column.
    """
    if len(y) < 4:
        raise ValueError("need at least 4 aligned events")
    outcome = _as_floats("y", y, len(y))
    benchmark = _as_floats("surprise", surprise, len(y))
    forecast = _as_floats("prediction", prediction, len(y))
    full = _ols(outcome, [benchmark, forecast])
    reduced = _ols(outcome, [benchmark])
    dof = full.n - full.n_params
    noise_floor = 1.0 / dof if dof > 0 else float("nan")
    if full.n_params == reduced.n_params or dof <= 0:
        return AddedRegressorTest(t_stat=0.0, p_value=1.0, noise_floor=noise_floor)
    gain = max(0.0, full.r2 - reduced.r2)
    residual = 1.0 - full.r2
    if residual <= 0.0:
        return AddedRegressorTest(t_stat=math.inf, p_value=0.0, noise_floor=noise_floor)
    f_stat = gain / (residual / dof)
    t_stat = math.copysign(math.sqrt(f_stat), full.beta[2])
    p_value = 2.0 * (1.0 - _NORMAL.cdf(abs(t_stat)))
    return AddedRegressorTest(t_stat=t_stat, p_value=p_value, noise_floor=noise_floor)


def paired_delta_delta(
    y: list[float],
    surprise: list[float],
    pred_a: list[float],
    pred_b: list[float],
    *,
    n_boot: int = DEFAULT_BOOTSTRAP,
    seed: int = 0,
) -> PairedDelta:
    """ΔR²(A) − ΔR²(B) on one shared bootstrap of the same events."""
    if n_boot < 1:
        raise ValueError("n_boot must be positive")
    point_a = delta_r_squared(y, surprise, pred_a)
    point_b = delta_r_squared(y, surprise, pred_b)
    n = len(y)
    rng = random.Random(seed)
    diffs: list[float] = []
    for _ in range(n_boot):
        index = [rng.randrange(n) for _ in range(n)]
        outcome = [y[i] for i in index]
        benchmark = [surprise[i] for i in index]
        arm_a = [pred_a[i] for i in index]
        arm_b = [pred_b[i] for i in index]
        diffs.append(delta_r_squared(outcome, benchmark, arm_a) - delta_r_squared(outcome, benchmark, arm_b))
    if point_b == 0.0:
        # B adds no column beyond surprise, so every resampled difference is
        # ΔR²(A) ≥ 0 and the bootstrap cannot reject. Test A's column directly.
        test = added_regressor_test(y, surprise, pred_a)
        p_value = test.p_value
        z_stat = abs(test.t_stat)
        p_method = "f_test"
    else:
        not_better = sum(1 for diff in diffs if diff <= 0.0)
        p_value = (not_better + 1) / (n_boot + 1)
        z_stat = _NORMAL.inv_cdf(min(1.0 - 1e-12, max(1e-12, 1.0 - p_value)))
        p_method = "bootstrap"
    diffs.sort()
    last = len(diffs) - 1
    return PairedDelta(
        delta_r2_a=point_a,
        delta_r2_b=point_b,
        delta_delta=point_a - point_b,
        n=n,
        n_boot=n_boot,
        ci_low=diffs[int(0.025 * last)],
        ci_high=diffs[int(0.975 * last)],
        trials=trial_count(),
        cutoff_assumption=CUTOFF_ASSUMPTION,
        p_value=p_value,
        z_stat=z_stat,
        p_method=p_method,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 12 validation hygiene. Does not run an archive.")
    parser.add_argument("--check", action="store_true", help="Print the frozen trial list and cutoff")
    parser.add_argument("--run", action="store_true", help="Refused")
    args = parser.parse_args(argv)
    if args.run:
        print("refusing: this script does not run archive predictions", file=sys.stderr)
        return 2
    print(f"trials={trial_count()}")
    for trial in FROZEN_TRIALS:
        print(f"{trial.trial_id} {trial.arm}")
    print(f"cutoff_assumption={CUTOFF_ASSUMPTION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
