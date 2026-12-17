"""G10: TimeSeriesBagger spawns child seeds it never uses - dead code, or a behaviour change?

Question: `TimeSeriesBagger.fit` (bagging/base.py:264-275) spawns n_estimators + 1 child seeds,
uses child_seeds[0] for the bootstrap indices, and never passes child_seeds[1:] to the cloned
estimators.  The docstring says random_state is "For reproducibility. None for
non-deterministic behavior."  Does an unused seed change results?

DGP: X ~ N(0,1) (200 x 3), y = X0 + 0.1 N(0,1), seeded.  Three base models:
  (a) Ridge (deterministic)              (b) RandomForestRegressor(random_state=None)
  (c) RandomForestRegressor(random_state=0)
For each: two fits with bagger random_state=42, comparing predictions; for (c) also whether
all fitted estimators carry the same internal random_state.

The verdict depends on: whether two random_state=42 fits differ in (b), and whether the
estimators in (c) all share one seed.
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge

from temporalcv.bagging import MovingBlockBootstrap, TimeSeriesBagger


def fit_predict(model: object, X: np.ndarray, y: np.ndarray, Xt: np.ndarray) -> tuple:
    bag = TimeSeriesBagger(model, MovingBlockBootstrap(block_length=10), n_estimators=10,
                           random_state=42)
    bag.fit(X, y)
    return bag.predict(Xt), bag


def main() -> None:
    rng = np.random.default_rng(20261208)
    X = rng.standard_normal((200, 3))
    y = X[:, 0] + 0.1 * rng.standard_normal(200)
    Xt = rng.standard_normal((20, 3))
    print("=== G10: TimeSeriesBagger(random_state=42), two independent fits ===")
    for name, make in [
        ("Ridge()", lambda: Ridge()),
        ("RandomForestRegressor(n_estimators=20, random_state=None)",
         lambda: RandomForestRegressor(n_estimators=20, random_state=None, n_jobs=1)),
        ("RandomForestRegressor(n_estimators=20, random_state=0)",
         lambda: RandomForestRegressor(n_estimators=20, random_state=0, n_jobs=1)),
    ]:
        p1, b1 = fit_predict(make(), X, y, Xt)
        p2, _ = fit_predict(make(), X, y, Xt)
        same = np.array_equal(p1, p2)
        print(f"  {name:58s} identical predictions: {same!s:5}  max |diff| ="
              f" {np.max(np.abs(p1 - p2)):.3e}")
        seeds = [getattr(e, "random_state", "n/a") for e in b1.estimators_]
        print(f"      per-estimator random_state after fit: {sorted(set(map(str, seeds)))}")


if __name__ == "__main__":
    main()
