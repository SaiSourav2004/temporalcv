"""
Reference values for ``cw_test``: the unit of the adjusted differential (#179) and its
variance at a horizon above 1 (#175).

Each class names the release-2.5.0 value it replaces. The hand computations below follow
the formulas of the docstring, written out again here and not taken from the library.
"""

from __future__ import annotations

import math
import warnings

import numpy as np
import pytest
from scipy import stats

from temporalcv.statistical_tests import cw_test, dm_test

METHODS = ("hac", "self_normalized", "clark_west")


def consistent_inputs(n: int, seed: int) -> tuple[np.ndarray, ...]:
    """Errors and forecasts of two models of the same actuals: e = actual - forecast."""
    rng = np.random.default_rng(seed)
    actual = rng.standard_normal(n)
    restricted = 0.3 * rng.standard_normal(n)
    unrestricted = restricted + 0.4 * rng.standard_normal(n)
    return actual - unrestricted, actual - restricted, unrestricted, restricted


def adjusted(e_u: np.ndarray, e_r: np.ndarray, f_u: np.ndarray, f_r: np.ndarray) -> np.ndarray:
    return np.asarray(e_u**2 - e_r**2 - (f_r - f_u) ** 2)


def autocovariances(d: np.ndarray, lags: int) -> np.ndarray:
    """Sums of products of the centred series over n, for lags 0 to ``lags``."""
    c = d - d.mean()
    n = d.size
    return np.array([c[k:] @ c[: n - k] / n for k in range(lags + 1)])


class TestTheAdjustedDifferentialIsFormedInAUnitOfItsOwn:
    """#179: the errors and forecasts are divided by a power of two before any square."""

    @pytest.mark.parametrize("restricted", [0.3, 0.7, 1.1])
    @pytest.mark.parametrize("method", ["hac", "self_normalized"])
    def test_a_constant_adjusted_differential_has_no_variance(
        self, restricted: float, method: str
    ) -> None:
        """
        Unrestricted errors of 0, restricted errors of ``restricted``, and each model's
        forecasts the negatives of its errors: the adjusted differential is the same in
        every period. Release 2.5.0 returned -3.55e16 (HAC, p = 0) at 0.3, from the
        rounding of a mean taken in one pass.
        """
        e_r = np.full(30, restricted)
        with pytest.warns(UserWarning, match="CW test variance is zero"):
            result = cw_test(np.zeros(30), e_r, np.zeros(30), -e_r, variance_method=method)

        assert math.isnan(result.statistic)
        assert result.pvalue == 1.0

    @pytest.mark.parametrize("method", METHODS)
    def test_small_errors_give_the_statistic_of_their_rescaled_copy(self, method: str) -> None:
        """
        Restricted errors of 1e-100 and 2e-100 in turn: squares near 1e-200, whose
        variance is below the floats. Release 2.5.0 returned nan with a warning of zero
        variance, and raised ``FloatingPointError`` under ``np.errstate(under="raise")``.
        """
        small = np.tile([1e-100, 2e-100], 20)
        zeros = np.zeros(40)
        reference = cw_test(zeros, small * 1e100, zeros, -small * 1e100, variance_method=method)

        with np.errstate(under="raise"), warnings.catch_warnings():
            warnings.simplefilter("error")
            result = cw_test(zeros, small, zeros, -small, variance_method=method)

        assert result.statistic == pytest.approx(reference.statistic, rel=1e-12)
        assert result.mean_loss_diff_adjusted == pytest.approx(-5e-200, rel=1e-12)

    @pytest.mark.parametrize("method", METHODS)
    def test_errors_whose_squares_are_subnormal(self, method: str) -> None:
        """
        With ``a = 2**-538``, unrestricted errors ``[0, 2a] * 20`` and restricted errors
        ``a``: the adjusted differential is ``-2a**2`` and ``2a**2`` in turn, of mean zero.
        Its squares are below the floats. Release 2.5.0 lost them and warned of a zero
        variance (statistic nan); the statistic is 0.
        """
        a = 2.0**-538
        e_u, e_r = np.tile([0.0, 2 * a], 20), np.full(40, a)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            result = cw_test(e_u, e_r, -e_u, -e_r, variance_method=method)

        assert result.statistic == 0.0
        assert result.pvalue == 1.0

    @pytest.mark.parametrize("method", METHODS)
    def test_large_errors_keep_their_means(self, method: str) -> None:
        """
        Restricted errors ``[1, 2] * 20`` times ``2**510``: their squares are floats, their
        sums are not. Release 2.5.0 returned the statistic nan and the means -inf.
        """
        small = np.tile([1.0, 2.0], 20)
        big = small * 2.0**510
        zeros = np.zeros(40)

        result = cw_test(zeros, big, zeros, -big, variance_method=method)
        reference = cw_test(zeros, small, zeros, -small, variance_method=method)

        assert result.statistic == reference.statistic
        assert result.mean_loss_diff == -2.5 * 2.0**1020
        assert result.adjustment_magnitude == 2.5 * 2.0**1020
        assert result.mean_loss_diff_adjusted == -5.0 * 2.0**1020

    @pytest.mark.parametrize("method", METHODS)
    @pytest.mark.parametrize("h", [1, 4])
    def test_a_power_of_two_changes_no_bit(self, method: str, h: int) -> None:
        """
        Release 2.5.0 lost the squares at ``2**-600`` (nan) and overflowed at ``2**520``.
        """
        inputs = consistent_inputs(60, seed=11)
        base = cw_test(*inputs, h=h, variance_method=method)

        for power in (-600, -30, 7, 400, 520):
            scaled = [np.ldexp(x, power) for x in inputs]
            result = cw_test(*scaled, h=h, variance_method=method)
            assert result.statistic == base.statistic, power
            assert result.pvalue == base.pvalue, power
            if power in (-30, 7, 400):  # the means are floats in that unit
                assert result.mean_loss_diff == math.ldexp(base.mean_loss_diff, 2 * power)

    def test_values_that_are_not_finite_are_refused(self) -> None:
        e_u, e_r, f_u, f_r = consistent_inputs(40, seed=2)
        with pytest.raises(ValueError, match="errors_unrestricted must be finite"):
            cw_test(np.r_[e_u[:-1], np.inf], e_r, f_u, f_r)
        with pytest.raises(ValueError, match="predictions_restricted must be finite"):
            cw_test(e_u, e_r, f_u, np.r_[f_r[:-1], -np.inf])
        with pytest.raises(ValueError, match="exceeds the largest float"):
            cw_test(e_u, e_r, np.full(40, -1.5e308), np.full(40, 1.5e308))

    def test_the_horizon_is_a_whole_number_below_n(self) -> None:
        inputs = consistent_inputs(40, seed=3)
        with pytest.raises(ValueError, match="fractional|whole"):
            cw_test(*inputs, h=2.5)  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            cw_test(*inputs, h=True)
        with pytest.raises(ValueError, match="below the number of observations"):
            cw_test(*inputs, h=40)


class TestTheVarianceAtAHorizonAboveOne:
    """#175: ``dm_test``'s variance by default; the paper's as ``"clark_west"``."""

    @pytest.mark.parametrize("h", [2, 4, 8])
    def test_the_default_is_dm_tests_variance(self, h: int) -> None:
        """
        Equal forecasts leave no adjustment: the statistic is then ``dm_test``'s, factor
        included. This holds the two functions together; the computation by hand below
        is the reference against release 2.5.0, whose Bartlett weights both shared.
        """
        rng = np.random.default_rng(4)
        e_1, e_2 = rng.standard_normal(120), 1.2 * rng.standard_normal(120)
        ones = np.ones(120)

        result = cw_test(e_1, e_2, ones, ones, h=h)

        assert result.statistic == pytest.approx(dm_test(e_1, e_2, h=h).statistic, rel=1e-12)
        assert result.harvey_adjusted is True

    @pytest.mark.parametrize("h", [3, 4])
    def test_the_default_by_hand(self, h: int) -> None:
        inputs = consistent_inputs(100, seed=5)
        d = adjusted(*inputs)
        n = d.size
        gamma = autocovariances(d, h - 1)
        long_run = gamma[0] + 2 * gamma[1:].sum()
        assert long_run > 0  # no Bartlett fallback for these draws
        factor = math.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
        expected = d.mean() / math.sqrt(long_run / n) * factor

        result = cw_test(*inputs, h=h, alternative="less")

        assert result.statistic == pytest.approx(expected, rel=1e-10)
        assert result.pvalue == pytest.approx(stats.norm.cdf(expected), rel=1e-10)

    def test_a_long_run_variance_that_is_not_positive_falls_back_on_bartlett(self) -> None:
        """
        ``d = [1, 0] * 20`` at ``h = 2``: ``gamma_0 = 0.25`` and ``gamma_1 = -0.24375``, so
        unit weights give a negative sum and Bartlett's ``1/2`` gives 0.00625.
        """
        e_u, zeros = np.tile([1.0, 0.0], 20), np.zeros(40)
        factor = math.sqrt((40 + 1 - 4 + 2 / 40) / 40)
        expected = 0.5 / math.sqrt(0.00625 / 40) * factor

        with pytest.warns(UserWarning, match="Bartlett weights are used instead"):
            result = cw_test(e_u, zeros, zeros, zeros, h=2)

        assert result.statistic == pytest.approx(expected, rel=1e-12)

    @pytest.mark.parametrize("h", [3, 4])
    def test_clark_west_is_newey_west_with_bandwidth_one_and_a_half_h(self, h: int) -> None:
        """
        Lag ``j <= m = 1.5 h`` weighted ``1 - j/(m + 1)``: at ``h = 3``, four lags over
        5.5; at ``h = 4``, six lags over 7. No small-sample factor.
        """
        inputs = consistent_inputs(100, seed=6)
        d = adjusted(*inputs)
        n = d.size
        m = 1.5 * h
        gamma = autocovariances(d, math.floor(m))
        weights = 1 - np.arange(1, gamma.size) / (m + 1)
        expected = d.mean() / math.sqrt((gamma[0] + 2 * weights @ gamma[1:]) / n)

        result = cw_test(*inputs, h=h, variance_method="clark_west", harvey_correction=True)

        assert result.statistic == pytest.approx(expected, rel=1e-10)
        assert result.pvalue == pytest.approx(2 * stats.norm.sf(abs(expected)), rel=1e-10)
        assert result.harvey_adjusted is False

    def test_at_one_step_all_but_the_self_normalizer_use_the_sample_variance(self) -> None:
        inputs = consistent_inputs(80, seed=7)
        d = adjusted(*inputs)
        expected = d.mean() / math.sqrt(np.mean((d - d.mean()) ** 2) / d.size)

        for method in ("hac", "clark_west"):
            assert cw_test(*inputs, variance_method=method).statistic == pytest.approx(
                expected, rel=1e-12
            )

    def test_the_lag_warning_counts_the_lags_of_each_method(self) -> None:
        """At n = 40, ``h = 8`` needs 7 lags under "hac" and 12 under "clark_west"."""
        inputs = consistent_inputs(40, seed=8)
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            cw_test(*inputs, h=8)  # 7 <= 40 / 4
        with pytest.warns(UserWarning, match="needs 12 autocovariances"):
            cw_test(*inputs, h=8, variance_method="clark_west")
