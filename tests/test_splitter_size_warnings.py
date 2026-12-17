"""
A splitter that delivers less than it was asked for says so.

2.3.1 warns and leaves every fold as it was (issue #62; audit 2026-12-08, rows 22 and 26).
"""

from __future__ import annotations

import itertools
import warnings

import numpy as np
import pytest

from temporalcv import TimeSeriesCrossValidator, WalkForwardCV


def _rows(n: int) -> np.ndarray:
    return np.zeros((n, 1))


def _split(cv: WalkForwardCV | TimeSeriesCrossValidator, n: int) -> tuple[list, list[str]]:
    """Return the folds and the text of every warning raised while splitting."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        folds = list(cv.split(_rows(n)))
    return folds, [str(w.message) for w in caught]


class TestTimeSeriesCrossValidator:
    """``expanding=False`` and ``min_train_size``."""

    def test_expanding_false_warns_on_construction(self) -> None:
        with pytest.warns(UserWarning, match="issues/62"):
            TimeSeriesCrossValidator(expanding=False)

    def test_expanding_true_is_silent(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            folds = list(TimeSeriesCrossValidator(n_splits=5, gap=10).split(_rows(200)))
        assert len(folds) == 5

    def test_fold_shorter_than_min_train_size_warns(self) -> None:
        folds, messages = _split(TimeSeriesCrossValidator(n_splits=5, min_train_size=30), 120)
        assert [len(train) for train, _ in folds] == [20, 40, 60, 80, 100]
        assert len(messages) == 1
        assert "20" in messages[0]
        assert "min_train_size=30" in messages[0]

    def test_min_train_size_that_is_met_is_silent(self) -> None:
        _, messages = _split(TimeSeriesCrossValidator(n_splits=5, min_train_size=20), 120)
        assert messages == []


class TestWalkForwardCV:
    """``n_splits`` and, for an expanding window, ``window_size``."""

    def test_fewer_folds_than_n_splits_warns(self) -> None:
        cv = WalkForwardCV(n_splits=10, window_type="sliding", window_size=50, test_size=10)
        folds, messages = _split(cv, 100)
        assert len(folds) == 5
        assert len(messages) == 1
        assert "5 of the 10" in messages[0]

    def test_expanding_fold_shorter_than_window_size_warns(self) -> None:
        folds, messages = _split(WalkForwardCV(n_splits=5, window_size=80, test_size=10), 100)
        assert [len(train) for train, _ in folds] == [50, 60, 70, 80, 90]
        assert len(messages) == 1
        assert "50" in messages[0]
        assert "window_size=80" in messages[0]

    def test_get_n_splits_is_silent(self) -> None:
        """scikit-learn calls it beside split(); one configuration needs one warning."""
        cv = WalkForwardCV(n_splits=10, window_type="sliding", window_size=50, test_size=10)
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert cv.get_n_splits(_rows(100)) == 5

    def test_every_violation_on_a_grid_warns_and_nothing_else_does(self) -> None:
        """A warning appears exactly when a fold is missing or too short."""
        grid = itertools.product(
            (5, 13, 30, 60, 100, 200),
            (1, 3, 5, 10),
            (None, 3),
            (0, 10),
            (1, 5, 20),
            (("expanding", None), ("expanding", 50), ("sliding", 10), ("sliding", 50)),
        )
        violations = 0
        for n, n_splits, horizon, extra_gap, test_size, (window_type, window_size) in grid:
            cv = WalkForwardCV(
                n_splits=n_splits,
                horizon=horizon,
                extra_gap=extra_gap,
                test_size=test_size,
                window_type=window_type,  # type: ignore[arg-type]
                window_size=window_size,
            )
            try:
                folds, messages = _split(cv, n)
            except ValueError:
                continue  # too little data for one fold: it already raises
            missing = len(folds) < n_splits
            short = window_size is not None and min(len(tr) for tr, _ in folds) < window_size
            violations += missing or short
            assert len(messages) == missing + short, repr(cv)
        assert violations > 100
