"""gate_residual_diagnostics on residuals whose mean is zero: run once per installed release.

Usage: ``python residual_mean_test.py [series per cell] > residual_mean_test_${release}.out``

Question (issue 132; audit of 2026-12-08, C05 CVG-10; review of PR 173): with the
default flags, how often does the gate HALT residuals that have no bias?

Design. The gate is called with its defaults unless the label says otherwise, so the
level of each test is 0.05; 20,000 series per cell by default.

- AR(1) residuals with coefficient 0, 0.3, 0.6 or 0.9 and mean zero; 50, 200 or 500 rows.
- Residuals without a fixed mean: a random walk, and a centred line plus noise.
- A season: ``x[t] = c * x[t - s] + e[t]`` with ``s`` of 12 or 7, with the default
  ``max_lag=10`` and with ``max_lag=12``.
- The errors of a three-step forecast (sums of three shocks).
- Skewed noise (exponential less 1), noise whose variance clusters (a switching
  standard deviation; GARCH(1,1)), and noise about -1 in the first half of the rows
  and +1 in the second.
- A change of units: an AR(1) with coefficient 0.8 and mean 0.5, 300 rows, as it is and
  multiplied by 1e8 and by 1e-15.

Columns:

- HALT: the gate's status is HALT (with the defaults only the test of the mean can).
- not PASS: the status is WARN or HALT.
- inconclusive: the gate reports that the test of the mean could not conclude (a source
  without that report prints a dash).
- power: HALT when a constant of 3 standard errors of the sample mean is added. The
  standard error is the exact one of an AR(1) of this length,
  ``sqrt(g / n * (1 + 2 * sum((1 - k / n) * phi**k)))`` with ``g = 1 / (1 - phi**2)``,
  not its limit ``1 / ((1 - phi) * sqrt(n))``, which is 13% too large at 50 rows and
  coefficient 0.9. A test of the right size has power near 0.85 there.
- differs: the status is not the one of the same series in its original units.
"""

from __future__ import annotations

import sys

import numpy as np
from designs import header, run_cells, series, shown, standard_error_line

from temporalcv.gates import GateStatus, gate_residual_diagnostics

SEED = 20261222
COEFFICIENTS = (0.0, 0.3, 0.6, 0.9)
ROWS = (50, 200, 500)
NAN = float("nan")
UNITS = ("ar", (0.8,), "normal")

# (label, design, rows, keywords of the call, AR(1) coefficient for the power or None,
#  constant added, factor)
CELLS = [
    (f"AR(1) {phi:<4}", ("ar", (phi,), "normal"), n, {}, phi, 0.0, 1.0)
    for n in ROWS
    for phi in COEFFICIENTS
] + [
    ("random walk", ("walk",), 200, {}, None, 0.0, 1.0),
    ("random walk", ("walk",), 500, {}, None, 0.0, 1.0),
    ("centred line (slope 0.05) + noise", ("trend", 0.05), 200, {}, None, 0.0, 1.0),
    ("season 12, 0.8", ("season", 0.8, 12), 240, {}, None, 0.0, 1.0),
    ("season 12, 0.8, max_lag=12", ("season", 0.8, 12), 240, {"max_lag": 12}, None, 0.0, 1.0),
    ("season 12, 0.8, max_lag=12", ("season", 0.8, 12), 480, {"max_lag": 12}, None, 0.0, 1.0),
    ("season 7, 0.9", ("season", 0.9, 7), 50, {}, None, 0.0, 1.0),
    ("season 7, 0.9", ("season", 0.9, 7), 200, {}, None, 0.0, 1.0),
    ("three-step forecast errors", ("moving_sum", 3), 200, {}, None, 0.0, 1.0),
    ("exponential noise", ("ar", (0.0,), "exponential"), 50, {}, None, 0.0, 1.0),
    ("exponential noise", ("ar", (0.0,), "exponential"), 200, {}, None, 0.0, 1.0),
    ("switching variance", ("switching",), 200, {}, None, 0.0, 1.0),
    ("GARCH(1,1)", ("garch", 0.0), 200, {}, None, 0.0, 1.0),
    ("-1 then +1 (two halves)", ("halves", 2.0), 200, {}, None, 0.0, 1.0),
    ("AR(1) 0.8 + 0.5", UNITS, 300, {}, None, 0.5, 1.0),
    ("AR(1) 0.8 + 0.5, times 1e8", UNITS, 300, {}, None, 0.5, 1e8),
    ("AR(1) 0.8 + 0.5, times 1e-15", UNITS, 300, {}, None, 0.5, 1e-15),
]


def mean_standard_error(phi: float, n: int) -> float:
    """Return the standard deviation of the mean of ``n`` values of a unit-noise AR(1).

    Example: ``mean_standard_error(0.0, 100)`` is 0.1.
    """
    k = np.arange(1, n)
    weights = 1.0 + 2.0 * float(np.sum((1.0 - k / n) * phi**k))
    return float(np.sqrt(weights / ((1.0 - phi**2) * n)))


def measure(cell: tuple, rng: np.random.Generator) -> list[float]:
    """Return HALT, not PASS, inconclusive, power and differs for one replicate."""
    _, design, n, keywords, phi, constant, factor = cell
    residuals = series(design, n, rng)[0] + constant
    result = gate_residual_diagnostics(residuals * factor, **keywords)
    inconclusive = NAN
    if "inconclusive_tests" in result.details:
        inconclusive = "mean_zero" in result.details["inconclusive_tests"]
    power = differs = NAN
    if phi is not None:
        shifted = residuals + 3.0 * mean_standard_error(phi, n)
        power = gate_residual_diagnostics(shifted).status == GateStatus.HALT
    if factor != 1.0:
        differs = gate_residual_diagnostics(residuals, **keywords).status != result.status
    return [
        result.status == GateStatus.HALT,
        result.status != GateStatus.PASS,
        inconclusive,
        power,
        differs,
    ]


def main(series_per_cell: int) -> None:
    """Print one line per cell."""
    probe = gate_residual_diagnostics(np.random.default_rng(0).standard_normal(100))
    header(series_per_cell, inconclusive_tests="inconclusive_tests" in probe.details)
    print("test of the mean:", probe.details["tests"]["mean_zero"].get("method", "not named"))
    print("level 0.05")
    rates = run_cells(measure, CELLS, series_per_cell, SEED)
    print(f"{'residuals':34s} rows  HALT     not PASS   inconclusive   power    differs")
    for cell, row in zip(CELLS, rates):
        halt, flagged, inconclusive, power, differs = (shown(rate) for rate in row)
        print(
            f"{cell[0]:34s} {cell[2]:<5d} {halt}  {flagged}    {inconclusive}        "
            f"{power}  {differs}"
        )
    print(standard_error_line(series_per_cell))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20_000)
