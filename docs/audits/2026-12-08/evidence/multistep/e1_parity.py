"""E1 parity: temporalcv.dm_test against R forecast::dm.test and statsmodels 0.15 on fixed data.

Question
    On five fixed datasets, how far are dm_test's statistic and p-value from R forecast::dm.test
    (default varestimator "acf" and the "bartlett" option) and from statsmodels'
    diebold_mariano_test (lags=h-1, harvey_adj=True)? Do the E1 prototype estimators reproduce R?

Data
    Five datasets drawn once with a fixed seed (MA(h-1) forecast errors), written to data/ so the
    R script reads the identical numbers. R is called through Rscript with R_LIBS taken from the environment.

The verdict depends on the max |diff| and max relative diff printed at the end.
statsmodels gives only two-sided p-values, so it is compared with dm_test(alternative="two-sided").
"""

from __future__ import annotations

import io
import os
import subprocess
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.stattools import diebold_mariano_test

from temporalcv.statistical_tests import dm_test

SEED = 7
HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
R_LIBS = os.environ.get("R_LIBS", "")  # set R_LIBS to a library with the forecast package
# id, n, h, theta pattern, sd of model-2 errors, loss, alternative
DATASETS = [
    ("ds1", 100, 1, "flat", 1.2, "squared", "two-sided"),
    ("ds2", 80, 2, "flat", 1.0, "squared", "two-sided"),
    ("ds3", 120, 4, "flat", 1.1, "squared", "two-sided"),
    ("ds4", 200, 8, "decay", 1.0, "squared", "less"),
    ("ds5", 60, 4, "flat", 1.3, "absolute", "greater"),
]


def make_errors(rng: np.random.Generator, n: int, h: int, pattern: str, sd2: float) -> np.ndarray:
    """Two independent MA(h-1) error series, shape (n, 2)."""
    theta = np.ones(h) if pattern == "flat" else 0.8 ** np.arange(h)
    out = np.empty((n, 2))
    for i, sd in enumerate((1.0, sd2)):
        out[:, i] = sd * np.convolve(rng.standard_normal(n + h - 1), theta, mode="valid")
    return out


def hln_stat(d: np.ndarray, h: int, kernel: str) -> float:
    """HLN-adjusted DM statistic with divisor-n autocovariances (rect or Bartlett h-1)."""
    n = d.size
    dd = d - d.mean()
    gam = np.array([np.dot(dd[k:], dd[: n - k]) / n for k in range(h)])
    w = np.ones(h - 1) if kernel == "rect" else 1 - np.arange(1, h) / h
    var = (gam[0] + 2 * np.dot(w, gam[1:])) / n
    return float(d.mean() / np.sqrt(var) * np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n))


def t_pvalue(stat: float, n: int, alternative: str) -> float:
    """p-value of a t(n-1) statistic for the given alternative."""
    if alternative == "two-sided":
        return float(2 * stats.t.sf(abs(stat), n - 1))
    return float(stats.t.cdf(stat, n - 1) if alternative == "less" else stats.t.sf(stat, n - 1))


def nw94_bandwidth(d: np.ndarray) -> float:
    """Real-valued NW (1994) Bartlett bandwidth, same formula as e1_dm_size.py."""
    n = d.size
    dd = d - d.mean()
    npre = int(np.floor(4 * (n / 100) ** (2 / 9)))
    sig = np.array([np.dot(dd[: n - j], dd[j:]) / n for j in range(npre + 1)])
    s0 = sig[0] + 2 * sig[1:].sum()
    s1 = 2 * np.dot(np.arange(1, npre + 1), sig[1:])
    return float(1.1447 * ((s1 / s0) ** 2) ** (1 / 3) * n ** (1 / 3))


def python_side(rng: np.random.Generator) -> pd.DataFrame:
    """Write datasets, compute every Python-side statistic."""
    DATA.mkdir(exist_ok=True)
    rows, man = [], []
    for ds_id, n, h, pat, sd2, loss, alt in DATASETS:
        e = make_errors(rng, n, h, pat, sd2)
        pd.DataFrame(e, columns=["e1", "e2"]).to_csv(
            DATA / f"{ds_id}.csv", index=False, float_format="%.17g"
        )
        e = pd.read_csv(DATA / f"{ds_id}.csv").to_numpy()  # use exactly what R reads
        man.append({"id": ds_id, "h": h, "loss": loss, "alternative": alt})
        d = np.abs(e[:, 0]) ** (1 if loss == "absolute" else 2) - np.abs(e[:, 1]) ** (
            1 if loss == "absolute" else 2
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dm_test(e[:, 0], e[:, 1], h=h, loss=loss, alternative=alt)
            r2 = dm_test(e[:, 0], e[:, 1], h=h, loss=loss, alternative="two-sided")
        crit = "mad" if loss == "absolute" else "mse"
        zero = np.zeros(n)
        sm = diebold_mariano_test(
            zero, -e[:, 0], -e[:, 1], lags=h - 1, criterion=crit, harvey_adj=True, horizon=h
        )
        sm_def = diebold_mariano_test(zero, -e[:, 0], -e[:, 1], criterion=crit, horizon=h)
        rect = hln_stat(d, h, "rect") if h > 1 else hln_stat(d, 1, "rect")
        bart = hln_stat(d, h, "bart") if h > 1 else rect
        rows.append(
            {
                "id": ds_id,
                "n": n,
                "h": h,
                "loss": loss,
                "alt": alt,
                "tcv_stat": r.statistic,
                "tcv_p": r.pvalue,
                "tcv_p2": r2.pvalue,
                "sm_stat": sm.statistic,
                "sm_p": sm.pvalue,
                "smdef_stat": sm_def.statistic,
                "smdef_p": sm_def.pvalue,
                "smdef_lags": sm_def.lags,
                "m2_stat": rect,
                "m2_p": t_pvalue(rect, n, alt),
                "m3_stat": bart,
                "m3_p": t_pvalue(bart, n, alt),
                "py_nw94_bw": nw94_bandwidth(d),
            }
        )
    pd.DataFrame(man).to_csv(DATA / "manifest.csv", index=False)
    return pd.DataFrame(rows)


def r_side() -> pd.DataFrame:
    """Run e1_parity.R and parse its CSV."""
    env = {**os.environ, "R_LIBS": R_LIBS}
    out = subprocess.run(
        ["Rscript", str(HERE / "e1_parity.R"), str(DATA)],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    print(out.stdout.strip().splitlines()[-1])
    return pd.read_csv(io.StringIO(out.stdout), comment="#")


def diff_line(label: str, a: pd.Series, b: pd.Series) -> None:
    """Print max absolute and max relative difference between two columns."""
    ad = (a - b).abs()
    rd = ad / b.abs()
    print(f"{label:<44} max|diff|={ad.max():.3e} (row {ad.idxmax()})  max rel={rd.max():.3e}")


def main() -> None:
    py = python_side(np.random.default_rng(SEED))
    df = py.merge(r_side(), on="id").set_index("id")
    pd.set_option("display.width", 200, "display.max_columns", 40)
    print(
        df[
            [
                "n",
                "h",
                "loss",
                "alt",
                "tcv_stat",
                "r_acf_stat",
                "r_bart_stat",
                "sm_stat",
                "smdef_stat",
                "smdef_lags",
            ]
        ].to_string(float_format=lambda x: f"{x:.6f}")
    )
    print(
        df[["tcv_p", "r_acf_p", "r_bart_p", "tcv_p2", "sm_p", "smdef_p", "m2_p", "m3_p"]].to_string(
            float_format=lambda x: f"{x:.6g}"
        )
    )
    print("\nDifferences (all five datasets)")
    diff_line("stat: tcv dm_test vs R acf (default)", df.tcv_stat, df.r_acf_stat)
    diff_line("p   : tcv dm_test vs R acf (default)", df.tcv_p, df.r_acf_p)
    diff_line("stat: tcv dm_test vs R bartlett", df.tcv_stat, df.r_bart_stat)
    diff_line("p   : tcv dm_test vs R bartlett", df.tcv_p, df.r_bart_p)
    diff_line("stat: tcv dm_test vs statsmodels lags=h-1,HLN", df.tcv_stat, df.sm_stat)
    diff_line("p   : tcv two-sided vs statsmodels lags=h-1,HLN", df.tcv_p2, df.sm_p)
    diff_line("stat: R bartlett vs statsmodels lags=h-1,HLN", df.r_bart_stat, df.sm_stat)
    diff_line("stat: prototype M2 rect vs R acf", df.m2_stat, df.r_acf_stat)
    diff_line("p   : prototype M2 rect vs R acf", df.m2_p, df.r_acf_p)
    diff_line("stat: prototype M3 Bartlett vs R bartlett", df.m3_stat, df.r_bart_stat)
    diff_line("p   : prototype M3 Bartlett vs R bartlett", df.m3_p, df.r_bart_p)
    diff_line("NW94 bandwidth: Python vs sandwich", df.py_nw94_bw, df.r_nw94_bw)
    h1 = df[df.h > 1]
    print("\nh > 1 rows only (ds2-ds5)")
    diff_line("stat: tcv dm_test vs R acf (default)", h1.tcv_stat, h1.r_acf_stat)
    diff_line("p   : tcv dm_test vs R acf (default)", h1.tcv_p, h1.r_acf_p)
    print("\nh = 1 row only (ds1)")
    diff_line(
        "stat: tcv dm_test vs R acf (default)",
        df.loc[["ds1"], "tcv_stat"],
        df.loc[["ds1"], "r_acf_stat"],
    )


if __name__ == "__main__":
    main()
