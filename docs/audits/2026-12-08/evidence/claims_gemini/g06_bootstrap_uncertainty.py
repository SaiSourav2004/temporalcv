"""G6: BootstrapUncertainty coverage for a 95% target on i.i.d. data.

Question: Gemini reports 92.34% +/- 0.16% coverage for alpha = 0.05 with 100 calibration
residuals and n_bootstrap = 100 (conformal.py:1057-1201).  Is the shortfall reproducible,
and how much of it comes from n_bootstrap = 100 (each test point's interval is the 2.5/97.5
percentile of only 100 resampled residuals) rather than from the 100 calibration points?

DGP: calibration residuals and test errors i.i.d. N(0, 1); predictions 0; 100 calibration
points, 100 test points per replication; 2,000 replications.  Arms:
  - BootstrapUncertainty with n_bootstrap = 100 (the default), all 2,000 replications;
  - BootstrapUncertainty with n_bootstrap = 1,000, the first 500 replications (runtime);
  - the B -> infinity limit: the 2.5% / 97.5% empirical quantiles (inverted CDF) of the same
    100 calibration residuals, all 2,000 replications;
  - SplitConformalPredictor on the same draws (finite-sample guarantee) as a reference.

The verdict depends on: mean coverage at n_bootstrap = 100 and its MC SE.
"""

from __future__ import annotations

import warnings

import numpy as np

from temporalcv.conformal import BootstrapUncertainty, SplitConformalPredictor

SEED = 20261208
REPS = 2000
REPS_B1000 = 500
N_CAL = 100
N_TEST = 100
ALPHA = 0.05


def coverage(lo: np.ndarray, hi: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((y >= lo) & (y <= hi)))


def main() -> None:
    warnings.simplefilter("ignore", UserWarning)  # SplitConformal exchangeability notice
    rng = np.random.default_rng(SEED)
    cal = rng.standard_normal((REPS, N_CAL))
    test = rng.standard_normal((REPS, N_TEST))
    arms: dict[str, list[float]] = {
        "boot B=100": [], "boot B=1000": [], "B->inf limit": [], "split conformal": []
    }
    width_cv: list[float] = []
    zeros_cal, zeros_test = np.zeros(N_CAL), np.zeros(N_TEST)
    for r in range(REPS):
        iv = BootstrapUncertainty(100, ALPHA, random_state=r).fit(zeros_cal, cal[r])
        iv = iv.predict_interval(zeros_test)
        arms["boot B=100"].append(coverage(iv.lower, iv.upper, test[r]))
        w = iv.upper - iv.lower
        width_cv.append(float(np.std(w, ddof=1) / np.mean(w)))
        if r < REPS_B1000:
            iv = BootstrapUncertainty(1000, ALPHA, random_state=r).fit(zeros_cal, cal[r])
            iv = iv.predict_interval(zeros_test)
            arms["boot B=1000"].append(coverage(iv.lower, iv.upper, test[r]))
        lo, hi = np.quantile(cal[r], [ALPHA / 2, 1 - ALPHA / 2], method="inverted_cdf")
        arms["B->inf limit"].append(coverage(np.full(N_TEST, lo), np.full(N_TEST, hi), test[r]))
        sc = SplitConformalPredictor(alpha=ALPHA).calibrate(zeros_cal, cal[r])
        iv = sc.predict_interval(zeros_test)
        arms["split conformal"].append(coverage(iv.lower, iv.upper, test[r]))
    print(f"=== G6: coverage for target {1 - ALPHA:.2f}, n_cal={N_CAL}, n_test={N_TEST} ===")
    for k, v in arms.items():
        a = np.asarray(v)
        print(f"  {k:16s} mean coverage {a.mean():.4f} +/- {a.std(ddof=1) / np.sqrt(len(a)):.4f}"
              f"  ({len(a)} reps)")
    print("  B=100: mean coefficient of variation of interval width across 100 identical test"
          f" points: {np.mean(width_cv):.4f}")


if __name__ == "__main__":
    main()
