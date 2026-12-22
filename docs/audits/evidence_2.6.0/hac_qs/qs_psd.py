"""
#89: with every lag weighed, the QS estimate is positive semi-definite.

The audit of 2026-12-08 (C04 STAT-16) found negative QS estimates in three settings. Its scripts
were not kept, so this reruns the settings with draws of its own (seed 89), on the hac.py that
is imported; the first line of the output is the start of that file's SHA-256.

1. The alternating series 1, -1, ... of 40 values at bandwidth 1 (the audit's -0.3395).
2. Two columns of scores, n = 10, bandwidth 4 (the audit's "trial 114"), 2,000 draws, each
   column an AR(1) with phi = -0.7 in a unit of its own: how many long-run covariances have
   an eigenvalue below zero?
3. One AR(1) series with phi = -0.7, n = 40, bandwidth 3 (the audit's 11.42%), 10,000 draws:
   how often is the long-run variance below zero, and how often does newey_west_se raise?
4. 3,000 draws with n from 5 to 400, 1 to 4 columns, bandwidth 1 to 30, and an AR(1)
   coefficient from -0.95 to 0.95.

In 2 and 4, an eigenvalue counts as below zero when it is below -1e-12 times the largest
absolute eigenvalue; the smallest such ratio is printed too.

Run from this folder: python qs_psd.py
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

import temporalcv.hac as hac
from temporalcv.hac import long_run_covariance, newey_west_se

QS = "quadratic_spectral"


def ar1(rng: np.random.Generator, n: int, k: int, phi: float) -> np.ndarray:
    noise = rng.standard_normal((n, k))
    values = noise.copy()
    for t in range(1, n):
        values[t] = phi * values[t - 1] + noise[t]
    return values * np.exp(rng.uniform(-3, 3, size=k))


def smallest_ratio(omega: np.ndarray) -> float:
    eigenvalues = np.linalg.eigvalsh(omega)
    return float(eigenvalues[0] / np.max(np.abs(eigenvalues)))


def main() -> None:
    digest = hashlib.sha256(Path(hac.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the hac.py that was imported: {digest}")
    rng = np.random.default_rng(89)

    alternating = np.array([(-1.0) ** t for t in range(40)])
    omega = float(long_run_covariance(alternating, bandwidth=1, kernel=QS)[0, 0])
    print(f"1. alternating series of 40, bandwidth 1: long_run_covariance = {omega:.10f}")

    ratios = [smallest_ratio(long_run_covariance(ar1(rng, 10, 2, -0.7), bandwidth=4, kernel=QS))
              for _ in range(2000)]
    below = sum(ratio < -1e-12 for ratio in ratios)
    print(f"2. two columns, n = 10, bandwidth 4: an eigenvalue below zero in {below} of 2000;"
          f" smallest ratio {min(ratios):.3e}")

    negative = raised = 0
    for _ in range(10_000):
        series = ar1(rng, 40, 1, -0.7)[:, 0]
        negative += float(long_run_covariance(series, bandwidth=3, kernel=QS)[0, 0]) < 0
        try:
            newey_west_se(series, bandwidth=3, kernel=QS)
        except ValueError:
            raised += 1
    print(f"3. AR(1) phi = -0.7, n = 40, bandwidth 3: negative in {negative} of 10000"
          f" ({negative / 100:.2f}%); newey_west_se raised in {raised}")

    worst = np.inf
    below = 0
    for _ in range(3000):
        n, k = int(rng.integers(5, 401)), int(rng.integers(1, 5))
        bandwidth, phi = int(rng.integers(1, 31)), float(rng.uniform(-0.95, 0.95))
        ratio = smallest_ratio(long_run_covariance(ar1(rng, n, k, phi), bandwidth=bandwidth, kernel=QS))
        worst = min(worst, ratio)
        below += ratio < -1e-12
    print(f"4. 3000 draws: an eigenvalue below zero in {below};"
          f" smallest ratio {worst:.3e}")


if __name__ == "__main__":
    main()
