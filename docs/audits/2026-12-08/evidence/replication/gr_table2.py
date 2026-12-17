"""Gneiting & Raftery (2007) Table 2 as a replication target for compute_interval_score.

Question: does temporalcv's compute_interval_score (and compute_winkler_score) reproduce the
published average interval scores 4.77 / 8.04 / 5.32 for the intervals I, J, K?
DGP (G&R 2007, JASA 102(477), Section 6.3, p. 371, eq. 44): the stationary bilinear process
X_{t+1} = X_t / 2 + (1 + X_t / 2) * eps_{t+1}, eps iid N(0, 1); conditional law of X_{t+1} given
X_t is N(X_t / 2, (1 + X_t / 2)^2). One path of length 100,001 gives 100,000 one-step 95% intervals:
  I = X_t/2 -/+ c |1 + X_t/2|, c = Phi^{-1}(.975)                          (eq. 45)
  J = [F^{-1}(.025), F^{-1}(.975)], F the stationary distribution          (eq. 46)
  K = X_t/2 -/+ gamma(|1 + X_t/2|), gamma(y) = sqrt(2 (log 7.36 - log y)) y for y <= 7.36, else 0
                                                                            (eq. 47)
F^{-1} is estimated from a separate path of 2,000,000 draws (burn-in 1,000). The published
numbers come from one path, so I report the mean and SE over 200 independent paths.
Verdict depends on: temporalcv's score equal to the hand-coded eq. (43) to 1e-12 on every path,
and the 200-path mean within about 2 SE (plus single-path spread) of the printed values.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import norm

from temporalcv import compute_interval_score, compute_winkler_score

ALPHA, N, PATHS, SEED = 0.05, 100_000, 200, 20071
PUBLISHED = {"I": (95.01, 4.00, 4.77), "J": (95.08, 5.45, 8.04), "K": (94.98, 3.79, 5.32)}


def bilinear_path(rng: np.random.Generator, n: int, burn: int = 1000) -> np.ndarray:
    """Simulate X_1..X_n of eq. (44) after a burn-in."""
    eps = rng.normal(size=n + burn)
    x = np.empty(n + burn)
    x[0] = 0.0
    for t in range(n + burn - 1):
        x[t + 1] = 0.5 * x[t] + (1.0 + 0.5 * x[t]) * eps[t + 1]
    return x[burn:]


def gamma_k(y: np.ndarray) -> np.ndarray:
    """Half-width of interval K (eq. 47)."""
    out = np.zeros_like(y)
    ok = y <= 7.36
    out[ok] = np.sqrt(2.0 * (np.log(7.36) - np.log(y[ok]))) * y[ok]
    return out


def hand_score(x: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> float:
    """Eq. (43), negatively oriented."""
    pen = (2 / ALPHA) * ((lo - x) * (x < lo) + (x - hi) * (x > hi))
    return float(np.mean(hi - lo + pen))


def main() -> None:
    rng = np.random.default_rng(SEED)
    stat = bilinear_path(rng, 2_000_000)
    qlo, qhi = np.quantile(stat, [0.025, 0.975])
    c = norm.ppf(0.975)
    res = {k: [] for k in PUBLISHED}
    max_diff = 0.0
    for _ in range(PATHS):
        x = bilinear_path(rng, N + 1)
        xt, y = x[:-1], x[1:]
        s = np.abs(1.0 + 0.5 * xt)
        ints = {
            "I": (0.5 * xt - c * s, 0.5 * xt + c * s),
            "J": (np.full(N, qlo), np.full(N, qhi)),
            "K": (0.5 * xt - gamma_k(s), 0.5 * xt + gamma_k(s)),
        }
        for k, (lo, hi) in ints.items():
            ours = compute_interval_score(y, lo, hi, alpha=ALPHA)
            wink = compute_winkler_score(y, lo, hi, alpha=ALPHA)
            max_diff = max(max_diff, abs(ours - hand_score(y, lo, hi)), abs(wink - ours))
            cov = 100 * np.mean((y >= lo) & (y <= hi))
            res[k].append((cov, float(np.mean(hi - lo)), ours))
    print(f"stationary quantiles from 2,000,000 draws: F^-1(.025)={qlo:.4f} F^-1(.975)={qhi:.4f}")
    print(f"max |temporalcv - eq.(43)| and |winkler - interval| over all paths: {max_diff:.2e}")
    for k, pub in PUBLISHED.items():
        a = np.array(res[k])
        m, sd = a.mean(axis=0), a.std(axis=0, ddof=1)
        se = sd / np.sqrt(PATHS)
        print(
            f"{k}: coverage {m[0]:.2f}% (path sd {sd[0]:.2f})  width {m[1]:.3f} (sd {sd[1]:.3f})  "
            f"score {m[2]:.3f} ± {se[2]:.3f} (path sd {sd[2]:.3f}; {PATHS} paths)  "
            f"published {pub[0]}% / {pub[1]} / {pub[2]}"
        )


if __name__ == "__main__":
    main()
