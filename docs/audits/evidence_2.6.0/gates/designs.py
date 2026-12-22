"""Data designs shared by the evidence scripts of this folder.

Every series is an AR(1), ``y[t] = phi * y[t - 1] + e[t]``, with unit-variance innovations
and a burn-in of 300 values from zero. A replicate's generator is seeded by the script's
seed, the cell and the replicate number, so any cell can be rerun alone.
"""

from __future__ import annotations

import numpy as np

BURN_IN = 300


def innovations(kind: str, size: int, rng: np.random.Generator) -> np.ndarray:
    """Return ``size`` innovations with variance 1: "normal", "laplace" or "t3".

    Example: ``innovations("laplace", 3, np.random.default_rng(0)).shape`` is ``(3,)``.
    """
    if kind == "normal":
        return rng.standard_normal(size)
    if kind == "laplace":
        return rng.laplace(scale=1.0 / np.sqrt(2.0), size=size)
    if kind == "t3":
        return rng.standard_t(3, size=size) / np.sqrt(3.0)
    raise ValueError(f"kind must be 'normal', 'laplace' or 't3', got {kind!r}")


def ar_path(
    coefficients: tuple[float, ...], n: int, rng: np.random.Generator, kind: str = "normal"
) -> tuple[np.ndarray, np.ndarray]:
    """Return an AR(p) path of ``n`` values after the burn-in, and its innovations.

    Example: ``ar_path((0.5,), 10, np.random.default_rng(0))[0].shape`` is ``(10,)``.
    """
    shocks = innovations(kind, n + BURN_IN, rng)
    path = np.zeros(n + BURN_IN)
    for t in range(len(coefficients), n + BURN_IN):
        path[t] = sum(c * path[t - lag - 1] for lag, c in enumerate(coefficients)) + shocks[t]
    return path[BURN_IN:], shocks[BURN_IN:]
