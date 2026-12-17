"""Reference prototype of Hansen's (2005) SPA test and White's (2000) Reality Check.

Question
--------
What p-values does a correct implementation of Hansen (2005) give? This module is the
"repaired in-house" prototype used by e5_spa_compare.py and e5_spa_size.py. Run as a
script, it checks its kernel and long-run variance against arch 9.0.0 and a direct loop.

Equations used (Hansen 2005, Journal of Business & Economic Statistics 23(4); journal pages)
--------------------------------------------------------------------------------------
(H1) d_{k,t} = L_{0,t} - L_{k,t}, k = 1..m (Table 1, p.367); d-bar_k = n^-1 sum_t d_{k,t}.
(H2) T^SPA = max[ max_k n^(1/2) d-bar_k / omega_k , 0 ]                      (p.368).
(H3) omega_k^2 = gamma_{0,k} + 2 sum_{i=1}^{n-1} kappa(n, i) gamma_{i,k},
     gamma_{i,k} = n^-1 sum_{j=1}^{n-i} (d_{k,j} - d-bar_k)(d_{k,j+i} - d-bar_k),
     kappa(n, i) = ((n - i) / n) (1 - q)^i + (i / n) (1 - q)^(n - i), q = 1 / block (p.372).
(H4) Stationary bootstrap: tau_{b,1} uniform on 1..n; tau_{b,t} uniform with probability q,
     otherwise tau_{b,t-1} + 1, wrapping n to 1 (pp.371-372).
(H5) Z*_{k,b,t} = d*_{k,b,t} - g_i(d-bar_k), with g_l(x) = max(0, x),
     g_c(x) = x 1{x >= -sqrt((omega_k^2 / n) 2 log log n)}, g_u(x) = x (p.372). Equivalently the
     bootstrap is centred at mu^l = min(d-bar, 0), mu^c = d-bar 1{n^(1/2) d-bar / omega <=
     -sqrt(2 log log n)} and mu^u = 0 (pp.368, 371).
(H6) T*_b = max{0, max_k n^(1/2) Zbar*_{k,b} / omega_k}, with the same omega_k as in T (p.372).
(H7) p_i = B^-1 sum_b 1{T*_b > T} (p.372). When T = 0 the prototype returns 1, following p.368:
     with d-bar <= 0 "there is no evidence against the null hypothesis, and consequently the
     null should not be rejected"; the literal (H7) would return P*(T* > 0) instead.
(W1) White's Reality Check: T^RC = max_k n^(1/2) d-bar_k (p.367), bootstrap
     max_k n^(1/2)(d-bar*_k - d-bar_k) (upper recentring, no studentization), p = P*(T* > T).

Options that reproduce arch >= 9.0 instead of Hansen: ``restudentize=True`` recomputes omega_k
in each bootstrap sample with the same kernel (arch's docstring cites Goetze & Kuensch 1996);
``floor=False`` drops the max(., 0) in (H2) and (H6). arch does both.

Run: cd <staging> && $PY -I spa_hansen.py > spa_hansen.out 2>&1
"""

from __future__ import annotations

import numpy as np

CHUNK = 200


def sb_kappa(n: int, block: float) -> np.ndarray:
    """Return kappa(n, i), i = 0..n-1, the stationary-bootstrap weights of (H3).

    Example: ``sb_kappa(4, 2.0)[0]`` is 1.0.
    """
    q = 1.0 / block
    i = np.arange(n, dtype=float)
    return (n - i) / n * (1 - q) ** i + i / n * (1 - q) ** (n - i)


def long_run_var(x: np.ndarray, kappa: np.ndarray) -> np.ndarray:
    """Return omega^2 of (H3) for every column of x (shape (..., n, m)).

    Uses zero-padded FFT autocovariances gamma_i = n^-1 sum_j x_j x_{j+i}.
    Example: ``long_run_var(np.random.default_rng(0).normal(size=(100, 2)), sb_kappa(100, 5))``.
    """
    n = x.shape[-2]
    xc = x - x.mean(axis=-2, keepdims=True)
    f = np.fft.rfft(xc, n=2 * n, axis=-2)
    acov = np.fft.irfft(f.real**2 + f.imag**2, n=2 * n, axis=-2)[..., :n, :] / n
    return acov[..., 0, :] + 2 * np.einsum("...im,i->...m", acov[..., 1:, :], kappa[1:])


def sb_indices(n: int, reps: int, block: float, rng: np.random.Generator) -> np.ndarray:
    """Return (reps, n) stationary-bootstrap indices as in (H4), 0-based.

    Example: ``sb_indices(10, 3, 2.0, np.random.default_rng(0)).shape`` is (3, 10).
    """
    starts = rng.integers(0, n, (reps, n))
    new = rng.random((reps, n)) < 1.0 / block
    new[:, 0] = True
    t = np.arange(n)
    last = np.maximum.accumulate(np.where(new, t, 0), axis=1)
    return (np.take_along_axis(starts, last, axis=1) + (t - last)) % n


def spa_hansen(
    bench_loss: np.ndarray,
    model_losses: np.ndarray,
    reps: int,
    block: float,
    seed: int,
    restudentize: bool = False,
    floor: bool = True,
) -> dict[str, float]:
    """Hansen (2005) SPA p-values (lower, consistent, upper) and White's RC p-value.

    Example: ``spa_hansen(l0, l, 999, 10, 0)["consistent"]`` is a p-value.
    """
    d = bench_loss[:, None] - model_losses
    n = d.shape[0]
    kappa = sb_kappa(n, block)
    dbar = d.mean(axis=0)
    omega = np.sqrt(long_run_var(d, kappa))
    if np.any(omega <= 0):
        raise ValueError(f"non-positive long-run variance for models {np.flatnonzero(omega <= 0)}")
    t_max = float(np.max(np.sqrt(n) * dbar / omega))
    t_obs = max(t_max, 0.0) if floor else t_max
    thr = -np.sqrt(omega**2 / n * 2 * np.log(np.log(n)))
    g = {
        "lower": np.maximum(dbar, 0.0),
        "consistent": np.where(dbar >= thr, dbar, 0.0),
        "upper": dbar,
    }
    rng = np.random.default_rng(seed)
    star: dict[str, list[np.ndarray]] = {k: [] for k in (*g, "rc")}
    for start in range(0, reps, CHUNK):
        idx = sb_indices(n, min(CHUNK, reps - start), block, rng)
        ds = d[idx]
        ds_bar = ds.mean(axis=1)
        scale = np.sqrt(long_run_var(ds, kappa)) if restudentize else omega
        for key, centre in g.items():
            m = np.max(np.sqrt(n) * (ds_bar - centre) / scale, axis=1)
            star[key].append(np.maximum(m, 0.0) if floor else m)
        star["rc"].append(np.max(np.sqrt(n) * (ds_bar - dbar), axis=1))
    out = {"T": t_obs, "T_rc": float(np.max(np.sqrt(n) * dbar))}
    for key in g:
        draws = np.concatenate(star[key])
        out[key] = 1.0 if (floor and t_obs == 0.0) else float(np.mean(draws > t_obs))
    out["rc"] = float(np.mean(np.concatenate(star["rc"]) > out["T_rc"]))
    return out


def _self_check() -> None:
    """Check kappa and omega against arch 9.0.0 and a direct loop; check mean block length.

    Example: ``_self_check()`` prints the largest discrepancies.
    """
    from arch.bootstrap import StationaryBootstrap
    from arch.bootstrap.multiple_comparison import _KernelVariance

    rng = np.random.default_rng(20261208)
    n, block = 300, 7
    x = rng.normal(size=(n, 3)).cumsum(axis=0) * 0.1 + rng.normal(size=(n, 3))
    kappa = sb_kappa(n, block)
    arch_kernel = _KernelVariance._implied_kernel(StationaryBootstrap(block, x[:, 0]), n)
    print(f"max |kappa - arch implied kernel| = {np.max(np.abs(kappa - arch_kernel)):.3e}")
    arch_var = _KernelVariance(StationaryBootstrap(block, x[:, 0]), n)(x)
    mine = long_run_var(x, kappa)
    xc = x - x.mean(axis=0)
    direct = np.array(
        [
            np.sum(xc[:, k] ** 2) / n
            + 2 * sum(kappa[i] * np.sum(xc[i:, k] * xc[:-i, k]) / n for i in range(1, n))
            for k in range(3)
        ]
    )
    print(f"omega^2 prototype {np.round(mine, 6)}")
    print(f"max |prototype - arch _KernelVariance| = {np.max(np.abs(mine - arch_var)):.3e}")
    print(f"max |prototype - direct O(n^2) loop|   = {np.max(np.abs(mine - direct)):.3e}")
    idx = sb_indices(2_000_000, 1, block, rng)[0]
    jumps = np.flatnonzero(np.diff(idx) != 1)
    print(
        f"stationary bootstrap mean block length {idx.size / (jumps.size + 1):.3f} (target {block})"
    )


if __name__ == "__main__":
    _self_check()
