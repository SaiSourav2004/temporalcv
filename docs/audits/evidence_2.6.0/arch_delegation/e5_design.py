"""The data design of experiment E5 of the 2026-12-08 audit, shared by the scripts here.

Copied from ``docs/audits/2026-12-08/evidence/bootstrap_spa/e5_common.py`` (that folder is a
frozen record). Benchmark errors are AR(1) with coefficient 0.4 and unit variance; the error of
model k is ``scale_k * (0.7 * benchmark + sqrt(1 - 0.49) * a_k)`` with ``a_k`` an independent
AR(1) series. Under squared loss the expected loss differential of model k is
``1 - scale_k ** 2``.
"""

from __future__ import annotations

import numpy as np

PHI, RHO = 0.4, 0.7
DESIGNS = {
    "D1": np.ones(10),  # ten models equal to the benchmark
    "D2": np.r_[0.9, np.ones(4)],  # one better model and four equal ones
    "D3": np.r_[0.95, np.full(40, 1.2)],  # one slightly better model and forty poor ones
}
SEEDS = {"D1": 101, "D2": 102, "D3": 103}


def make_errors(
    scales: np.ndarray, n: int, seed: int, phi: float = PHI
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Return the benchmark's errors (n,) and one error series per model.

    Example: ``make_errors(np.ones(3), 500, 0)[1]["m2"].shape`` is ``(500,)``.
    """
    rng = np.random.default_rng(seed)
    v = rng.standard_normal((n + 100, 1 + scales.size))
    x = np.empty_like(v)
    x[0] = v[0] / np.sqrt(1 - phi**2)
    for t in range(1, n + 100):
        x[t] = phi * x[t - 1] + v[t]
    z = x[100:] * np.sqrt(1 - phi**2)
    models = scales * (RHO * z[:, :1] + np.sqrt(1 - RHO**2) * z[:, 1:])
    return z[:, 0], {f"m{k}": models[:, k] for k in range(scales.size)}
