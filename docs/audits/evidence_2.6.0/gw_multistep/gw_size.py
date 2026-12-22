"""
Rejection rates of ``gw_test`` at a horizon above 1, on the design of the audit's E3.

Usage, from the repository root, once for each source tree (about a minute on 24 cores)::

    PYTHONPATH=src python docs/audits/evidence_2.6.0/gw_multistep/gw_size.py

The design, the seed and the order of the random draws are those of
``docs/audits/2026-12-08/evidence/multistep/e3_gw_size.py``, so the first 14 cells can be
compared with its stored output line by line.

Hypothesis true (``H0_flat``, ``H0_decay``)
    The two error series are independent moving averages of order ``h - 1`` of standard
    normal shocks, with weights 1 or ``0.8 ** j`` that are not normalized (at ``h = 4`` the
    flat series has standard deviation 2), and ``d = e1**2 - e2**2``. Then
    ``E[d_s | F_{s-h}] = 0`` exactly.

Hypothesis false
    ``H1_uncond``  the first series' shocks have standard deviation 0.85: a difference on
                   average.
    ``H1_cond``    the first series is multiplied by 1.25 or 0.75 in regimes of mean
                   length 20, and divided by the root mean square of those multipliers
                   over the sample, so that the two series have the same variance on
                   average and past differentials predict the next one. New in this
                   script.
    ``H1_strong``  the same with multipliers 1.6 and 0.4 and regimes of mean length 50.
                   New in this script.

Columns
    ``as_one_step``  ``gw_test(e1, e2)``: the errors taken for one-step errors, which is
                     all that release 2.5.0 offers.
    ``horizon``      ``gw_test(e1, e2, horizon=h)``; ``nan`` where the source tree has no
                     such argument.
    ``prototype``    the audit's own computation of equation (8) of the working paper
                     with unit weights (its column ``proto_rect``), copied below.
    ``fallback``     share of samples in which ``gw_test(horizon=h)`` warned that it
                     used Bartlett weights.

A p-value that is not finite stops the run.
"""

from __future__ import annotations

import hashlib
import inspect
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy import stats

from temporalcv import statistical_tests
from temporalcv.statistical_tests import gw_test

# Release 2.5.0 has no horizon argument. Decided once, so that an error that a call raises
# stops the run instead of being taken for a missing argument.
HAS_HORIZON = "horizon" in inspect.signature(gw_test).parameters
SEED = 20261209
REPS = 10_000
AUDIT_CELLS = (
    [("H0_flat", n, h) for h in (1, 4) for n in (100, 250, 500)]
    + [("H0_decay", n, 4) for n in (100, 250, 500)]
    + [("H1_uncond", n, 1) for n in (100, 250, 500)]
    + [("H0_flat", 2000, 4), ("H0_decay", 2000, 4)]
)
NEW_CELLS = (
    [("H0_flat", n, h) for h in (2, 8, 12) for n in (100, 250, 500, 2000)]
    + [("H1_uncond", n, 4) for n in (100, 250, 500, 2000)]
    + [("H1_cond", n, h) for h in (1, 4) for n in (250, 500, 2000)]
    + [("H1_strong", n, h) for h in (1, 4) for n in (250, 500, 2000)]
)
REGIMES = {"H1_cond": (1.25, 0.75, 20), "H1_strong": (1.6, 0.4, 50)}


def ma_errors(rng: np.random.Generator, n: int, theta: np.ndarray, sd: float) -> np.ndarray:
    """
    Moving-average errors with N(0, sd^2) shocks, as in the audit's script.

    Examples
    --------
    >>> ma_errors(np.random.default_rng(0), 5, np.ones(3), 1.0).shape
    (5,)
    """
    return np.asarray(
        sd * np.convolve(rng.standard_normal(n + theta.size - 1), theta, mode="valid")
    )


def regime_sd(rng: np.random.Generator, n: int, high: float, low: float, length: int) -> np.ndarray:
    """
    Two standard deviations in regimes whose lengths are geometric with the given mean.

    Examples
    --------
    >>> sorted(set(regime_sd(np.random.default_rng(0), 500, 1.25, 0.75, 20).tolist()))
    [0.75, 1.25]
    """
    switches = rng.random(n) < 1 / length
    state = (np.cumsum(switches) + int(rng.integers(2))) % 2
    return np.where(state == 1, high, low)


def prototype_pvalue(d: np.ndarray, h: int) -> float:
    """
    The audit's ``gw_wald(d, h, h, "rect")``: instruments ``[1, d_{s-h}]``, unit weights.

    Examples
    --------
    >>> d = np.random.default_rng(3).standard_normal(200)
    >>> 0.0 <= prototype_pvalue(d, 2) <= 1.0
    True
    """
    z = d[h:, None] * np.column_stack([np.ones(d.size - h), d[:-h]])
    n = z.shape[0]
    zbar = z.mean(axis=0)
    gammas = [z[j:].T @ z[: n - j] / n for j in range(h)]

    def omega(bartlett: bool) -> np.ndarray:
        om = gammas[0].copy()
        for j in range(1, h):
            om += (1 - j / h if bartlett else 1.0) * (gammas[j] + gammas[j].T)
        return np.asarray(om)

    om = omega(False)
    if np.linalg.eigvalsh(om).min() <= 0:
        om = omega(True)
    return float(stats.chi2.sf(float(n * zbar @ np.linalg.solve(om, zbar)), df=2))


def draw(rng: np.random.Generator, design: str, n: int, h: int) -> tuple[np.ndarray, np.ndarray]:
    """
    One pair of error series for the named design.

    Examples
    --------
    >>> e1, e2 = draw(np.random.default_rng(0), "H0_flat", 60, 4)
    >>> e1.shape, e2.shape
    ((60,), (60,))
    """
    theta = 0.8 ** np.arange(h) if design == "H0_decay" else np.ones(h)
    if design in REGIMES:
        sd = regime_sd(rng, n, *REGIMES[design])
        scale = np.sqrt(np.mean(sd**2))  # equal variances on average
        return sd / scale * ma_errors(rng, n, theta, 1.0), ma_errors(rng, n, theta, 1.0)
    sd1 = 0.85 if design == "H1_uncond" else 1.0
    return ma_errors(rng, n, theta, sd1), ma_errors(rng, n, theta, 1.0)


def run_cell(args: tuple[str, int, int, int]) -> tuple[str, int, int, list[float]]:
    """
    Rejection rates at 5% for one cell: as_one_step, horizon, prototype, fallback.

    Examples
    --------
    >>> run_cell(("H0_flat", 100, 1, 0))[:3]  # doctest: +SKIP
    ('H0_flat', 100, 1)
    """
    design, n, h, seed = args
    rng = np.random.default_rng(seed)
    counts = np.zeros(4)
    for _ in range(REPS):
        e1, e2 = draw(rng, design, n, h)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            pvalues = [gw_test(e1, e2).pvalue]
            pvalues.append(gw_test(e1, e2, horizon=h).pvalue if HAS_HORIZON else 1.0)
        pvalues.append(prototype_pvalue(e1**2 - e2**2, h))
        if not np.all(np.isfinite(pvalues)):
            raise ValueError(f"a p-value is not finite in {args}")
        counts[:3] += np.array(pvalues) < 0.05
        counts[3] += any("Bartlett" in str(w.message) for w in caught)
    rates = list(counts / REPS)
    if not HAS_HORIZON:
        rates[1] = rates[3] = float("nan")
    return design, n, h, rates


def source_digest() -> str:
    """
    Return the start of the SHA-256 of the ``statistical_tests.py`` that was imported.

    Examples
    --------
    >>> len(source_digest())
    16
    """
    return hashlib.sha256(Path(statistical_tests.__file__).read_bytes()).hexdigest()[:16]


def main() -> None:
    """
    Print one line for each cell: the audit's 14 first, then the new ones.

    Examples
    --------
    >>> main()  # doctest: +SKIP
    """
    seeds = np.random.SeedSequence(SEED).generate_state(len(AUDIT_CELLS))
    more = np.random.SeedSequence(SEED + 1).generate_state(len(NEW_CELLS))
    cells = [(*c, int(s)) for c, s in zip(AUDIT_CELLS, seeds, strict=True)]
    cells += [(*c, int(s)) for c, s in zip(NEW_CELLS, more, strict=True)]
    with Pool(min(len(cells), 48)) as pool:
        results = pool.map(run_cell, cells)
    print(f"sha256 of the statistical_tests.py that was imported: {source_digest()}")
    print(f"Rejection rate at 5%, {REPS:,} samples per cell; standard error 0.0022 at 0.05")
    print(
        f"{'design':>9} {'h':>2} {'n':>4} {'as_one_step':>11} {'horizon':>8} {'prototype':>9} {'fallback':>8}"
    )
    for i, (design, n, h, rates) in enumerate(results):
        if i == len(AUDIT_CELLS):
            print("cells that the audit did not run:")
        print(
            f"{design:>9} {h:>2} {n:>4} {rates[0]:>11.4f} {rates[1]:>8.4f} {rates[2]:>9.4f} {rates[3]:>8.4f}"
        )


if __name__ == "__main__":
    main()
