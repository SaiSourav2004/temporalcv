"""gate_theoretical_bounds on the oracle forecast: run once per installed release.

Usage: ``python theoretical_bounds_oracle.py [series per cell] > theoretical_bounds_oracle_<release>.out``

Question (issue 128; audit of 2026-12-08, C05 CVG-08 and experiment E7 of the cross-audit
synthesis): how often does the gate HALT the oracle, the forecast whose errors are the
true innovations?

Design: that of ``docs/audits/2026-12-08/evidence/gates/e7a_theoretical_bounds_oracle.py``.
- AR(1) with coefficient 0, 0.5, 0.7, 0.9 or 0.95 and innovations that are normal, Laplace
  or Student t(3), each scaled to variance 1; total length 200, 1,000 or 4,000. The first
  half is ``y_train``; the oracle's MAE is the mean absolute innovation of the second half.
- Two AR(2) series and one series with an exogenous regressor, total length 1,000.
- A short test period: 1,000 training rows and 50 test rows (normal, coefficient 0.7).
- A leak: a forecast with half its weight on the outcome, whose errors are half the
  innovations (AR(1) with coefficient 0.7, and the second AR(2)). The gate should HALT it.

Calls per replicate: the call of 2.5.0, ``gate(mae, y_train)``; and, where the installed
release has the keyword, ``gate(mae, y_train, n_test=...)`` and the same with
``tolerance=1``, which leaves the sampling margin alone: for the oracle its HALT rate
should then be near ``alpha``, 0.05.
"""

from __future__ import annotations

import inspect
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from designs import ar_path

import temporalcv
from temporalcv.gates import GateStatus, gate_theoretical_bounds

SEED = 20261224
HAS_N_TEST = "n_test" in inspect.signature(gate_theoretical_bounds).parameters


def statuses(mae: float, y_train: np.ndarray, n_test: int) -> tuple[bool, bool, bool, bool]:
    """HALT without ``n_test``; HALT and WARN with it; not PASS with it and ``tolerance=1``.

    The last three are False where the installed release lacks the keyword.
    """
    plain = gate_theoretical_bounds(mae, y_train).status == GateStatus.HALT
    if not HAS_N_TEST:
        return plain, False, False, False
    counted = gate_theoretical_bounds(mae, y_train, n_test=n_test).status
    bare = gate_theoretical_bounds(mae, y_train, 1.0, n_test=n_test).status
    return plain, counted == GateStatus.HALT, counted == GateStatus.WARN, bare != GateStatus.PASS


CHUNKS = 16


def one_chunk(job: tuple) -> tuple[int, np.ndarray]:
    """Return the cell and the four counts of ``statuses`` over one chunk of its replicates."""
    cell, kind, coefficients, family, n_train, n_test, error_scale, series, chunk = job
    counts = np.zeros(4)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for replicate in range(chunk, series, CHUNKS):
            rng = np.random.default_rng([SEED, cell, replicate])
            if kind == "exogenous":
                x, e = rng.standard_normal(n_train + n_test), rng.standard_normal(n_train + n_test)
                y, errors = 0.8 * x + 0.6 * e, 0.6 * e
            else:
                y, errors = ar_path(coefficients, n_train + n_test, rng, family)
            mae = float(np.mean(np.abs(error_scale * errors[n_train:])))
            counts += statuses(mae, y[:n_train], n_test)
    return cell, counts


AR2 = (1.2, -0.5)
# (label, kind, coefficients, innovations, training rows, test rows, scale of the errors)
OTHER_CASES = [
    (
        "oracle  AR(2) 0.5, 0.3  normal  train  500 test  500",
        "ar",
        (0.5, 0.3),
        "normal",
        500,
        500,
        1.0,
    ),
    ("oracle  AR(2) 1.2, -0.5 normal  train  500 test  500", "ar", AR2, "normal", 500, 500, 1.0),
    ("oracle  AR(2) 1.2, -0.5 normal  train  100 test  100", "ar", AR2, "normal", 100, 100, 1.0),
    (
        "oracle  y = 0.8 x + 0.6 e       train  500 test  500",
        "exogenous",
        (),
        "normal",
        500,
        500,
        1.0,
    ),
    ("oracle  AR(1) 0.7  normal  train 1000 test   50", "ar", (0.7,), "normal", 1000, 50, 1.0),
    ("leak    AR(1) 0.7  normal  train  100 test  100", "ar", (0.7,), "normal", 100, 100, 0.5),
    ("leak    AR(1) 0.7  normal  train 1000 test   50", "ar", (0.7,), "normal", 1000, 50, 0.5),
    ("leak    AR(2) 1.2, -0.5 normal  train  100 test  100", "ar", AR2, "normal", 100, 100, 0.5),
    ("leak    AR(2) 1.2, -0.5 normal  train  500 test  500", "ar", AR2, "normal", 500, 500, 0.5),
]


def cases() -> list[tuple]:
    """Every case: the AR(1) grid, then ``OTHER_CASES``."""
    grid = [
        (
            f"oracle  AR(1) {phi:<4} {family:7s} train {n // 2:4d} test {n // 2:4d}",
            "ar",
            (phi,),
            family,
            n // 2,
            n // 2,
            1.0,
        )
        for family in ("normal", "laplace", "t3")
        for n in (200, 1000, 4000)
        for phi in (0.0, 0.5, 0.7, 0.9, 0.95)
    ]
    return grid + OTHER_CASES


def main(series: int) -> None:
    """Print one line per case."""
    print(f"temporalcv {temporalcv.__version__}; {series} series per cell")
    print("the keyword n_test exists:", HAS_N_TEST)
    listed = cases()
    jobs = [
        (cell, *case[1:], series, chunk)
        for cell, case in enumerate(listed)
        for chunk in range(CHUNKS)
    ]
    totals = np.zeros((len(listed), 4))
    with ProcessPoolExecutor() as pool:
        for cell, counts in pool.map(one_chunk, jobs, chunksize=1):
            totals[cell] += counts

    print(f"{'case':54s}  HALT, 2.5.0 call   HALT, n_test   WARN, n_test   not PASS, tolerance=1")
    for case, rates in zip(listed, totals / series):
        if HAS_N_TEST:
            rest = f"{rates[1]:.4f}         {rates[2]:.4f}         {rates[3]:.4f}"
        else:
            rest = "-              -              -"
        print(f"{case[0]:54s}  {rates[0]:.4f}             {rest}")
    print(f"standard error of a rate of 0.05: {np.sqrt(0.05 * 0.95 / series):.4f}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20_000)
