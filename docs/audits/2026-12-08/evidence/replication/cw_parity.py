"""Clark-West (h=1, squared loss): temporalcv.cw_test against forecastdom 0.1.1 cw_test (R).

Question: on the same nested-model forecasts, does cw_test reproduce the Clark & West (2007)
MSPE-adjusted t-statistic as computed by an independent implementation?
DGP: y_t = 0.2 x_t + e_t, n = 150; restricted forecast 0, unrestricted forecast b_hat x_t with
b_hat = 0.2 + N(0, 0.05^2) noise per t; default_rng(20261208).
Reference: forecastdom::cw_test(e1 = restricted, e2 = unrestricted, f1, f2) (lm t-stat, iid SE).
Verdict depends on: equality of the statistic (with and without the HLN factor at h=1).
"""

from __future__ import annotations

import os
import subprocess

import numpy as np
import pandas as pd

import temporalcv as t

RNG = np.random.default_rng(20261208)
LIBS = os.environ["R_LIBS"]  # must also hold forecastdom (see README)


def main() -> None:
    n = 150
    x = RNG.normal(size=n)
    y = 0.2 * x + RNG.normal(size=n)
    f_r = np.zeros(n)
    f_u = (0.2 + RNG.normal(scale=0.05, size=n)) * x
    e_r, e_u = y - f_r, y - f_u
    pd.DataFrame({"e_r": e_r, "e_u": e_u, "f_r": f_r, "f_u": f_u}).to_csv("data/cw_in.csv",
                                                                         index=False)
    r_code = ("library(forecastdom); d <- read.csv('data/cw_in.csv'); "
              "r <- cw_test(d$e_r, d$e_u, d$f_r, d$f_u); cat(sprintf('%.10f', r$statistic))")
    ref = float(subprocess.run(["Rscript", "-e", r_code], capture_output=True, text=True,
                               check=True, env={"R_LIBS": LIBS, "PATH": "/usr/bin"}).stdout)
    for hc in (True, False):
        ours = t.cw_test(e_u, e_r, f_u, f_r, h=1, harvey_correction=hc).statistic
        print(f"CW h=1 harvey_correction={hc}: temporalcv={ours:.10f}  forecastdom={ref:.10f}  "
              f"|diff|={abs(ours - ref):.2e}  |ours|/|ref|={abs(ours) / abs(ref):.6f}  "
              f"sqrt(n/(n-1))={np.sqrt(n / (n - 1)):.6f}")


if __name__ == "__main__":
    main()
