"""X7 (Codex ENG-12): do regime indicators flag changes when there is no break, and is NaN DOWN?

Question: Codex 02-code-and-release-quality.md:76 says create_regime_indicators(np.arange(10.), [],
recent_window=2)["is_regime_change"] is [0,1,1,0,...] because, with no changepoint, distance from
the series start is used as "periods since change" (changepoint.py:566-577); and that
classify_direction_regime labels a missing value DOWN (regimes.py:243-249).

Part A: Codex's case as written.
Part B (independent): a seeded N(0,1) series of length 60 with no break; changepoints from
detect_changepoints_variance (the realistic path); default recent_window=4.
Part C: classify_direction_regime([nan, 0.1, -0.1, 0.0], threshold=0.05).

Verdict depends on: rows 1..recent_window flagged with no changepoint; NaN mapped to "DOWN".
"""

from __future__ import annotations

import numpy as np

from temporalcv.changepoint import create_regime_indicators, detect_changepoints_variance
from temporalcv.regimes import classify_direction_regime


def main() -> None:
    print("Part A: Codex's case")
    ind = create_regime_indicators(np.arange(10.0), [], recent_window=2)
    print(f"  is_regime_change={ind['is_regime_change'].tolist()}")
    print(f"  periods_since_change={ind['periods_since_change'].tolist()}")

    print("Part B: independent (N(0,1), n=60, seed 20261208, detector output, recent_window=4)")
    series = np.random.default_rng(20261208).normal(size=60)
    cps = detect_changepoints_variance(series)
    print(f"  changepoints detected={[cp.index for cp in cps.changepoints]}")
    ind = create_regime_indicators(series, cps)
    print(f"  rows flagged is_regime_change=1: {np.flatnonzero(ind['is_regime_change']).tolist()}")

    print("Part C: classify_direction_regime([nan, 0.1, -0.1, 0.0], threshold=0.05)")
    print(f"  {classify_direction_regime(np.array([np.nan, 0.1, -0.1, 0.0]), 0.05).tolist()}")


if __name__ == "__main__":
    main()
