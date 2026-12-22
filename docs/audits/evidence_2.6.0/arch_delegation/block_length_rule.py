"""Size of arch's SPA (consistent p-value) under two default block-length rules.

Usage: ``python block_length_rule.py 2000 > block_length_rule.out``

Null: five models with the benchmark's expected loss (the least favourable null). Errors are
AR(1) with coefficient ``phi``; each model's error is correlated 0.7 with the benchmark's
(``e5_design.make_errors``). The two rules are ``floor(n ** (1 / 3))``, the default of
temporalcv through 2.5.0, and ``floor(sqrt(n))``, the default of arch. 499 bootstrap draws.
"""

from __future__ import annotations

import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from arch.bootstrap import SPA
from e5_design import make_errors

from temporalcv._integer import floor_cuberoot

DRAWS, MODELS = 499, 5


def rejects(args: tuple[int, int, float]) -> list[bool]:
    """Whether the consistent p-value is at most 0.05 under each rule, for one data set."""
    seed, n, phi = args
    benchmark, models = make_errors(np.ones(MODELS), n, seed, phi=phi)
    model_losses = np.column_stack([errors**2 for errors in models.values()])
    out = []
    for block in (floor_cuberoot(n), math.isqrt(n)):
        test = SPA(benchmark**2, model_losses, block_size=block, reps=DRAWS, seed=seed)
        test.compute()
        out.append(bool(test.pvalues["consistent"] <= 0.05))
    return out


def main(data_sets: int) -> None:
    """Print the rejection rate of each rule for two sample sizes and four coefficients."""
    print(f"{data_sets} data sets per cell, {DRAWS} draws, {MODELS} models on the null")
    print("n    phi   blocks      floor(n^(1/3))    floor(sqrt(n))")
    with ProcessPoolExecutor() as pool:
        for n in (100, 500):
            for phi in (0.0, 0.5, 0.8, 0.9):
                jobs = [(1000 * n + int(10 * phi) * 100_000 + i, n, phi) for i in range(data_sets)]
                rate = np.array(list(pool.map(rejects, jobs, chunksize=8))).mean(axis=0)
                se = np.sqrt(rate * (1 - rate) / data_sets)
                blocks = f"{floor_cuberoot(n)} / {math.isqrt(n)}"
                print(
                    f"{n:<4d} {phi:<4.1f}  {blocks:<10s}  {rate[0]:.3f} ± {se[0]:.3f}"
                    f"     {rate[1]:.3f} ± {se[1]:.3f}",
                    flush=True,
                )


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2000)
