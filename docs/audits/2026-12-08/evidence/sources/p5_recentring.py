"""P5: are C's and G's SPA recentrings the same as Hansen (2005)?

Question
    Hansen (2005, JBES 23:365-380) defines null-mean estimators (p. 368, p. 371)
        mu_l = min(dbar, 0),  mu_c = dbar * 1{sqrt(n) dbar / omega <= -sqrt(2 log log n)},  mu_u = 0,
    and implements them in the bootstrap (p. 372) as Z* = d* - g_i(dbar) with
        g_l(x) = max(0, x),  g_c(x) = x * 1{x >= -sqrt(omega^2 / n * 2 log log n)},  g_u(x) = x.
    C (04_methodology_statistical_core.md:192) writes "mu_l = max(dbar, 0) ... mu_u = dbar";
    G (04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:113) writes mu_l = min(dbar, 0) ... mu_u = 0.

Data-generating process
    Random scenarios: m = 5 models, dbar_k ~ N(0, 0.3^2) * s, omega_k ~ U(0.5, 2), n ~ U{50..2000},
    with s drawn so that some dbar fall on each side of the c-threshold. For the p-value ordering
    check, i.i.d. N(dbar_k, omega_k^2) loss differentials, B = 499 i.i.d. bootstrap resamples shared by
    the three recentrings.

What the verdict depends on
    (1) dbar - g_i(dbar) == mu_i exactly for every scenario (then C's numbers are Hansen's g_i,
    i.e. the amounts subtracted, and G's are Hansen's mu_i, the bootstrap null means);
    (2) with common bootstrap draws, p_l <= p_c <= p_u in every scenario.

Run
    cd <staging> && $PY -I p5_recentring.py > p5_recentring.out 2>&1
"""

from __future__ import annotations

import numpy as np

SEED = 5
N_SCEN = 20_000
N_PVAL = 300
B = 499


def hansen_mu(dbar: np.ndarray, omega: np.ndarray, n: int) -> tuple[np.ndarray, ...]:
    """Return Hansen's (mu_l, mu_c, mu_u) null-mean estimators.

    Examples
    --------
    >>> [float(v[0]) for v in hansen_mu(np.array([-1.0]), np.array([1.0]), 100)]
    [-1.0, -1.0, 0.0]
    """
    thr = np.sqrt(2 * np.log(np.log(n)))
    mu_l = np.minimum(dbar, 0.0)
    mu_c = dbar * (np.sqrt(n) * dbar / omega <= -thr)
    mu_u = np.zeros_like(dbar)
    return mu_l, mu_c, mu_u


def hansen_g(dbar: np.ndarray, omega: np.ndarray, n: int) -> tuple[np.ndarray, ...]:
    """Return Hansen's recentring amounts (g_l, g_c, g_u) evaluated at dbar.

    Examples
    --------
    >>> [float(v[0]) for v in hansen_g(np.array([2.0]), np.array([1.0]), 100)]
    [2.0, 2.0, 2.0]
    """
    thr = np.sqrt(omega**2 / n * 2 * np.log(np.log(n)))
    return np.maximum(0.0, dbar), dbar * (dbar >= -thr), dbar.copy()


def spa_pvalues(d: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Return (p_l, p_c, p_u) for T^SPA with common i.i.d. bootstrap draws.

    Examples
    --------
    >>> p = spa_pvalues(np.random.default_rng(0).normal(size=(200, 3)), np.random.default_rng(1))
    >>> bool(p[0] <= p[1] <= p[2])
    True
    """
    n, m = d.shape
    dbar = d.mean(axis=0)
    omega = d.std(axis=0, ddof=1)  # i.i.d. data: var(sqrt(n) dbar) = var(d)
    t_obs = max(0.0, float(np.max(np.sqrt(n) * dbar / omega)))
    idx = rng.integers(0, n, size=(B, n))
    dstar = d[idx].mean(axis=1)  # (B, m)
    pv = []
    for g in hansen_g(dbar, omega, n):
        z = dstar - g
        t_star = np.maximum(0.0, np.max(np.sqrt(n) * z / omega, axis=1))
        pv.append(float(np.mean(t_star > t_obs)))
    return np.array(pv)


def main() -> None:
    """Run the identity check and the p-value ordering check."""
    rng = np.random.default_rng(SEED)
    max_err = 0.0
    n_c_active = 0
    for _ in range(N_SCEN):
        n = int(rng.integers(50, 2001))
        omega = rng.uniform(0.5, 2.0, size=5)
        dbar = rng.normal(0.0, 0.3, size=5) * rng.choice([0.05, 0.3, 1.0])
        mus = hansen_mu(dbar, omega, n)
        gs = hansen_g(dbar, omega, n)
        for mu, g in zip(mus, gs):
            max_err = max(max_err, float(np.max(np.abs((dbar - g) - mu))))
        n_c_active += int(bool(np.any(mus[1] != mus[0])) and bool(np.any(mus[1] != mus[2])))
    print(f"identity dbar - g_i(dbar) == mu_i: {N_SCEN:,} scenarios, max abs error {max_err:.3e}")
    print(f"scenarios where mu_c differs from both mu_l and mu_u: {n_c_active:,}")

    order_ok = 0
    gaps = []
    for _ in range(N_PVAL):
        n = int(rng.integers(100, 501))
        omega = rng.uniform(0.5, 2.0, size=5)
        mu = np.array([0.0, -0.1, -0.3, -0.6, -1.0]) * rng.uniform(0.0, 1.0)
        d = mu + omega * rng.standard_normal((n, 5))
        p = spa_pvalues(d, rng)
        order_ok += int(p[0] <= p[1] <= p[2])
        gaps.append(p[2] - p[0])
    print(f"p_l <= p_c <= p_u with common draws: {order_ok}/{N_PVAL} scenarios "
          f"(B={B}); mean p_u - p_l = {np.mean(gaps):.3f}")


if __name__ == "__main__":
    main()
