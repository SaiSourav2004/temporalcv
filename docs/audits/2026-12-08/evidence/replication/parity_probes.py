"""Cheap parity and known-answer probes that decide the R1 status of several methods.

Question: for methods whose replication target is an analytic value or an independent
implementation, does temporalcv 55b87d9 already match? Each probe prints temporalcv's value, the
reference value, and the absolute difference.

DGP: Gaussian draws from numpy default_rng(20261208); fixed deterministic inputs elsewhere.
Verdict depends on: |difference| at floating-point level (<1e-10) for exact formulas; for the
splitters, identical index arrays.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import special, stats
from sklearn.metrics import average_precision_score, brier_score_loss, mean_pinball_loss
from sklearn.model_selection import TimeSeriesSplit

import temporalcv as t
from temporalcv.metrics.event import compute_direction_brier, compute_pr_auc

RNG = np.random.default_rng(20261208)


def show(name: str, ours: float, ref: float) -> None:
    """Print one comparison line."""
    print(f"{name:58s} temporalcv={ours:.10g}  reference={ref:.10g}  |diff|={abs(ours - ref):.2e}")


def probe_metrics() -> None:
    """Pinball, Brier, PR-AUC, Huber, CRPS against sklearn / scipy / closed forms."""
    y = RNG.normal(size=500)
    q = y + RNG.normal(scale=0.5, size=500)
    for tau in (0.1, 0.5, 0.9):
        show(f"pinball tau={tau} vs sklearn mean_pinball_loss", t.compute_pinball_loss(y, q, tau),
             mean_pinball_loss(y, q, alpha=tau))
    p = RNG.uniform(size=500)
    d = (RNG.uniform(size=500) < p).astype(int)
    show("direction Brier (2-class) vs sklearn brier_score_loss",
         compute_direction_brier(p, d).brier_score, brier_score_loss(d, p))
    show("PR-AUC (trapezoid) vs sklearn average_precision_score",
         compute_pr_auc(p, d).pr_auc, average_precision_score(d, p))
    r = RNG.normal(scale=2.0, size=500)
    show("Huber delta=1 vs mean(scipy.special.huber)", t.compute_huber_loss(r, np.zeros(500), 1.0),
         float(np.mean(special.huber(1.0, r))))
    samples = RNG.normal(size=(1, 20_000))
    closed = 2 * stats.norm.pdf(0.0) - 1 / math.sqrt(math.pi)  # G&R (2007) Gaussian CRPS at z=0
    show("CRPS N(0,1) at y=0 (20k samples) vs closed form", t.compute_crps(np.zeros(1), samples),
         closed)


def probe_ar_bounds() -> None:
    """AR(1) h-step MSE bound against sigma^2 (1 - phi^(2h)) / (1 - phi^2)."""
    for phi, h in ((0.9, 1), (0.9, 4), (0.5, 3)):
        show(f"theoretical_ar1_mse_bound phi={phi} h={h}", t.theoretical_ar1_mse_bound(phi, 1.0, h),
             (1 - phi ** (2 * h)) / (1 - phi**2))


def probe_cpcv() -> None:
    """CPCV split count for N=6, k=2 against C(6,2)=15 and paths k/N*C(N,k)=5."""
    cv = t.CombinatorialPurgedCV(n_splits=6, n_test_splits=2, purge_gap=0, embargo_pct=0.0)
    n_splits = sum(1 for _ in cv.split(np.zeros((600, 1))))
    print(f"CPCV N=6 k=2: splits yielded={n_splits}  get_n_splits()={cv.get_n_splits()}  "
          f"C(6,2)={math.comb(6, 2)}  paths k/N*C(N,k)={2 * math.comb(6, 2) // 6}")


def probe_walk_forward() -> None:
    """WalkForwardCV sliding window against sklearn TimeSeriesSplit(max_train_size, gap)."""
    n, h, w, ts = 120, 3, 40, 5
    ours = list(t.WalkForwardCV(n_splits=5, horizon=h, window_type="sliding", window_size=w,
                                test_size=ts).split(np.zeros((n, 1))))
    for gap in (h - 1, h):
        ref = list(TimeSeriesSplit(n_splits=5, max_train_size=w, test_size=ts, gap=gap).split(
            np.zeros((n, 1))))
        same = all(np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
                   for a, b in zip(ours, ref))
        print(f"WalkForwardCV(h={h}, sliding w={w}) vs TimeSeriesSplit(gap={gap}): identical={same}")
    print("  first fold temporalcv: train", ours[0][0][[0, -1]], "test", ours[0][1][[0, -1]])


def probe_split_conformal() -> None:
    """Split conformal half-width against the ceil((n+1)(1-alpha))-th smallest score."""
    n, alpha = 50, 0.05
    preds = np.zeros(n)
    actuals = np.arange(1, n + 1, dtype=float)  # scores |y - yhat| = 1..50
    scp = t.SplitConformalPredictor(alpha=alpha)
    scp.calibrate(preds, actuals)
    width = scp.predict_interval(np.zeros(1))
    half = float((width.upper - width.lower)[0] / 2)
    k = math.ceil((n + 1) * (1 - alpha))
    show(f"split conformal n={n} alpha={alpha}: half-width vs score rank k={k}", half, float(k))
    print(f"  exact marginal coverage at rank k: k/(n+1) = {k / (n + 1):.4f}; "
          f"at rank {int(half)}: {int(half) / (n + 1):.4f}")


def probe_pelt_grid() -> None:
    """Does detect_changepoints_pelt restrict breakpoints to a grid (ruptures default jump=5)?"""
    y = np.concatenate([np.zeros(53), np.full(60, 5.0)]) + RNG.normal(scale=0.3, size=113)
    res = t.detect_changepoints_pelt(y, penalty="bic")
    locs = [cp.index for cp in res.changepoints]
    print(f"PELT on a mean shift at index 53 (n=113, sd 0.3): temporalcv changepoints={locs}")
    import ruptures as rpt

    exact = rpt.Pelt(model="l2", min_size=2, jump=1).fit(y).predict(pen=float(np.log(113)))
    print(f"  ruptures Pelt(jump=1) same cost and penalty: breakpoints={exact[:-1]}")


def main() -> None:
    probe_metrics()
    probe_ar_bounds()
    probe_cpcv()
    probe_walk_forward()
    probe_split_conformal()
    probe_pelt_grid()


if __name__ == "__main__":
    main()
