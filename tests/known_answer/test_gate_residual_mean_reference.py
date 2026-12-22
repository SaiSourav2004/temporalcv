"""
Reference tests for the test of a zero mean in ``gate_residual_diagnostics`` (issue 132).

Through 2.5.0 the gate tested the mean of the residuals with the one-sample t test, which
assumes independent residuals, and a rejection was a HALT. Zero-mean AR(1) residuals of
200 rows were HALTed in 32.5% of series at coefficient 0.6 and in 65.7% at 0.9 (audit of
2026-12-08, C05 CVG-10; ``docs/audits/evidence_2.6.0/gates/residual_mean_test.py``).

The gate now regresses the residuals on a constant and their own lags and tests the
intercept. The expected values below come from sources other than the gate:

- ``scipy.stats.ttest_1samp`` for residuals without lags;
- ``statsmodels`` ordinary least squares on a design built here, for the statistic;
- ``statsmodels.tsa.ar_model.ar_select_order`` for the order.
"""

from __future__ import annotations

import numpy as np
import pytest
import statsmodels.api as sm
from scipy import stats
from statsmodels.tsa.ar_model import ar_select_order

from temporalcv.gates import (
    GateStatus,
    _ar_order_by_aic,
    _mean_zero_test,
    gate_residual_diagnostics,
)
from temporalcv.lag_selection import select_lag_aic


def ar_series(coefficients: tuple[float, ...], n: int, seed: int, mean: float = 0.0) -> np.ndarray:
    """An AR(p) path of ``n`` values after a burn-in of 300, shifted by ``mean``."""
    rng = np.random.default_rng(seed)
    shocks = rng.standard_normal(n + 300)
    path = np.zeros(n + 300)
    for t in range(len(coefficients), n + 300):
        path[t] = sum(c * path[t - lag - 1] for lag, c in enumerate(coefficients)) + shocks[t]
    return path[300:] + mean


def moving_sum(width: int, n: int, seed: int) -> np.ndarray:
    """Sums of ``width`` consecutive shocks: the errors of a ``width``-step forecast."""
    shocks = np.random.default_rng(seed).standard_normal(n + width - 1)
    return np.convolve(shocks, np.ones(width), mode="valid")


SERIES = {
    "white noise": ar_series((0.0,), 200, 1),
    "AR(1) 0.8, mean 0.5": ar_series((0.8,), 300, 2, mean=0.5),
    "AR(2) 0.5, 0.3": ar_series((0.5, 0.3), 400, 3),
    "AR(1) -0.6": ar_series((-0.6,), 150, 4),
    "three-step errors": moving_sum(3, 250, 5),
}


def ols_intercept(x: np.ndarray, order: int) -> tuple[float, float, float]:
    """The intercept's t statistic, p-value and degrees of freedom, from statsmodels."""
    if order == 0:
        design = np.ones((len(x), 1))
    else:
        lags = np.column_stack([x[order - lag : len(x) - lag] for lag in range(1, order + 1)])
        design = sm.add_constant(lags)
    fit = sm.OLS(x[order:], design).fit()
    return float(fit.tvalues[0]), float(fit.pvalues[0]), float(fit.df_resid)


class TestTheStatistic:
    """The statistic is the t statistic of the intercept of the autoregression."""

    @pytest.mark.parametrize("name", list(SERIES))
    def test_no_lag_is_the_one_sample_t_test(self, name: str) -> None:
        x = SERIES[name]
        expected = stats.ttest_1samp(x, 0.0)

        result = _mean_zero_test(x, max_order=0)

        assert result["ar_order"] == 0
        assert result["statistic"] == pytest.approx(expected.statistic, rel=1e-10)
        assert result["p_value"] == pytest.approx(expected.pvalue, rel=1e-10)
        assert result["degrees_of_freedom"] == len(x) - 1

    @pytest.mark.parametrize("name", list(SERIES))
    def test_statistic_and_p_value_equal_statsmodels_ols(self, name: str) -> None:
        x = SERIES[name]

        result = _mean_zero_test(x, max_order=10)

        statistic, p_value, dof = ols_intercept(x, result["ar_order"])
        assert result["statistic"] == pytest.approx(statistic, rel=1e-8)
        assert result["p_value"] == pytest.approx(p_value, rel=1e-8)
        assert result["degrees_of_freedom"] == dof

    @pytest.mark.parametrize("name", list(SERIES))
    @pytest.mark.parametrize("max_order", [3, 10])
    def test_order_equals_statsmodels_and_select_lag_aic(self, name: str, max_order: int) -> None:
        x = SERIES[name]
        selected = ar_select_order(x, maxlag=max_order, ic="aic", trend="c").ar_lags

        order = _ar_order_by_aic(x, max_order)

        assert order == (max(selected) if selected else 0)
        assert order == select_lag_aic(x, max_lag=max_order).optimal_lag

    def test_the_orders_are_what_the_processes_have(self) -> None:
        """AIC finds no lag in white noise, and at least the true order elsewhere."""
        assert _ar_order_by_aic(SERIES["white noise"], 10) == 0
        assert _ar_order_by_aic(SERIES["AR(1) 0.8, mean 0.5"], 10) >= 1
        assert _ar_order_by_aic(SERIES["AR(2) 0.5, 0.3"], 10) >= 2

    def test_the_gate_reports_the_test(self) -> None:
        x = SERIES["AR(2) 0.5, 0.3"]
        expected = _mean_zero_test(x, max_order=10)

        reported = gate_residual_diagnostics(x).details["tests"]["mean_zero"]

        assert reported["statistic"] == expected["statistic"]
        assert reported["p_value"] == expected["p_value"]
        assert reported["ar_order"] == expected["ar_order"]
        assert reported["mean"] == pytest.approx(float(np.mean(x)))
        assert reported["std"] == pytest.approx(float(np.std(x, ddof=1)))
        assert "autoregression" in reported["method"]

    def test_the_order_is_capped_at_a_tenth_of_the_rows(self) -> None:
        """With 40 rows no more than 4 lags are tried, whatever ``max_lag`` says."""
        x = ar_series((0.5,), 40, 6)

        reported = gate_residual_diagnostics(x, max_lag=13).details["tests"]["mean_zero"]

        assert reported["ar_order"] == _ar_order_by_aic(x, 4)


class TestAutocorrelatedResidualsWithZeroMean:
    """The defect: autocorrelation alone was read as bias, and bias was a HALT."""

    SEEDS = range(40)

    def halts(self, coefficient: float) -> int:
        statuses = [
            gate_residual_diagnostics(ar_series((coefficient,), 200, 1000 + seed)).status
            for seed in self.SEEDS
        ]
        return sum(status == GateStatus.HALT for status in statuses)

    def one_sample_rejections(self, coefficient: float) -> int:
        """What the test of 2.5.0 does on the same series, computed here with scipy."""
        return sum(
            stats.ttest_1samp(ar_series((coefficient,), 200, 1000 + seed), 0.0).pvalue < 0.05
            for seed in self.SEEDS
        )

    @pytest.mark.parametrize("coefficient", [0.6, 0.9])
    def test_few_of_forty_zero_mean_series_are_halted(self, coefficient: float) -> None:
        """0 and 1 of 40 are HALTed. At a rate of 7.2%, more than 8 has probability 0.001."""
        assert self.halts(coefficient) <= 8

    @pytest.mark.parametrize(("coefficient", "rejected"), [(0.6, 16), (0.9, 25)])
    def test_the_one_sample_t_test_rejects_many_of_them(
        self, coefficient: float, rejected: int
    ) -> None:
        """The test the gate used through 2.5.0 rejects 16 and 25 of the same 40 series."""
        assert self.one_sample_rejections(coefficient) == rejected

    def test_a_series_the_old_test_rejected_is_not_halted(self) -> None:
        x = ar_series((0.9,), 200, 1001)
        assert stats.ttest_1samp(x, 0.0).pvalue < 0.05  # the HALT of 2.5.0

        result = gate_residual_diagnostics(x)

        assert result.status == GateStatus.WARN  # the Ljung-Box test still rejects
        assert "mean_zero" not in result.details["failing_tests"]
        assert "ljung_box" in result.details["failing_tests"]


class TestBiasIsStillFound:
    """A mean that differs from zero is a HALT, with or without autocorrelation."""

    @pytest.mark.parametrize("coefficient", [0.0, 0.6, 0.9])
    def test_a_shift_of_six_standard_errors_halts(self, coefficient: float) -> None:
        n = 400
        shift = 6.0 / ((1.0 - coefficient) * np.sqrt(n))
        x = ar_series((coefficient,), n, 7, mean=shift)

        result = gate_residual_diagnostics(x)

        assert result.status == GateStatus.HALT
        assert "mean_zero" in result.details["failing_tests"]
        assert "bias" in result.message

    def test_halt_on_bias_false_gives_a_warning(self) -> None:
        x = ar_series((0.0,), 200, 8, mean=1.0)

        result = gate_residual_diagnostics(x, halt_on_bias=False)

        assert result.status == GateStatus.WARN
        assert "mean_zero" in result.details["failing_tests"]

    def test_halt_on_bias_is_keyword_only(self) -> None:
        with pytest.raises(TypeError):
            gate_residual_diagnostics(SERIES["white noise"], 10, 0.05, False, False, False)  # type: ignore[misc]


class TestInputsWithoutSpread:
    """Constant residuals have no standard error; the answer is stated, not computed."""

    def test_all_zero_residuals_pass(self) -> None:
        result = gate_residual_diagnostics(np.zeros(60))

        test = result.details["tests"]["mean_zero"]
        assert (test["statistic"], test["p_value"], test["ar_order"]) == (0.0, 1.0, 0)
        assert "mean_zero" not in result.details["failing_tests"]

    @pytest.mark.parametrize("value", [1.0, -2.5])
    def test_a_constant_other_than_zero_is_bias(self, value: float) -> None:
        result = gate_residual_diagnostics(np.full(60, value))

        test = result.details["tests"]["mean_zero"]
        assert test["p_value"] == 0.0
        assert test["statistic"] == np.sign(value) * np.inf
        assert result.status == GateStatus.HALT

    def test_a_straight_line_is_bias(self) -> None:
        """An autoregression fits a line exactly; its mean, 24.5, is not zero."""
        result = gate_residual_diagnostics(np.arange(50.0))

        assert "mean_zero" in result.details["failing_tests"]
        assert result.status == GateStatus.HALT

    def test_residuals_in_two_columns_are_refused(self) -> None:
        columns = np.random.default_rng(0).standard_normal((40, 2))

        with pytest.raises(ValueError, match="residuals must be one-dimensional"):
            gate_residual_diagnostics(columns)
