"""gate_theoretical_bounds when the test period is short: run once per installed release.

Usage: ``python theoretical_bounds_short_test.py [series per cell] > theoretical_bounds_short_test_${release}.out``

Question (review of PR 173): the sampling margin of the gate is a normal approximation
to the mean of ``n_test`` absolute errors. How far from its level ``alpha`` is the gate
when ``n_test`` is small and the errors are far from normal?

Design. 1,000 training rows of independent innovations that are normal, Laplace,
exponential less 1 or three-point (-1, 0 and 1 with probabilities 0.45, 0.10 and 0.45),
and 1, 5 or 30 test rows. The forecast is the best there is: the median of the
innovations, so its errors are the innovations less their median. With three-point
innovations and one test row the error is exactly 0 in 10% of series.

Calls per replicate: the call of 2.5.0, ``gate(mae, y_train)``; and, where the installed
source has the keyword, ``gate(mae, y_train, n_test=...)`` and the same with
``tolerance=1``. With ``tolerance=1`` the share of series below the threshold would be
``alpha``, 0.05, if the approximation were exact.

Columns: "old call" is HALT of the 2.5.0 call on the installed source, so it is the
rate of release 2.5.0 only in the output of release 2.5.0; in the output of the fixed
source it is the rate of the fixed gate when ``n_test`` is not passed. Then HALT, WARN
and SKIP with ``n_test``; the same three with ``n_test`` and ``tolerance=1``. SKIP is
the gate saying that the margin is wider than the bound, so that no MAE could HALT. A
series below the threshold is HALT or WARN: WARN when the gate doubts its own margin,
which it does below 30 forecasts.
"""

from __future__ import annotations

import inspect
import sys

import numpy as np
from designs import header, run_cells, series, shown, standard_error_line

from temporalcv.gates import GateStatus, gate_theoretical_bounds

SEED = 20261227
NAN = float("nan")
HAS_N_TEST = "n_test" in inspect.signature(gate_theoretical_bounds).parameters
N_TRAIN = 1000

# (innovations, test rows)
CELLS = [
    (kind, n_test)
    for kind in ("normal", "laplace", "exponential", "three_point")
    for n_test in (1, 5, 30)
]


def measure(cell: tuple, rng: np.random.Generator) -> list[float]:
    """Return the five columns for one replicate."""
    kind, n_test = cell
    y, errors = series(("ar", (0.0,), kind), N_TRAIN + n_test, rng)
    mae = float(np.mean(np.abs(errors[N_TRAIN:])))
    row = [gate_theoretical_bounds(mae, y[:N_TRAIN]).status == GateStatus.HALT] + [NAN] * 6
    if HAS_N_TEST:
        counted = gate_theoretical_bounds(mae, y[:N_TRAIN], n_test=n_test)
        bare = gate_theoretical_bounds(mae, y[:N_TRAIN], 1.0, n_test=n_test)
        if not (np.isfinite(counted.threshold) and np.isfinite(bare.threshold)):
            raise FloatingPointError("a threshold is not finite")
        row[1:] = [
            result.status == status
            for result in (counted, bare)
            for status in (GateStatus.HALT, GateStatus.WARN, GateStatus.SKIP)
        ]
    return row


def main(series_per_cell: int) -> None:
    """Print one line per cell."""
    header(series_per_cell, n_test=HAS_N_TEST)
    rates = run_cells(measure, CELLS, series_per_cell, SEED)
    print(
        f"{'':12s} rows          old call with n_test                tolerance=1\n"
        f"{'innovations':12s} train  test   HALT     HALT     WARN     SKIP     HALT     WARN     "
        f"SKIP"
    )
    for (kind, n_test), row in zip(CELLS, rates):
        print(f"{kind:12s} {N_TRAIN:<6d} {n_test:<6d} " + "  ".join(shown(rate) for rate in row))
    print(standard_error_line(series_per_cell))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20_000)
