"""Pesaran-Timmermann 2-class: temporalcv.pt_test against statsmodels and a Pearson chi-square.

Question: on the same direction data, does pt_test match statsmodels 0.15.0's
pesaran_timmermann and the PT (1992) identity PT^2 ~= n * phi^2 (2x2 Pearson chi-square / n)?
DGP: actual ~ N(0,1), predicted = actual + N(0, 1.5^2), n = 60 and 500; default_rng(20261208).
Verdict depends on: whether pt_test's statistic equals the reference (it should, after the audit's
2-class variance repair: subtract V(P*), divide its last term by n^2).
"""

from __future__ import annotations

import numpy as np
from scipy.stats import chi2_contingency
from statsmodels.stats.diagnostic import pesaran_timmermann

import temporalcv as t

RNG = np.random.default_rng(20261208)


def main() -> None:
    for n in (60, 500):
        a = RNG.normal(size=n)
        p = a + RNG.normal(scale=1.5, size=n)
        ours = t.pt_test(a, p)
        sm = pesaran_timmermann(a > 0, p > 0)
        table = np.array([[np.sum((a > 0) & (p > 0)), np.sum((a > 0) & (p <= 0))],
                          [np.sum((a <= 0) & (p > 0)), np.sum((a <= 0) & (p <= 0))]])
        chi2 = chi2_contingency(table, correction=False)[0]
        print(f"n={n}: temporalcv PT={ours.statistic:.4f}  statsmodels PT={sm.statistic:.4f}  "
              f"sqrt(Pearson chi2)={np.sqrt(chi2):.4f}")


if __name__ == "__main__":
    main()
