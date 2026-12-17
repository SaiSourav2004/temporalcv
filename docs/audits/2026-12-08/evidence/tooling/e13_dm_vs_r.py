"""E13: how closely does temporalcv's dm_test agree with R forecast::dm.test on identical data?

Question: C proposes rtol ~ 1e-6 (06_tests.md:77-85) and |dstat| < 1e-10 (04:777) for a
same-data comparison with R. Which tolerance is justified, and is exact agreement possible?
Data (seed 20261208, numpy default_rng), written by Python as raw float64 and read by R with
readBin, so both sides see bit-identical inputs (checked through R's %a echo):
  iid_equal      n=100  e1, e2 ~ N(0,1)
  model1_better  n=100  N(0,.5) vs N(0,1.5)                  (small p-values)
  ma3_biased     n=100  MA(3) errors, e2 shifted by +0.3      (serial correlation as at h=4)
  ma1_n500       n=500  MA(1) errors, e2 scaled by 1.1
  small_n30      n=30   N(0,1) vs N(0,1.5)
  extreme        n=200  N(0,.2) vs N(0,2)                    (p-values far below 1e-16)
Grid: h in {1,2,4} x loss {absolute, squared} x alternative {two-sided, less, greater};
R is run with both varestimator="acf" (its default) and "bartlett".
Three numpy re-implementations isolate the cause of any difference: R's acf estimator, R's
bartlett estimator (both autocovariances /n), and temporalcv's (Bartlett weights 1-j/h,
autocovariances /(n-j)). The verdict depends on whether the residual gap is round-off
(~1e-15) or an estimator difference (>= 1e-3), and on how p-values are formed.
"""

import os
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy import stats

from temporalcv.statistical_tests import dm_test

ST = Path(__file__).resolve().parent
DATA = Path(os.environ["WORK"]) / "e13_data"
R_LIBS = os.environ["R_LIBS"]
SEED = 20261208
ALT_PY = {"two.sided": "two-sided", "less": "less", "greater": "greater"}
LOSS = {1: "absolute", 2: "squared"}


def ma(rng: np.random.Generator, n: int, theta: list[float]) -> np.ndarray:
    eps = rng.normal(size=n + len(theta) - 1)
    w = np.asarray(theta) / np.sqrt(np.sum(np.square(theta)))
    return np.convolve(eps, w, mode="valid")


def make_cases() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    rng = np.random.default_rng(SEED)
    return {
        "iid_equal": (rng.normal(0, 1, 100), rng.normal(0, 1, 100)),
        "model1_better": (rng.normal(0, 0.5, 100), rng.normal(0, 1.5, 100)),
        "ma3_biased": (ma(rng, 100, [1, 0.8, 0.6, 0.4]), ma(rng, 100, [1, 0.8, 0.6, 0.4]) + 0.3),
        "ma1_n500": (ma(rng, 500, [1, 0.5]), 1.1 * ma(rng, 500, [1, 0.5])),
        "small_n30": (rng.normal(0, 1, 30), rng.normal(0, 1.5, 30)),
        "extreme": (rng.normal(0, 0.2, 200), rng.normal(0, 2, 200)),
    }


def write_and_run_r(cases: dict[str, tuple[np.ndarray, np.ndarray]]) -> list[dict[str, str]]:
    DATA.mkdir(exist_ok=True)
    lines = ["case,n"]
    for name, (e1, e2) in cases.items():
        np.concatenate([e1, e2]).astype("<f8").tofile(DATA / f"{name}.bin")
        lines.append(f"{name},{len(e1)}")
    (DATA / "manifest.csv").write_text("\n".join(lines) + "\n")
    env = {**os.environ, "R_LIBS": R_LIBS}
    out = subprocess.run(["Rscript", str(ST / "e13_r_dm.R"), str(DATA)], env=env,
                         capture_output=True, text=True, check=True)
    print(out.stdout.strip())
    echo = read_csv(DATA / "r_echo.csv")
    for name, (e1, e2) in cases.items():
        r1 = np.array([float.fromhex(r["e1"]) for r in echo if r["case"] == name])
        r2 = np.array([float.fromhex(r["e2"]) for r in echo if r["case"] == name])
        assert np.array_equal(r1, e1) and np.array_equal(r2, e2), f"data mismatch in {name}"
    print("Data check: R read every value bit-identically (via %a echo).")
    return read_csv(DATA / "r_dm.csv")


def read_csv(path: Path) -> list[dict[str, str]]:
    raw = path.read_text().splitlines()
    head = [h.strip('"') for h in raw[0].split(",")]
    return [dict(zip(head, (v.strip('"') for v in line.split(",")))) for line in raw[1:]]


def reimpl(d: np.ndarray, h: int, kind: str) -> float:
    """HLN-adjusted DM statistic with one of three long-run variance estimators."""
    n, dm = len(d), d - d.mean()
    lags = range(1, h)
    if kind == "tcv":  # temporalcv: Bartlett 1 - j/h, autocovariance sum/(n-j)
        g = [np.mean(dm[j:] * dm[:-j]) for j in lags]
        w = [1 - j / h for j in lags]
    else:  # R: autocovariance sum/n; acf = rectangular, bartlett = 1 - j/h
        g = [np.sum(dm[j:] * dm[:-j]) / n for j in lags]
        w = [1.0 if kind == "acf" else 1 - j / h for j in lags]
    var = (np.mean(dm**2) + 2 * sum(wi * gi for wi, gi in zip(w, g))) / n
    k = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    return float(d.mean() / np.sqrt(var) * k)


def p_sf(stat: float, n: int, alt: str) -> float:
    """p-value from the survival function (no 1 - cdf cancellation)."""
    t = stats.t(df=n - 1)
    return {"two.sided": 2 * t.sf(abs(stat)), "less": t.cdf(stat), "greater": t.sf(stat)}[alt]


def rel(a: float, b: float) -> float:
    return abs(a - b) / abs(b) if b != 0 else (0.0 if a == 0 else float("inf"))


def main() -> None:
    import temporalcv

    print(f"temporalcv {temporalcv.__version__} ({temporalcv.__file__}); numpy {np.__version__}")
    cases = make_cases()
    rrows = write_and_run_r(cases)
    fell = [r for r in rrows if r["fell_back_to_h1"] == "TRUE"]
    print(f"R rows: {len(rrows)}; rows where R fell back to h=1 (negative variance): {len(fell)}")
    for r in fell:
        print(f"   fell back: {r['case']} h={r['h']} power={r['power']} {r['varestimator']}")

    recs = []
    for r in rrows:
        e1, e2 = cases[r["case"]]
        h, power, alt, ve = int(r["h"]), int(r["power"]), r["alternative"], r["varestimator"]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = dm_test(e1, e2, h=h, loss=LOSS[power], alternative=ALT_PY[alt])
        d = np.abs(e1) ** power - np.abs(e2) ** power
        recs.append(dict(case=r["case"], n=len(e1), h=h, power=power, alt=alt, ve=ve,
                         fell=r["fell_back_to_h1"] == "TRUE",
                         r_stat=float.fromhex(r["statistic"]), r_p=float.fromhex(r["pvalue"]),
                         t_stat=res.statistic, t_p=res.pvalue,
                         re_r=reimpl(d, 1 if r["fell_back_to_h1"] == "TRUE" else h, ve),
                         re_t=reimpl(d, h, "tcv")))
    report(recs)


def report(recs: list[dict]) -> None:
    print("\n(1) temporalcv dm_test vs R dm.test, max over 6 cases x 2 losses x 3 alternatives")
    print(f"{'h':>2} {'R varest':>9} {'max|dstat|':>11} {'max rel stat':>13} "
          f"{'max|dp|':>10} {'max rel p':>10}")
    for h in (1, 2, 4):
        for ve in ("acf", "bartlett"):
            sub = [x for x in recs if x["h"] == h and x["ve"] == ve and not x["fell"]]
            ds = max(abs(x["t_stat"] - x["r_stat"]) for x in sub)
            rs = max(rel(x["t_stat"], x["r_stat"]) for x in sub)
            dp = max(abs(x["t_p"] - x["r_p"]) for x in sub)
            rp = max(rel(x["t_p"], x["r_p"]) for x in sub)
            print(f"{h:>2} {ve:>9} {ds:11.3e} {rs:13.3e} {dp:10.3e} {rp:10.3e}   ({len(sub)} rows)")

    print("\n(2) Cause check: numpy re-implementations vs the libraries (max rel. stat diff)")
    for ve in ("acf", "bartlett"):
        m = max(rel(x["re_r"], x["r_stat"]) for x in recs if x["ve"] == ve)
        print(f"   R {ve:>8} formula (autocov /n) re-impl vs R dm.test({ve}): {m:.3e}")
    m = max(rel(x["re_t"], x["t_stat"]) for x in recs if x["ve"] == "acf")
    print(f"   temporalcv formula (Bartlett, autocov /(n-j)) re-impl vs dm_test: {m:.3e}")
    m = max(rel(x["re_t"], x["re_r"]) for x in recs if x["ve"] == "bartlett" and x["h"] > 1)
    print(f"   temporalcv re-impl vs R-bartlett re-impl, h>1 (divisor effect only): {m:.3e}")

    print("\n(2b) Share of rows passing np.isclose(temporalcv, R) at candidate tolerances")
    tols = [(1e-6, 0.0), (1e-10, 0.0), (1e-10, 1e-15)]
    print(f"{'h':>2} {'R varest':>9} " + " ".join(f"{f'stat r{r:g} a{a:g}':>17}" for r, a in tols)
          + " " + " ".join(f"{f'p r{r:g} a{a:g}':>14}" for r, a in tols))
    for h in (1, 2, 4):
        for ve in ("acf", "bartlett"):
            sub = [x for x in recs if x["h"] == h and x["ve"] == ve]
            cs = [sum(np.isclose(x["t_stat"], x["r_stat"], rtol=r, atol=a) for x in sub)
                  for r, a in tols]
            cp = [sum(np.isclose(x["t_p"], x["r_p"], rtol=r, atol=a) for x in sub)
                  for r, a in tols]
            print(f"{h:>2} {ve:>9} " + " ".join(f"{f'{c}/{len(sub)}':>17}" for c in cs)
                  + " " + " ".join(f"{f'{c}/{len(sub)}':>14}" for c in cp))

    print("\n(3) h=1 p-values: where does the relative p difference come from?")
    h1 = [x for x in recs if x["h"] == 1 and x["ve"] == "acf"]
    for x in sorted(h1, key=lambda x: x["r_p"])[:6]:
        sf = p_sf(x["t_stat"], x["n"], x["alt"])
        print(f"   {x['case']:>13} power={x['power']} {x['alt']:>9}: R p={x['r_p']:.6e} "
              f"temporalcv p={x['t_p']:.6e} sf-based p={sf:.6e} "
              f"rel(tcv,R)={rel(x['t_p'], x['r_p']):.2e} rel(sf,R)={rel(sf, x['r_p']):.2e}")
    big = [x for x in h1 if x["r_p"] >= 1e-6]
    print(f"   rows with R p >= 1e-6: {len(big)}; max rel p diff "
          f"{max(rel(x['t_p'], x['r_p']) for x in big):.3e}; max |dp| "
          f"{max(abs(x['t_p'] - x['r_p']) for x in h1):.3e} (all h=1 rows)")
    norm = max(abs(x["t_p"] - p_norm(x)) for x in h1)
    print(f"   if temporalcv used N(0,1) instead of t(n-1) at h=1: max |dp| vs its own t p = "
          f"{norm:.3e}  (the two libraries agree on t(n-1); this rules it out as a cause)")

    print("\n(4) h>1 detail, squared loss, two-sided (stat: temporalcv / R-acf / R-bartlett)")
    for x in recs:
        if x["h"] > 1 and x["power"] == 2 and x["alt"] == "two.sided" and x["ve"] == "acf":
            bart = next(y for y in recs if y["ve"] == "bartlett" and all(
                y[k] == x[k] for k in ("case", "h", "power", "alt")))
            tag = " (R acf fell back to h=1)" if x["fell"] else ""
            print(f"   {x['case']:>13} h={x['h']}: {x['t_stat']:+.6f} / {x['r_stat']:+.6f} / "
                  f"{bart['r_stat']:+.6f}   p: {x['t_p']:.4f} / {x['r_p']:.4f} / "
                  f"{bart['r_p']:.4f}{tag}")


def p_norm(x: dict) -> float:
    s = x["t_stat"]
    return {"two.sided": 2 * stats.norm.sf(abs(s)), "less": stats.norm.cdf(s),
            "greater": stats.norm.sf(s)}[x["alt"]]


if __name__ == "__main__":
    print(f"python {sys.version.split()[0]}")
    main()
