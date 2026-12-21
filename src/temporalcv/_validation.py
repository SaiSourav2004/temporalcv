"""Input checks shared by the validation gates, the guardrails and the metrics."""

from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import NDArray


def require_finite(**inputs: Any) -> None:
    """
    Raise ``ValueError`` naming the first input that holds a NaN or an infinity.

    Every comparison with NaN is false, so a gate that only asks "is this too good?"
    answers "no" and passes. A value that cannot be judged has to be refused instead.
    """
    for name, value in inputs.items():
        values = np.asarray(value, dtype=float)
        if np.isfinite(values).all():
            continue
        if values.ndim == 0:
            raise ValueError(f"{name} must be a finite number, got {value}.")
        kind = "NaN" if np.isnan(values).any() else "infinite"
        raise ValueError(
            f"{name} contains {kind} values. Clean data before processing. "
            "Use np.nan_to_num() or dropna() to handle missing values."
        )


def require_not_nan(**inputs: float) -> None:
    """
    Raise ``ValueError`` naming the first threshold that is NaN.

    An infinite threshold is allowed: it switches a check off on purpose.
    """
    for name, value in inputs.items():
        if np.isnan(value):
            raise ValueError(f"{name} must be a number, got {value}.")


def check_option(name: str, value: object, allowed: tuple[str, ...]) -> None:
    """
    Raise ``ValueError`` unless ``value`` is one of the ``allowed`` strings.

    The message names the parameter, the accepted values and the value received.
    """
    if not isinstance(value, str) or value not in allowed:
        accepted = ", ".join(repr(a) for a in allowed)
        raise ValueError(f"{name} must be one of {accepted}; got {value!r}.")


def as_vector(
    values: Any,
    name: str,
    *,
    allow_empty: bool = False,
    allow_nan: bool = False,
) -> NDArray[np.float64]:
    """
    Return ``values`` as a one-dimensional float array, or raise ``ValueError`` naming it.

    A metric is a mean over paired observations. A column of ``n`` predictions
    broadcasts against ``n`` flat actuals into an ``n`` by ``n`` matrix, an empty
    array has no mean, and every comparison with NaN is false. Each of those
    inputs used to return a number that described nothing.

    Parameters
    ----------
    values : array-like
        The input to convert.
    name : str
        The name used for the input in the error message.
    allow_empty : bool, default False
        Accept an array of length zero. For functions that return one value per
        element, where an empty input has an empty answer.
    allow_nan : bool, default False
        Accept NaN. For functions that return one value per element and pass a
        missing value through to the same position of the result.

    Raises
    ------
    ValueError
        If the input is not one-dimensional, or is empty or holds NaN where
        that is not allowed.
    """
    vector: NDArray[np.float64] = np.asarray(values, dtype=np.float64)
    if vector.ndim != 1:
        raise ValueError(f"{name} must be one-dimensional, got shape {vector.shape}")
    if vector.size == 0 and not allow_empty:
        raise ValueError(f"{name} cannot be empty")
    if not allow_nan and np.isnan(vector).any():
        raise ValueError(
            f"{name} contains NaN values. Clean data before processing. "
            "Use np.nan_to_num() or dropna() to handle missing values."
        )
    return vector


def require_same_length(**arrays: NDArray[Any]) -> None:
    """
    Raise ``ValueError`` unless every array has the length of the first one.

    The message names each array with its length.
    """
    lengths = {name: len(array) for name, array in arrays.items()}
    if len(set(lengths.values())) > 1:
        got = ", ".join(f"{name}={length}" for name, length in lengths.items())
        raise ValueError(f"Array lengths must match. Got {got}")
