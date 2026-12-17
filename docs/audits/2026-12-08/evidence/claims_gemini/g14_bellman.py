"""G14: BellmanConformalPredictor after a 3x variance break.

Question: Gemini (04 §1.1) reports, for alpha = 0.05, n_cal = 100, a stream of 150 pre-break
plus 250 post-break steps with the error s.d. tripling at the break, R = 40, scale 1: late
coverage (last 100 steps) 0.505 +/- 0.009, and 0/40 paths "recover", where recovery means the
half-width q_t reaching 90% of the post-break oracle half-width 1.96 * 3 within 250 steps.

DGP: predictions 0; calibration errors N(0, 1) (100); stream errors N(0, 1) for 150 steps then
N(0, 9) for 250 steps; BellmanConformalPredictor(alpha=0.05, horizon=5, n_grid=50, gamma=0.1,
lambda_reg=0.01) (the constructor defaults); per step: predict_interval, record coverage, then
update.  200 paths with a seed different from Gemini's (so this is a replication, not a rerun),
plus a stationary control (no break).  For reference, a 95% split-conformal interval
calibrated on the pre-break errors would cover |N(0,9)| with probability
P(|Z| < 1.96/3) = 0.486.

The verdict depends on: late coverage and the number of paths that recover.
"""

from __future__ import annotations

import numpy as np
from scipy import stats

from temporalcv.conformal import BellmanConformalPredictor

SEED = 20261209
PATHS = 200
N_CAL, N_PRE, N_POST = 100, 150, 250
ALPHA = 0.05
Z = float(stats.norm.ppf(1 - ALPHA / 2))


def one_path(rng: np.random.Generator, brk: float) -> tuple[float, float, float, int | None]:
    sig = np.r_[np.ones(N_PRE), brk * np.ones(N_POST)]
    errs = rng.standard_normal(N_PRE + N_POST) * sig
    m = BellmanConformalPredictor(alpha=ALPHA, horizon=5, n_grid=50, gamma=0.1, lambda_reg=0.01)
    m.initialize(np.zeros(N_CAL), rng.standard_normal(N_CAL))
    cov = np.zeros(N_PRE + N_POST)
    q = np.zeros(N_PRE + N_POST)
    for t in range(N_PRE + N_POST):
        lo, hi = m.predict_interval(0.0)
        cov[t] = float(lo <= errs[t] <= hi)
        q[t] = 0.5 * (hi - lo)
        m.update(0.0, float(errs[t]))
    hit = np.flatnonzero(q[N_PRE:] >= 0.9 * Z * brk)
    rec = int(hit[0] + 1) if len(hit) else None
    return cov[:N_PRE].mean(), cov[-100:].mean(), q[-100:].mean() / (Z * brk), rec


def summarize(label: str, res: list[tuple[float, float, float, int | None]]) -> None:
    pre = np.array([r[0] for r in res])
    late = np.array([r[1] for r in res])
    wr = np.array([r[2] for r in res])
    rec = [r[3] for r in res if r[3] is not None]
    se = lambda v: v.std(ddof=1) / np.sqrt(len(v))  # noqa: E731
    print(f"  {label}: pre-break coverage {pre.mean():.3f} +/- {se(pre):.3f} | late-100 coverage"
          f" {late.mean():.3f} +/- {se(late):.3f} | late half-width / oracle {wr.mean():.3f} |"
          f" paths recovering within {N_POST} steps: {len(rec)}/{len(res)}")


def main() -> None:
    rng = np.random.default_rng(SEED)
    print(f"=== G14: BellmanConformalPredictor, alpha={ALPHA}, {PATHS} paths ===")
    summarize("3x break  ", [one_path(rng, 3.0) for _ in range(PATHS)])
    summarize("stationary", [one_path(rng, 1.0) for _ in range(PATHS)])
    print(f"  reference: P(|N(0,1)| < {Z:.3f}/3) = {2 * stats.norm.cdf(Z / 3) - 1:.3f}")


if __name__ == "__main__":
    main()
