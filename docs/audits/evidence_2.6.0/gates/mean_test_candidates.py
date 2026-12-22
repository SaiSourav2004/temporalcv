"""Size of five tests of a zero mean on autocorrelated residuals (run on the branch).

Usage: ``python mean_test_candidates.py [series per cell] > mean_test_candidates.out``

Question: which test of the mean should gate_residual_diagnostics use? Issue 132 proposed
a Newey-West standard error. Five candidates are compared at the 5% level on zero-mean
AR(1) series (coefficients 0, 0.3, 0.6, 0.9; 50, 200 and 1,000 rows):

- ``iid``: the one-sample t test, which the gate used through 2.5.0.
- ``nw``: ``newey_west_se`` with its default bandwidth, normal critical value.
- ``nw_prewhitened``: ``newey_west_se(prewhiten=True)``, normal critical value.
- ``self_normalized``: ``compute_self_normalized_variance`` with the two-sided 5%
  critical value that ``dm_test`` uses.
- ``ar_intercept``: the test the gate uses from 2.6.0, read from the gate's result.
"""

from __future__ import annotations

import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from designs import ar_path
from scipy import stats

import temporalcv
from temporalcv.gates import gate_residual_diagnostics
from temporalcv.hac import newey_west_se
from temporalcv.statistical_tests import _SN_CRITICAL_VALUES, compute_self_normalized_variance

SEED = 20261223
NAMES = ("iid", "nw", "nw_prewhitened", "self_normalized", "ar_intercept")


def rejections(x: np.ndarray) -> list[bool]:
    """Whether each candidate rejects a zero mean at the 5% level, in the order of NAMES."""
    n, mean = len(x), float(np.mean(x))
    z = 1.959963984540054
    statistic = np.sqrt(n) * mean / np.sqrt(compute_self_normalized_variance(x))
    gate = gate_residual_diagnostics(x)
    return [
        bool(stats.ttest_1samp(x, 0).pvalue < 0.05),
        bool(abs(mean / newey_west_se(x).se) > z),
        bool(abs(mean / newey_west_se(x, prewhiten=True).se) > z),
        bool(abs(statistic) > _SN_CRITICAL_VALUES[("two-sided", 0.05)]),
        "mean_zero" in gate.details["failing_tests"],
    ]


def one_cell(job: tuple[int, float, int, int]) -> np.ndarray:
    """Return the rejection rate of each candidate in one cell."""
    cell, phi, n, series = job
    counts = np.zeros(len(NAMES))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for replicate in range(series):
            x, _ = ar_path((phi,), n, np.random.default_rng([SEED, cell, replicate]))
            counts += rejections(x)
    return counts / series


def main(series: int) -> None:
    """Print one line per cell."""
    print(f"temporalcv {temporalcv.__version__}; {series} series per cell; level 0.05")
    print("rows  coefficient  " + "  ".join(f"{name:>15s}" for name in NAMES))
    jobs = [
        (cell, phi, n, series)
        for cell, (n, phi) in enumerate(
            (n, phi) for n in (50, 200, 1000) for phi in (0.0, 0.3, 0.6, 0.9)
        )
    ]
    with ProcessPoolExecutor() as pool:
        for (_, phi, n, _), rates in zip(jobs, pool.map(one_cell, jobs)):
            print(f"{n:<5d} {phi:<11.1f}  " + "  ".join(f"{rate:15.4f}" for rate in rates))
    print(f"standard error of a rate of 0.05: {np.sqrt(0.05 * 0.95 / series):.4f}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10_000)
