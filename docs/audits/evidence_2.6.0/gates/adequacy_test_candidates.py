"""Two tests of whether an autoregression left lags out: needs the source of 2.6.0.

Usage: ``python adequacy_test_candidates.py [series per cell] > adequacy_test_candidates.out``

Question (review of PR 173): the three gates fit an autoregression of at most ``max_lag``
lags and must not HALT on what it says when the series depends on lags further back, as
a season of 12 does with the default ``max_lag=10``. Which test should tell?

Candidates, both on the fit the gates make (order by AIC up to ``min(max_lag, n // 10)``)
and both looking as far as lag ``min(max_lag + 10, m // 4)`` for ``m`` residuals:

- ``ljung_box``: the Ljung-Box test of the residuals, the degrees of freedom reduced by
  the order of the fit. This is what the review proposed.
- ``further_lags``: the F test that the lags from the order of the fit to that lag add
  nothing to the regression. This is what the gates use, at the 1% level.

Design: 4,000 series per cell by default. In the first group the lags tried reach the
dependence, so a rejection is a false alarm; in the second they do not, so a rejection
is the right answer.
"""

from __future__ import annotations

import sys

import numpy as np
from designs import header, run_cells, series, shown, standard_error_line

from temporalcv.gates import (
    _adequacy,
    _ar_order_by_aic,
    _diagnostic_lags,
    _fit_autoregression,
    _ljung_box_test,
    _standardise,
)

SEED = 20261226
SEASON_12, SEASON_7 = ("season", 0.8, 12), ("season", 0.8, 7)

# (label, design, rows, max_lag)
CELLS = [
    ("the lags are enough: white noise", ("ar", (0.0,), "normal"), 100, 10),
    ("the lags are enough: AR(1) 0.7", ("ar", (0.7,), "normal"), 100, 10),
    ("the lags are enough: AR(1) 0.7", ("ar", (0.7,), "normal"), 500, 10),
    ("the lags are enough: AR(2) 1.2, -0.5", ("ar", (1.2, -0.5), "normal"), 200, 10),
    ("the lags are enough: season 7, 0.8", SEASON_7, 200, 10),
    ("the lags are enough: season 12, 0.8", SEASON_12, 150, 12),
    ("the lags are enough: season 12, 0.8", SEASON_12, 480, 12),
    ("the lags are enough: season 12, 0.8", SEASON_12, 1000, 12),
    ("lags are left out:   season 12, 0.8", SEASON_12, 150, 10),
    ("lags are left out:   season 12, 0.8", SEASON_12, 480, 10),
    ("lags are left out:   season 12, 0.3", ("season", 0.3, 12), 480, 10),
    ("lags are left out:   season 7, 0.8", SEASON_7, 60, 10),
]


def measure(cell: tuple, rng: np.random.Generator) -> list[float]:
    """Return whether each candidate rejects at 5% and at 1%, for one replicate."""
    _, design, n, max_lag = cell
    z = _standardise(series(design, n, rng)[0], centre=True)[0]
    order = _ar_order_by_aic(z, min(max_lag, n // 10))
    fit = _fit_autoregression(z, order)
    lags = _diagnostic_lags(max_lag, len(fit.residuals))
    ljung_box = _ljung_box_test(fit.residuals, lags, model_df=order)[1]
    further_lags = _adequacy(z, order, lags)["p_value"]
    return [ljung_box < 0.05, ljung_box < 0.01, further_lags < 0.05, further_lags < 0.01]


def main(series_per_cell: int) -> None:
    """Print one line per cell: the rejection rates of the two candidates."""
    header(series_per_cell)
    rates = run_cells(measure, CELLS, series_per_cell, SEED)
    print(
        f"{'':38s}                ljung_box           further_lags\n"
        f"{'series':38s} rows  max_lag  at 5%    at 1%      at 5%    at 1%"
    )
    for cell, row in zip(CELLS, rates):
        at = [shown(rate) for rate in row]
        print(f"{cell[0]:38s} {cell[2]:<5d} {cell[3]:<8d} {at[0]}  {at[1]}    {at[2]}  {at[3]}")
    print(standard_error_line(series_per_cell))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4_000)
