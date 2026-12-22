"""A sliding outer window must leave room for validation inside it."""

import unittest
import warnings

import numpy as np
from sklearn.linear_model import Ridge

from temporalcv.cv import NestedWalkForwardCV


class TestNestedSliding(unittest.TestCase):
    def test_search_runs_in_every_outer_fold(self) -> None:
        rng = np.random.default_rng(42)
        X = rng.standard_normal((500, 3))
        y = X @ [1.0, -2.0, 0.5] + rng.normal(scale=0.01, size=len(X))
        for size in (120, 400):
            with self.subTest(size=size), warnings.catch_warnings():
                warnings.filterwarnings("error", message="Inner CV has only")
                cv = NestedWalkForwardCV(
                    estimator=Ridge(),
                    param_grid={"alpha": [1000.0, 0.01, 1.0]},
                    window_type="sliding",
                    window_size=size,
                    horizon=2,
                    extra_gap=1,
                    n_outer_splits=3,
                    n_inner_splits=3,
                )
                cv.fit(X, y)
                self.assertEqual(len(cv.best_params_per_fold_), 3)
                for params in cv.best_params_per_fold_:
                    self.assertNotEqual(params["alpha"], 1000.0)
