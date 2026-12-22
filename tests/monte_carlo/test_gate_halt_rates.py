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

from temporalcv.gates import GateStatus, gate_residual_diagnostics


def ar_path(
    coefficients: tuple[float, ...], n: int, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """An AR(p) path of ``n`` values after a burn-in of 300, and its innovations."""
    shocks = rng.standard_normal(n + 300)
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
