"""gate_suspicious_improvement on forecasts that are correct: run once per installed release.

Usage: ``python suspicious_improvement_oracle.py [series per cell] > suspicious_improvement_oracle_<release>.out``

Question (issue 113; audit of 2026-12-08, C05 CVG-09): how often does the gate HALT the
conditional mean of a series, the best forecast there is, and does it still HALT a forecast
that saw the outcome?

Design: that of ``docs/audits/2026-12-08/evidence/refuter/c9_strat.py``, with more series.
- AR(1) with coefficient 0, 0.3, 0.5 or 0.9, Gaussian innovations, 200 or 500 rows.
- The forecast is the conditional mean ``phi * y[t - 1]`` (errors: the innovations), or a
  leak with half its weight on the outcome (errors: half the innovations).
- Two more series of 500 rows: an AR(2) with coefficients 1.2 and -0.5 and its conditional
  mean, and the AR(1) with coefficient 0.5 forecast two steps ahead by ``0.25 * y[t - 2]``.
- The baseline is persistence, ``y[t - horizon]``; both MAEs are over the rows that have one.

Calls per replicate: the call of 2.5.0, ``gate(model_mae, persistence_mae)``; where the
installed release has the keyword, the same with ``actuals=y``; and
``run_gates_stratified([], y, forecast, regimes="auto")``, whose report takes the worst of
the per-regime gates.
"""

from __future__ import annotations

import inspect
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from designs import ar_path

import temporalcv
from temporalcv.gates import GateStatus, gate_suspicious_improvement, run_gates_stratified

SEED = 20261225
CHUNKS = 16
HAS_ACTUALS = "actuals" in inspect.signature(gate_suspicious_improvement).parameters

# (label, coefficients, rows, forecast horizon, scale of the errors)
CASES = [
    (f"{name:7s} AR(1) {phi:<4} rows {n}", (phi,), n, 1, scale)
    for name, scale in (("oracle", 1.0), ("leak", 0.5))
    for n in (200, 500)
    for phi in (0.0, 0.3, 0.5, 0.9)
] + [
    ("oracle  AR(2) 1.2, -0.5 rows 500", (1.2, -0.5), 500, 1, 1.0),
    ("leak    AR(2) 1.2, -0.5 rows 500", (1.2, -0.5), 500, 1, 0.5),
    ("oracle  AR(1) 0.5, two steps ahead, rows 500", (0.5,), 500, 2, 1.0),
    ("leak    AR(1) 0.5, two steps ahead, rows 500", (0.5,), 500, 2, 0.5),
]


def forecast_errors(
    coefficients: tuple[float, ...], shocks: np.ndarray, horizon: int
) -> np.ndarray:
    """Errors of the conditional mean ``horizon`` steps ahead, one per row.

    One step ahead they are the innovations. Two steps ahead, for an AR(1):
    ``y[t] - phi**2 * y[t - 2] = e[t] + phi * e[t - 1]``.
    """
    if horizon == 1:
        return shocks
    return shocks + coefficients[0] * np.concatenate(([0.0], shocks[:-1]))


def one_chunk(job: tuple) -> tuple[int, np.ndarray]:
    """Return the cell and, over one chunk of its replicates, the counts of ``COLUMNS``."""
    cell, coefficients, n, horizon, scale, series, chunk = job
    counts = np.zeros(6)
    first = max(horizon, len(coefficients))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for replicate in range(chunk, series, CHUNKS):
            rng = np.random.default_rng([SEED, cell, replicate])
            y, shocks = ar_path(coefficients, n, rng)
            errors = scale * forecast_errors(coefficients, shocks, horizon)
            model_mae = float(np.mean(np.abs(errors[first:])))
            persistence_mae = float(np.mean(np.abs(y[first:] - y[first - horizon : n - horizon])))
            plain = gate_suspicious_improvement(model_mae, persistence_mae).status
            counts[0] += plain == GateStatus.HALT
            counts[1] += plain == GateStatus.WARN
            if HAS_ACTUALS:
                informed = gate_suspicious_improvement(
                    model_mae, persistence_mae, actuals=y, horizon=horizon
                ).status
                counts[2] += informed == GateStatus.HALT
                counts[3] += informed == GateStatus.WARN
            if horizon == 1:
                report = run_gates_stratified([], y, y - errors, regimes="auto")
                counts[4] += report.status == "HALT"
                counts[5] += report.status == "WARN"
    return cell, counts


def main(series: int) -> None:
    """Print one line per case."""
    print(f"temporalcv {temporalcv.__version__}; {series} series per cell")
    print("the keyword actuals exists:", HAS_ACTUALS)
    jobs = [
        (cell, *case[1:], series, chunk)
        for cell, case in enumerate(CASES)
        for chunk in range(CHUNKS)
    ]
    totals = np.zeros((len(CASES), 6))
    with ProcessPoolExecutor() as pool:
        for cell, counts in pool.map(one_chunk, jobs, chunksize=1):
            totals[cell] += counts

    print(
        f"{'case':46s}  2.5.0 call      with actuals    stratified report\n"
        f"{'':46s}  HALT    WARN    HALT    WARN    HALT    WARN"
    )
    for case, rates in zip(CASES, totals / series):
        cells = [f"{rate:.4f}" for rate in rates]
        if not HAS_ACTUALS:
            cells[2] = cells[3] = "-     "
        if case[3] != 1:
            cells[4] = cells[5] = "-     "
        print(f"{case[0]:46s}  " + "  ".join(cells))
    print(f"standard error of a rate of 0.05: {np.sqrt(0.05 * 0.95 / series):.4f}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4_000)
