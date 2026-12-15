"""Queue 12: the metric and the frozen trial list, without an archive run."""

from __future__ import annotations

import sys
from pathlib import Path

ABLATIONS = Path(__file__).resolve().parents[2] / "research" / "ablations"
if str(ABLATIONS) not in sys.path:
    sys.path.insert(0, str(ABLATIONS))

import validation_hygiene as hygiene

Y = [0.1, 0.2, 0.4, 0.7, 0.9]
SURPRISE = [0.2, 0.4, 0.5, 0.6, 0.8]


def test_frozen_trials_and_unknown_cutoff() -> None:
    assert hygiene.trial_count() == 18
    assert [trial.trial_id for trial in hygiene.FROZEN_TRIALS] == [
        "10A",
        "10B",
        "10C",
        "13A",
        "13B",
        "24A",
        "23A",
        "23B",
        "20A",
        "21A",
        "21B",
        "26A",
        "29A",
        "29B",
        "22A",
        "22B",
        "26B",
        "26L",
    ]
    assert hygiene.CUTOFF_ASSUMPTION == "unknown"
    assert hygiene.main(["--check"]) == 0
    assert hygiene.main(["--run"]) == 2


def test_constant_and_affine_predictions_score_zero() -> None:
    assert abs(hygiene.delta_r_squared(Y, SURPRISE, [0.5] * len(Y))) < 1e-9
    affine = [0.1 + 0.3 * value for value in SURPRISE]
    assert abs(hygiene.delta_r_squared(Y, SURPRISE, affine)) < 1e-9


def test_prediction_that_matches_outcome_beats_a_flat_surprise() -> None:
    flat_surprise = [0.5] * len(Y)
    score = hygiene.delta_r_squared(Y, flat_surprise, Y)
    assert abs(score - 1.0) < 1e-8


def test_paired_contrast_uses_one_shared_sample() -> None:
    same = hygiene.paired_delta_delta(Y, SURPRISE, Y, Y, n_boot=40, seed=1)
    assert same.delta_delta == 0.0
    assert same.ci_low == 0.0 and same.ci_high == 0.0
    assert same.trials == 18
    assert same.cutoff_assumption == "unknown"

    contrast = hygiene.paired_delta_delta(Y, SURPRISE, Y, [0.5] * len(Y), n_boot=40, seed=1)
    again = hygiene.paired_delta_delta(Y, SURPRISE, Y, [0.5] * len(Y), n_boot=40, seed=1)
    assert contrast.delta_delta > 0
    assert contrast.ci_low == again.ci_low
    assert contrast.n == len(Y)
    assert contrast.n_boot == 40


def test_ols_returns_aligned_coefficients_and_same_r2() -> None:
    fit = hygiene._ols(Y, [SURPRISE, [0.5] * len(Y)])
    assert len(fit.beta) == 3
    assert fit.beta[2] == 0.0  # the constant column was dropped
    assert fit.n_params == 2
    assert fit.r2 == hygiene._r2(Y, [SURPRISE])
    exact = hygiene._ols([1.0 + 2.0 * s for s in SURPRISE], [SURPRISE])
    assert abs(exact.beta[0] - 1.0) < 1e-9 and abs(exact.beta[1] - 2.0) < 1e-9


def _noise_panel(n: int = 400, seed: int = 5):
    import random

    rng = random.Random(seed)
    surprise = [rng.random() for _ in range(n)]
    y = [0.3 * s + rng.gauss(0.0, 0.3) for s in surprise]
    return y, surprise, rng


def test_in_sample_delta_r2_of_noise_is_positive_but_not_significant() -> None:
    y, surprise, rng = _noise_panel()
    noise = [rng.random() for _ in y]
    raw = hygiene.delta_r_squared(y, surprise, noise)
    adj = hygiene.delta_adj_r_squared(y, surprise, noise)
    assert raw > 0.0  # adding any column raises in-sample R²
    assert adj < raw
    test = hygiene.added_regressor_test(y, surprise, noise)
    assert abs(test.noise_floor - 1.0 / (len(y) - 3)) < 1e-12
    assert test.p_value > 0.05


def test_paired_contrast_against_surprise_uses_the_f_test() -> None:
    y, surprise, rng = _noise_panel()
    noise = [rng.random() for _ in y]
    result = hygiene.paired_delta_delta(y, surprise, noise, surprise, n_boot=50, seed=0)
    assert result.delta_r2_b == 0.0
    assert result.ci_low >= 0.0  # the bootstrap cannot cross zero here
    assert result.p_method == "f_test"
    assert result.p_value > 0.05
    informative = [value + rng.gauss(0.0, 0.05) for value in y]
    strong = hygiene.paired_delta_delta(y, surprise, informative, surprise, n_boot=50, seed=0)
    assert strong.p_value < 1e-6
    assert strong.z_stat > 5


def test_paired_contrast_between_two_arms_uses_the_bootstrap() -> None:
    y, surprise, rng = _noise_panel()
    good = [value + rng.gauss(0.0, 0.05) for value in y]
    noise = [rng.random() for _ in y]
    result = hygiene.paired_delta_delta(y, surprise, good, noise, n_boot=50, seed=0)
    assert result.p_method == "bootstrap"
    assert result.p_value == 1 / 51
    reverse = hygiene.paired_delta_delta(y, surprise, noise, good, n_boot=50, seed=0)
    assert reverse.p_value == 1.0
