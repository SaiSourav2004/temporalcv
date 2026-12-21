"""Input checks shared by the validation gates and guardrails."""

from __future__ import annotations

from typing import Any

import numpy as np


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
