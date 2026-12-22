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

from temporalcv.statistical_tests import dm_test


def exact_statistic(d: list[int], h: int, weights: str = "unit") -> float:
    """Return the statistic for the integer loss differential ``d``, from exact sums."""
    n = len(d)
    mean = Fraction(sum(d), n)
    centred = [Fraction(x) - mean for x in d]
    gamma = [sum(centred[t] * centred[t - j] for t in range(j, n)) / n for j in range(h)]
    weight = [Fraction(1) if weights == "unit" else 1 - Fraction(j, h) for j in range(h)]
    long_run = gamma[0] + 2 * sum(weight[j] * gamma[j] for j in range(1, h))
    factor = (n + 1 - 2 * h + Fraction(h * (h - 1), n)) / n
    return float(mean) / math.sqrt(long_run / n) * math.sqrt(factor)


def errors_with_absolute_loss_differential(d: list[int]) -> tuple[np.ndarray, np.ndarray]:
    """Return two error series whose absolute losses differ by exactly ``d``."""
    values = np.array(d, dtype=float)
    return np.maximum(values, 0.0), np.maximum(-values, 0.0)


# 36 integers in a cycle of about nine periods, with a mean of 19/18. The sum of the
# autocovariances with unit weights is positive to lag 4 and negative from lag 5 to 8.
PERSISTENT = [3, 4, 2, 1, -1, -2, 0, 2, 5, 4, 3, 1, 0, -2, -3, -1, 1, 2, 4, 3, 1, 0, -1, -2, 0, 1, 3, 5, 4, 2, 0, -1, -2, -1, 1, 2]  # fmt: skip
# 32 integers that change sign every period, with a mean of 1/4
ALTERNATING = [3, -2] * 8 + [2, -2] * 8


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

    def test_the_largest_horizon_without_that_warning(self) -> None:
        """h - 1 = 9 = 36 / 4 is not more than a quarter."""
        e1, e2 = errors_with_absolute_loss_differential(PERSISTENT)

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            result = dm_test(e1, e2, h=10, loss="absolute")

        assert result.statistic == pytest.approx(exact_statistic(PERSISTENT, 10), rel=1e-12)
