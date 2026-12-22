"""gate_suspicious_improvement on forecasts that are correct: run once per installed release.

Usage: ``python suspicious_improvement_oracle.py [series per cell] > suspicious_improvement_oracle_${release}.out``

Question (issue 113; audit of 2026-12-08, C05 CVG-09; review of PR 173): how often does
the gate HALT the best forecast of a series, and does it still HALT a forecast that saw
the outcome?

Design. The baseline is persistence, ``y[t - horizon]``; both MAEs are over the rows
that have one. "oracle" is the best forecast from the series' own past; "leak" is a
forecast with half its weight on the outcome, whose errors are half the oracle's.

- The design of ``docs/audits/2026-12-08/evidence/refuter/c9_strat.py``, with more
  series: AR(1) with coefficient 0, 0.3, 0.5 or 0.9, 200 or 500 rows; an AR(2); and the
  AR(1) with coefficient 0.5 forecast two steps ahead by ``0.25 * y[t - 2]``.
- A season: ``y[t] = 0.8 * y[t - s] + e[t]`` with ``s`` of 12 or 7, with the default
  ``max_lag=10`` and with ``max_lag=12``; 62 rows of the weekly series leave 6 lags.
- Skewed innovations (exponential less 1), a series of independent zeros and ones
  (ones with probability 0.1) forecast by 0, noise with a switching standard
  deviation forecast by 0, an AR(1) with GARCH(1,1) innovations, and an AR(1) whose
  level rises by 3 in the middle.
- A random walk, one step ahead and 5 or 12 steps ahead with 31 or 60 rows per step
  of the horizon. Its best forecast is persistence itself: an improvement of zero.
- A change of units: an AR(1) multiplied by 1e8 or 1e-14, or with 1e8 added.
- Regimes that depend on the previous value: white noise of 5,000 rows, with a row in
  BIG when the previous absolute value is above 2, in SMALL when it is below 0.2 and
  in MID otherwise. "oracle" is the forecast 0; "leak in SMALL" is persistence
  everywhere except in SMALL, where the forecast is 30% of the outcome.

Calls per replicate: the call of 2.5.0, ``gate(model_mae, persistence_mae)``; where the
installed source has the keywords, the same with ``actuals=y`` and ``horizon`` (and
``max_lag`` where the label says so); and, one step ahead,
``run_gates_stratified([], y, forecast, regimes=...)`` with ``regimes="auto"`` or the
labels above, whose report takes the worst of the per-regime gates.

Columns: HALT and WARN of each of the three, and, for the change of units, the share of
series whose status with ``actuals`` is not the one in the original units.
"""

from __future__ import annotations

import inspect
import sys

import numpy as np
from designs import header, run_cells, series, shown, standard_error_line

from temporalcv.gates import GateStatus, gate_suspicious_improvement, run_gates_stratified

SEED = 20261225
NAN = float("nan")
PARAMETERS = inspect.signature(gate_suspicious_improvement).parameters
HAS_ACTUALS, HAS_MAX_LAG = "actuals" in PARAMETERS, "max_lag" in PARAMETERS
BOTH = (("oracle", 1.0), ("leak", 0.5))
WALK = ("walk",)


def cell(
    label: str,
    design: tuple,
    rows: int,
    horizon: int = 1,
    scale: float = 1.0,
    keywords: dict | None = None,
    units: tuple[float, float] = (1.0, 0.0),
    regimes: str = "auto",
) -> tuple:
    """Return one cell: ``units`` is the factor and the constant applied to the series."""
    return (label, design, rows, horizon, scale, keywords or {}, units, regimes)


def cells() -> list[tuple]:
    """Every cell: those of the first version, then the new ones."""
    normal = lambda *coefficients: ("ar", coefficients, "normal")  # noqa: E731
    first_version = [
        cell(f"{name:7s} AR(1) {phi:<4}", normal(phi), n, 1, scale)
        for name, scale in BOTH
        for n in (200, 500)
        for phi in (0.0, 0.3, 0.5, 0.9)
    ] + [
        cell("oracle  AR(2) 1.2, -0.5", normal(1.2, -0.5), 500),
        cell("leak    AR(2) 1.2, -0.5", normal(1.2, -0.5), 500, 1, 0.5),
        cell("oracle  AR(1) 0.5, two steps ahead", normal(0.5), 500, 2),
        cell("leak    AR(1) 0.5, two steps ahead", normal(0.5), 500, 2, 0.5),
    ]
    season = [
        cell(f"{name:7s} season 12, 0.8{note}", ("season", 0.8, 12), 400, 1, scale, keywords)
        for note, keywords in (("", {}), (", max_lag=12", {"max_lag": 12}))
        for name, scale in BOTH
    ] + [
        cell(f"{name:7s} season 7, 0.8", ("season", 0.8, 7), rows, 1, scale)
        for rows in (200, 62)
        for name, scale in BOTH
    ]
    others = [
        (("ar", (0.6,), "exponential"), "AR(1) 0.6 exponential"),
        (("switching",), "switching variance"),
        (("garch", 0.5), "AR(1) 0.5 GARCH(1,1)"),
        (("shift", 0.5, 3.0, 250), "AR(1) 0.5, level +3 at row 250"),
        (WALK, "random walk"),
    ]
    rest = [
        cell(f"{name:7s} {label}", design, 500, 1, scale)
        for design, label in others
        for name, scale in BOTH
    ] + [
        cell("oracle  zeros and ones, 0.1", ("bernoulli", 0.1), 500),
    ]
    long_horizons = [
        cell(f"{name:7s} random walk, {h} steps ahead", WALK, origins * h, h, scale)
        for h, origins in ((5, 31), (12, 31), (12, 60))
        for name, scale in BOTH
    ]
    units = [
        cell("oracle  AR(1) 0.3, times 1e8", normal(0.3), 500, units=(1e8, 0.0)),
        cell("oracle  AR(1) 0.3, times 1e-14", normal(0.3), 500, units=(1e-14, 0.0)),
        cell("oracle  AR(1) 0.3, plus 1e8", normal(0.3), 500, units=(1.0, 1e8)),
    ]
    by_previous = [
        cell("oracle  white noise, regimes by |y[t-1]|", normal(0.0), 5000, regimes="previous"),
        cell("leak in SMALL, regimes by |y[t-1]|", normal(0.0), 5000, regimes="leak in SMALL"),
    ]
    return first_version + season + rest + long_horizons + units + by_previous


def forecast_errors(design: tuple, y: np.ndarray, best: np.ndarray, horizon: int) -> np.ndarray:
    """Errors of the best forecast ``horizon`` steps ahead, one per row.

    One step ahead they are ``best``. For a random walk the best forecast at any
    horizon is persistence. Two steps ahead, for an AR(1):
    ``y[t] - phi**2 * y[t - 2] = e[t] + phi * e[t - 1]``.
    """
    if horizon == 1:
        return best
    if design == WALK:
        return np.concatenate((np.zeros(horizon), y[horizon:] - y[:-horizon]))
    return best + design[1][0] * np.concatenate(([0.0], best[:-1]))


def regime_labels(y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the previous value of each row and its regime: BIG, MID or SMALL."""
    previous = np.concatenate(([0.0], y[:-1]))
    size = np.abs(previous)
    return previous, np.where(size > 2.0, "BIG", np.where(size < 0.2, "SMALL", "MID"))


def measure(case: tuple, rng: np.random.Generator) -> list[float]:
    """Return the seven columns for one replicate."""
    _, design, n, horizon, scale, keywords, (factor, constant), regimes = case
    y, best = series(design, n, rng)
    errors = scale * forecast_errors(design, y, best, horizon)
    labels: np.ndarray | str = "auto"
    if regimes != "auto":
        previous, labels = regime_labels(y)
        if regimes == "leak in SMALL":
            errors = np.where(labels == "SMALL", 0.7 * y, y - previous)
    first = max(horizon, len(design[1]) if design[0] == "ar" else 1)
    model_mae = float(np.mean(np.abs(errors[first:])))
    persistence_mae = float(np.mean(np.abs(y[first:] - y[first - horizon : n - horizon])))
    plain = gate_suspicious_improvement(model_mae, persistence_mae).status
    row = [plain == GateStatus.HALT, plain == GateStatus.WARN] + [NAN] * 5
    if HAS_ACTUALS and (HAS_MAX_LAG or not keywords):
        informed = gate_suspicious_improvement(
            model_mae, persistence_mae, actuals=factor * y + constant, horizon=horizon, **keywords
        ).status
        row[2:4] = [informed == GateStatus.HALT, informed == GateStatus.WARN]
        if (factor, constant) != (1.0, 0.0):
            base = gate_suspicious_improvement(model_mae, persistence_mae, actuals=y)
            row[6] = informed != base.status
    if horizon == 1 and not keywords:
        report = run_gates_stratified([], y, y - errors, regimes=labels)
        row[4:6] = [report.status == "HALT", report.status == "WARN"]
    return row


def main(series_per_cell: int) -> None:
    """Print one line per cell."""
    header(series_per_cell, actuals=HAS_ACTUALS, max_lag=HAS_MAX_LAG)
    listed = cells()
    rates = run_cells(measure, listed, series_per_cell, SEED)
    print(
        f"{'':46s}       2.5.0 call        with actuals      stratified        units\n"
        f"{'forecast and series':46s} rows  HALT     WARN     HALT     WARN     HALT     WARN     "
        f"differs"
    )
    for case, row in zip(listed, rates):
        print(f"{case[0]:46s} {case[2]:<5d} " + "  ".join(shown(rate) for rate in row))
    print(standard_error_line(series_per_cell))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4_000)
