"""gate_theoretical_bounds on forecasts that are correct: run once per installed release.

Usage: ``python theoretical_bounds_oracle.py [series per cell] > theoretical_bounds_oracle_${release}.out``

Question (issue 128; audit of 2026-12-08, C05 CVG-08 and experiment E7 of the cross-audit
synthesis; review of PR 173): how often does the gate HALT the best forecast of a series,
and does it still HALT a forecast that saw the outcome?

Design. The first rows are ``y_train``; ``model_mae`` is the mean absolute error of the
forecast over the test rows that follow. "oracle" is the best one-step forecast (its
errors are the innovations, less their median where they are skewed); "leak" is a
forecast with half its weight on the outcome, whose errors are half the oracle's.

- The grid of ``docs/audits/2026-12-08/evidence/gates/e7a_theoretical_bounds_oracle.py``:
  AR(1) with coefficient 0, 0.5, 0.7, 0.9 or 0.95 and innovations that are normal,
  Laplace or Student t(3), each scaled to variance 1; total length 200, 1,000 or 4,000,
  half of it training rows. Two AR(2) series, one series with an exogenous regressor,
  and a short test period (1,000 training rows, 50 test rows).
- A season: ``y[t] = 0.8 * y[t - s] + e[t]`` with ``s`` of 12 or 7, with the default
  ``max_lag=10`` and with ``max_lag=12``.
- A random walk and an AR(3).
- Skewed innovations (exponential less 1) and a series of independent zeros and ones
  (ones with probability 0.375), whose best forecast is 0.
- Volatility that clusters: noise with a switching standard deviation, forecast by 0,
  and an AR(1) with GARCH(1,1) innovations.
- A level shift of 3 in the middle of the training rows of an AR(1).
- One test row.
- A change of units: an AR(1) multiplied by 1e8 or 1e-12, or with 1e8 added.

Calls per replicate: the call of 2.5.0, ``gate(mae, y_train)``; and, where the installed
source has the keywords, ``gate(mae, y_train, n_test=...)`` (with ``max_lag`` where the
label says so) and the same with ``tolerance=1``, which leaves the sampling margin
alone: for the oracle the share that is not PASS should then be near ``alpha``, 0.05.
Every threshold of the second call is checked to be finite.

Columns: "old call" is HALT of the 2.5.0 call on the installed source, so it is the
rate of release 2.5.0 only in the output of release 2.5.0; in the output of the fixed
source it is the rate of the fixed gate when ``n_test`` is not passed. Then HALT, WARN
and SKIP with ``n_test``; not PASS with ``tolerance=1``; and, for the change of units,
the share of series whose status is not the one in the original units.
"""

from __future__ import annotations

import inspect
import sys

import numpy as np
from designs import header, run_cells, series, shown, standard_error_line

from temporalcv.gates import GateStatus, gate_theoretical_bounds

SEED = 20261224
NAN = float("nan")
PARAMETERS = inspect.signature(gate_theoretical_bounds).parameters
HAS_N_TEST, HAS_MAX_LAG = "n_test" in PARAMETERS, "max_lag" in PARAMETERS

AR2 = (1.2, -0.5)
SEASON_12, SEASON_7 = ("season", 0.8, 12), ("season", 0.8, 7)
BOTH = (("oracle", 1.0), ("leak", 0.5))


def cell(
    label: str,
    design: tuple,
    n_train: int,
    n_test: int,
    scale: float = 1.0,
    keywords: dict | None = None,
    units: tuple[float, float] = (1.0, 0.0),
) -> tuple:
    """Return one cell: ``units`` is the factor and the constant applied to the series."""
    return (label, design, n_train, n_test, scale, keywords or {}, units)


def cells() -> list[tuple]:
    """Every cell: the AR(1) grid and the other cases of the first version, then the new ones."""
    normal = lambda *coefficients: ("ar", coefficients, "normal")  # noqa: E731
    grid = [
        cell(f"oracle  AR(1) {phi:<4} {family}", ("ar", (phi,), family), n // 2, n // 2)
        for family in ("normal", "laplace", "t3")
        for n in (200, 1000, 4000)
        for phi in (0.0, 0.5, 0.7, 0.9, 0.95)
    ]
    first_version = [
        cell("oracle  AR(2) 0.5, 0.3", normal(0.5, 0.3), 500, 500),
        cell("oracle  AR(2) 1.2, -0.5", normal(*AR2), 500, 500),
        cell("oracle  AR(2) 1.2, -0.5", normal(*AR2), 100, 100),
        cell("oracle  y = 0.8 x + 0.6 e, model with x", ("exogenous",), 500, 500),
        cell("oracle  AR(1) 0.7", normal(0.7), 1000, 50),
        cell("leak    AR(1) 0.7", normal(0.7), 100, 100, 0.5),
        cell("leak    AR(1) 0.7", normal(0.7), 1000, 50, 0.5),
        cell("leak    AR(2) 1.2, -0.5", normal(*AR2), 100, 100, 0.5),
        cell("leak    AR(2) 1.2, -0.5", normal(*AR2), 500, 500, 0.5),
    ]
    season = [
        cell(f"{name:7s} season 12, 0.8{note}", SEASON_12, n_train, n_test, scale, keywords)
        for n_train, n_test in ((150, 100), (480, 480))
        for note, keywords in (("", {}), (", max_lag=12", {"max_lag": 12}))
        for name, scale in BOTH
    ] + [
        cell(f"{name:7s} season 7, 0.8", SEASON_7, n, n, scale)
        for n in (60, 100)
        for name, scale in BOTH
    ]
    others = [
        (("walk",), "random walk", 150, 100),
        (normal(0.5, -0.3, 0.4), "AR(3) 0.5, -0.3, 0.4", 150, 100),
        (("ar", (0.6,), "exponential"), "AR(1) 0.6 exponential", 500, 500),
        (("switching",), "switching variance", 500, 500),
        (("garch", 0.5), "AR(1) 0.5 GARCH(1,1)", 500, 500),
        (("shift", 0.5, 3.0, 250), "AR(1) 0.5, level +3 at row 250", 500, 500),
    ]
    rest = [
        cell(f"{name:7s} {label}", design, n_train, n_test, scale)
        for design, label, n_train, n_test in others
        for name, scale in BOTH
    ] + [
        cell("oracle  zeros and ones, 0.375", ("bernoulli", 0.375), 500, 500),
        cell("oracle  zeros and ones, 0.375", ("bernoulli", 0.375), 2000, 2000),
        cell("oracle  white noise, one test row", normal(0.0), 1000, 1),
        cell("oracle  AR(1) 0.7, times 1e8", normal(0.7), 100, 100, units=(1e8, 0.0)),
        cell("oracle  AR(1) 0.7, times 1e-12", normal(0.7), 100, 100, units=(1e-12, 0.0)),
        cell("oracle  AR(1) 0.7, plus 1e8", normal(0.7), 100, 100, units=(1.0, 1e8)),
    ]
    return grid + first_version + season + rest


def status(mae: float, y_train: np.ndarray, n_test: int, keywords: dict) -> GateStatus:
    """Return the status of the fullest call the installed source has."""
    if not HAS_N_TEST:
        return gate_theoretical_bounds(mae, y_train).status
    result = gate_theoretical_bounds(mae, y_train, n_test=n_test, **keywords)
    if not np.isfinite(result.threshold):
        raise FloatingPointError(f"threshold {result.threshold} is not finite")
    return result.status


def measure(case: tuple, rng: np.random.Generator) -> list[float]:
    """Return the six columns for one replicate."""
    _, design, n_train, n_test, scale, keywords, (factor, constant) = case
    y, errors = series(design, n_train + n_test, rng)
    mae = float(np.mean(np.abs(scale * errors[n_train:])))
    y_train = factor * y[:n_train] + constant
    row = [gate_theoretical_bounds(factor * mae, y_train).status == GateStatus.HALT] + [NAN] * 5
    if HAS_N_TEST and (HAS_MAX_LAG or not keywords):
        counted = status(factor * mae, y_train, n_test, keywords)
        bare = gate_theoretical_bounds(factor * mae, y_train, 1.0, n_test=n_test, **keywords)
        row[1:5] = [
            counted == GateStatus.HALT,
            counted == GateStatus.WARN,
            counted == GateStatus.SKIP,
            bare.status != GateStatus.PASS,
        ]
    if (factor, constant) != (1.0, 0.0):
        row[5] = status(factor * mae, y_train, n_test, {}) != status(mae, y[:n_train], n_test, {})
    return row


def main(series_per_cell: int) -> None:
    """Print one line per cell."""
    header(series_per_cell, n_test=HAS_N_TEST, max_lag=HAS_MAX_LAG)
    listed = cells()
    rates = run_cells(measure, listed, series_per_cell, SEED)
    print(
        f"{'':41s} rows          old call with n_test                tolerance=1   units\n"
        f"{'forecast and series':41s} train  test   HALT     HALT     WARN     SKIP     "
        f"not PASS      differs"
    )
    for case, row in zip(listed, rates):
        plain, halt, warn, skip, bare, differs = (shown(rate) for rate in row)
        print(
            f"{case[0]:41s} {case[2]:<6d} {case[3]:<6d} {plain}  {halt}  {warn}  {skip}  "
            f"{bare}       {differs}"
        )
    print(standard_error_line(series_per_cell))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20_000)
