"""gate_residual_diagnostics on zero-mean AR(1) residuals: run once per installed release.

Usage: ``python residual_mean_test.py [series per cell] > residual_mean_test_<release>.out``

Question (issue 132; audit of 2026-12-08, C05 CVG-10): with the default flags, how often
does the gate HALT residuals whose mean is zero but which are autocorrelated?

Design: residuals are an AR(1) with coefficient 0, 0.3, 0.6 or 0.9 and mean zero; 50, 200
or 500 rows; 20,000 series per cell by default. The gate is called with its defaults, so
the level of each test is 0.05. Three rates per cell:

- HALT: the gate's status is HALT (with the defaults only the test of the mean can do that).
- not PASS: the status is WARN or HALT (any of the three tests rejects).
- power: HALT when a constant is added that is 3 standard errors of the sample mean,
  ``3 / ((1 - phi) * sqrt(n))``. A test of the right size has power near 0.85 there.
"""

from __future__ import annotations

import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from designs import ar_path

import temporalcv
from temporalcv.gates import GateStatus, gate_residual_diagnostics

SEED = 20261222
COEFFICIENTS = (0.0, 0.3, 0.6, 0.9)
ROWS = (50, 200, 500)


def one_cell(job: tuple[int, float, int, int]) -> tuple[float, float, float]:
    """Return the HALT rate, the not-PASS rate and the power of one cell."""
    cell, phi, n, series = job
    halts = not_pass = detected = 0
    shift = 3.0 / ((1.0 - phi) * np.sqrt(n))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for replicate in range(series):
            residuals, _ = ar_path((phi,), n, np.random.default_rng([SEED, cell, replicate]))
            status = gate_residual_diagnostics(residuals).status
            halts += status == GateStatus.HALT
            not_pass += status != GateStatus.PASS
            detected += gate_residual_diagnostics(residuals + shift).status == GateStatus.HALT
    return halts / series, not_pass / series, detected / series


def main(series: int) -> None:
    """Print one line per cell."""
    print(f"temporalcv {temporalcv.__version__}; {series} series per cell; level 0.05")
    print("rows  coefficient   HALT    not PASS   power at 3 s.e.")
    jobs = [
        (cell, phi, n, series)
        for cell, (n, phi) in enumerate((n, phi) for n in ROWS for phi in COEFFICIENTS)
    ]
    with ProcessPoolExecutor() as pool:
        for (_, phi, n, _), (halt, flagged, power) in zip(jobs, pool.map(one_cell, jobs)):
            print(f"{n:<5d} {phi:<12.1f} {halt:.4f}  {flagged:.4f}     {power:.4f}")
    print(f"standard error of a rate of 0.05: {np.sqrt(0.05 * 0.95 / series):.4f}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20_000)
