"""Coverage of ``BootstrapUncertainty`` on the audit's design E9a (#129; 16 G6).

Run against a release and against a branch; the first line printed identifies the module.

Design E9a (``docs/audits/2026-12-08/evidence/claims_gemini/g06_bootstrap_uncertainty.py``):
calibration residuals and test errors i.i.d. N(0, 1), predictions 0, 100 calibration points and
100 test points per replication, 2,000 replications, alpha = 0.05, seed 20261208. The estimator
is built with its defaults (2.5.0: 10,000 draws, ``random_state=42``). The roadmap's acceptance:
coverage within 1 point of 95%.

A second table runs other sizes and levels, 500 replications each, against the coverage
``k / (n + 1)``, ``k = ceil((n + 1)(1 - alpha))``, that the ranks give exchangeable residuals.
"""

from __future__ import annotations

import hashlib
import math
import pathlib
import time
import warnings

import numpy as np

import temporalcv.conformal as conformal
from temporalcv.conformal import BootstrapUncertainty

SEED = 20261208
N_TEST = 100
DESIGNS = [  # (n_cal, alpha, replications)
    (100, 0.05, 2000),
    (39, 0.05, 500),
    (50, 0.10, 500),
    (200, 0.05, 500),
    (400, 0.01, 500),
]


def module_hash() -> str:
    return hashlib.sha256(pathlib.Path(conformal.__file__).read_bytes()).hexdigest()[:16]


def run(n_cal: int, alpha: float, reps: int) -> tuple[float, float, int]:
    """Mean coverage, its Monte Carlo standard error, and replications with an infinite bound."""
    rng = np.random.default_rng(SEED)
    cal = rng.standard_normal((reps, n_cal))
    test = rng.standard_normal((reps, N_TEST))
    zeros_cal, zeros_test = np.zeros(n_cal), np.zeros(N_TEST)
    covered = np.empty(reps)
    infinite = 0
    for r in range(reps):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)  # too few residuals for finite bounds
            interval = BootstrapUncertainty(alpha=alpha).fit(zeros_cal, cal[r])
        interval = interval.predict_interval(zeros_test)
        covered[r] = np.mean((test[r] >= interval.lower) & (test[r] <= interval.upper))
        infinite += int(not np.all(np.isfinite(interval.lower) & np.isfinite(interval.upper)))
    return float(covered.mean()), float(covered.std(ddof=1) / math.sqrt(reps)), infinite


def main() -> None:
    print(f"temporalcv.conformal sha256[:16] = {module_hash()}")
    print("n_cal  alpha  reps  coverage  MC SE    k/(n+1)  target  infinite  seconds")
    for n_cal, alpha, reps in DESIGNS:
        start = time.perf_counter()
        mean, se, infinite = run(n_cal, alpha, reps)
        k = math.ceil((n_cal + 1) * (1 - alpha) - 1e-9)
        print(
            f"{n_cal:5d}  {alpha:5.2f}  {reps:4d}  {mean:8.4f}  {se:6.4f}  {k / (n_cal + 1):7.4f}"
            f"  {1 - alpha:6.2f}  {infinite:8d}  {time.perf_counter() - start:7.1f}"
        )


if __name__ == "__main__":
    main()
