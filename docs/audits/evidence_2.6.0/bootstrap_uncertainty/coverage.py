"""Coverage of ``BootstrapUncertainty`` on the audit's design E9a (#129; 16 G6).

Run against a release and against a branch. The first line printed identifies the module by
the hash of its source; the computation uses nothing else from temporalcv.

Design E9a (``docs/audits/2026-12-08/evidence/claims_gemini/g06_bootstrap_uncertainty.py``):
calibration residuals and test errors i.i.d. N(0, 1), predictions 0, 100 calibration points and
100 test points per replication, 2,000 replications, alpha = 0.05, seed 20261208. The estimator
is built with its defaults (2.5.0: 10,000 draws, ``random_state=42``). The roadmap's acceptance
is coverage within 1 point of 95%. Release 2.5.0's 94.14% meets it too, so the sharper check is
the coverage ``k / (n + 1)`` = 96/101 that the ranks give exchangeable residuals: 2.5.0 misses
it by more than ten Monte Carlo standard errors.

The other rows run other sizes and levels, 500 replications each, against the same coverage
``k / (n + 1)``, ``k = ceil((n + 1)(1 - alpha))``. It is computed in exact arithmetic from the
decimal value of alpha, so that it does not share the library's rounding. Every design has
enough residuals for finite bounds, so any warning stops the run, and so does a NaN bound.

Predictions of 0 and symmetric errors leave the sign and the offset of the bounds unseen here;
the unit tests in ``tests/test_conformal.py`` check both.
"""

from __future__ import annotations

import hashlib
import math
import pathlib
import time
import warnings
from fractions import Fraction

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
    """The first 16 hexadecimal digits of the SHA-256 of ``temporalcv/conformal.py``."""
    if conformal.__file__ is None:
        raise RuntimeError("temporalcv.conformal has no source file to identify it by")
    return hashlib.sha256(pathlib.Path(conformal.__file__).read_bytes()).hexdigest()[:16]


def rank_coverage(n_cal: int, alpha: float) -> float:
    """``k / (n + 1)`` with ``k = ceil((n + 1)(1 - alpha))``, for the decimal value of alpha."""
    k = math.ceil((n_cal + 1) * (1 - Fraction(repr(alpha))))
    return k / (n_cal + 1)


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
            warnings.simplefilter("error")
            boot = BootstrapUncertainty(alpha=alpha).fit(zeros_cal, cal[r])
            interval = boot.predict_interval(zeros_test)
        bounds = np.concatenate([interval.lower, interval.upper])
        if np.isnan(bounds).any():
            raise RuntimeError(f"a NaN bound at n_cal={n_cal}, alpha={alpha}, replication {r}")
        covered[r] = np.mean((test[r] >= interval.lower) & (test[r] <= interval.upper))
        infinite += int(np.isinf(bounds).any())
    return float(covered.mean()), float(covered.std(ddof=1) / math.sqrt(reps)), infinite


def main() -> None:
    """Print the module's hash, then one row per design."""
    print(f"temporalcv.conformal sha256[:16] = {module_hash()}")
    print("n_cal  alpha  reps  coverage  MC SE    k/(n+1)  target  infinite  seconds")
    for n_cal, alpha, reps in DESIGNS:
        start = time.perf_counter()
        mean, se, infinite = run(n_cal, alpha, reps)
        print(
            f"{n_cal:5d}  {alpha:5.2f}  {reps:4d}  {mean:8.4f}  {se:6.4f}"
            f"  {rank_coverage(n_cal, alpha):7.4f}  {1 - alpha:6.2f}  {infinite:8d}"
            f"  {time.perf_counter() - start:7.1f}"
        )


if __name__ == "__main__":
    main()
