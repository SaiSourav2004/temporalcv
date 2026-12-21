"""
The two helpers of ``temporalcv._validation`` added in 2.5.0 for the gates and diagnostics.

``check_option_or`` checks a parameter that takes a keyword or a value of another type
(``block_size="auto"`` or an integer). ``fresh_copy`` gives each fit its own model.
"""

from __future__ import annotations

import copy
import threading

import numpy as np
import pytest
from sklearn.linear_model import Ridge

from temporalcv._validation import check_option_or, fresh_copy


class _Counting:
    """No ``get_params``: ``sklearn.base.clone`` refuses it."""

    def __init__(self) -> None:
        self.n_fits = 0

    def fit(self, X: np.ndarray, y: np.ndarray) -> _Counting:
        self.n_fits += 1
        return self


class _Uncopyable(_Counting):
    """Holds a lock, which ``copy.deepcopy`` cannot copy."""

    def __init__(self) -> None:
        super().__init__()
        self.lock = threading.Lock()


class TestFreshCopy:
    X = np.arange(20, dtype=float).reshape(-1, 1)
    y = np.zeros(20)

    def test_fresh_copy_of_an_estimator_is_unfitted_and_keeps_its_parameters(self) -> None:
        fitted = Ridge(alpha=3.0).fit(self.X, self.y)
        fresh = fresh_copy(fitted)

        assert fresh is not fitted
        assert fresh.get_params() == fitted.get_params()
        assert not hasattr(fresh, "coef_")

    def test_fresh_copy_without_get_params_is_a_deep_copy(self) -> None:
        model = _Counting()
        model.n_fits = 4
        fresh = fresh_copy(model)

        fresh.fit(self.X, self.y)
        assert (model.n_fits, fresh.n_fits) == (4, 5)

    def test_fresh_copy_of_an_uncopyable_model_raises(self) -> None:
        with pytest.raises(TypeError, match="Cannot make a fresh copy of a _Uncopyable"):
            fresh_copy(_Uncopyable())
        with pytest.raises(TypeError):
            copy.deepcopy(_Uncopyable())  # the reason, shown directly


class TestCheckOptionOr:
    def test_the_keyword_and_the_other_type_pass(self) -> None:
        check_option_or("block_size", "auto", ("auto",), "an integer", (int, np.integer))
        check_option_or("block_size", 4, ("auto",), "an integer", (int, np.integer))
        check_option_or("block_size", np.int64(4), ("auto",), "an integer", (int, np.integer))

    @pytest.mark.parametrize("value", ["Auto", "", None, 2.5, True])
    def test_anything_else_raises(self, value: object) -> None:
        with pytest.raises(ValueError) as excinfo:
            check_option_or("block_size", value, ("auto",), "an integer", (int, np.integer))

        assert str(excinfo.value) == f"block_size must be 'auto' or an integer; got {value!r}."

    def test_without_types_only_strings_are_checked(self) -> None:
        check_option_or("regimes", None, ("auto",), "an array")
        check_option_or("regimes", np.array(["A"]), ("auto",), "an array")
        with pytest.raises(ValueError, match="regimes must be 'auto' or an array"):
            check_option_or("regimes", "automatic", ("auto",), "an array")
