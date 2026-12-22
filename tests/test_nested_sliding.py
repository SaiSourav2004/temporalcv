"""A sliding outer window must leave room for validation inside it."""

import numpy as np
import pytest
from sklearn.linear_model import Ridge

from temporalcv.cv import NestedWalkForwardCV


@pytest.mark.parametrize("size", [120, 400])
def test_sliding_inner_scores_match_explicit_training_slices(size: int) -> None:
    """Check the moving left edge and both gaps without reusing the splitter."""
    rng = np.random.default_rng(42)
    X = rng.standard_normal((500, 3))
    y = X @ [1.0, -2.0, 0.5] + rng.normal(scale=0.01, size=len(X))
    alphas = [1000.0, 0.01, 1.0]
    cv = NestedWalkForwardCV(
        estimator=Ridge(),
        param_grid={"alpha": alphas},
        window_type="sliding",
        window_size=size,
        horizon=2,
        extra_gap=1,
        n_outer_splits=3,
        n_inner_splits=3,
    ).fit(X, y)

    gap = 2 + 1
    records = cv.get_result().inner_cv_results
    assert len(records) == 3
    for fold, record in enumerate(records):
        stop = len(X) - 3 + fold - gap
        start = stop - size
        assert record["n_inner_splits"] == 3
        assert len(record["results"]) == len(alphas)
        for candidate in record["results"]:
            expected = []
            for t in range(stop - 3, stop):
                train = slice(start, t - gap)
                model = Ridge(**candidate["params"]).fit(X[train], y[train])
                error = y[t] - model.predict(X[t : t + 1])[0]
                expected.append(-(error**2))
            np.testing.assert_allclose(candidate["scores"], expected, atol=1e-12)
        assert cv.best_params_per_fold_[fold]["alpha"] != alphas[0]
