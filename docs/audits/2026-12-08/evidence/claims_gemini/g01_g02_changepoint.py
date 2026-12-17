"""G1 and G2: changepoint.py scale dependence of PELT and the regime-threshold inversion.

G1 question: does `detect_changepoints_pelt(penalty="bic")` (changepoint.py:315, `pen = log(n)`
on an L2 cost) find false changepoints on white noise once the series is rescaled, and miss a
real shift once it is shrunk?  Gemini reports 38 false changepoints at scale 100 (n=200,
min_size=5) and 0 detections of a 3-sigma shift at scale 0.01.

DGP (G1): white noise N(0, 1) of length 200, and a mean shift N(0,1) -> N(3,1) at t=100,
both multiplied by scale s in {0.01, 1, 10, 100}; 200 replications per cell; min_size in
{2 (the default), 5 (Gemini's setting)}.  Contrast: the same call with a user-supplied
penalty sigma_hat^2 * log(n), where sigma_hat is the MAD of first differences / sqrt(2)
(scale-equivariant), passed through the public `penalty=` float argument.

G2 question: with fewer than three segments and no user thresholds,
`classify_regimes_from_changepoints` sets low = 0.5 * mean and high = 1.5 * mean
(changepoint.py:502-503; Gemini wrote 0.85/1.15).  When the mean of the segment values is
negative, low > high.  What labels does that produce?

DGP (G2): deterministic level series, so no randomness is needed.

The verdict depends on: G1 - the false-CP count at scale 100 and the detection count at
scale 0.01; G2 - whether the labels of a series and its mirror image differ.
"""

from __future__ import annotations

import numpy as np

from temporalcv.changepoint import (
    Changepoint,
    classify_regimes_from_changepoints,
    detect_changepoints_pelt,
)

SEED = 20261208
N = 200
REPS = 200
SCALES = (0.01, 1.0, 10.0, 100.0)


def scale_aware_penalty(x: np.ndarray) -> float:
    """sigma_hat^2 * log(n) with a robust, shift-insensitive sigma_hat."""
    d = np.diff(x)
    sigma = np.median(np.abs(d - np.median(d))) / 0.6745 / np.sqrt(2.0)
    return float(sigma**2 * np.log(len(x)))


def count_cps(x: np.ndarray, min_size: int, penalty: str | float) -> int:
    return len(detect_changepoints_pelt(x, penalty=penalty, min_size=min_size).changepoints)


def mean_se(v: list[int]) -> str:
    a = np.asarray(v, dtype=float)
    return f"{a.mean():6.2f} +/- {a.std(ddof=1) / np.sqrt(len(a)):.2f}"


def run_g1() -> None:
    print("=== G1: PELT with penalty='bic' (pen = log(n) = %.3f) ===" % np.log(N))
    rng = np.random.default_rng(SEED)
    wn = rng.standard_normal((REPS, N))
    shift = rng.standard_normal((REPS, N)) + np.r_[np.zeros(N // 2), 3.0 * np.ones(N // 2)]
    for min_size in (2, 5):
        print(f"\nmin_size={min_size}  ({REPS} reps; mean number of changepoints +/- MC SE)")
        print(f"{'scale':>7} | {'WN, bic':>16} | {'shift, bic':>16} | {'WN, scaled pen':>16} |"
              f" {'shift, scaled pen':>17}")
        for s in SCALES:
            a = [count_cps(wn[r] * s, min_size, "bic") for r in range(REPS)]
            b = [count_cps(shift[r] * s, min_size, "bic") for r in range(REPS)]
            c = [count_cps(wn[r] * s, min_size, scale_aware_penalty(wn[r] * s)) for r in range(REPS)]
            d = [
                count_cps(shift[r] * s, min_size, scale_aware_penalty(shift[r] * s))
                for r in range(REPS)
            ]
            print(f"{s:7g} | {mean_se(a):>16} | {mean_se(b):>16} | {mean_se(c):>16} |"
                  f" {mean_se(d):>17}")
    # Gemini's single-draw style check: one white-noise path, min_size=5, scale 100.
    one = np.random.default_rng(1).standard_normal(N)
    print("\nSingle path (seed 1), min_size=5, white noise:")
    for s in SCALES:
        print(f"  scale {s:g}: {count_cps(one * s, 5, 'bic')} changepoints;"
              f" ceiling is {N // 5 - 1} (ruptures' default jump=5 allows breaks only at"
              " multiples of 5, which is why min_size 2 and 5 give identical counts)")


def labels(series: np.ndarray, cps: list[int], method: str) -> list[str]:
    cp_objs = [Changepoint(index=i, cost_reduction=0.0) for i in cps]
    lab = classify_regimes_from_changepoints(series, cp_objs, method=method)
    bounds = [0] + cps + [len(series)]
    return [str(lab[a]) for a in bounds[:-1]]


def run_g2() -> None:
    print("\n=== G2: classify_regimes_from_changepoints, < 3 segments, method='level' ===")
    cases = [
        ("one segment at +10", np.full(40, 10.0), []),
        ("one segment at -10", np.full(40, -10.0), []),
        ("segments (+8, +12)", np.r_[np.full(20, 8.0), np.full(20, 12.0)], [20]),
        ("segments (-8, -12)", np.r_[np.full(20, -8.0), np.full(20, -12.0)], [20]),
        ("segments (+4, +16)", np.r_[np.full(20, 4.0), np.full(20, 16.0)], [20]),
        ("segments (-4, -16)", np.r_[np.full(20, -4.0), np.full(20, -16.0)], [20]),
    ]
    for name, x, cps in cases:
        m = float(np.mean([x[a:b].mean() for a, b in zip([0] + cps, cps + [len(x)])]))
        lo, hi = 0.5 * m, 1.5 * m
        print(f"  {name:22s} mean={m:6.1f} low={lo:6.1f} high={hi:6.1f} inverted={lo > hi!s:5}"
              f" labels={labels(x, cps, 'level')}")
    print("\n  method='trend', one segment, slope +1 vs slope -1:")
    t = np.arange(40, dtype=float)
    print(f"    slope +1 -> {labels(t, [], 'trend')}; slope -1 -> {labels(-t, [], 'trend')}")
    print("\n  Source lines (changepoint.py:500-503):")
    import inspect

    import temporalcv.changepoint as cp

    src = inspect.getsource(cp).splitlines()
    for ln in range(499, 503):
        print(f"    {ln + 1}: {src[ln]}")


if __name__ == "__main__":
    run_g1()
    run_g2()
