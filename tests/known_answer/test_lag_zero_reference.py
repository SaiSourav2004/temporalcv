"""
Lag 0 in the AIC and BIC lag search, against information criteria computed by hand.

Until 2.5.0 ``select_lag_aic`` and ``select_lag_bic`` searched p = 1, ..., max_lag, so
white noise was always given a lag of at least 1 and ``suggest_cv_gap`` could return a
gap far above the horizon for a series with no memory (audit of 2026-12-08, 16 E14).

The expected values here do not come from the functions under test. ``_hand_criteria``
fits each AR(p) by least squares with NumPy on the rows ``max_lag, ..., n - 1`` and
applies the textbook definitions

    AIC = -2 llf + 2 k,    BIC = -2 llf + k log(m),    k = p + 2,

where ``m = n - max_lag`` rows are scored, ``llf = -(m / 2) (log(2 pi RSS / m) + 1)`` is
the Gaussian log-likelihood at the least-squares fit, and ``k`` counts the intercept,
the ``p`` lag coefficients and the innovation variance.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
import pytest

from temporalcv.lag_selection import (
    auto_select_lag,
    select_lag_aic,
    select_lag_bic,
    suggest_cv_gap,
)

Criterion = Literal["aic", "bic"]
SELECT = {"aic": select_lag_aic, "bic": select_lag_bic}

# The seed, sample sizes and processes of the audit's experiment E14.
E14_SEED = 20261208
PROCESSES: dict[str, tuple[float, ...]] = {
    "AR(1)": (0.5,),
    "AR(2)": (0.5, 0.3),
    "AR(3)": (0.5, 0.0, 0.3),
}


def _default_max_lag(n: int) -> int:
    """The documented rule: ``min(10 log10(n), n / 4)``, as whole numbers."""
    return min(int(10 * np.log10(n)), n // 4)


def _hand_criteria(y: np.ndarray, max_lag: int) -> dict[int, dict[Criterion, float]]:
    """AIC and BIC of AR(p), p = 0, ..., max_lag, all fitted on rows ``max_lag`` onwards."""
    target = y[max_lag:]
    m = len(target)
    out: dict[int, dict[Criterion, float]] = {}
    for p in range(max_lag + 1):
        columns = [np.ones(m)] + [y[max_lag - k : len(y) - k] for k in range(1, p + 1)]
        design = np.column_stack(columns)
        coefficients = np.linalg.lstsq(design, target, rcond=None)[0]
        rss = float(np.sum((target - design @ coefficients) ** 2))
        llf = -0.5 * m * (np.log(2 * np.pi * rss / m) + 1)
        k = p + 2
        out[p] = {"aic": -2 * llf + 2 * k, "bic": -2 * llf + k * np.log(m)}
    return out


def _hand_lag(y: np.ndarray, criterion: Criterion, *, first: int = 0) -> int:
    """The lag with the lowest hand-computed criterion among ``first, ..., max_lag``."""
    scores = _hand_criteria(y, _default_max_lag(len(y)))
    return min((p for p in scores if p >= first), key=lambda p: scores[p][criterion])


def _ar_series(coefficients: tuple[float, ...], n: int, rng: np.random.Generator) -> np.ndarray:
    """A Gaussian AR series of length ``n`` after a burn-in of 200 (E14's generator)."""
    e = rng.standard_normal(n + 200)
    x = np.zeros(n + 200)
    for t in range(len(coefficients), n + 200):
        x[t] = sum(c * x[t - i - 1] for i, c in enumerate(coefficients)) + e[t]
    return x[200:]


def _white_noise(seed: int, n: int = 300) -> np.ndarray:
    return np.random.default_rng(seed).standard_normal(n)


SERIES = {
    "white noise": _white_noise(0),
    "AR(1)": _ar_series((0.5,), 300, np.random.default_rng(1)),
    "AR(2)": _ar_series((0.5, 0.3), 300, np.random.default_rng(1)),
}


@pytest.mark.parametrize("criterion", ["aic", "bic"])
@pytest.mark.parametrize("name", sorted(SERIES))
def test_every_criterion_value_matches_the_hand_computation(
    name: str, criterion: Criterion
) -> None:
    """Lags 0 to 24 are all scored, each on the same 276 rows, lag 0 included."""
    y = SERIES[name]
    expected = _hand_criteria(y, 24)

    result = SELECT[criterion](y)

    assert _default_max_lag(len(y)) == 24
    assert result.all_lags_tested == list(range(25))
    assert sorted(result.criterion_values) == list(range(25))
    for p in range(25):
        assert result.criterion_values[p] == pytest.approx(expected[p][criterion], rel=1e-10)
    assert result.optimal_lag == min(expected, key=lambda p: expected[p][criterion])


@pytest.mark.parametrize("criterion", ["aic", "bic"])
def test_white_noise_is_given_lag_zero(criterion: Criterion) -> None:
    """Seed 0: the intercept-only model has the lowest AIC and BIC. Before: lag 1."""
    y = _white_noise(0)
    assert _hand_lag(y, criterion) == 0

    assert SELECT[criterion](y).optimal_lag == 0
    assert auto_select_lag(y, method=criterion) == 0


def test_the_true_order_is_still_found() -> None:
    """Lag 0 is a candidate, not a default: an AR(2) keeps lag 2 under BIC."""
    y = SERIES["AR(2)"]
    assert _hand_lag(y, "bic") == 2

    assert select_lag_bic(y).optimal_lag == 2


def test_bic_gives_white_noise_lag_zero_in_at_least_90_percent_of_series() -> None:
    """The roadmap's acceptance line, on the first 200 white-noise series of E14 at n = 100.

    The audit's prototype gave lag 0 in 95.4% of 2,000 such series, and 0% before. Each
    selected lag is also the lowest hand-computed BIC.
    """
    zero = 0
    for rep in range(200):
        y = np.random.default_rng([E14_SEED, 100, 0, rep]).standard_normal(100)
        lag = select_lag_bic(y).optimal_lag
        assert lag == _hand_lag(y, "bic")
        zero += lag == 0

    assert zero >= 180


@pytest.mark.parametrize(
    ("seed", "method", "horizon", "before"),
    [
        (8, "aic", 1, 5),
        (8, "aic", 3, 5),
        (47, "bic", 1, 2),
    ],
)
def test_the_gap_of_white_noise_is_the_horizon(
    seed: int, method: Criterion, horizon: int, before: int
) -> None:
    """Series the old search gave lags 5 (AIC) and 2 (BIC): the gap was above the horizon.

    ``before`` is the gap of the search that starts at lag 1, recomputed by hand here.
    """
    y = _white_noise(seed)
    assert _hand_lag(y, method) == 0
    assert max(horizon, _hand_lag(y, method, first=1)) == before

    assert suggest_cv_gap(y, horizon=horizon, method=method) == horizon


@pytest.mark.parametrize("method", ["aic", "bic"])
@pytest.mark.parametrize("name", sorted(PROCESSES))
def test_the_gap_of_an_autoregressive_series_is_unchanged(name: str, method: Criterion) -> None:
    """On AR(1) to AR(3) data at n = 300 the gap equals that of a search from lag 1.

    E14 found the gap unchanged in at least 99.95% of 2,000 series per cell, and in every
    series at n = 300. The first 25 series of each cell are checked at horizons 1 and 3.
    """
    coefficients = PROCESSES[name]
    for rep in range(25):
        rng = np.random.default_rng([E14_SEED, 300, len(coefficients), rep])
        y = _ar_series(coefficients, 300, rng)
        from_lag_one = _hand_lag(y, method, first=1)
        for horizon in (1, 3):
            assert suggest_cv_gap(y, horizon=horizon, method=method) == max(horizon, from_lag_one)


@pytest.mark.parametrize("criterion", ["aic", "bic"])
def test_max_lag_zero_scores_the_intercept_only_model(criterion: Criterion) -> None:
    """With ``max_lag=0`` the one candidate is lag 0. Before: "no finite information criterion"."""
    y = _white_noise(0, 50)
    expected = _hand_criteria(y, 0)[0][criterion]

    result = SELECT[criterion](y, max_lag=0)

    assert result.optimal_lag == 0
    assert result.all_lags_tested == [0]
    assert result.criterion_values[0] == pytest.approx(expected, rel=1e-10)


@pytest.mark.parametrize("criterion", ["aic", "bic"])
def test_negative_max_lag_is_refused_by_name(criterion: Criterion) -> None:
    with pytest.raises(ValueError, match="max_lag must be >= 0, got -1"):
        SELECT[criterion](_white_noise(0, 50), max_lag=-1)
