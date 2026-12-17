"""Same-input parity of DM, HAC, ADF and PP against R (forecast, sandwich, urca), statsmodels, arch.

Question: on identical inputs, which temporalcv paths already match an independent
implementation (status "replicable now"/"parity only") and which differ (status "after repair")?
DGP: e1, e2 = MA(3) Gaussian errors (n=120, seed 20261208) with e2 scaled by 1.2; x = AR(1)
phi=0.6, n=200, same generator. Nelson-Plosser log real GNP from data/nporg.csv (urca::nporg).
Reference: r_parity.R (forecast 9.0.2, sandwich 3.1-3, urca 1.3-4), statsmodels 0.15.0, arch 9.0.0.
Verdict depends on: agreement to ~1e-8 (same formula) versus a visible gap (different formula).
Bandwidth convention: temporalcv lag-truncation L corresponds to sandwich bw = L + 1.
"""

from __future__ import annotations

import os
import subprocess
import warnings

import numpy as np
import pandas as pd
from arch.unitroot import ADF, PhillipsPerron
from statsmodels.tsa.stattools import diebold_mariano_test

import temporalcv as t

RNG = np.random.default_rng(20261208)


def ma3(n: int) -> np.ndarray:
    """MA(3) series with unit innovations."""
    u = RNG.normal(size=n + 3)
    return u[3:] + 0.6 * u[2:-1] + 0.4 * u[1:-2] + 0.2 * u[:-3]


def make_inputs() -> pd.DataFrame:
    """Write the shared input file for R."""
    n = 200
    x = np.zeros(n)
    eps = RNG.normal(size=n)
    for i in range(1, n):
        x[i] = 0.6 * x[i - 1] + eps[i]
    e1 = np.full(n, np.nan)
    e2 = np.full(n, np.nan)
    e1[:120], e2[:120] = ma3(120), 1.2 * ma3(120)
    df = pd.DataFrame({"e1": e1, "e2": e2, "x": x})
    df.to_csv("data/r_parity_in.csv", index=False, na_rep="NA")
    return df


def run_r() -> dict[str, float]:
    """Run r_parity.R and parse key=value lines."""
    out = subprocess.run(["Rscript", "r_parity.R"], capture_output=True, text=True, check=True,
                         env={"R_LIBS": os.environ["R_LIBS"],
                              "PATH": "/usr/bin:/usr/local/bin"})
    return {k: float(v) for k, v in (ln.split("=") for ln in out.stdout.split())}


def main() -> None:
    df = make_inputs()
    ref = run_r()
    e1, e2 = df.e1.dropna().to_numpy(), df.e2.dropna().to_numpy()
    y = np.zeros_like(e1)
    for h in (1, 4):
        ours = t.dm_test(e1, e2, h=h, harvey_correction=True).statistic
        sm = diebold_mariano_test(y, y - e1, y - e2, horizon=h, harvey_adj=True, lags=h - 1)
        print(f"DM h={h}: temporalcv={ours:.6f}  R acf={ref[f'dm_h{h}_acf']:.6f}  "
              f"R bartlett={ref[f'dm_h{h}_bartlett']:.6f}  statsmodels(lags=h-1)={sm.statistic:.6f}")
    x = df.x.to_numpy()
    for k, rk in (("bartlett", "Bartlett"), ("parzen", "Parzen"),
                  ("quadratic_spectral", "QuadraticSpectral")):
        ours = float(np.asarray(t.long_run_covariance(x, bandwidth=4, kernel=k)).ravel()[0])
        print(f"LRV {k:18s} L=4: temporalcv={ours:.10f}  sandwich lrvar(bw=5)*n={ref[f'lrvar_{rk}_bw5']:.10f}")
    print(f"bandwidth andrews/bartlett: temporalcv={t.optimal_bandwidth(x, method='andrews')}  "
          f"sandwich bwAndrews={ref['bwAndrews_bartlett']:.4f} (bw = L+1 convention)")
    print(f"bandwidth newey_west/bartlett: temporalcv={t.optimal_bandwidth(x, method='newey_west')}  "
          f"sandwich bwNeweyWest={ref['bwNeweyWest_bartlett']:.4f}")
    g = np.log(pd.read_csv("data/nporg.csv")["gnp.r"].dropna().to_numpy())
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        adf = t.adf_test(g, max_lags=2, regression="ct").statistic
        pp = t.pp_test(g, regression="ct").statistic
    print(f"ADF NP real GNP ct k=2: temporalcv={adf:.6f}  urca ur.df={ref['urdf_gnpr_trend_lag2']:.6f}  "
          f"arch ADF={ADF(g, lags=2, trend='ct').stat:.6f}")
    print(f"PP  NP real GNP ct:     temporalcv={pp:.6f}  urca ur.pp(short)={ref['urpp_gnpr_trend_Zt_short']:.6f}  "
          f"arch PhillipsPerron={PhillipsPerron(g, trend='ct').stat:.6f}  "
          f"(DF with 0 lags = {ADF(g, lags=0, trend='ct').stat:.6f})")


if __name__ == "__main__":
    main()
