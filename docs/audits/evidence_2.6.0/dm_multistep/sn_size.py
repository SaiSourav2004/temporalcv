"""
Size of ``dm_test`` with each variance method, on the designs of the audit's experiment E1.

Usage, from the repository root (about 20 seconds on 39 cores)::

    PYTHONPATH=src python docs/audits/evidence_2.6.0/dm_multistep/sn_size.py

The question: does ``variance_method="self_normalized"`` hold the 5% level where the HAC
variance does not, that is, with few observations for each step of the horizon?

Designs, all with a true hypothesis and a loss differential that is a moving average of
order ``h - 1``:

- flat:  ``d_t`` is the sum of ``h`` successive N(0, 1) draws;
- decay: the same with weights ``0.8 ** j``;
- sqerr: ``d = e1**2 - e2**2`` with ``e1`` and ``e2`` independent flat moving averages.

For flat and decay, ``dm_test`` receives two error series whose absolute losses differ by
exactly ``d``. The grid is that of the audit, with three cells added where the horizon is
long for the sample. A p-value that is not finite stops the run.
"""

from __future__ import annotations

import warnings
from multiprocessing import Pool

import numpy as np

from temporalcv.statistical_tests import dm_test

REPS, SEED = 10_000, 20261222


def ma(rng, n, theta):
    return np.convolve(rng.standard_normal(n + theta.size - 1), theta, mode="valid")


def cell(args):
    dgp, n, h, seed = args
    rng = np.random.default_rng(seed)
    rej = {"hac": 0, "self_normalized": 0}
    for _ in range(REPS):
        if dgp == "sqerr":
            e1, e2, loss = ma(rng, n, np.ones(h)), ma(rng, n, np.ones(h)), "squared"
        else:
            d = ma(rng, n, np.ones(h) if dgp == "flat" else 0.8 ** np.arange(h))
            e1, e2, loss = np.maximum(d, 0.0), np.maximum(-d, 0.0), "absolute"
        for vm in rej:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                p = dm_test(e1, e2, h=h, loss=loss, variance_method=vm).pvalue
            if not np.isfinite(p):
                raise ValueError(f"non-finite p-value in {args}")
            rej[vm] += p < 0.05
    return dgp, n, h, rej["hac"] / REPS, rej["self_normalized"] / REPS


if __name__ == "__main__":
    cells = [
        (g, n, h)
        for g in ("flat", "decay", "sqerr")
        for h in (2, 4, 8)
        for n in (50, 100, 200, 1000)
    ]
    cells += [("flat", 30, 29), ("decay", 30, 12), ("flat", 60, 12)]
    seeds = np.random.SeedSequence(SEED).generate_state(len(cells))
    with Pool(len(cells)) as pool:
        out = pool.map(cell, [(*c, int(s)) for c, s in zip(cells, seeds)])
    print(f"two-sided rejection rate at 5%, {REPS:,} samples per cell (s.e. 0.0022 at 0.05)")
    print("design | n | h | n/h | hac | self_normalized")
    for dgp, n, h, a, b in out:
        print(f"{dgp} | {n} | {h} | {n / h:.1f} | {a:.4f} | {b:.4f}")
