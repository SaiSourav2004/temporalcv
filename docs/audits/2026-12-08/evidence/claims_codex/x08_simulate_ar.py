"""X8 (Codex ENG-14): is simulate_ar(0.9999) far from stationarity at the first retained point?

Question: Codex 02-code-and-release-quality.md:78 says simulate_ar([.9999], n=1, n_paths=10000,
rng=42) has first-point variance 98.686, against 5,000.25 at stationarity, consistent with
zero initialization and the default burn-in (_MIN_BURN_IN = 100, simulators.py:52, 189-190).

Theory: y_0 = eps_0, so after B burn-in steps the first kept point has variance
sum_{k=0}^{B} phi^(2k) = (1 - phi^(2(B+1))) / (1 - phi^2); stationary variance 1 / (1 - phi^2).
Part A: Codex's call. Part B (independent): seed 20261208, 20,000 paths; phi = 0.9 as a control.
The standard error of a sample variance of N normal draws is var * sqrt(2 / (N - 1)).

Verdict depends on: the empirical variance matching the finite-run formula, not the stationary one.
"""

from __future__ import annotations

import numpy as np

from temporalcv.simulators import simulate_ar


def report(phi: float, n_paths: int, seed: int, burn_in: int = 100) -> None:
    x = simulate_ar([phi], n=1, n_paths=n_paths, rng=seed)[:, 0]
    var = float(np.var(x, ddof=1))
    var0 = float(np.var(x, ddof=0))
    se = var * np.sqrt(2.0 / (n_paths - 1))
    finite = (1 - phi ** (2 * (burn_in + 1))) / (1 - phi**2)
    stationary = 1.0 / (1 - phi**2)
    print(
        f"  phi={phi} paths={n_paths} seed={seed}: empirical var={var:.3f} +/- {se:.3f} "
        f"(ddof=0: {var0:.3f}); "
        f"finite-run formula={finite:.3f}; stationary={stationary:.2f}"
    )


if __name__ == "__main__":
    print("Part A: Codex's call")
    report(0.9999, 10_000, 42)
    print("Part B: independent seed and control")
    report(0.9999, 20_000, 20261208)
    report(0.9, 20_000, 20261208)
