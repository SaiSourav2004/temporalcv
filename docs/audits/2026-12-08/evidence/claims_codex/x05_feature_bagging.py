"""X5 (Codex ENG-10): does a shared FeatureBagging object change an already fitted bagger?

Question: Codex 02-code-and-release-quality.md:74 says FeatureBagging stores feature_indices_ on
itself (bagging/strategies/feature_bagging.py:116) and TimeSeriesBagger.predict reads them back at
prediction time (bagging/base.py:306), so fitting a second bagger with the same strategy object
changes the first bagger's predictions, by up to 15.1852 in Codex's case.

Part A: Codex's case. X = default_rng(55).normal(size=(100, 4)), y = X[:,0] + 10*X[:,1],
one FeatureBagging(0.5) shared by baggers with random_state 1 and 2, n_estimators=3.
Part B (independent): X = default_rng(20261208).normal(size=(200, 6)), y = X @ [1..6] + noise,
FeatureBagging(0.5), n_estimators=5, seeds 11 and 12. Control: two separate strategy objects.

Verdict depends on: max |pred_before - pred_after| > 0 with a shared object and == 0 without.
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LinearRegression

from temporalcv.bagging import FeatureBagging, TimeSeriesBagger


def shift_after_second_fit(
    X: np.ndarray, y: np.ndarray, n_est: int, seeds: tuple[int, int], shared: bool
) -> float:
    s1 = FeatureBagging(0.5)
    s2 = s1 if shared else FeatureBagging(0.5)
    b1 = TimeSeriesBagger(LinearRegression(), s1, n_estimators=n_est, random_state=seeds[0])
    b1.fit(X, y)
    before = b1.predict(X)
    TimeSeriesBagger(LinearRegression(), s2, n_estimators=n_est, random_state=seeds[1]).fit(X, y)
    after = b1.predict(X)
    return float(np.max(np.abs(after - before)))


def main() -> None:
    X = np.random.default_rng(55).normal(size=(100, 4))
    y = X[:, 0] + 10 * X[:, 1]
    print("Part A: Codex's case")
    print(f"  shared strategy: max |change| = {shift_after_second_fit(X, y, 3, (1, 2), True):.4f}")
    print(
        f"  separate strategy: max |change| = {shift_after_second_fit(X, y, 3, (1, 2), False):.4f}"
    )

    rng = np.random.default_rng(20261208)
    X = rng.normal(size=(200, 6))
    y = X @ np.arange(1.0, 7.0) + rng.normal(size=200)
    print("Part B: independent case (n=200, p=6, n_estimators=5, seeds 11/12)")
    print(
        f"  shared strategy: max |change| = {shift_after_second_fit(X, y, 5, (11, 12), True):.4f}"
    )
    print(
        f"  separate strategy: max |change| = {shift_after_second_fit(X, y, 5, (11, 12), False):.4f}"
    )


if __name__ == "__main__":
    main()
