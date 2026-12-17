"""Shared data-generating process and wrappers for the E5 SPA / Reality Check scripts.

Forecast-error DGP (n observations, AR(1) dependence, errors correlated with the benchmark)
-----------------------------------------------------------------------------------------
benchmark: e0_t = 0.4 e0_{t-1} + v_t, v_t ~ N(0, 1), standardised to z0 (unit variance).
model k:   e_k = c_k (0.7 z0 + sqrt(1 - 0.49) a_k), a_k an independent standardised AR(1)(0.4).
Squared-error loss, so E[L_0 - L_k] = 1 - c_k^2: c_k = 1 is equal to the benchmark, c_k < 1
better, c_k > 1 worse. The losses are serially dependent (squared AR(1) errors).

Wrappers run three implementations on the same errors: temporalcv 55b87d9 (`spa_test`,
`reality_check_test`, which square the errors themselves), arch 9.0.0 (`SPA` with its default
studentization, and `RealityCheck(studentize=False)`, whose upper p-value is White's RC), and
the prototype in spa_hansen.py. All use the same mean block length.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
from arch.bootstrap import SPA, RealityCheck

from temporalcv.statistical_tests import reality_check_test, spa_test

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spa_hansen import spa_hansen  # noqa: E402

PHI = 0.4
RHO = 0.7


def ar1_standardised(n: int, cols: int, rng: np.random.Generator) -> np.ndarray:
    """Return (n, cols) independent AR(1)(PHI) series scaled to unit variance.

    Example: ``ar1_standardised(500, 3, np.random.default_rng(0)).shape`` is (500, 3).
    """
    v = rng.standard_normal((n + 100, cols))
    x = np.empty_like(v)
    x[0] = v[0] / np.sqrt(1 - PHI**2)
    for t in range(1, n + 100):
        x[t] = PHI * x[t - 1] + v[t]
    return x[100:] * np.sqrt(1 - PHI**2)


def make_errors(scales: np.ndarray, n: int, rng: np.random.Generator) -> tuple:
    """Return (benchmark errors (n,), model errors (n, m)) for model scales c_k.

    Example: ``make_errors(np.ones(3), 500, np.random.default_rng(0))[1].shape`` is (500, 3).
    """
    z = ar1_standardised(n, 1 + scales.size, rng)
    e0 = z[:, 0]
    models = scales * (RHO * e0[:, None] + np.sqrt(1 - RHO**2) * z[:, 1:])
    return e0, models


def run_tcv(e0: np.ndarray, em: np.ndarray, reps: int, block: int, seed: int) -> dict:
    """temporalcv spa_test and reality_check_test p-values (squared loss).

    Example: ``run_tcv(e0, em, 999, 10, 1)["tcv_main"]``.
    """
    models = {f"m{k}": em[:, k] for k in range(em.shape[1])}
    spa = spa_test(
        e0, models, loss="squared", n_bootstrap=reps, block_size=block, random_state=seed
    )
    rc = reality_check_test(
        e0, models, loss="squared", n_bootstrap=reps, block_size=block, random_state=seed + 1
    )
    return {
        "tcv_main": spa.pvalue,
        "tcv_consistent": spa.pvalue_consistent,
        "tcv_lower": spa.pvalue_lower,
        "tcv_rc": rc.pvalue,
        "tcv_stat": spa.statistic,
    }


def run_arch(l0: np.ndarray, lm: np.ndarray, reps: int, block: int, seed: int) -> dict:
    """arch 9.0.0 SPA (default studentization) and non-studentized RealityCheck p-values.

    Example: ``run_arch(l0, lm, 999, 10, 1)["arch_consistent"]``.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        spa = SPA(l0, lm, block_size=block, reps=reps, seed=seed)
        spa.compute()
        rc = RealityCheck(l0, lm, block_size=block, reps=reps, studentize=False, seed=seed + 1)
        rc.compute()
    p, prc = spa.pvalues, rc.pvalues
    return {
        "arch_lower": float(p["lower"]),
        "arch_consistent": float(p["consistent"]),
        "arch_upper": float(p["upper"]),
        "arch_rc": float(prc["upper"]),
    }


def run_proto(l0: np.ndarray, lm: np.ndarray, reps: int, block: int, seed: int) -> dict:
    """Prototype p-values: Hansen (fixed omega, floored) and the arch convention.

    Example: ``run_proto(l0, lm, 999, 10, 1)["hansen_consistent"]``.
    """
    h = spa_hansen(l0, lm, reps, block, seed)
    a = spa_hansen(l0, lm, reps, block, seed + 7, restudentize=True, floor=False)
    out = {f"hansen_{k}": h[k] for k in ("lower", "consistent", "upper", "rc")}
    out.update({f"protoarch_{k}": a[k] for k in ("lower", "consistent", "upper")})
    out["hansen_T"] = h["T"]
    return out


def run_all(e0: np.ndarray, em: np.ndarray, reps: int, block: int, seed: int) -> dict:
    """Run temporalcv, arch and the prototype on one set of errors.

    Example: ``run_all(e0, em, 999, 10, 1)``.
    """
    l0, lm = e0**2, em**2
    out = run_tcv(e0, em, reps, block, seed)
    out.update(run_arch(l0, lm, reps, block, seed + 10))
    out.update(run_proto(l0, lm, reps, block, seed + 20))
    return out
