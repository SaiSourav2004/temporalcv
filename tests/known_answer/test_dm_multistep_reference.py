"""
``dm_test`` at a horizon above 1: the variance with unit weights.

The expected values here come from exact rational arithmetic on integer errors, written
out in this file, and not from the code under test. The comparison with R on shared data
is in ``tests/cross_validation/test_dm_vs_r_forecast.py``.

The statistic is ``mean(d) / sqrt(V / n) * k`` with

- ``V = gamma_0 + 2 * (gamma_1 + ... + gamma_{h-1})``, ``gamma_j`` the lag-``j``
  autocovariance of the loss differential ``d`` with divisor ``n``;
- ``k = sqrt((n + 1 - 2h + h(h-1)/n) / n)``, the factor of Harvey, Leybourne and
  Newbold (1997).

Release 2.5.0 weighted ``gamma_j`` by ``1 - j/h`` and divided its sum of products by
``n - j``.
"""

from __future__ import annotations

import math
import warnings
from fractions import Fraction

import numpy as np
import pytest
from scipy import stats

from temporalcv import statistical_tests
from temporalcv.statistical_tests import dm_test


def exact_long_run(d: list[int] | list[float], h: int, weights: str = "unit") -> Fraction:
    """
    Return the long-run variance of ``d`` as an exact fraction.

    A float is a whole number over a power of two, and ``Fraction(x)`` is that number,
    so the result is exact for floats as well as for integers.
    """
    values = [Fraction(x) for x in d]
    n = len(values)
    mean = sum(values, Fraction(0)) / n
    centred = [x - mean for x in values]
    gamma = [
        sum((centred[t] * centred[t - j] for t in range(j, n)), Fraction(0)) / n for j in range(h)
    ]
    weight = [Fraction(1) if weights == "unit" else 1 - Fraction(j, h) for j in range(h)]
    return gamma[0] + 2 * sum((weight[j] * gamma[j] for j in range(1, h)), Fraction(0))


def exact_statistic(d: list[int] | list[float], h: int, weights: str = "unit") -> float:
    """Return the statistic for the loss differential ``d``, from exact sums."""
    n = len(d)
    factor = (n + 1 - 2 * h + Fraction(h * (h - 1), n)) / n
    mean = sum((Fraction(x) for x in d), Fraction(0)) / n
    return float(mean) / math.sqrt(exact_long_run(d, h, weights) / n) * math.sqrt(factor)


def errors_with_absolute_loss_differential(
    d: list[int] | list[float],
) -> tuple[np.ndarray, np.ndarray]:
    """Return two error series whose absolute losses differ by exactly ``d``."""
    values = np.array(d, dtype=float)
    return np.maximum(values, 0.0), np.maximum(-values, 0.0)


# 36 integers in a cycle of about nine periods, with a mean of 19/18. The sum of the
# autocovariances with unit weights is positive to lag 4 and negative from lag 5 to 8.
PERSISTENT = [3, 4, 2, 1, -1, -2, 0, 2, 5, 4, 3, 1, 0, -2, -3, -1, 1, 2, 4, 3, 1, 0, -1, -2, 0, 1, 3, 5, 4, 2, 0, -1, -2, -1, 1, 2]  # fmt: skip
# 32 integers that change sign every period, with a mean of 1/4
ALTERNATING = [3, -2] * 8 + [2, -2] * 8
# 30 integers with a mean of 1. Centred they are 9, 8, -17 and 27 zeros: the sums of
# products at lags 0, 1 and 2 are 434, -64 and -153, and 434 - 2 * (64 + 153) is zero.
ZERO_AT_THREE_STEPS = [10, 9, -16] + [1] * 27
# 32 integers, two of them near 2**23 with opposite signs. The variance is 4.4e12 and the
# long-run variance at h = 2 is 1/16 (a sum of products of 2): the autocovariances cancel
# to fourteen digits, and what is left is positive.
WIDE_RANGE = [2**23 + 1, 1 - 2**23, 1, 2, 1, 0] + [1] * 26
# 30 floats: 0.1 moved up and down by 2**-11, then 28 times 0.1. Their mean is the float
# 0.1 exactly, and at h = 2 the sum with unit weights is exactly zero.
NEAR_CONSTANT = [0.1 + 2.0**-11, 0.1 - 2.0**-11] + [0.1] * 28


class TestTheStatisticWithUnitWeights:
    @pytest.mark.parametrize("h", [1, 2, 3, 4, 5])
    def test_equals_the_exact_computation(self, h: int) -> None:
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        result = dm_test(e1, e2, h=h, loss="absolute")

        assert result.statistic == pytest.approx(exact_statistic(PERSISTENT, h), rel=1e-12)

    def test_bartlett_weights_would_give_another_number(self) -> None:
        """
        At h = 3 on this series: 1.662278 with unit weights, 1.917222 with Bartlett's.

        Both numbers were computed once with the exact sums above. Release 2.5.0 used
        Bartlett's weights (and divided each sum of products by n - j).
        """
        unit = exact_statistic(PERSISTENT, 3)
        bartlett = exact_statistic(PERSISTENT, 3, weights="bartlett")
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        result = dm_test(e1, e2, h=3, loss="absolute")

        assert unit == pytest.approx(1.662278, abs=5e-7)
        assert bartlett == pytest.approx(1.917222, abs=5e-7)
        assert result.statistic == pytest.approx(unit, rel=1e-12)

    def test_the_pvalue_is_students_t_on_n_minus_1(self) -> None:
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        result = dm_test(e1, e2, h=3, loss="absolute")

        expected = 2 * stats.t.sf(abs(exact_statistic(PERSISTENT, 3)), df=len(PERSISTENT) - 1)
        assert result.pvalue == pytest.approx(expected, rel=1e-12)

    def test_without_the_harvey_factor_the_reference_is_normal(self) -> None:
        h, n = 3, len(PERSISTENT)
        factor = math.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        result = dm_test(e1, e2, h=h, loss="absolute", harvey_correction=False)

        unadjusted = exact_statistic(PERSISTENT, h) / factor
        assert result.statistic == pytest.approx(unadjusted, rel=1e-12)
        assert result.pvalue == pytest.approx(2 * stats.norm.sf(abs(unadjusted)), rel=1e-12)

    def test_one_step_is_unchanged(self) -> None:
        """At h = 1 there is one autocovariance, and its weight was always 1."""
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)
        n = len(PERSISTENT)
        mean = sum(PERSISTENT) / n
        variance = sum((x - mean) ** 2 for x in PERSISTENT) / n

        result = dm_test(e1, e2, h=1, loss="absolute")

        expected = mean / math.sqrt(variance / n) * math.sqrt((n - 1) / n)
        assert result.statistic == pytest.approx(expected, rel=1e-12)


class TestAVarianceThatIsNotPositive:
    """With unit weights the sum of autocovariances can be negative. Bartlett's cannot."""

    @pytest.mark.parametrize(
        ("series", "h", "statistic"),
        [
            (ALTERNATING, 2, 2.388623),
            (ALTERNATING, 4, 1.866810),
            (ALTERNATING, 6, 1.542615),
            (PERSISTENT, 6, 2.270510),
            (PERSISTENT, 8, 3.401103),
        ],
    )
    def test_warns_and_uses_bartlett_weights(
        self, series: list[int], h: int, statistic: float
    ) -> None:
        """The third value of each case was computed once with the exact sums above."""
        e1, e2 = errors_with_absolute_loss_differential(series)

        with pytest.warns(UserWarning, match="Bartlett weights are used instead"):
            result = dm_test(e1, e2, h=h, loss="absolute")

        expected = exact_statistic(series, h, weights="bartlett")
        assert expected == pytest.approx(statistic, abs=5e-7)
        assert result.statistic == pytest.approx(expected, rel=1e-10)

    def test_the_warning_names_the_lag_and_the_alternative(self) -> None:
        e1, e2 = errors_with_absolute_loss_differential(ALTERNATING)

        with pytest.warns(UserWarning) as caught:
            dm_test(e1, e2, h=4, loss="absolute")

        message = str(caught[0].message)
        assert "unit weights to lag 3" in message
        assert "reject more often than its nominal level" in message
        assert "variance_method='self_normalized'" in message

    def test_no_warning_where_the_variance_is_positive(self) -> None:
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            dm_test(e1, e2, h=4, loss="absolute")

    def test_one_step_never_falls_back(self) -> None:
        e1, e2 = errors_with_absolute_loss_differential(ALTERNATING)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            result = dm_test(e1, e2, h=1, loss="absolute")

        assert result.statistic == pytest.approx(exact_statistic(ALTERNATING, 1), rel=1e-12)

    def test_a_constant_differential_is_still_reported_as_such(self) -> None:
        """No variance at all: the warning of 2.5.0, not the one about the weights."""
        errors = np.linspace(-1.0, 1.0, 40)

        with pytest.warns(UserWarning, match="variance is non-positive") as caught:
            result = dm_test(errors, errors, h=3)

        assert len(caught) == 1
        assert math.isnan(result.statistic)


class TestALongRunVarianceThatIsExactlyZero:
    """
    Rounding must not turn a zero into a divisor of the order of 1e-16.

    Before the sums of products were added ahead of the division by n, this series gave
    a statistic of 119,106,418 and a p-value of 1.5e-214 at h = 3.
    """

    def test_the_series_is_what_the_class_says(self) -> None:
        assert exact_long_run(ZERO_AT_THREE_STEPS, 3) == 0
        assert exact_long_run(ZERO_AT_THREE_STEPS, 2) == Fraction(51, 5)
        assert exact_long_run(ZERO_AT_THREE_STEPS, 3, weights="bartlett") == Fraction(74, 9)

    @pytest.mark.parametrize("scale", [1.0, 3.0, 0.1, 1e-9, 7e11, 1 / 3, 1e-300, 1e300])
    def test_zero_counts_as_not_positive_in_any_unit(self, scale: float) -> None:
        """1.750676 was computed once with the exact sums above."""
        e1, e2 = errors_with_absolute_loss_differential(ZERO_AT_THREE_STEPS)

        with pytest.warns(UserWarning, match="Bartlett weights are used instead"):
            result = dm_test(scale * e1, scale * e2, h=3, loss="absolute")

        expected = exact_statistic(ZERO_AT_THREE_STEPS, 3, weights="bartlett")
        assert expected == pytest.approx(1.750676, abs=5e-7)
        assert result.statistic == pytest.approx(expected, rel=1e-10)

    def test_one_step_less_is_an_ordinary_case(self) -> None:
        """At h = 2 the same series has a long-run variance of 51/5: 1.628986."""
        e1, e2 = errors_with_absolute_loss_differential(ZERO_AT_THREE_STEPS)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            result = dm_test(e1, e2, h=2, loss="absolute")

        assert exact_statistic(ZERO_AT_THREE_STEPS, 2) == pytest.approx(1.628986, abs=5e-7)
        assert result.statistic == pytest.approx(exact_statistic(ZERO_AT_THREE_STEPS, 2), rel=1e-12)


class TestTheSignOfTheVarianceIsThatOfTheData:
    """
    Where the autocovariances nearly cancel, the arithmetic of the function must not decide.

    The sum counts as positive when it is above what it could move by if every error
    moved by one unit in its last place. Where the float sum is near that threshold it is
    computed again in exact integer arithmetic.
    """

    def test_the_two_series_are_what_the_comments_say(self) -> None:
        assert exact_long_run(WIDE_RANGE, 2) == Fraction(1, 16)
        assert exact_long_run(WIDE_RANGE, 1) > 4 * 10**12
        assert exact_long_run(NEAR_CONSTANT, 2) == 0
        assert exact_long_run(NEAR_CONSTANT, 2, weights="bartlett") == Fraction(1, 125829120)

    def test_a_small_positive_variance_is_used(self) -> None:
        """
        21.563859, computed once with the exact sums above.

        With a tolerance of (2h - 1) * n * eps times the variance, this series fell
        back to Bartlett weights and its p-value went from 3.2e-20 to 0.999997.
        """
        e1, e2 = errors_with_absolute_loss_differential(WIDE_RANGE)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            result = dm_test(e1, e2, h=2, loss="absolute")

        assert exact_statistic(WIDE_RANGE, 2) == pytest.approx(21.563859, abs=5e-7)
        assert result.statistic == pytest.approx(exact_statistic(WIDE_RANGE, 2), rel=1e-12)
        assert result.pvalue == pytest.approx(3.177158e-20, rel=1e-6, abs=0)

    def test_a_positive_sum_below_the_precision_of_the_data_is_not_used(self) -> None:
        """
        The same series with 2**30 in place of 2**23: the sum is still 2.

        One unit in the last place of the two large values can now move it by more than
        that (the threshold is 7,680, against 0.47 for WIDE_RANGE), so the Bartlett
        weights are used, with the warning.
        """
        wide = [2**30 + 1, 1 - 2**30, 1, 2, 1, 0] + [1] * 26
        e1, e2 = errors_with_absolute_loss_differential(wide)

        with pytest.warns(UserWarning, match="too close to zero to be told from it"):
            result = dm_test(e1, e2, h=2, loss="absolute")

        assert 32 * exact_long_run(wide, 2) == 2
        expected = exact_statistic(wide, 2, weights="bartlett")
        assert result.statistic == pytest.approx(expected, rel=1e-12)

    def test_a_zero_that_the_rounded_mean_made_positive_is_a_zero(self) -> None:
        """
        5835.9017, computed once with the exact sums above (Bartlett weights).

        In floating point the sum came out positive, of the order of 1e-20, and the
        statistic was 17,308,238,609.
        """
        e1, e2 = errors_with_absolute_loss_differential(NEAR_CONSTANT)

        with pytest.warns(UserWarning, match="Bartlett weights are used instead"):
            result = dm_test(e1, e2, h=2, loss="absolute")

        expected = exact_statistic(NEAR_CONSTANT, 2, weights="bartlett")
        assert expected == pytest.approx(5835.9017, abs=5e-5)
        assert result.statistic == pytest.approx(expected, rel=1e-12)


class TestTheDecisionIsTheDatas:
    """
    Whether the sum counts as positive does not depend on how the errors are written.

    The threshold is what the sum could move by if every error moved by one unit in its
    last place. A change of units moves the errors within that, and the sum is symmetric
    in time, so neither moves the decision.
    """

    def test_a_change_of_units_does_not_move_it(self) -> None:
        """
        Errors of 1000 + d and 1000 - d, whose squared losses differ by exactly 4000 d.

        For ZERO_AT_THREE_STEPS the sum is exactly zero at h = 3, and the Bartlett weights
        are used. Multiplied by 1 + 2**-20 the errors are rounded, and the differential,
        computed as (e1 - e2) * (e1 + e2), stays within its precision of 4000 d.
        """
        d = np.array(ZERO_AT_THREE_STEPS, dtype=float)
        expected = exact_statistic(ZERO_AT_THREE_STEPS, 3, weights="bartlett")

        for factor in (1.0, 1.0 + 2.0**-20):
            with pytest.warns(UserWarning, match="Bartlett weights are used instead"):
                result = dm_test((1000 + d) * factor, (1000 - d) * factor, h=3)
            assert result.statistic == pytest.approx(expected, rel=1e-9)

    def test_nor_does_the_direction_of_time(self) -> None:
        """
        Two values of 1 + 2**52 and 1 - 2**52 side by side, and two others moved by 105/64.

        The exact sum at h = 2 is 5.38330078125, far within what one unit in the last
        place of the two large values could move it by: the Bartlett weights are used,
        forward and backward.
        """
        d = np.ones(32)
        d[[1, 10, 11, 13]] = [1 + 105 / 64, 1 + 2.0**52, 1 - 2.0**52, 1 - 105 / 64]
        e1, e2 = errors_with_absolute_loss_differential(d.tolist())
        expected = exact_statistic(d.tolist(), 2, weights="bartlett")

        for first, second in ((e1, e2), (e1[::-1], e2[::-1])):
            with pytest.warns(UserWarning, match="Bartlett weights are used instead"):
                result = dm_test(first, second, h=2, loss="absolute")
            assert result.statistic == pytest.approx(expected, rel=1e-9)
            assert result.mean_loss_diff == 1.0

        assert 32 * exact_long_run(d.tolist(), 2) == Fraction(5.38330078125)

    @pytest.mark.parametrize("h", [1, 3, 8])
    def test_reversed_series_give_the_same_test(self, h: int) -> None:
        rng = np.random.default_rng(20261222)
        e1, e2 = rng.standard_normal(200), 1.1 * rng.standard_normal(200)

        forward = dm_test(e1, e2, h=h)
        backward = dm_test(e1[::-1], e2[::-1], h=h)

        assert backward.statistic == pytest.approx(forward.statistic, rel=1e-12)
        assert backward.pvalue == pytest.approx(forward.pvalue, rel=1e-10)

    @pytest.mark.parametrize("variance_method", ["hac", "self_normalized"])
    def test_equal_losses_are_exactly_equal(self, variance_method: str) -> None:
        """
        Errors of 2**-100 against 0, after a period in which both errors are 2**500.

        The losses of the first period are equal: the differential is 0 there and
        2**-200 in the 31 others. Errors 2**600 times smaller than the largest must not
        vanish from the test, which is that of 0 followed by 31 ones: a statistic of
        exactly 31 at h = 1.
        """
        e1, e2 = np.full(32, 2.0**-100), np.zeros(32)
        e1[0] = e2[0] = 2.0**500
        zero_then_ones = np.r_[0.0, np.ones(31)]

        result = dm_test(e1, e2, variance_method=variance_method)

        reference = dm_test(zero_then_ones, np.zeros(32), variance_method=variance_method)
        assert (result.statistic, result.pvalue) == (reference.statistic, reference.pvalue)
        assert result.mean_loss_diff == 31 / 32 * 2.0**-200
        assert exact_statistic([0] + [1] * 31, 1) == pytest.approx(31.0, rel=1e-12)
        if variance_method == "hac":
            assert result.statistic == pytest.approx(31.0, rel=1e-12)

    def test_a_sum_that_one_unit_in_the_last_place_moves_past_zero(self) -> None:
        """
        Values of 2**58 and -2**58 five periods apart in a series of 10s, at h = 31.

        The exact sum with unit weights is 2. Moving 2**58 by one unit in its last place
        (64) makes it -6: the sum is within the precision of the data, and the Bartlett
        weights are used.
        """
        d = np.full(32, 10.0)
        d[[0, 1, 3, 6, 31]] = [11, 2.0**58, 30, -(2.0**58), 9]
        e1, e2 = errors_with_absolute_loss_differential(d.tolist())
        moved = d.tolist()
        moved[1] += 64

        with (
            pytest.warns(UserWarning, match="needs 30 autocovariances"),
            pytest.warns(UserWarning, match="too close to zero to be told from it"),
        ):
            result = dm_test(e1, e2, h=31, loss="absolute")

        assert 32 * exact_long_run(d.tolist(), 31) == 2
        assert 32 * exact_long_run(moved, 31) == -6
        expected = exact_statistic(d.tolist(), 31, weights="bartlett")
        assert result.statistic == pytest.approx(expected, rel=1e-9)
        assert result.mean_loss_diff == 10.0

    def test_a_mean_loss_among_the_subnormal_floats(self) -> None:
        """
        Squares of 1.75 * 2**-538 against 0: 0.77 times the smallest subnormal float.

        The mean loss differential rounds to that float, 2**-1074. The losses do not
        vary, so there is no statistic.
        """
        with pytest.warns(UserWarning, match="variance is non-positive"):
            result = dm_test(np.full(31, 1.75 * 2.0**-538), np.zeros(31))

        assert float(Fraction(1.75 * 2.0**-538) ** 2) == 2.0**-1074
        assert result.mean_loss_diff == 2.0**-1074

    def test_a_sum_far_from_the_threshold_needs_no_exact_arithmetic(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """1 plus noise of 1e-4, 10,000 values, at h = 365: the float sums decide."""

        def refuse(d: np.ndarray, h: int) -> tuple[Fraction, Fraction]:
            raise AssertionError("the sums were computed in exact arithmetic")

        monkeypatch.setattr(statistical_tests, "_exact_long_run_sums", refuse)
        d = 1 + 1e-4 * np.random.default_rng(123).standard_normal(10_000)

        result = dm_test(d, np.zeros_like(d), h=365, loss="absolute")

        assert math.isfinite(result.statistic)


class TestLossesThatDifferInTheirLastDigits:
    """
    Two error series that differ by about one unit in their last place.

    The differential is then of the order of the precision of the losses, and the data
    do not determine any variation of it: no statistic, a p-value of 1 and a warning.
    """

    @pytest.mark.parametrize("variance_method", ["hac", "self_normalized"])
    @pytest.mark.parametrize("h", [1, 3])
    def test_no_statistic_and_a_pvalue_of_one(self, h: int, variance_method: str) -> None:
        rng = np.random.default_rng(20261222)
        e2 = rng.standard_normal(60)
        e1 = e2 * (1 + 2.0**-52 * rng.integers(-2, 3, 60))

        with pytest.warns(UserWarning, match="variance is (non-positive|zero)"):
            result = dm_test(e1, e2, h=h, variance_method=variance_method)

        assert np.any(e1 != e2)
        assert math.isnan(result.statistic)
        assert result.pvalue == 1.0


class TestAConstantDifferentialThatIsNotZero:
    """
    One model is worse by the same amount in every period: there is no variance.

    0.1 is not a binary fraction, so the mean of thirty of them is not 0.1 exactly.
    Through 2.5.0 the difference passed for variation: a statistic of 1.9e16 at h = 1.
    """

    @pytest.mark.parametrize("variance_method", ["hac", "self_normalized"])
    @pytest.mark.parametrize("loss", ["absolute", "squared"])
    @pytest.mark.parametrize("h", [1, 3])
    def test_no_statistic_and_a_pvalue_of_one(
        self, h: int, loss: str, variance_method: str
    ) -> None:
        with pytest.warns(UserWarning, match="variance is (non-positive|zero)") as caught:
            result = dm_test(
                np.full(30, 0.1), np.zeros(30), h=h, loss=loss, variance_method=variance_method
            )

        assert len(caught) == 1
        assert math.isnan(result.statistic)
        assert result.pvalue == 1.0
        assert result.mean_loss_diff == pytest.approx(0.1 if loss == "absolute" else 0.01)


class TestTheUnitOfTheErrors:
    """The statistic is a ratio: it cannot depend on the unit the errors are in."""

    @pytest.mark.parametrize("exponent", [-500, -200, 200, 500])
    @pytest.mark.parametrize("h", [1, 3])
    def test_a_power_of_two_changes_no_bit_with_absolute_loss(self, h: int, exponent: int) -> None:
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)
        scale = 2.0**exponent

        result = dm_test(scale * e1, scale * e2, h=h, loss="absolute")

        reference = dm_test(e1, e2, h=h, loss="absolute")
        assert result.statistic == reference.statistic
        assert result.pvalue == reference.pvalue
        assert result.mean_loss_diff == scale * reference.mean_loss_diff

    @pytest.mark.parametrize("exponent", [-250, -100, 100, 250])
    @pytest.mark.parametrize("variance_method", ["hac", "self_normalized"])
    def test_nor_with_squared_loss(self, variance_method: str, exponent: int) -> None:
        rng = np.random.default_rng(20261222)
        e1, e2 = rng.standard_normal(60), 1.2 * rng.standard_normal(60)
        scale = 2.0**exponent

        result = dm_test(scale * e1, scale * e2, h=2, variance_method=variance_method)

        reference = dm_test(e1, e2, h=2, variance_method=variance_method)
        assert result.statistic == reference.statistic
        assert result.pvalue == reference.pvalue

    @pytest.mark.parametrize("scale", [1e-81, 1e77])
    def test_units_where_the_products_of_2_5_0_overflowed_or_vanished(self, scale: float) -> None:
        """Release 2.5.0 returned nan for both, with a p-value of nan or of 1.0."""
        e1, e2 = np.tile([1.0, 2.0], 15), np.ones(30)

        with pytest.warns(UserWarning, match="Bartlett weights are used instead"):
            result = dm_test(scale * e1, scale * e2, h=2)
        with pytest.warns(UserWarning, match="Bartlett weights are used instead"):
            reference = dm_test(e1, e2, h=2)

        assert result.statistic == pytest.approx(reference.statistic, rel=1e-12)

    def test_errors_whose_squares_overflow_raise(self) -> None:
        rng = np.random.default_rng(20261222)

        with pytest.raises(ValueError, match="loss differential is not finite"):
            dm_test(1e200 * rng.standard_normal(40), rng.standard_normal(40))

    def test_infinite_errors_raise(self) -> None:
        rng = np.random.default_rng(20261222)
        errors = rng.standard_normal(40)
        errors[5] = np.inf

        with pytest.raises(ValueError, match="errors_1 must be finite"):
            dm_test(errors, rng.standard_normal(40), loss="absolute")

    def test_squares_that_would_vanish_do_not_change_the_result(self) -> None:
        """
        Squared errors of 1 against 0, 0, 0, 2: the differential 1, 1, 1, -3 has mean 0.

        In the unit 2**-538 the squares of the first series are below the smallest float.
        Taken in that unit they were zero, the mean was not, and the p-value was 0.003.
        """
        e1, e2 = np.ones(32), np.tile([0.0, 0.0, 0.0, 2.0], 8)

        result = dm_test(2.0**-538 * e1, 2.0**-538 * e2)

        assert (result.statistic, result.pvalue) == (0.0, 1.0)
        assert dm_test(e1, e2).pvalue == 1.0

    def test_a_differential_far_smaller_than_the_errors(self) -> None:
        """
        Errors of 1 in both series at even periods, of whole numbers times 2**-660 at odd ones.

        The differential is 0, or a whole number times 2**-660, and its products with
        itself are below the smallest float. Divided by its own size first, it gives the
        statistic of the whole numbers: 3.955210, computed once with the exact sums above.
        Release 2.5.0 returned a statistic of nan, with a warning that the variance was zero.
        """
        whole_1 = [3, 0, 5, 1, 4, 2, 5, 0, 1, 3, 4, 4, 2, 0, 5, 3, 1, 2, 5, 4]
        whole_2 = [1, 2, 0, 1, 1, 3, 2, 0, 0, 1, 2, 5, 0, 1, 3, 0, 1, 0, 2, 1]
        e1, e2 = np.ones(40), np.ones(40)
        e1[1::2] = np.array(whole_1) * 2.0**-660
        e2[1::2] = np.array(whole_2) * 2.0**-660
        differential = [0] * 40
        differential[1::2] = [a - b for a, b in zip(whole_1, whole_2)]

        result = dm_test(e1, e2, h=2, loss="absolute")

        assert exact_long_run(differential, 2) > 0
        assert exact_statistic(differential, 2) == pytest.approx(3.955210, abs=5e-7)
        assert result.statistic == pytest.approx(exact_statistic(differential, 2), rel=1e-12)
        assert result.mean_loss_diff == sum(differential) / 40 * 2.0**-660

    def test_a_mean_loss_near_the_largest_float_is_returned(self) -> None:
        """Squares of 1e154 and 0 in turn: the mean is 5e307, and their sum is not a float."""
        e1, e2 = np.tile([1e154, 0.0], 15), np.zeros(30)

        with np.errstate(all="raise"):
            result = dm_test(e1, e2)

        assert result.mean_loss_diff == pytest.approx(5e307, rel=1e-12)
        assert result.statistic == pytest.approx(dm_test(np.tile([1.0, 0.0], 15), e2).statistic)

    def test_the_same_errors_with_absolute_loss_do_not(self) -> None:
        rng = np.random.default_rng(20261222)
        e1, e2 = rng.standard_normal(40), rng.standard_normal(40)

        result = dm_test(1e200 * e1, 1e200 * e2, loss="absolute")

        assert result.statistic == pytest.approx(
            dm_test(e1, e2, loss="absolute").statistic, rel=1e-12
        )


class TestTheHorizonIsAWholeNumber:
    @pytest.mark.parametrize("variance_method", ["hac", "self_normalized"])
    @pytest.mark.parametrize("h", [float("nan"), 2.5, float("inf")])
    def test_a_fraction_or_a_non_number_raises(self, h: float, variance_method: str) -> None:
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        with pytest.raises(ValueError, match="Horizon h must be a whole number"):
            dm_test(e1, e2, h=h, loss="absolute", variance_method=variance_method)

    @pytest.mark.parametrize("h", ["2", None, [2], True, np.bool_(True), np.timedelta64(3)])
    def test_what_is_not_a_number_raises_a_type_error(self, h: object) -> None:
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        with pytest.raises(TypeError, match="Horizon h must be a whole number"):
            dm_test(e1, e2, h=h, loss="absolute")  # type: ignore[arg-type]

    @pytest.mark.parametrize("h", [Fraction(2**61 + 1, 2**60), np.longdouble("3.5")])
    def test_wholeness_is_decided_in_the_type_of_the_value(self, h: object) -> None:
        """As a float the fraction is 2.0: it must be refused before any conversion."""
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        with pytest.raises(ValueError, match="Horizon h must be a whole number"):
            dm_test(e1, e2, h=h, loss="absolute")  # type: ignore[arg-type]

    def test_an_infinite_horizon_raises_under_strict_floating_point_errors(self) -> None:
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        with np.errstate(invalid="raise"), pytest.raises(ValueError, match="whole number"):
            dm_test(e1, e2, h=np.float64("inf"), loss="absolute")  # type: ignore[arg-type]

    @pytest.mark.parametrize("h", [3.0, np.int8(3), np.float32(3.0), Fraction(6, 2)])
    def test_a_whole_number_of_another_type_is_that_horizon(self, h: object) -> None:
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        result = dm_test(e1, e2, h=h, loss="absolute")  # type: ignore[arg-type]

        assert result.statistic == dm_test(e1, e2, h=3, loss="absolute").statistic
        assert result.h == 3
        assert type(result.h) is int

    def test_a_narrow_integer_type_does_not_overflow(self) -> None:
        """Through 2.5.0 this raised OverflowError: n + 1 does not fit in an int8."""
        rng = np.random.default_rng(20261222)
        e1, e2 = rng.standard_normal(300), rng.standard_normal(300)

        with pytest.warns(UserWarning) as caught:
            result = dm_test(e1, e2, h=np.int8(100))

        assert any("needs 99 autocovariances" in str(w.message) for w in caught)
        assert math.isfinite(result.statistic)


class TestTheHorizonAgainstTheSampleSize:
    @pytest.mark.parametrize("h", [36, 37, 100])
    def test_a_horizon_of_the_sample_size_or_more_raises(self, h: int) -> None:
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        with pytest.raises(ValueError, match=f"below the number of observations. Got h={h}"):
            dm_test(e1, e2, h=h, loss="absolute")

    def test_a_long_horizon_warns_that_the_variance_is_unreliable(self) -> None:
        """h - 1 = 10 autocovariances from 36 observations: more than a quarter."""
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        with pytest.warns(UserWarning, match="needs 10 autocovariances, more than n/4"):
            dm_test(e1, e2, h=11, loss="absolute")

    def test_the_warning_prints_a_quarter_of_the_sample_as_it_is(self) -> None:
        """30 / 4 is 7.5. It was printed as 8, next to "8 autocovariances, more than"."""
        rng = np.random.default_rng(20261222)

        with pytest.warns(UserWarning, match=r"needs 8 autocovariances, more than n/4 \(7\.5\)"):
            dm_test(rng.standard_normal(30), rng.standard_normal(30), h=9)

    def test_the_self_normalized_variance_has_no_lags_to_warn_about(self) -> None:
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            dm_test(e1, e2, h=11, loss="absolute", variance_method="self_normalized")

    def test_the_largest_horizon_without_that_warning(self) -> None:
        """h - 1 = 9 = 36 / 4 is not more than a quarter."""
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            result = dm_test(e1, e2, h=10, loss="absolute")

        assert result.statistic == pytest.approx(exact_statistic(PERSISTENT, 10), rel=1e-12)
