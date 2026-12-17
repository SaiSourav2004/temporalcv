"""KPSS on the Nelson-Plosser series: temporalcv.kpss_test against urca::ur.kpss and KPSS (1992).

Question: does kpss_test reproduce, for fixed truncation lag l = 0..8, the statistics that urca
computes on the Nelson-Plosser data (urca::nporg, exported by kpss_nporg.R), and so the values
KPSS (1992) tabulate for these series?
Data: data/nporg.csv (urca 1.3.4). Logs of every series except the bond yield, as in Nelson and
Plosser (1982). Deterministic.
Published values: KPSS Cowles Discussion Paper 979 (1991), Table 2 (PDF p. 27), as read from the
page image by the R1 paper check: real GNP, unemployment rate, CPI at l = 0 and l = 8.
Verdict depends on: agreement with kpss_nporg_R.out to the printed 3 decimals, and with the
published entries to their printed precision.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from temporalcv import kpss_test


PUBLISHED = {  # (series, regression): (value at l=0, value at l=8)
    ("gnp.r", "c"): (5.96, 0.78), ("gnp.r", "ct"): (0.630, 0.137),
    ("ur", "c"): (0.31, 0.09), ("ur", "ct"): (0.216, 0.061),
    ("cpi", "c"): (7.90, 0.99), ("cpi", "ct"): (1.85, 0.246),
}


def compare_published(df: pd.DataFrame) -> None:
    """Print temporalcv's statistic (4 dp) beside the KPSS-printed entries."""
    for (col, reg), pub in PUBLISHED.items():
        lx = np.log(df[col].dropna().to_numpy(dtype=float))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ours = [kpss_test(lx, regression=reg, nlags=lag).statistic for lag in (0, 8)]
        print(f"published {col:6s} {reg:2s}: l=0 {pub[0]} vs {ours[0]:.4f};  l=8 {pub[1]} vs {ours[1]:.4f}")


def main() -> None:
    df = pd.read_csv("data/nporg.csv")
    compare_published(df)
    for col in df.columns[1:]:
        x = df[col].dropna().to_numpy(dtype=float)
        lx = x if col == "bnd" else np.log(x)
        for reg, name in (("c", "eta_mu "), ("ct", "eta_tau")):
            stats = []
            for lag in range(9):
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")  # statsmodels p-value interpolation warnings
                    stats.append(kpss_test(lx, regression=reg, nlags=lag).statistic)
            print(f"{col:7s} n={len(lx):3d}  {name} l=0..8: " + " ".join(f"{s:.3f}" for s in stats))


if __name__ == "__main__":
    main()
