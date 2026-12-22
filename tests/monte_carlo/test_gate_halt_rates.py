"""
Monte Carlo rates of the gates on forecasts that are correct.

Tier 2: statistical calibration tests.

A gate that HALTs a correct forecast is wrong in the direction that costs trust. Each
class states a design, the rate measured with a large simulation
(``docs/audits/evidence_2.6.0/gates/``), and the rate of release 2.5.0 on the same design.
Bands are four standard errors wide, and every series has its own fixed seed.
"""

from __future__ import annotations

import warnings

import numpy as np
import pytest

from temporalcv.gates import GateStatus, gate_residual_diagnostics, gate_theoretical_bounds


def ar_path(
    coefficients: tuple[float, ...], n: int, rng: np.random.Generator, laplace: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """An AR(p) path of ``n`` values after a burn-in of 300, and its innovations (variance 1)."""
    size = n + 300
    shocks = rng.laplace(0.0, 1.0 / np.sqrt(2.0), size) if laplace else rng.standard_normal(size)
    path = np.zeros(n + 300)
    for t in range(len(coefficients), n + 300):
        path[t] = sum(c * path[t - lag - 1] for lag, c in enumerate(coefficients)) + shocks[t]
    return path[300:], shocks[300:]


def standard_error(rate: float, series: int) -> float:
    """Standard error of an observed rate when the true rate is ``rate``."""
    return float(np.sqrt(rate * (1.0 - rate) / series))


@pytest.mark.slow
@pytest.mark.monte_carlo
class TestResidualDiagnosticsOnZeroMeanResiduals:
    """
    ``gate_residual_diagnostics`` with its defaults on AR(1) residuals whose mean is zero.

    200 rows; only the test of the mean can HALT. Measured over 20,000 series per
    coefficient: 5.5% at 0, 6.0% at 0.6 and 7.2% at 0.9. Release 2.5.0, whose test assumed
    independent residuals: 4.9%, 32.5% and 65.7%.
    """

    SERIES = 1000
    ROWS = 200

    def halt_rate(self, coefficient: float, shift: float = 0.0) -> float:
        halts = 0
        for seed in range(self.SERIES):
            rng = np.random.default_rng([132, int(round(coefficient * 100)), seed])
            residuals, _ = ar_path((coefficient,), self.ROWS, rng)
            halts += gate_residual_diagnostics(residuals + shift).status == GateStatus.HALT
        return halts / self.SERIES

    @pytest.mark.parametrize("coefficient", [0.0, 0.6])
    def test_halt_rate_is_the_level(self, coefficient: float) -> None:
        """Inside 0.05 plus or minus four standard errors (0.022 to 0.078)."""
        rate = self.halt_rate(coefficient)

        assert abs(rate - 0.05) <= 4 * standard_error(0.05, self.SERIES), rate

    def test_halt_rate_near_a_unit_root_is_at_most_twice_the_level(self) -> None:
        """At coefficient 0.9 the test is oversized (7.2%); 2.5.0 HALTed 65.7%."""
        rate = self.halt_rate(0.9)

        assert rate <= 0.10, rate

    @pytest.mark.parametrize("coefficient", [0.0, 0.6, 0.9])
    def test_a_mean_three_standard_errors_from_zero_is_found(self, coefficient: float) -> None:
        """Power is 84%, 81% and 72% over 20,000 series; the normal limit gives 85%."""
        shift = 3.0 / ((1.0 - coefficient) * np.sqrt(self.ROWS))

        rate = self.halt_rate(coefficient, shift)

        assert rate >= 0.60, rate

    def test_white_noise_is_flagged_by_one_of_three_tests_at_most_15_percent(self) -> None:
        """Three tests at 5% each: WARN or HALT in 14.3% of 20,000 series (bound 3 x 5%)."""
        flagged = 0
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for seed in range(self.SERIES):
                noise = np.random.default_rng([132, 7, seed]).standard_normal(self.ROWS)
                flagged += gate_residual_diagnostics(noise).status != GateStatus.PASS
        rate = flagged / self.SERIES

        assert rate <= 0.15 + 4 * standard_error(0.15, self.SERIES), rate
        assert rate >= 0.05, rate


@pytest.mark.slow
@pytest.mark.monte_carlo
class TestTheoreticalBoundsOnTheOracle:
    """
    ``gate_theoretical_bounds`` on the forecast whose errors are the true innovations.

    The first rows of a series are ``y_train``; the oracle's MAE is the mean absolute
    innovation of the rest. Measured over 20,000 series per case
    (``theoretical_bounds_oracle.py``), HALT rates of release 2.5.0 and now:

    - Gaussian AR(1), 100 + 100 rows: 13.3 to 14.2%, now 0.2%
    - Laplace AR(1), 500 + 500 rows: 56.8 to 58.1%, now under 0.1%
    - AR(2) with coefficients 1.2 and -0.5, 500 + 500 rows: 76.2%, now 0.0%
    - Gaussian AR(1), 1,000 + 50 rows: 17.1%, now 0.4%
    """

    SERIES = 600

    def rates(
        self,
        coefficients: tuple[float, ...],
        n_train: int,
        n_test: int,
        *,
        laplace: bool = False,
        error_scale: float = 1.0,
        pass_n_test: bool = True,
        tolerance: float = 1.1,
    ) -> dict[GateStatus, float]:
        counts = dict.fromkeys(GateStatus, 0)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", FutureWarning)
            for seed in range(self.SERIES):
                rng = np.random.default_rng([128, n_train, n_test, seed])
                y, innovations = ar_path(coefficients, n_train + n_test, rng, laplace)
                mae = float(np.mean(np.abs(error_scale * innovations[n_train:])))
                keywords = {"n_test": n_test} if pass_n_test else {}
                counts[gate_theoretical_bounds(mae, y[:n_train], tolerance, **keywords).status] += 1
        return {status: count / self.SERIES for status, count in counts.items()}

    @pytest.mark.parametrize("coefficient", [0.0, 0.7, 0.95])
    def test_gaussian_oracle_at_200_rows_is_halted_in_fewer_than_5_percent(
        self, coefficient: float
    ) -> None:
        """The acceptance line of issue 128."""
        rates = self.rates((coefficient,), 100, 100)

        assert rates[GateStatus.HALT] < 0.05, rates

    def test_the_call_of_2_5_0_is_under_5_percent_too(self) -> None:
        """Without ``n_test`` the margin is narrower: 0.8% of 20,000 series (2.5.0: 14.2%)."""
        rates = self.rates((0.7,), 100, 100, pass_n_test=False)

        assert rates[GateStatus.HALT] < 0.05, rates

    def test_with_a_tolerance_of_one_the_rate_is_at_most_alpha(self) -> None:
        """
        ``tolerance=1`` leaves the sampling margin alone, at the level ``alpha`` = 0.05.

        Measured: 2.7 to 3.3% at this size. Below the level, because the residuals of a
        fitted autoregression are a little smaller than the errors of a forecast; above
        1%, so the margin has not switched the gate off.
        """
        rates = self.rates((0.7,), 100, 100, tolerance=1.0)
        not_pass = 1.0 - rates[GateStatus.PASS]

        assert not_pass <= 0.05 + 4 * standard_error(0.05, self.SERIES), rates
        assert not_pass >= 0.01, rates

    def test_laplace_oracle(self) -> None:
        rates = self.rates((0.7,), 500, 500, laplace=True)

        assert rates[GateStatus.HALT] < 0.05, rates

    def test_oracle_of_a_series_with_two_lags(self) -> None:
        rates = self.rates((1.2, -0.5), 500, 500)

        assert rates[GateStatus.HALT] < 0.05, rates
        assert rates[GateStatus.WARN] < 0.05, rates

    def test_oracle_with_a_short_test_period(self) -> None:
        rates = self.rates((0.7,), 1000, 50)

        assert rates[GateStatus.HALT] < 0.05, rates

    @pytest.mark.parametrize("coefficients", [(0.7,), (1.2, -0.5)])
    def test_a_forecast_with_half_its_weight_on_the_outcome_is_halted(
        self, coefficients: tuple[float, ...]
    ) -> None:
        """Errors half the innovations: HALT in 99.6 to 99.8% of 20,000 series (2.5.0: 100%)."""
        rates = self.rates(coefficients, 100, 100, error_scale=0.5)

        assert rates[GateStatus.HALT] >= 0.98, rates
        assert rates[GateStatus.PASS] <= 0.01, rates
