"""Property-based tests for the folds of ``CrossFitCV`` (#131, audit 05 CVG-04).

For every (n_samples, n_splits, extra_gap, test_size), ``split`` either raises
``ValueError`` or yields folds for which all of the following hold:

1. Every index lies in ``[0, n_samples)``.
2. It yields ``n_splits - 1`` folds, which is what ``get_n_splits()`` says with and
   without the data.
3. Each training set is ``0 .. test start - extra_gap - 1`` and is not empty.
4. The test folds are consecutive and end at the last row; every fold has
   ``test_size`` rows, and the last fold has at least that many.

It raises exactly when the folds do not fit, a condition the test states on its own.
"""

from __future__ import annotations

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from temporalcv.cv import CrossFitCV

Params = tuple[int, int, int, int | None]


@st.composite
def crossfit_params(draw: st.DrawFn) -> Params:
    """Any (n_samples, n_splits, extra_gap, test_size), fitting or not."""
    n_splits = draw(st.integers(min_value=2, max_value=8))
    n_samples = draw(st.integers(min_value=1, max_value=300))
    extra_gap = draw(st.integers(min_value=0, max_value=40))
    test_size = draw(st.one_of(st.none(), st.integers(min_value=1, max_value=120)))
    return n_samples, n_splits, extra_gap, test_size


def _folds_fit(n_samples: int, n_splits: int, extra_gap: int, test_size: int | None) -> bool:
    """Whether ``n_splits`` folds fit, and fold 1 keeps at least one training row."""
    fold_size = n_samples // n_splits if test_size is None else test_size
    return fold_size >= 1 and n_splits * fold_size <= n_samples and fold_size > extra_gap


@given(crossfit_params())
@settings(max_examples=400, deadline=None)
def test_folds_stay_inside_the_data_or_split_raises(params: Params) -> None:
    n_samples, n_splits, extra_gap, test_size = params
    cv = CrossFitCV(n_splits=n_splits, extra_gap=extra_gap, test_size=test_size)
    X = np.zeros((n_samples, 1))

    if not _folds_fit(n_samples, n_splits, extra_gap, test_size):
        with pytest.raises(ValueError):
            list(cv.split(X))
        assert cv.get_n_splits(X, strict=False) == 0
        return

    folds = list(cv.split(X))
    fold_size = n_samples // n_splits if test_size is None else test_size

    # 1. Inside the data.
    for train, test in folds:
        assert train.min() >= 0 and test.min() >= 0
        assert train.max() < n_samples and test.max() < n_samples

    # 2. The number of folds that get_n_splits reports.
    assert len(folds) == n_splits - 1 == cv.get_n_splits() == cv.get_n_splits(X)

    # 3. Training rows end extra_gap rows before the test rows.
    for train, test in folds:
        assert train.tolist() == list(range(int(test[0]) - extra_gap))
        assert len(train) >= 1

    # 4. Consecutive test folds of fold_size rows, the last one reaching the last row.
    starts = [int(test[0]) for _, test in folds]
    assert starts == [k * fold_size for k in range(1, n_splits)]
    for _, test in folds[:-1]:
        assert len(test) == fold_size
    last = folds[-1][1]
    assert len(last) >= fold_size and int(last[-1]) == n_samples - 1
    for _, test in folds:
        assert test.tolist() == list(range(int(test[0]), int(test[-1]) + 1))
