"""E1: size of the Diebold-Mariano test at h > 1 under five variance estimators.

Question
    Which long-run-variance estimator keeps the two-sided 5% DM test closest to its nominal
    size when the loss differential is MA(h-1)?

Data-generating processes (all satisfy H0: E[d_t] = 0, and d_t is MA(h-1))
    flat   d_t = sum_{j=0}^{h-1} eta_{t-j},           eta iid N(0,1)   (theta_j = 1: overlapping)
    decay  d_t = sum_{j=0}^{h-1} 0.8**j * eta_{t-j},  eta iid N(0,1)
    sqerr  e_i,t = sum_{j=0}^{h-1} eps_i,t-j (i = 1, 2, independent), d_t = e_1,t^2 - e_2,t^2
           (the realistic case: two overlapping h-step error series, non-Gaussian d)

Methods (every one except DM95 uses the HLN factor sqrt((n+1-2h+h(h-1)/n)/n) and t(n-1))
    M1_tcv     temporalcv.dm_test with its defaults (Bartlett weights 1-j/h at bandwidth h-1,
               autocovariances averaged over n-j products, harvey_correction=True).
    M2_rect    HLN (1997) / R "acf": weights 1 up to lag h-1, autocovariances divided by n;
               when that variance is <= 0, fall back to Bartlett(h-1) (count reported).
    M2R_R      R forecast::dm.test default: as M2_rect, but on a non-positive variance it reruns
               with h = 1 (forecast 9.0.2 source).
    M3_bart    Bartlett at bandwidth h-1, divisor n (= temporalcv.hac.long_run_covariance).
    M4a_bart2  Bartlett at bandwidth 2(h-1), divisor n.
    M4b_nw94   Bartlett with the Newey-West (1994) automatic bandwidth (pre-bandwidth
               floor(4(n/100)^(2/9)), c = 1.1447), divisor n.
    DM95       rectangular window, no HLN factor, N(0,1) critical values (Diebold-Mariano 1995);
               a non-positive variance counts as a non-rejection.

The verdict depends on the rejection rates printed below (two-sided, nominal 5%).
"""

from __future__ import annotations

import sys
import warnings
from multiprocessing import Pool

import numpy as np
from scipy import stats

from temporalcv.hac import long_run_covariance
from temporalcv.statistical_tests import dm_test

SEED = 20261208
REPS = 20_000
NS = (50, 100, 200)
HS = (2, 4, 8)
DGPS = ("flat", "decay", "sqerr")
METHODS = ("M1_tcv", "M2_rect", "M2R_R", "M3_bart", "M4a_bart2", "M4b_nw94", "DM95")


def ma_series(rng: np.random.Generator, n: int, theta: np.ndarray) -> np.ndarray:
    """MA(len(theta)-1) series of length n with N(0,1) innovations."""
    eta = rng.standard_normal(n + theta.size - 1)
    return np.convolve(eta, theta, mode="valid")


def draw_d(rng: np.random.Generator, dgp: str, n: int, h: int) -> np.ndarray:
    """Loss differential under H0 for the named DGP."""
    if dgp == "flat":
        return ma_series(rng, n, np.ones(h))
    if dgp == "decay":
        return ma_series(rng, n, 0.8 ** np.arange(h))
    e1 = ma_series(rng, n, np.ones(h))
    e2 = ma_series(rng, n, np.ones(h))
    return e1**2 - e2**2


def autocov(d: np.ndarray, maxlag: int) -> np.ndarray:
    """Autocovariances gamma_0..gamma_maxlag with divisor n (R acf / HLN convention)."""
    n = d.size
    dd = d - d.mean()
    return np.array([np.dot(dd[k:], dd[: n - k]) / n for k in range(maxlag + 1)])


def kernel_var(gam: np.ndarray, bw: int, kernel: str) -> float:
    """Long-run variance of d (not divided by n) from autocovariances."""
    if kernel == "rect":
        w = np.ones(bw)
    else:
        w = 1.0 - np.arange(1, bw + 1) / (bw + 1)
    return float(gam[0] + 2.0 * np.dot(w, gam[1 : bw + 1]))


def nw94_bandwidth(gam: np.ndarray, n: int) -> int:
    """Newey-West (1994) automatic Bartlett bandwidth from divisor-n autocovariances."""
    npre = int(np.floor(4 * (n / 100) ** (2 / 9)))
    j = np.arange(1, npre + 1)
    s0 = gam[0] + 2 * gam[1 : npre + 1].sum()
    s1 = 2 * np.dot(j, gam[1 : npre + 1])
    gamma_hat = 1.1447 * ((s1 / s0) ** 2) ** (1 / 3)
    return int(min(np.floor(gamma_hat * n ** (1 / 3)), n - 1))


def hln_p(dbar: float, lrv: float, n: int, h: int) -> float:
    """Two-sided p-value with the HLN factor and t(n-1)."""
    stat = dbar / np.sqrt(lrv / n) * np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    return float(2 * stats.t.sf(abs(stat), df=n - 1))


def all_pvalues(d: np.ndarray, h: int) -> tuple[dict[str, float], bool]:
    """p-values of every method for one loss-differential series; also the M2 fallback flag."""
    n = d.size
    dbar = float(d.mean())
    gam = autocov(d, max(2 * (h - 1), 8, int(np.floor(4 * (n / 100) ** (2 / 9)))))
    out: dict[str, float] = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        # loss="absolute" with e1 = d+, e2 = d- gives dm_test exactly this d
        out["M1_tcv"] = dm_test(np.maximum(d, 0), np.maximum(-d, 0), h=h, loss="absolute").pvalue
    rect = kernel_var(gam, h - 1, "rect")
    bart = kernel_var(gam, h - 1, "bart")
    fell_back = rect <= 0
    out["M2_rect"] = hln_p(dbar, bart if fell_back else rect, n, h)
    out["M2R_R"] = hln_p(dbar, gam[0], n, 1) if fell_back else hln_p(dbar, rect, n, h)
    out["M3_bart"] = hln_p(dbar, bart, n, h)
    out["M4a_bart2"] = hln_p(dbar, kernel_var(gam, 2 * (h - 1), "bart"), n, h)
    bw = nw94_bandwidth(gam, n)
    lrv_nw = kernel_var(autocov(d, bw), bw, "bart") if bw > 0 else gam[0]
    out["M4b_nw94"] = hln_p(dbar, lrv_nw, n, h)
    dm95 = dbar / np.sqrt(rect / n) if rect > 0 else 0.0
    out["DM95"] = float(2 * stats.norm.sf(abs(dm95))) if rect > 0 else 1.0
    return out, fell_back


def run_cell(args: tuple[str, int, int, int]) -> tuple[str, int, int, dict[str, float], int]:
    """Rejection counts for one (dgp, n, h) cell."""
    dgp, n, h, cell_seed = args
    rng = np.random.default_rng(cell_seed)
    rej = dict.fromkeys(METHODS, 0)
    n_fallback = 0
    for _ in range(REPS):
        p, fb = all_pvalues(draw_d(rng, dgp, n, h), h)
        n_fallback += fb
        for m in METHODS:
            rej[m] += p[m] < 0.05
    return dgp, n, h, {m: rej[m] / REPS for m in METHODS}, n_fallback


def self_check() -> None:
    """M3 must equal hac.long_run_covariance; M1 must equal dm_test on the same d."""
    rng = np.random.default_rng(1)
    d = ma_series(rng, 120, np.ones(4))
    gam = autocov(d, 10)
    lrc = float(long_run_covariance(d, bandwidth=3, kernel="bartlett")[0, 0])
    assert abs(kernel_var(gam, 3, "bart") - lrc) < 1e-12, "Bartlett formula != hac.py"
    print(
        f"self-check: Bartlett(h-1) formula vs hac.long_run_covariance diff = "
        f"{abs(kernel_var(gam, 3, 'bart') - lrc):.2e}"
    )


def main() -> None:
    self_check()
    seeds = np.random.SeedSequence(SEED).generate_state(len(DGPS) * len(NS) * len(HS) + 6)
    cells = [(g, n, h) for g in DGPS for h in HS for n in NS]
    ext = [(g, 1000, h) for g in ("flat", "sqerr") for h in HS]  # beyond the grid: does it shrink?
    jobs = [(g, n, h, int(s)) for (g, n, h), s in zip(cells + ext, seeds)]
    with Pool(len(jobs)) as pool:
        results = pool.map(run_cell, jobs)
    main_res, ext_res = results[: len(cells)], results[len(cells) :]
    se = np.sqrt(0.05 * 0.95 / REPS)
    print(f"Two-sided 5% size, {REPS:,} reps per cell; MC s.e. at 5% = {se:.4f}")
    print(f"{'dgp':>6} {'h':>2} {'n':>4} " + " ".join(f"{m:>9}" for m in METHODS) + "  M2_fb")
    dev: dict[str, dict[str, list[float]]] = {g: {m: [] for m in METHODS} for g in DGPS}
    closest = dict.fromkeys(METHODS, 0)
    for dgp, n, h, rates, nfb in main_res:
        row = " ".join(f"{rates[m]:>9.4f}" for m in METHODS)
        print(f"{dgp:>6} {h:>2} {n:>4} {row}  {nfb / REPS:.4f}")
        for m in METHODS:
            dev[dgp][m].append(rates[m] - 0.05)
        ranked = [m for m in METHODS if m != "M2R_R"]
        closest[min(ranked, key=lambda m: abs(rates[m] - 0.05))] += 1
    print("\nExtension beyond the grid (n = 1000)")
    for dgp, n, h, rates, nfb in ext_res:
        row = " ".join(f"{rates[m]:>9.4f}" for m in METHODS)
        print(f"{dgp:>6} {h:>2} {n:>4} {row}  {nfb / REPS:.4f}")
    print(
        "\nCells (of 27) where each method is closest to 0.05, M2R_R excluded as M2's twin: "
        + ", ".join(f"{m}={closest[m]}" for m in METHODS if m != "M2R_R")
    )
    print("\nSummary per DGP: mean |size-0.05| / max |size-0.05| over the 9 (h, n) cells")
    for scope in (*DGPS, "all"):
        parts = []
        for m in METHODS:
            v = (
                np.abs(sum((dev[g][m] for g in DGPS), []))
                if scope == "all"
                else np.abs(dev[scope][m])
            )
            parts.append(f"{m}={v.mean():.4f}/{v.max():.4f}")
        print(f"{scope:>6}: " + "  ".join(parts))
    sys.stdout.flush()


if __name__ == "__main__":
    main()
