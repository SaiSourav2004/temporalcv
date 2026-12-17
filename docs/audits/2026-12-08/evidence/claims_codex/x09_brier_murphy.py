"""X9 (Codex STAT-08): do the binned Murphy components fail to add up to the raw Brier score?

Question: Codex 03-statistical-validity.md:118 says compute_direction_brier([.01, .09], [0, 1])
returns raw Brier 0.4141 while reliability - resolution + uncertainty = 0.4525, because both
forecasts fall in one of 10 fixed bins (metrics/event.py:245) and the score is unbinned (:376).
The private helper's docstring states "BS = Reliability - Resolution + Uncertainty".

Part A: Codex's case. Part B (independent): n=500, p ~ Beta(2, 2), outcome ~ Bernoulli(p)
(seed 20261208): gap between raw Brier and the binned sum; and the same sum computed with one
group per distinct forecast value, which satisfies the identity exactly (Murphy 1973).

Verdict depends on: a nonzero gap between brier_score and rel - res + unc in the public result.
"""

from __future__ import annotations

import numpy as np

from temporalcv.metrics.event import compute_direction_brier


def exact_level_sum(p: np.ndarray, o: np.ndarray) -> float:
    """rel - res + unc with one group per distinct forecast (identity holds exactly)."""
    obar = o.mean()
    rel = res = 0.0
    for v in np.unique(p):
        m = p == v
        rel += m.sum() * (v - o[m].mean()) ** 2
        res += m.sum() * (o[m].mean() - obar) ** 2
    return float((rel - res) / len(p) + obar * (1 - obar))


def show(p: np.ndarray, o: np.ndarray, label: str) -> None:
    r = compute_direction_brier(p, o)
    s = r.reliability - r.resolution + r.uncertainty
    print(
        f"  {label}: brier={r.brier_score:.4f} rel={r.reliability:.4f} res={r.resolution:.4f} "
        f"unc={r.uncertainty:.4f} rel-res+unc={s:.4f} gap={s - r.brier_score:+.4f} "
        f"exact-level sum={exact_level_sum(p, o):.4f}"
    )


if __name__ == "__main__":
    print("Part A: Codex's case")
    show(np.array([0.01, 0.09]), np.array([0, 1]), "[.01,.09] vs [0,1]")
    print("Part B: independent (n=500, Beta(2,2) forecasts, calibrated outcomes, seed 20261208)")
    rng = np.random.default_rng(20261208)
    p = rng.beta(2, 2, size=500)
    o = (rng.random(500) < p).astype(int)
    show(p, o, "calibrated")
