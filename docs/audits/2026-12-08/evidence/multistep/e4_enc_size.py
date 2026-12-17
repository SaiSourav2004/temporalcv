"""E4: size of the forecast-encompassing test at h > 1: current code, Bartlett sandwich, MHLN.

Question
    Under H0 "forecast A encompasses B" with overlapping h-step errors, which fix keeps the 5%
    test closest to nominal size: the regression with a Bartlett(h-1) HAC sandwich
    (temporalcv.hac.newey_west_covariance) or the MHLN statistic of Harvey, Leybourne and
    Newbold (1998)?

Data-generating process (H0 holds exactly: E[e_A,t (e_A,t - e_B,t)] = 0)
    e_A,t = sum_{j<h} eps_t-j / sqrt(h),   u_t = sum_{j<h} v_t-j / sqrt(h),   e_B,t = e_A,t + u_t,
    y_t ~ N(0,1), f_A = y - e_A, f_B = y - e_B (theta_j = 1: overlapping h-step errors).
    gauss: eps, v independent N(0,1).
    t5   : (eps_t, v_t) = (z1, z2) * sqrt(3/chi2_5) shared per t: uncorrelated but dependent,
           unit variance, heavy tails (the non-normal case behind HLN 1998's MHLN).

Methods (5% level; "2s" two-sided, "1s" one-sided against lambda > 0)
    cur      forecast_encompassing_test(y, f_A, f_B, h) as shipped (two-sided default and
             alternative="a-encompasses-b").
    sand     same regression e_A = a + lambda (f_B - f_A); covariance from
             hac.newey_west_covariance(residuals, X, bandwidth=h-1, kernel="bartlett"); t(n-2).
    mhln     d_t = e_A,t (e_A,t - e_B,t); HLN factor; rectangular variance up to lag h-1
             (divisor n); t(n-1). Thesis eq. (3.42). Bartlett(h-1) fallback when the variance
             is <= 0 (count reported).
    mhln_b   ablation: MHLN with the Bartlett(h-1) variance instead of the rectangular one.
"""

from __future__ import annotations

import warnings
from multiprocessing import Pool

import numpy as np
from scipy import stats

from temporalcv.hac import newey_west_covariance
from temporalcv.statistical_tests import forecast_encompassing_test

SEED = 20261210
REPS = 10_000
NS = (50, 100, 200)
HS = (2, 4)
COLS = ("cur_2s", "cur_1s", "sand_2s", "sand_1s", "mhln_2s", "mhln_1s", "mhlnb_2s", "mhlnb_1s")


def innovations(rng: np.random.Generator, m: int, dgp: str) -> tuple[np.ndarray, np.ndarray]:
    """Two unit-variance innovation series, Gaussian or bivariate t5 with a shared scale."""
    z = rng.standard_normal((2, m))
    if dgp == "t5":
        z = z * np.sqrt(3.0 / rng.chisquare(5, m))
    return z[0], z[1]


def draw(rng: np.random.Generator, n: int, h: int, dgp: str) -> tuple[np.ndarray, ...]:
    """Actuals and the two forecasts under H0."""
    eps, v = innovations(rng, n + h - 1, dgp)
    kern = np.ones(h) / np.sqrt(h)
    e_a = np.convolve(eps, kern, mode="valid")
    e_b = e_a + np.convolve(v, kern, mode="valid")
    y = rng.standard_normal(n)
    return y, y - e_a, y - e_b


def mhln(e_a: np.ndarray, e_b: np.ndarray, h: int, kernel: str) -> tuple[float, bool]:
    """MHLN statistic (HLN factor applied) and whether the rectangular variance fell back."""
    d = e_a * (e_a - e_b)
    n = d.size
    dd = d - d.mean()
    gam = np.array([np.dot(dd[k:], dd[: n - k]) / n for k in range(h)])
    bart = gam[0] + 2 * np.dot(1 - np.arange(1, h) / h, gam[1:])
    var = gam[0] + 2 * gam[1:].sum() if kernel == "rect" else bart
    fell_back = kernel == "rect" and var <= 0
    if fell_back:
        var = bart
    return float(d.mean() / np.sqrt(var / n) * np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)), (
        fell_back
    )


def sandwich_t(y: np.ndarray, f_a: np.ndarray, f_b: np.ndarray, h: int) -> float:
    """t-statistic for lambda with the Bartlett(h-1) Newey-West sandwich."""
    x = np.column_stack([np.ones(y.size), f_b - f_a])
    e_a = y - f_a
    beta = np.linalg.lstsq(x, e_a, rcond=None)[0]
    cov = newey_west_covariance(e_a - x @ beta, x, bandwidth=h - 1, kernel="bartlett").covariance
    return float(beta[1] / np.sqrt(cov[1, 1]))


def rejections(y: np.ndarray, f_a: np.ndarray, f_b: np.ndarray, h: int) -> tuple[dict, bool]:
    """Reject (True/False) for each column at 5%."""
    n = y.size
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        p2 = forecast_encompassing_test(y, f_a, f_b, h=h).pvalue
        p1 = forecast_encompassing_test(y, f_a, f_b, h=h, alternative="a-encompasses-b").pvalue
    ts = sandwich_t(y, f_a, f_b, h)
    tm, fb = mhln(y - f_a, y - f_b, h, "rect")
    tb, _ = mhln(y - f_a, y - f_b, h, "bart")
    c2r, c1r = stats.t.ppf(0.975, n - 2), stats.t.ppf(0.95, n - 2)
    c2m, c1m = stats.t.ppf(0.975, n - 1), stats.t.ppf(0.95, n - 1)
    rej = {
        "cur_2s": p2 < 0.05,
        "cur_1s": p1 < 0.05,
        "sand_2s": abs(ts) > c2r,
        "sand_1s": ts > c1r,
        "mhln_2s": abs(tm) > c2m,
        "mhln_1s": tm > c1m,
        "mhlnb_2s": abs(tb) > c2m,
        "mhlnb_1s": tb > c1m,
    }
    return rej, fb


def run_cell(args: tuple[str, int, int, int]) -> tuple[str, int, int, dict[str, float], float]:
    """Rejection rates for one (dgp, n, h) cell."""
    dgp, n, h, seed = args
    rng = np.random.default_rng(seed)
    count = dict.fromkeys(COLS, 0)
    nfb = 0
    for _ in range(REPS):
        rej, fb = rejections(*draw(rng, n, h, dgp), h)
        nfb += fb
        for c in COLS:
            count[c] += rej[c]
    return dgp, n, h, {c: count[c] / REPS for c in COLS}, nfb / REPS


def scale_check() -> None:
    """The fixes must not depend on the units of y; the current code does (h = 4)."""
    rng = np.random.default_rng(11)
    y, f_a, f_b = draw(rng, 200, 4, "gauss")
    for s in (0.01, 1.0, 100.0):
        cur = forecast_encompassing_test(y * s, f_a * s, f_b * s, h=4).statistic
        sand = sandwich_t(y * s, f_a * s, f_b * s, 4)
        m, _ = mhln((y - f_a) * s, (y - f_b) * s, 4, "rect")
        print(f"scale {s:>6}: current t={cur:12.4f}  sandwich t={sand:.6f}  MHLN={m:.6f}")


def main() -> None:
    scale_check()
    cells = [(g, n, h) for g in ("gauss", "t5") for h in HS for n in NS]
    seeds = np.random.SeedSequence(SEED).generate_state(len(cells))
    with Pool(len(cells)) as pool:
        res = pool.map(run_cell, [(*c, int(s)) for c, s in zip(cells, seeds)])
    print(
        f"\nRejection rate under H0 at 5%, {REPS:,} reps per cell; MC s.e. at 0.05 = "
        f"{np.sqrt(0.0475 / REPS):.4f}"
    )
    print(f"{'dgp':>5} {'h':>2} {'n':>4} " + " ".join(f"{c:>9}" for c in COLS) + "  mhln_fb")
    for dgp, n, h, r, fb in res:
        print(f"{dgp:>5} {h:>2} {n:>4} " + " ".join(f"{r[c]:>9.4f}" for c in COLS) + f"  {fb:.4f}")
    for side in ("2s", "1s"):
        for m in ("sand", "mhln", "mhlnb"):
            dev = np.array([abs(r[f"{m}_{side}"] - 0.05) for *_, r, _ in res])
            print(f"{m}_{side}: mean |size-0.05| = {dev.mean():.4f}, max = {dev.max():.4f}")


if __name__ == "__main__":
    main()
