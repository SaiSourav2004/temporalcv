"""P7: confirm Lobato's (2001) critical values 28.31 / 45.40 / 99.76 for the K=1 statistic.

Question
    Lobato (2001, JASA 96:1066-1076) tabulates upper quantiles of
        U_1 = W(1)^2 / int_0^1 (W(r) - r W(1))^2 dr,
    the limit of the squared self-normalized statistic n * xbar^2 / (n^-2 * sum_t S_t^2), with
    S_t the partial sums of the demeaned data. Quoted values for K = 1: 90% 28.31, 95% 45.40,
    99% 99.76. Their square roots are the two-sided critical values of the |t|-type statistic.

Data-generating process
    i.i.d. N(0, 1) increments on a grid of N steps (the finite-sample statistic with Gaussian data,
    which converges to U_1). Two grids (N = 1,000 and N = 5,000) show the discretization effect.

What the verdict depends on
    Whether the simulated 90/95/99% quantiles agree with 28.31 / 45.40 / 99.76 within Monte Carlo
    error (standard errors from 100 independent batches).

Run
    cd <staging> && $PY -I p7_lobato_sim.py > p7_lobato_sim.out 2>&1
"""

from __future__ import annotations

import multiprocessing as mp

import numpy as np

SEED = 20261208
LEVELS = (0.90, 0.95, 0.99)
LOBATO = (28.31, 45.40, 99.76)
N_BATCHES = 100


def u1_draws(seed: int, n_paths: int, n_steps: int, chunk: int = 2_000) -> np.ndarray:
    """Draw ``n_paths`` values of the discretized U_1 statistic.

    Parameters
    ----------
    seed : int
        Seed for ``np.random.default_rng``.
    n_paths : int
        Number of simulated statistics.
    n_steps : int
        Grid size (sample size n of the finite-sample statistic).
    chunk : int
        Paths simulated per vectorized block.

    Returns
    -------
    np.ndarray
        Array of ``n_paths`` statistics n * xbar^2 / (n^-2 * sum_t S_t^2).

    Examples
    --------
    >>> u1_draws(1, 10, 100).shape
    (10,)
    """
    rng = np.random.default_rng(seed)
    out = np.empty(n_paths)
    done = 0
    while done < n_paths:
        m = min(chunk, n_paths - done)
        x = rng.standard_normal((m, n_steps))
        xbar = x.mean(axis=1)
        s = np.cumsum(x - xbar[:, None], axis=1)  # partial sums of demeaned data
        c = (s**2).sum(axis=1) / n_steps**2
        out[done : done + m] = n_steps * xbar**2 / c
        done += m
    return out


def _batch(args: tuple[int, int, int]) -> np.ndarray:
    """Worker wrapper for ``u1_draws``."""
    seed, n_paths, n_steps = args
    return u1_draws(seed, n_paths, n_steps)


def summarize(n_steps: int, paths_per_batch: int, pool: mp.pool.Pool) -> None:
    """Print pooled quantiles with batch-means standard errors for one grid size."""
    seeds = np.random.SeedSequence([SEED, n_steps]).spawn(N_BATCHES)
    jobs = [(int(s.generate_state(1)[0]), paths_per_batch, n_steps) for s in seeds]
    batches = pool.map(_batch, jobs)
    pooled = np.concatenate(batches)
    per_batch = np.array([np.quantile(b, LEVELS) for b in batches])
    se = per_batch.std(axis=0, ddof=1) / np.sqrt(N_BATCHES)
    q = np.quantile(pooled, LEVELS)
    print(f"N={n_steps} steps, {pooled.size:,} draws ({N_BATCHES} batches of {paths_per_batch:,})")
    for lev, qq, ee, lob in zip(LEVELS, q, se, LOBATO):
        z = (qq - lob) / ee
        print(
            f"  {lev:.2f}: U1 quantile {qq:7.3f} +/- {ee:5.3f}  Lobato {lob:6.2f}  "
            f"(diff/se {z:+5.2f})  sqrt: {np.sqrt(qq):6.3f} (Lobato sqrt {np.sqrt(lob):6.3f})"
        )
    print(f"  P(U1 > 45.40) = {np.mean(pooled > 45.40):.4f}, P(U1 > 99.76) = "
          f"{np.mean(pooled > 99.76):.4f}, P(U1 > 28.31) = {np.mean(pooled > 28.31):.4f}")


def main() -> None:
    """Run both grid sizes."""
    with mp.Pool(100) as pool:
        summarize(1_000, 20_000, pool)
        summarize(5_000, 10_000, pool)


if __name__ == "__main__":
    main()
