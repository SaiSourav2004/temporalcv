"""Rejection rates of spa_test and pp_test at the 5% level: run once per installed release.

Usage: ``python size_and_power.py > size_and_power_<release>.out``

The designs and seeds are those of ``tests/monte_carlo/test_arch_delegation_size.py``:

- SPA size: five models on the null, 200 observations, 600 data sets, 199 draws.
- SPA power: one model with errors 0.9 times as large and four equal ones, 500 observations,
  200 data sets.
- Phillips-Perron size: a unit root whose differences are AR(1) with coefficient 0.8,
  200 values, 1,000 series.
"""

from __future__ import annotations

import warnings

import numpy as np
from e5_design import make_errors

import temporalcv
from temporalcv import pp_test, spa_test


def spa_rejection_rate(scales: np.ndarray, n: int, data_sets: int, first_seed: int) -> float:
    """Share of data sets in which the main p-value of ``spa_test`` is at most 0.05."""
    rejections = 0
    for i in range(data_sets):
        benchmark, models = make_errors(scales, n, first_seed + i)
        result = spa_test(benchmark, models, n_bootstrap=199, random_state=first_seed + i)
        rejections += result.pvalue <= 0.05
    return rejections / data_sets


def pp_rejection_rate(data_sets: int = 1000, n: int = 200) -> float:
    """Share of unit-root series with AR(1) differences for which ``pp_test`` rejects."""
    rejections = 0
    for seed in range(data_sets):
        rng = np.random.default_rng(30_000 + seed)
        shocks = rng.standard_normal(n + 100)
        differences = np.empty(n + 100)
        differences[0] = shocks[0]
        for t in range(1, n + 100):
            differences[t] = 0.8 * differences[t - 1] + shocks[t]
        rejections += pp_test(np.cumsum(differences[100:])).pvalue <= 0.05
    return rejections / data_sets


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    print(f"temporalcv {temporalcv.__version__}")
    print(
        f"spa_test, size, five null models: {spa_rejection_rate(np.ones(5), 200, 600, 10_000):.3f}"
    )
    power = spa_rejection_rate(np.r_[0.9, np.ones(4)], 500, 200, 20_000)
    print(f"spa_test, power, one better model: {power:.3f}")
    print(f"pp_test, size, unit root with AR(1) differences: {pp_rejection_rate():.3f}")
