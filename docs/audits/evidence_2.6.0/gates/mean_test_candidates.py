"""Size of six tests of a zero mean on autocorrelated residuals: needs the source of 2.6.0.

Usage: ``python mean_test_candidates.py [series per cell] > mean_test_candidates.out``

Question: which test of the mean should gate_residual_diagnostics use? Issue 132 proposed
a Newey-West standard error. The candidates are compared at the 5% level on zero-mean
AR(1) series (coefficients 0, 0.3, 0.6, 0.9; 50, 200 and 1,000 rows):

- ``iid``: the one-sample t test, which the gate used through 2.5.0.
- ``nw``: ``newey_west_se`` with its default bandwidth, normal critical value.
- ``nw_prewhitened``: ``newey_west_se(prewhiten=True)``, normal critical value.
- ``self_normalized``: ``compute_self_normalized_variance`` with the two-sided 5%
  critical value that ``dm_test`` uses.
- ``ar_intercept``: the t test of the intercept of an autoregression, read from the
  gate's result whether or not the gate found it conclusive.
- ``gate``: what the gate of 2.6.0 does with it. The test of the mean rejects only when
  it is conclusive: a unit root is rejected and the fitted lags leave nothing out.
"""

from __future__ import annotations

import sys

import numpy as np
from designs import header, run_cells, series, standard_error_line
from scipy import stats

from temporalcv.gates import gate_residual_diagnostics
from temporalcv.hac import newey_west_se
from temporalcv.statistical_tests import _SN_CRITICAL_VALUES, compute_self_normalized_variance

SEED = 20261223
NAMES = ("iid", "nw", "nw_prewhitened", "self_normalized", "ar_intercept", "gate")
CELLS = [(n, phi) for n in (50, 200, 1000) for phi in (0.0, 0.3, 0.6, 0.9)]


def measure(cell: tuple, rng: np.random.Generator) -> list[bool]:
    """Whether each candidate rejects a zero mean at the 5% level, in the order of NAMES."""
    n, phi = cell
    x = series(("ar", (phi,), "normal"), n, rng)[0]
    mean = float(np.mean(x))
    z = 1.959963984540054
    statistic = np.sqrt(n) * mean / np.sqrt(compute_self_normalized_variance(x))
    gate = gate_residual_diagnostics(x).details
    if "autoregression" not in gate["tests"]["mean_zero"].get("method", ""):
        raise RuntimeError("the installed source does not test the mean by an autoregression")
    return [
        bool(stats.ttest_1samp(x, 0).pvalue < 0.05),
        bool(abs(mean / newey_west_se(x).se) > z),
        bool(abs(mean / newey_west_se(x, prewhiten=True).se) > z),
        bool(abs(statistic) > _SN_CRITICAL_VALUES[("two-sided", 0.05)]),
        bool(gate["tests"]["mean_zero"]["p_value"] < 0.05),
        "mean_zero" in gate["failing_tests"],
    ]


def main(series_per_cell: int) -> None:
    """Print one line per cell."""
    header(series_per_cell)
    print("level 0.05")
    rates = run_cells(measure, CELLS, series_per_cell, SEED)
    print("rows  coefficient  " + "  ".join(f"{name:>15s}" for name in NAMES))
    for (n, phi), row in zip(CELLS, rates):
        print(f"{n:<5d} {phi:<11.1f}  " + "  ".join(f"{rate:15.4f}" for rate in row))
    print(standard_error_line(series_per_cell))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10_000)
