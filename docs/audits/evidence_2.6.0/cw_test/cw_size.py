"""Size of the Clark-West test at h > 1 under candidate variances, on the same draws (#175).

Run with PYTHONPATH pointing at the temporalcv source whose ``cw_test`` fills the column
"cw_test"; the other columns are computed here from the adjusted loss differential.

Designs:
  A. The design of #175: y white noise; the target is the sum of its next h values; the restricted
     forecast is 0; the unrestricted forecast is a rolling regression (window 120) of the target
     on a constant and an AR(1) predictor (0.9) independent of y. h in {1, 4, 8}; P in {100, 400}
     forecasts; 2,000 samples per cell.
  B. Clark and West (2007), DGP 2 of section 6.1 (pseudo-macro, size: the z coefficients are 0),
     rolling regressions with R = 80, horizon 4, P in {40, 80, 120, 160}, P - h + 1 forecasts;
     4,000 samples per cell (the paper: 10,000). Their Table 6, panel A.3, reports MSPE-adjusted
     sizes 0.156, 0.118, 0.106, 0.105 at nominal 0.10 for the four P.

Variances of the mean of the adjusted differential f (n = number of forecasts):
  cw_test   the function on PYTHONPATH, alternative="less" (the larger model more accurate)
  cw_test clark_west  the same with variance_method="clark_west" (2.6.0 on; "n/a" before)
  NW 1.5h   Newey-West, bandwidth m = 1.5h, weights 1 - j/(m + 1), divisor n; the sample variance
            at h = 1 (the paper's section 5)
  NW S=1.5h the Bartlett kernel read with Andrews' bandwidth S = 1.5h: weights 1 - j/S, j < S
  unit+HLN  dm_test's variance: unit weights to lag h - 1, divisor n (Bartlett 1 - j/h if not
            positive), and the factor of Harvey, Leybourne and Newbold (1997)
  NW+HLN    NW 1.5h with that factor
All: one-sided normal critical values; rejection when the statistic exceeds z(1 - level).
"""

from __future__ import annotations

import math
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import stats

from temporalcv.statistical_tests import cw_test

LEVELS = (0.10, 0.05)
VARIANTS = ("cw_test", "cw_test clark_west", "NW 1.5h", "NW S=1.5h", "unit+HLN", "NW+HLN")


def _autocov(c: np.ndarray, lags: int) -> np.ndarray:
    n = len(c)
    return np.array([c[k:] @ c[: n - k] / n for k in range(lags + 1)])


def _variants(f: np.ndarray, h: int) -> dict[str, float]:
    """One-sided statistics (large favours the larger model), except cw_test's p-value."""
    n = len(f)
    mean = f.mean()
    c = f - mean
    out: dict[str, float] = {}
    hln = math.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n) if h > 1 else 1.0
    if h == 1:
        nw = nw_s = c @ c / n
    else:
        m = 1.5 * h
        g = _autocov(c, int(math.floor(m)))
        nw = g[0] + 2 * sum((1 - j / (m + 1)) * g[j] for j in range(1, len(g)))
        g_s = _autocov(c, int(math.ceil(m)) - 1)
        nw_s = g_s[0] + 2 * sum((1 - j / m) * g_s[j] for j in range(1, len(g_s)))
    g_u = _autocov(c, h - 1)
    unit = g_u[0] + 2 * g_u[1:].sum()
    if unit <= 0:
        unit = g_u[0] + 2 * sum((1 - j / h) * g_u[j] for j in range(1, h))
    out["NW 1.5h"] = mean / math.sqrt(nw / n)
    out["NW S=1.5h"] = mean / math.sqrt(nw_s / n)
    out["unit+HLN"] = mean / math.sqrt(unit / n) * hln
    out["NW+HLN"] = mean / math.sqrt(nw / n) * hln
    return out


def _cw(actual, f_u, f_r, h):
    e_u, e_r = actual - f_u, actual - f_r
    f = e_r**2 - (e_u**2 - (f_r - f_u) ** 2)  # positive when the larger model is better
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        p = cw_test(e_u, e_r, f_u, f_r, h=h, alternative="less").pvalue
        try:
            p_cw = cw_test(
                e_u, e_r, f_u, f_r, h=h, alternative="less", variance_method="clark_west"
            ).pvalue
        except ValueError:  # a release without the option
            p_cw = math.nan
    stat = _variants(f, h)
    return p, stat, p_cw


def design_a(task):
    h, P, seed = task
    R = 120
    rng = np.random.default_rng([h, P, seed])
    T = R + P + 2 * h
    y = rng.standard_normal(T + h)
    x = np.empty(T)
    x[0] = rng.standard_normal() / math.sqrt(1 - 0.81)
    for t in range(1, T):
        x[t] = 0.9 * x[t - 1] + rng.standard_normal()
    target = np.array([y[t + 1 : t + 1 + h].sum() for t in range(T)])
    f_u = np.empty(P)
    actual = np.empty(P)
    for i in range(P):
        t = R + h + i
        lo, hi = t - h - R + 1, t - h + 1
        X = np.column_stack([np.ones(R), x[lo:hi]])
        beta = np.linalg.lstsq(X, target[lo:hi], rcond=None)[0]
        f_u[i] = beta[0] + beta[1] * x[t]
        actual[i] = target[t]
    return ("A", h, P) + _cw(actual, f_u, np.zeros(P), h)


def _dgp2(rng, T):
    """Clark and West (2007), eq. 6.5 under the null: y AR(1) with mean, z AR(4), corr(e, v)."""
    cov = np.array([[10.505, 1.036], [1.036, 0.366]])
    burn = 200
    ev = rng.multivariate_normal(np.zeros(2), cov, size=T + burn)
    y = np.zeros(T + burn)
    z = np.zeros(T + burn)
    y[:4] = 2.237 / (1 - 0.261)
    for t in range(4, T + burn):
        y[t] = 2.237 + 0.261 * y[t - 1] + ev[t, 0]
        z[t] = 0.804 * z[t - 1] - 0.221 * z[t - 2] + 0.226 * z[t - 3] - 0.205 * z[t - 4] + ev[t, 1]
    return y[burn:], z[burn:]


def design_b(task):
    h, P, seed = task
    R = 80
    rng = np.random.default_rng([2, h, P, seed])
    T = R + P + 2 * h + 8
    y, z = _dgp2(rng, T)
    # Y[s] = y[s+1] + ... + y[s+h], the target of a forecast made at origin s
    Y = np.array([y[s + 1 : s + 1 + h].sum() if s + h < T else np.nan for s in range(T)])
    X1 = np.column_stack([np.ones(T), y])
    X2 = np.column_stack(
        [
            np.ones(T),
            y,
            z,
            np.r_[np.nan, z[:-1]],
            np.r_[[np.nan] * 2, z[:-2]],
            np.r_[[np.nan] * 3, z[:-3]],
        ]
    )
    n_fc = P - h + 1
    f_r = np.empty(n_fc)
    f_u = np.empty(n_fc)
    actual = np.empty(n_fc)
    first_origin = 3 + h + R  # earliest origin whose R training rows have all z lags
    for i in range(n_fc):
        o = first_origin + i
        rows = slice(o - h - R + 1, o - h + 1)  # targets known at the origin
        b1 = np.linalg.lstsq(X1[rows], Y[rows], rcond=None)[0]
        b2 = np.linalg.lstsq(X2[rows], Y[rows], rcond=None)[0]
        f_r[i] = X1[o] @ b1
        f_u[i] = X2[o] @ b2
        actual[i] = Y[o]
    return ("B", h, P) + _cw(actual, f_u, f_r, h)


def main() -> None:
    reps_a, reps_b = int(sys.argv[1]), int(sys.argv[2])
    tasks_a = [(h, P, s) for h in (1, 4, 8) for P in (100, 400) for s in range(reps_a)]
    tasks_b = [(4, P, s) for P in (40, 80, 120, 160) for s in range(reps_b)]
    with ProcessPoolExecutor() as pool:
        out = list(pool.map(design_a, tasks_a, chunksize=20))
        out += list(pool.map(design_b, tasks_b, chunksize=20))
    z = {lv: stats.norm.ppf(1 - lv) for lv in LEVELS}
    header = " | ".join(f"{v} {int(lv * 100)}%" for v in VARIANTS for lv in LEVELS)
    for name, reps in (("A", reps_a), ("B", reps_b)):
        print(f"design {name}, {reps} samples per cell; one-sided rejection rates")
        print(f"h | P | {header}")
        cells = sorted({(r[1], r[2]) for r in out if r[0] == name})
        for h, P in cells:
            rows = [r for r in out if r[0] == name and r[1] == h and r[2] == P]
            vals = []
            for v in VARIANTS:
                for lv in LEVELS:
                    if v == "cw_test":
                        rate = np.mean([r[3] < lv for r in rows])
                    elif v == "cw_test clark_west":
                        rate = np.mean([r[5] < lv for r in rows])
                        if any(math.isnan(r[5]) for r in rows):
                            vals.append("n/a")
                            continue
                    else:
                        rate = np.mean([r[4][v] > z[lv] for r in rows])
                    vals.append(f"{rate:.3f}")
            print(f"{h} | {P} | " + " | ".join(vals))
        print()


if __name__ == "__main__":
    main()
