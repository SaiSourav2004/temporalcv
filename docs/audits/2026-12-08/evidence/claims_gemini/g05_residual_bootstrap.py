"""G5: does ResidualBootstrap attenuate the X -> y slope, and only when X holds lagged y?

Question: `ResidualBootstrap` (bagging/strategies/residual_bootstrap.py:228-237) runs STL on
y alone, block-resamples the STL residual, and keeps X unchanged.  Gemini reports that with
X = y_{t-1} from an AR(1) with phi = 0.8 the bootstrap-sample OLS slope falls from 0.762 to
0.378, and says the strategy should be documented as valid "for exogenous X only".

DGPs (n = 200, 100 paths, 50 bootstrap samples per path, seasonal_period=12,
block_length=6 as in Gemini's probe):
  A. AR(1) phi = 0.8, X = y_{t-1}            (Gemini's case: X holds lagged y)
  B. exogenous i.i.d. x ~ N(0,1), y = 0.8 x + N(0,1)   (exogenous, high-frequency X)
  C. exogenous smooth x = sin(2 pi t / 12) + t/100, y = 0.8 x + N(0,1)   (exogenous, smooth X)
For each, the OLS slope (with intercept) on the original sample and the mean slope across the
bootstrap samples; a MovingBlockBootstrap (resamples (X, y) rows together) is the reference.

The verdict depends on: the ratio (mean bootstrap slope / original slope) in A, and whether B
also attenuates (if it does, "exogenous X only" is not a sufficient condition).
"""

from __future__ import annotations

import warnings

import numpy as np

from temporalcv.bagging import MovingBlockBootstrap, ResidualBootstrap

SEED = 20261208
N = 200
PATHS = 100
B = 50


def slope(x: np.ndarray, y: np.ndarray) -> float:
    design = np.column_stack([np.ones(len(x)), x])
    return float(np.linalg.lstsq(design, y, rcond=None)[0][1])


def make(case: str, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    if case == "A":
        e = rng.standard_normal(N + 101)
        z = np.zeros(N + 101)
        for t in range(1, N + 101):
            z[t] = 0.8 * z[t - 1] + e[t]
        z = z[100:]
        return z[:-1].reshape(-1, 1), z[1:]
    t = np.arange(N, dtype=float)
    if case == "B":
        x = rng.standard_normal(N)
    else:
        x = np.sin(2 * np.pi * t / 12) + t / 100
    return x.reshape(-1, 1), 0.8 * x + rng.standard_normal(N)


def run_case(case: str, rng: np.random.Generator) -> None:
    orig, rb_mean, mbb_mean = [], [], []
    for _ in range(PATHS):
        X, y = make(case, rng)
        orig.append(slope(X[:, 0], y))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            rb = ResidualBootstrap(seasonal_period=12, block_length=6)
            rb_s = rb.generate_samples(X, y, n_samples=B, rng=rng)
        mbb_s = MovingBlockBootstrap(block_length=6).generate_samples(X, y, n_samples=B, rng=rng)
        rb_mean.append(np.mean([slope(xb[:, 0], yb) for xb, yb in rb_s]))
        mbb_mean.append(np.mean([slope(xb[:, 0], yb) for xb, yb in mbb_s]))
    o, r, m = (np.asarray(v) for v in (orig, rb_mean, mbb_mean))
    se = lambda v: v.std(ddof=1) / np.sqrt(len(v))  # noqa: E731
    print(f"  case {case}: original slope {o.mean():.3f} +/- {se(o):.3f} | ResidualBootstrap"
          f" {r.mean():.3f} +/- {se(r):.3f} (ratio {np.mean(r / o):.3f}) | MovingBlockBootstrap"
          f" {m.mean():.3f} +/- {se(m):.3f} (ratio {np.mean(m / o):.3f})")
    q10, q90 = np.percentile(r / o, [10, 90])
    print(f"          per-path ResidualBootstrap ratio, 10th-90th percentile: {q10:.3f}-{q90:.3f}")


if __name__ == "__main__":
    print(f"=== G5: ResidualBootstrap slope attenuation ({PATHS} paths x {B} samples) ===")
    rng = np.random.default_rng(SEED)
    for case in ("A", "B", "C"):
        run_case(case, rng)
    print("  A = X is y_{t-1} (AR(1) phi=0.8); B = exogenous i.i.d. X; C = exogenous smooth X")
