"""
#135: coverage of the 95% moving-block interval for the mean of an AR(1) series, and for its
mean absolute value, with the default block length and with block_length="politis_white".

For each design (phi, n) and each block length, RUNS series x_t = phi x_{t-1} + z_t with z
standard normal, started from the stationary distribution; the 95% percentile interval of
moving_block_bootstrap for the mean, with 500 replications; whether it holds 0, the mean of the
process. Every block length sees the same series and the same bootstrap seeds. At phi = 0.9 and
n = 200 the script also tries fixed lengths from 5 to 60. Then the same for the interval of
bootstrap_ci_mae, the one the gates use, on the same series and seeds: whether it holds the mean
absolute value of the process, sqrt(2 / pi) / sqrt(1 - phi**2). The first line is the start of the
SHA-256 of the block_bootstrap_ci.py that was imported. Run from this folder:

    python pw_coverage.py [runs]

The columns: the coverage and its standard error, sqrt(p (1 - p) / runs); the block lengths
used (their mean, and smallest and largest); the mean width of the interval.
"""

from __future__ import annotations

import hashlib
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import temporalcv.inference.block_bootstrap_ci as bbci
from temporalcv.inference import bootstrap_ci_mae, moving_block_bootstrap

DESIGNS = [(0.0, 200), (0.5, 200), (0.9, 200), (0.0, 800), (0.5, 800), (0.9, 800)]
RULES: list[int | str] = ["auto", "politis_white"]
SWEEP = [5, 10, 15, 20, 30, 40, 50, 60]  # fixed lengths at phi = 0.9, n = 200
N_BOOTSTRAP = 500


def series(phi: float, n: int, run: int) -> np.ndarray:
    shocks = np.random.default_rng([135, round(100 * phi), n, run]).standard_normal(n)
    x = np.empty(n)
    x[0] = shocks[0] / math.sqrt(1 - phi**2)
    for t in range(1, n):
        x[t] = phi * x[t - 1] + shocks[t]
    return x


Job = tuple[float, int, int | str, int, str]


def cell(job: Job) -> tuple[float, int, int | str, str, dict[str, float]]:
    phi, n, rule, runs, statistic = job
    covered, lengths, widths = 0, [], []
    truth = 0.0 if statistic == "mean" else math.sqrt(2 / math.pi) / math.sqrt(1 - phi**2)
    for run in range(runs):
        x = series(phi, n, run)
        if statistic == "mean":
            result = moving_block_bootstrap(
                x,
                np.mean,
                n_bootstrap=N_BOOTSTRAP,
                block_length=rule,
                alpha=0.05,
                random_state=run,
            )
        else:
            result = bootstrap_ci_mae(
                x, n_bootstrap=N_BOOTSTRAP, block_length=rule, alpha=0.05, random_state=run
            )
        covered += result.ci_lower <= truth <= result.ci_upper
        lengths.append(result.block_length)
        widths.append(result.ci_upper - result.ci_lower)
    p = covered / runs
    return (
        phi,
        n,
        rule,
        statistic,
        {
            "coverage": p,
            "se": math.sqrt(p * (1 - p) / runs),
            "length": float(np.mean(lengths)),
            "shortest": float(min(lengths)),
            "longest": float(max(lengths)),
            "width": float(np.mean(widths)),
        },
    )


def main() -> None:
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    jobs: list[Job] = [(phi, n, rule, runs, "mean") for phi, n in DESIGNS for rule in RULES]
    jobs += [(0.9, 200, length, runs, "mean") for length in SWEEP]
    jobs += [(phi, n, rule, runs, "mae") for phi, n in DESIGNS for rule in RULES]
    with ProcessPoolExecutor(max_workers=min(len(jobs), os.cpu_count() or 1)) as pool:
        results = list(pool.map(cell, jobs))
    digest = hashlib.sha256(Path(bbci.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the block_bootstrap_ci.py that was imported: {digest}")
    print(f"{runs} series per row; {N_BOOTSTRAP} bootstrap replications; 95% percentile interval")
    print(
        f"{'phi':>5}{'n':>6}  {'block length':<15}{'coverage':>9}{'se':>7}"
        f"{'mean length':>13}{'range':>10}{'mean width':>12}"
    )
    for phi, n, rule, statistic, r in results:
        if statistic == "mae" and (phi, n, rule) == (DESIGNS[0][0], DESIGNS[0][1], RULES[0]):
            print("MAE, as bootstrap_ci_mae: whether the interval holds sqrt(2/pi)/sqrt(1-phi**2)")
        span = f"{r['shortest']:.0f}-{r['longest']:.0f}"
        print(
            f"{phi:>5}{n:>6}  {rule!s:<15}{r['coverage']:>9.3f}{r['se']:>7.3f}"
            f"{r['length']:>13.2f}{span:>10}{r['width']:>12.3f}"
        )


if __name__ == "__main__":
    main()
