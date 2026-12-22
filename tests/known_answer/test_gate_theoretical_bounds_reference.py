"""
Reference tests for the threshold of ``gate_theoretical_bounds`` (issue 128).

Through 2.5.0 the gate HALTed below ``0.90 * sigma * sqrt(2 / pi)``, with ``sigma`` the
standard deviation of the residuals of an AR(1). The rule had no margin for sampling
error, assumed Gaussian innovations, and fitted one lag whatever the series: the forecast
whose errors are the true innovations was HALTed in 13 to 14% of Gaussian AR(1) series of
200 rows, in 50 to 67% with Laplace innovations, and in 76% of AR(2) series (audit of
2026-12-08, C05 CVG-08; ``docs/audits/evidence_2.6.0/gates/theoretical_bounds_oracle.py``).

The rule now is ``model_mae < bound / tolerance - z * s * sqrt(1 / m + 1 / n_test)``.
The expected values below are computed here, from ``statsmodels`` fits and ``scipy``
quantiles, and not by the gate.
"""

from __future__ import annotations

import warnings

import numpy as np
import pytest
from scipy import stats
from statsmodels.tsa.ar_model import AutoReg, ar_select_order

from temporalcv.gates import GateStatus, gate_theoretical_bounds


def ar_path(
    coefficients: tuple[float, ...], n: int, seed: int, laplace: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """An AR(p) path of ``n`` values after a burn-in of 300, and its innovations (variance 1)."""
    rng = np.random.default_rng(seed)
    size = n + 300
    shocks = rng.laplace(0.0, 1.0 / np.sqrt(2.0), size) if laplace else rng.standard_normal(size)
    path = np.zeros(size)
    for t in range(len(coefficients), size):
        path[t] = sum(c * path[t - lag - 1] for lag, c in enumerate(coefficients)) + shocks[t]
    return path[300:], shocks[300:]


def expected_rule(
    y_train: np.ndarray, n_test: int | None, tolerance: float = 1.1, alpha: float = 0.05
) -> dict[str, float]:
    """The bound, the margin and the threshold, from a statsmodels autoregression."""
    selected = ar_select_order(y_train, maxlag=min(10, len(y_train) // 10), ic="aic", trend="c")
    order = max(selected.ar_lags) if selected.ar_lags else 0
    if order == 0:
        residuals = y_train - y_train.mean()
    else:
        residuals = AutoReg(y_train, lags=order, trend="c").fit().resid
    absolute = np.abs(residuals)
    terms = 1.0 / len(absolute) + (1.0 / n_test if n_test is not None else 0.0)
    standard_error = float(np.std(absolute, ddof=1) * np.sqrt(terms))
    margin = float(stats.norm.ppf(1.0 - alpha)) * standard_error
    bound = float(absolute.mean())
    return {
        "ar_order": order,
        "n_residuals": len(absolute),
        "theoretical_mae": bound,
        "sigma_innovation": float(np.std(residuals, ddof=1)),
        "standard_error": standard_error,
        "margin": margin,
        "threshold": bound / tolerance - margin,
    }


SERIES = {
    "AR(1) 0.7": ar_path((0.7,), 300, 11)[0],
    "AR(1) 0.7, Laplace": ar_path((0.7,), 400, 12, laplace=True)[0],
    "AR(2) 1.2, -0.5": ar_path((1.2, -0.5), 500, 13)[0],
    "white noise": ar_path((0.0,), 200, 14)[0],
    "AR(1) -0.6, 60 rows": ar_path((-0.6,), 60, 15)[0],
}


class TestTheThreshold:
    """``details`` and ``threshold`` equal the rule computed from a statsmodels fit."""

    @pytest.mark.parametrize("name", list(SERIES))
    @pytest.mark.parametrize("n_test", [25, 400])
    def test_details_equal_the_rule(self, name: str, n_test: int) -> None:
        y_train = SERIES[name]
        expected = expected_rule(y_train, n_test)

        result = gate_theoretical_bounds(1.0, y_train, n_test=n_test)

        for key in ("ar_order", "n_residuals"):
            assert result.details[key] == expected[key], key
        for key in ("theoretical_mae", "sigma_innovation", "standard_error", "margin"):
            assert result.details[key] == pytest.approx(expected[key], rel=1e-8), key
        assert result.threshold == pytest.approx(expected["threshold"], rel=1e-8)
        assert result.details["threshold"] == result.threshold
        assert result.details["n_test"] == n_test

    def test_the_orders_are_what_the_processes_have(self) -> None:
        orders = {
            name: gate_theoretical_bounds(1.0, y, n_test=100).details["ar_order"]
            for name, y in SERIES.items()
        }

        assert orders["white noise"] == 0
        assert orders["AR(1) 0.7"] >= 1
        assert orders["AR(2) 1.2, -0.5"] >= 2

    @pytest.mark.parametrize(("alpha", "tolerance"), [(0.01, 1.1), (0.10, 1.0), (0.5, 1.25)])
    def test_alpha_and_tolerance_enter_as_stated(self, alpha: float, tolerance: float) -> None:
        y_train = SERIES["AR(1) 0.7"]
        expected = expected_rule(y_train, 80, tolerance=tolerance, alpha=alpha)

        result = gate_theoretical_bounds(1.0, y_train, tolerance, n_test=80, alpha=alpha)

        assert result.threshold == pytest.approx(expected["threshold"], rel=1e-8)
        assert result.details["tolerance"] == tolerance
        assert result.details["alpha"] == alpha

    def test_alpha_of_one_half_leaves_no_margin(self) -> None:
        """The normal quantile of 0.5 is 0: the threshold is the bound over the tolerance."""
        y_train = SERIES["AR(1) 0.7"]

        result = gate_theoretical_bounds(1.0, y_train, 1.25, n_test=80, alpha=0.5)

        assert result.details["margin"] == pytest.approx(0.0, abs=1e-12)
        assert result.threshold == pytest.approx(result.details["theoretical_mae"] / 1.25)

    def test_fewer_test_rows_mean_a_wider_margin(self) -> None:
        y_train = SERIES["AR(1) 0.7"]
        margins = [
            gate_theoretical_bounds(1.0, y_train, n_test=n_test).details["margin"]
            for n_test in (10, 100, 1000, 100_000)
        ]

        assert margins == sorted(margins, reverse=True)
        # With very many test rows only the sampling error of the bound is left
        train_only = expected_rule(y_train, None)["margin"]
        assert margins[-1] == pytest.approx(train_only, rel=2e-3)

    def test_the_status_follows_the_threshold(self) -> None:
        y_train = SERIES["AR(1) 0.7"]
        threshold = expected_rule(y_train, 100)["threshold"]

        assert gate_theoretical_bounds(threshold + 1e-9, y_train, n_test=100).status == (
            GateStatus.PASS
        )
        halted = gate_theoretical_bounds(threshold - 1e-9, y_train, n_test=100)
        assert halted.status == GateStatus.HALT
        assert "is below the threshold" in halted.message
        assert "leakage" in halted.recommendation


class TestForecastsThatAreCorrect:
    """The defect: the forecast whose errors are the innovations was HALTed."""

    @staticmethod
    def rule_of_2_5_0(y_train: np.ndarray) -> float:
        """``0.90 * sigma * sqrt(2 / pi)``, with the AR(1) of release 2.5.0, computed here."""
        centred = y_train - y_train.mean()
        phi = float(centred[1:] @ centred[:-1]) / float(centred @ centred)
        residuals = centred[1:] - phi * centred[:-1]
        return float(0.90 * np.std(residuals, ddof=1) * np.sqrt(2.0 / np.pi))

    @pytest.mark.parametrize("seed", [5, 10])
    def test_laplace_innovations(self, seed: int) -> None:
        """E|e| of a Laplace variable is 0.707 sigma, below 0.90 * 0.798 sigma = 0.718 sigma."""
        y, innovations = ar_path((0.7,), 2000, seed, laplace=True)
        y_train, oracle_mae = y[:1000], float(np.mean(np.abs(innovations[1000:])))
        assert oracle_mae < self.rule_of_2_5_0(y_train)  # the HALT of 2.5.0

        result = gate_theoretical_bounds(oracle_mae, y_train, n_test=1000)

        assert result.status == GateStatus.PASS
        # The bound is the mean absolute innovation of the training rows, which the
        # Gaussian formula overstates by 13% (0.798 against 0.707)
        true_mean_absolute = float(np.mean(np.abs(innovations[:1000])))
        assert result.details["theoretical_mae"] == pytest.approx(true_mean_absolute, rel=0.02)
        gaussian = result.details["sigma_innovation"] * np.sqrt(2 / np.pi)
        assert result.details["theoretical_mae"] < 0.95 * gaussian

    @pytest.mark.parametrize("seed", [0, 1, 2])
    def test_a_second_lag(self, seed: int) -> None:
        """An AR(1) fitted to this AR(2) has residuals 15% larger than the innovations."""
        y, innovations = ar_path((1.2, -0.5), 1000, seed)
        y_train, oracle_mae = y[:500], float(np.mean(np.abs(innovations[500:])))

        result = gate_theoretical_bounds(oracle_mae, y_train, n_test=500)

        assert result.status == GateStatus.PASS
        assert result.details["ar_order"] >= 2
        assert result.details["theoretical_mae"] == pytest.approx(np.sqrt(2 / np.pi), rel=0.08)

    def test_a_short_test_period_needs_n_test(self) -> None:
        """50 test rows: the MAE itself has a standard error of 0.085."""
        y, innovations = ar_path((0.7,), 1050, 4)
        y_train, oracle_mae = y[:1000], float(np.mean(np.abs(innovations[1000:])))

        with pytest.warns(FutureWarning, match="n_test"):
            without = gate_theoretical_bounds(oracle_mae, y_train)
        counted = gate_theoretical_bounds(oracle_mae, y_train, n_test=50)

        assert without.status == GateStatus.HALT
        assert without.details["n_test"] is None
        assert counted.status == GateStatus.PASS
        assert counted.details["margin"] > 3 * without.details["margin"]


class TestForecastsThatSawTheOutcome:
    """A forecast with half its weight on the outcome has errors half the innovations."""

    @pytest.mark.parametrize("coefficients", [(0.7,), (1.2, -0.5), (0.0,)])
    @pytest.mark.parametrize("seed", [0, 1, 2])
    def test_the_leak_halts(self, coefficients: tuple[float, ...], seed: int) -> None:
        y, innovations = ar_path(coefficients, 400, seed)
        y_train, leaked_mae = y[:200], float(np.mean(np.abs(0.5 * innovations[200:])))

        result = gate_theoretical_bounds(leaked_mae, y_train, n_test=200)

        assert result.status == GateStatus.HALT


class TestTolerance:
    """``tolerance`` is a ratio, as in ``gate_synthetic_ar1`` and ``check_against_ar1_bounds``."""

    Y_TRAIN = SERIES["AR(1) 0.7"]

    def test_a_ratio_gives_no_warning(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            result = gate_theoretical_bounds(1.0, self.Y_TRAIN, 1.0, n_test=100)

        assert result.details["tolerance"] == 1.0

    @pytest.mark.parametrize("fraction", [0.10, 0.05, 0.5, 0.0])
    def test_a_fraction_is_read_as_before_with_a_warning(self, fraction: float) -> None:
        """Through 2.5.0: HALT below ``(1 - fraction) * bound``."""
        with pytest.warns(FutureWarning, match="tolerance is a ratio now"):
            result = gate_theoretical_bounds(1.0, self.Y_TRAIN, fraction, n_test=100)

        bound, margin = result.details["theoretical_mae"], result.details["margin"]
        assert result.details["tolerance"] == pytest.approx(1.0 / (1.0 - fraction))
        assert result.threshold == pytest.approx((1.0 - fraction) * bound - margin)

    def test_the_warning_names_the_ratio_to_pass(self) -> None:
        with pytest.warns(FutureWarning, match=r"pass tolerance=1\.11111 for the same rule"):
            gate_theoretical_bounds(1.0, self.Y_TRAIN, 0.10, n_test=100)

    @pytest.mark.parametrize("bad", [-0.1, -1.0, float("-inf")])
    def test_a_negative_tolerance_is_refused(self, bad: float) -> None:
        with pytest.raises(ValueError, match="tolerance must be a ratio of at least 1"):
            gate_theoretical_bounds(1.0, self.Y_TRAIN, bad, n_test=100)

    def test_an_infinite_tolerance_never_halts(self) -> None:
        result = gate_theoretical_bounds(0.0, self.Y_TRAIN, float("inf"), n_test=100)

        assert result.status == GateStatus.PASS
        assert result.threshold == pytest.approx(-result.details["margin"])


class TestArguments:
    """``n_test`` and ``alpha`` are keyword-only and checked."""

    Y_TRAIN = SERIES["white noise"]

    def test_n_test_and_alpha_are_keyword_only(self) -> None:
        with pytest.raises(TypeError):
            gate_theoretical_bounds(1.0, self.Y_TRAIN, 1.1, 100)  # type: ignore[misc]

    @pytest.mark.parametrize("bad", [0, -5, 2.5, "10", True, float("nan")])
    def test_n_test_must_be_a_positive_integer(self, bad: object) -> None:
        with pytest.raises(ValueError, match="n_test"):
            gate_theoretical_bounds(1.0, self.Y_TRAIN, n_test=bad)  # type: ignore[arg-type]

    def test_n_test_may_be_a_numpy_integer(self) -> None:
        result = gate_theoretical_bounds(1.0, self.Y_TRAIN, n_test=np.int64(40))

        assert result.details["n_test"] == 40

    @pytest.mark.parametrize("bad", [0, 0.0, -0.05, 0.51, 1, float("nan"), True, "0.05", None])
    def test_alpha_must_be_in_the_half_open_interval(self, bad: object) -> None:
        with pytest.raises(ValueError, match="alpha"):
            gate_theoretical_bounds(1.0, self.Y_TRAIN, n_test=50, alpha=bad)  # type: ignore[arg-type]

    def test_a_call_without_n_test_warns_and_counts_the_training_rows_only(self) -> None:
        expected = expected_rule(self.Y_TRAIN, None)

        with pytest.warns(FutureWarning, match="without n_test"):
            result = gate_theoretical_bounds(1.0, self.Y_TRAIN)

        assert result.threshold == pytest.approx(expected["threshold"], rel=1e-8)

    def test_two_columns_are_refused(self) -> None:
        with pytest.raises(ValueError, match="y_train must be one-dimensional"):
            gate_theoretical_bounds(1.0, np.zeros((40, 2)), n_test=10)

    def test_too_few_rows_skip_without_a_warning(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            result = gate_theoretical_bounds(1.0, self.Y_TRAIN[:29])

        assert result.status == GateStatus.SKIP
