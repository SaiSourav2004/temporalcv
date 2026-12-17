"""Moving-block and stationary bootstrap: bootstrap variance of the mean versus its exact formula.

Question: do temporalcv's MovingBlockBootstrap and StationaryBootstrap reproduce the bootstrap
population variance of the sample mean given by Kunsch (1989) for the MBB and by Politis & Romano
(1994, Lemma 1; quoted in Hansen 2005, p. 372) for the circular stationary bootstrap?
MBB (n a multiple of b, k = n/b blocks drawn uniformly from the n-b+1 overlapping blocks):
    Var*(mean*) = (1/k) * mean_i (Bbar_i - mean(Bbar))^2.
SB (circular, restart prob p = 1/L):
    n * Var*(mean*) = g_0 + 2 sum_{i=1}^{n-1} kappa(n,i) g_i,
    kappa(n,i) = (1 - i/n)(1-p)^i + (i/n)(1-p)^(n-i), g_i = autocovariances with divisor n.
DGP: AR(1) phi = 0.5, n = 200, default_rng(20261208); B = 40,000 bootstrap draws.
Verdict depends on: |MC - exact| within 3 Monte Carlo standard errors.
"""

from __future__ import annotations

import numpy as np

from temporalcv import MovingBlockBootstrap, StationaryBootstrap

RNG = np.random.default_rng(20261208)
N, B, L = 200, 40_000, 5


def boot_means(strategy: object, y: np.ndarray) -> np.ndarray:
    """Means of B bootstrap resamples of y."""
    samples = strategy.generate_samples(y[:, None], y, B, np.random.default_rng(1))  # type: ignore[attr-defined]
    return np.array([yb.mean() for _, yb in samples])


def mbb_exact(y: np.ndarray, b: int) -> float:
    """Exact MBB variance of the resample mean (n a multiple of b)."""
    block_means = np.convolve(y, np.ones(b) / b, mode="valid")
    return float(np.mean((block_means - block_means.mean()) ** 2) / (len(y) // b))


def sb_exact(y: np.ndarray, p: float) -> float:
    """Exact circular stationary-bootstrap variance of the resample mean."""
    n, d = len(y), y - y.mean()
    g = np.array([np.dot(d[: n - i], d[i:]) / n for i in range(n)])
    i = np.arange(1, n)
    kappa = (1 - i / n) * (1 - p) ** i + (i / n) * (1 - p) ** (n - i)
    return float((g[0] + 2 * np.sum(kappa * g[1:])) / n)


def report(name: str, means: np.ndarray, exact: float) -> None:
    """Print MC estimate, its SE, and the exact value."""
    v = means.var()
    se = v * np.sqrt(2 / (B - 1))
    print(f"{name}: MC var*={v:.6e} +/- {se:.1e} ({B} draws)  exact={exact:.6e}  "
          f"z={(v - exact) / se:+.2f}")


def main() -> None:
    e = RNG.normal(size=N + 100)
    y = np.zeros(N + 100)
    for t in range(1, N + 100):
        y[t] = 0.5 * y[t - 1] + e[t]
    y = y[100:]
    report("MovingBlockBootstrap(b=5)", boot_means(MovingBlockBootstrap(block_length=L), y),
           mbb_exact(y, L))
    report("StationaryBootstrap(L=5)", boot_means(StationaryBootstrap(expected_block_length=L), y),
           sb_exact(y, 1 / L))


if __name__ == "__main__":
    main()
