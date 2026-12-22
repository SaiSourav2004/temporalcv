"""
Tests for CrossFitCV temporal cross-fitting.

Tests the forward-only cross-fitting implementation for debiased metrics.

Knowledge Tier: [T1] - Cross-fitting debiasing, [T2] - Temporal adaptation
"""

from __future__ import annotations

import numpy as np
import pytest
from sklearn.linear_model import Ridge

from temporalcv.cv import CrossFitCV


class TestCrossFitCVBasic:
    """Basic functionality tests for CrossFitCV."""

    def test_basic_split_runs(self) -> None:
        """Basic split should run without errors."""
        cv = CrossFitCV(n_splits=5)
        X = np.random.default_rng(42).standard_normal((100, 3))

        splits = list(cv.split(X))

        # n_splits - 1 because fold 0 is skipped (no training data)
        assert len(splits) == 4

    def test_forward_only_semantics(self) -> None:
        """Training indices should always be before test indices."""
        cv = CrossFitCV(n_splits=5)
        X = np.random.default_rng(42).standard_normal((100, 3))

        for train_idx, test_idx in cv.split(X):
            # All training indices should be before all test indices
            assert train_idx.max() < test_idx.min()

    def test_non_overlapping_test_folds(self) -> None:
        """Each observation should appear in exactly one test fold."""
        cv = CrossFitCV(n_splits=5)
        X = np.random.default_rng(42).standard_normal((100, 3))

        all_test_indices = []
        for _, test_idx in cv.split(X):
            all_test_indices.extend(test_idx)

        # Check no duplicates
        assert len(all_test_indices) == len(set(all_test_indices))

    def test_fold_0_not_included(self) -> None:
        """Fold 0 should not appear in test indices (no training data)."""
        cv = CrossFitCV(n_splits=5)
        n_samples = 100
        X = np.random.default_rng(42).standard_normal((n_samples, 3))
        fold_size = n_samples // 5  # 20

        all_test_indices = []
        for _, test_idx in cv.split(X):
            all_test_indices.extend(test_idx)

        # Fold 0 is indices 0-19, should NOT be in test indices
        for i in range(fold_size):
            assert i not in all_test_indices


class TestFitPredict:
    """Tests for fit_predict method."""

    def test_fit_predict_returns_correct_shape(self) -> None:
        """fit_predict should return array of same length as y."""
        rng = np.random.default_rng(42)
        n = 100
        X = rng.standard_normal((n, 3))
        y = X @ rng.standard_normal(3) + rng.standard_normal(n) * 0.1

        cv = CrossFitCV(n_splits=5)
        predictions = cv.fit_predict(Ridge(), X, y)

        assert len(predictions) == n

    def test_first_fold_is_nan(self) -> None:
        """First fold predictions should be NaN (no training data)."""
        rng = np.random.default_rng(42)
        n = 100
        X = rng.standard_normal((n, 3))
        y = X @ rng.standard_normal(3) + rng.standard_normal(n) * 0.1

        cv = CrossFitCV(n_splits=5)
        predictions = cv.fit_predict(Ridge(), X, y)

        fold_size = n // 5  # 20
        # First fold (indices 0-19) should be NaN
        assert np.all(np.isnan(predictions[:fold_size]))
        # Other folds should NOT be NaN
        assert np.all(~np.isnan(predictions[fold_size:]))

    def test_predictions_are_out_of_sample(self) -> None:
        """Predictions should be truly out-of-sample."""
        rng = np.random.default_rng(42)
        n = 100
        X = rng.standard_normal((n, 3))
        # Create relationship that would overfit in-sample
        y = X @ np.array([1.0, 2.0, 3.0]) + rng.standard_normal(n) * 0.5

        cv = CrossFitCV(n_splits=5)

        # Get out-of-sample predictions
        oos_predictions = cv.fit_predict(Ridge(alpha=0.0), X, y)

        # Compare to in-sample predictions
        model = Ridge(alpha=0.0)
        model.fit(X, y)
        in_sample_predictions = model.predict(X)

        # Out-of-sample predictions should differ from in-sample
        valid_mask = ~np.isnan(oos_predictions)
        assert not np.allclose(oos_predictions[valid_mask], in_sample_predictions[valid_mask])


class TestFitPredictResiduals:
    """Tests for fit_predict_residuals method."""

    def test_residuals_are_y_minus_predictions(self) -> None:
        """Residuals should equal y - predictions."""
        rng = np.random.default_rng(42)
        n = 100
        X = rng.standard_normal((n, 3))
        y = X @ rng.standard_normal(3) + rng.standard_normal(n) * 0.1

        cv = CrossFitCV(n_splits=5)
        predictions = cv.fit_predict(Ridge(), X, y)
        residuals = cv.fit_predict_residuals(Ridge(), X, y)

        valid_mask = ~np.isnan(predictions)
        np.testing.assert_allclose(residuals[valid_mask], y[valid_mask] - predictions[valid_mask])


class TestGapEnforcement:
    """Tests for gap parameter."""

    def test_gap_enforced_in_splits(self) -> None:
        """Gap should be enforced between train and test."""
        cv = CrossFitCV(n_splits=5, extra_gap=5)
        X = np.random.default_rng(42).standard_normal((100, 3))

        for train_idx, test_idx in cv.split(X):
            actual_gap = test_idx.min() - train_idx.max() - 1
            assert actual_gap >= 5

    def test_a_gap_as_long_as_a_fold_raises(self) -> None:
        """
        A gap that leaves fold 1 without training rows raises (#131).

        Until 2.5.0 this test read "a large gap may reduce the number of valid splits":
        50 rows in 5 folds of 10 with ``extra_gap=10`` yielded 3 folds without a word.
        """
        X = np.random.default_rng(42).standard_normal((50, 3))

        assert len(list(CrossFitCV(n_splits=5, extra_gap=9).split(X))) == 4
        with pytest.raises(ValueError, match="Fold 1 would train on 0 samples"):
            list(CrossFitCV(n_splits=5, extra_gap=10).split(X))


class TestGetNSplits:
    """Tests for get_n_splits method."""

    def test_get_n_splits_without_x(self) -> None:
        """Without X, should return n_splits - 1."""
        cv = CrossFitCV(n_splits=5)

        assert cv.get_n_splits() == 4

    def test_get_n_splits_with_x(self) -> None:
        """With X, should return actual number of valid splits."""
        cv = CrossFitCV(n_splits=5)
        X = np.random.default_rng(42).standard_normal((100, 3))

        actual = cv.get_n_splits(X)
        expected = len(list(cv.split(X)))

        assert actual == expected


class TestFoldIndices:
    """Tests for get_fold_indices method."""

    def test_fold_indices_correct(self) -> None:
        """Fold indices should divide data correctly."""
        cv = CrossFitCV(n_splits=5)
        X = np.random.default_rng(42).standard_normal((100, 3))

        folds = cv.get_fold_indices(X)

        assert len(folds) == 5
        # Check consecutive
        for i in range(len(folds) - 1):
            assert folds[i][1] == folds[i + 1][0]

        # Check covers all data
        assert folds[0][0] == 0
        assert folds[-1][1] == 100


class TestEdgeCases:
    """Edge case tests for CrossFitCV."""

    def test_minimum_splits(self) -> None:
        """Should work with minimum 2 splits."""
        cv = CrossFitCV(n_splits=2)
        X = np.random.default_rng(42).standard_normal((100, 3))

        splits = list(cv.split(X))

        assert len(splits) == 1  # Only fold 1, fold 0 skipped

    def test_one_split_raises(self) -> None:
        """Should raise error with n_splits=1."""
        with pytest.raises(ValueError, match="n_splits must be >= 2"):
            CrossFitCV(n_splits=1)

    def test_small_data_with_many_splits(self) -> None:
        """Should handle small data gracefully."""
        cv = CrossFitCV(n_splits=5)
        X = np.random.default_rng(42).standard_normal((10, 3))

        # Should work but have few samples per fold
        splits = list(cv.split(X))
        assert len(splits) <= 4

    def test_negative_gap_raises(self) -> None:
        """Should raise error for negative gap."""
        with pytest.raises(ValueError, match="gap must be >= 0"):
            CrossFitCV(n_splits=5, extra_gap=-1)

    def test_test_size_parameter(self) -> None:
        """Custom test_size should be respected."""
        cv = CrossFitCV(n_splits=5, test_size=10)
        X = np.random.default_rng(42).standard_normal((100, 3))

        for _, test_idx in cv.split(X):
            # All but last fold should have test_size samples
            if test_idx[-1] < 99:  # Not last fold
                assert len(test_idx) == 10


class TestFoldsThatDoNotFitRaise:
    """
    ``split`` raises when the folds do not fit; it yields ``n_splits - 1`` folds otherwise.

    Issue #131 (audit of 2026-12-08, 05 CVG-04). On 2.5.0,
    ``CrossFitCV(n_splits=5, test_size=30)`` on 100 rows yielded the test rows 90 to 119,
    and ``extra_gap=25`` yielded 3 folds where ``get_n_splits()`` said 4.
    """

    X = np.zeros((100, 2))

    def test_a_test_size_that_overruns_the_data_raises(self) -> None:
        cv = CrossFitCV(n_splits=5, test_size=30)
        with pytest.raises(ValueError, match=r"Not enough samples \(100\) for 5 splits") as info:
            list(cv.split(self.X))
        assert "n_splits=5 x test_size=30" in str(info.value)
        assert "at least 150 samples" in str(info.value)

    def test_no_yielded_index_lies_beyond_the_data(self) -> None:
        """The largest ``test_size`` that fits: 5 folds of 20 rows in 100."""
        folds = list(CrossFitCV(n_splits=5, test_size=20).split(self.X))
        assert [(int(te[0]), int(te[-1])) for _, te in folds] == [
            (20, 39),
            (40, 59),
            (60, 79),
            (80, 99),
        ]
        with pytest.raises(ValueError, match="at least 105 samples"):
            list(CrossFitCV(n_splits=5, test_size=21).split(self.X))

    def test_fit_predict_raises_value_error_not_index_error(self) -> None:
        """On 2.5.0: ``IndexError: index 100 is out of bounds for axis 0 with size 100``."""
        y = np.arange(100.0)
        with pytest.raises(ValueError, match="Not enough samples"):
            CrossFitCV(n_splits=5, test_size=30).fit_predict(Ridge(), self.X, y)

    def test_a_gap_that_empties_fold_1_raises(self) -> None:
        cv = CrossFitCV(n_splits=5, extra_gap=25)
        with pytest.raises(ValueError, match="Fold 1 would train on 0 samples") as info:
            list(cv.split(self.X))
        assert "extra_gap=25" in str(info.value)
        assert "at least 130 samples" in str(info.value)

    def test_the_longest_gap_that_fits_leaves_one_training_row(self) -> None:
        folds = list(CrossFitCV(n_splits=5, extra_gap=19).split(self.X))
        assert len(folds) == 4
        assert folds[0][0].tolist() == [0]
        assert int(folds[0][1][0]) == 20

    def test_a_gap_as_long_as_test_size_raises_whatever_the_data(self) -> None:
        cv = CrossFitCV(n_splits=3, test_size=10, extra_gap=10)
        with pytest.raises(ValueError, match="test_size=10 must be larger than extra_gap=10"):
            list(cv.split(np.zeros((10_000, 1))))

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"n_splits": 5},
            {"n_splits": 5, "extra_gap": 19},
            {"n_splits": 5, "test_size": 10},
            {"n_splits": 5, "test_size": 20, "extra_gap": 3},
            {"n_splits": 2, "test_size": 50},
        ],
    )
    def test_get_n_splits_is_the_number_of_folds_yielded(self, kwargs: dict[str, int]) -> None:
        cv = CrossFitCV(**kwargs)
        yielded = len(list(cv.split(self.X)))
        assert cv.get_n_splits() == cv.get_n_splits(self.X) == yielded == kwargs["n_splits"] - 1

    @pytest.mark.parametrize("kwargs", [{"test_size": 30}, {"extra_gap": 25}])
    def test_get_n_splits_with_data_raises_or_returns_zero(self, kwargs: dict[str, int]) -> None:
        cv = CrossFitCV(n_splits=5, **kwargs)
        with pytest.raises(ValueError, match="Cannot compute n_splits: Not enough samples"):
            cv.get_n_splits(self.X)
        assert cv.get_n_splits(self.X, strict=False) == 0

    def test_get_fold_indices_raises_for_the_same_configurations(self) -> None:
        with pytest.raises(ValueError, match="Not enough samples"):
            CrossFitCV(n_splits=5, test_size=30).get_fold_indices(self.X)

    def test_the_last_fold_takes_the_rows_that_remain(self) -> None:
        """Unchanged: every row after fold 0 is predicted once."""
        folds = list(CrossFitCV(n_splits=5, test_size=10).split(self.X))
        assert [len(te) for _, te in folds] == [10, 10, 10, 60]
        assert int(folds[-1][1][-1]) == 99


class TestSklearnCompatibility:
    """Tests for sklearn compatibility."""

    def test_with_cross_val_score(self) -> None:
        """Should work with sklearn cross_val_score."""
        from sklearn.model_selection import cross_val_score

        rng = np.random.default_rng(42)
        n = 100
        X = rng.standard_normal((n, 3))
        y = X @ rng.standard_normal(3) + rng.standard_normal(n) * 0.1

        cv = CrossFitCV(n_splits=5)
        scores = cross_val_score(Ridge(), X, y, cv=cv)

        assert len(scores) == 4  # n_splits - 1

    def test_repr(self) -> None:
        """Repr should be informative."""
        cv = CrossFitCV(n_splits=5, extra_gap=2, test_size=10)

        repr_str = repr(cv)

        assert "CrossFitCV" in repr_str
        assert "n_splits=5" in repr_str
        assert "extra_gap=2" in repr_str
        assert "test_size=10" in repr_str
