"""Imports of optional dependencies, with one error message that names the extra."""

from __future__ import annotations

import importlib
import math
from types import ModuleType

ARCH_MINIMUM = "9.0"


def _leading_integers(version: str) -> tuple[int, ...]:
    """
    Return the leading integers of a version string, for comparison.

    Examples
    --------
    >>> _leading_integers("9.0.0"), _leading_integers("10.1.dev3"), _leading_integers("")
    ((9, 0, 0), (10, 1), ())
    """
    numbers: list[int] = []
    for piece in version.split("."):
        if not piece.isdigit():
            break
        numbers.append(int(piece))
    return tuple(numbers)


def arch_scale(spread: float) -> float:
    """
    Return a power of two near ``spread``, to divide data by before they reach arch.

    arch compares some variances and standard errors with machine epsilon, an absolute
    number, so its results for data of the order of 1e-16 are not those for the same data
    in other units. After the division the spread is between 1 and 2. A division by a
    power of two is exact, so results on an ordinary scale are unchanged by it.

    Parameters
    ----------
    spread : float
        A measure of the spread of the data, such as a mean absolute deviation.

    Returns
    -------
    float
        ``2 ** floor(log2(spread))``, or 1.0 if ``spread`` is zero or not finite.

    Examples
    --------
    >>> arch_scale(3.0), arch_scale(0.3), arch_scale(0.0)
    (2.0, 0.25, 1.0)
    """
    if not math.isfinite(spread) or spread <= 0.0:
        return 1.0
    return math.ldexp(1.0, math.frexp(spread)[1] - 1)


def import_arch(submodule: str, *, needed_by: str) -> ModuleType:
    """
    Import ``arch.<submodule>``, or raise ``ImportError`` naming what needs it and the extra.

    The tests that are delegated to arch (SPA, Reality Check, Phillips-Perron) have no
    in-house fallback: a fallback would be a second implementation whose numbers differ.

    Parameters
    ----------
    submodule : str
        The submodule of arch, such as ``"bootstrap"`` or ``"unitroot"``.
    needed_by : str
        The name of the caller, used in the error message.

    Returns
    -------
    ModuleType
        The imported module.

    Raises
    ------
    ImportError
        If arch is not installed, or if the installed version is below 9.0. The
        tests are checked against arch 9; an older version is not used. arch 8.0.0
        returns the same SPA p-values with and without studentization.

    Examples
    --------
    >>> try:
    ...     module = import_arch("bootstrap", needed_by="spa_test")
    ...     found = hasattr(module, "SPA")
    ... except ImportError as error:
    ...     found = "temporalcv[arch]" in str(error)
    >>> found
    True
    """
    try:
        module = importlib.import_module(f"arch.{submodule}")
        version = str(getattr(importlib.import_module("arch"), "__version__", ""))
    except ImportError as error:
        raise ImportError(
            f"{needed_by} needs the arch package (version {ARCH_MINIMUM} or later), which is "
            "not installed. Install it with: pip install 'temporalcv[arch]'"
        ) from error
    if _leading_integers(version) < _leading_integers(ARCH_MINIMUM):
        raise ImportError(
            f"{needed_by} needs arch {ARCH_MINIMUM} or later, and version {version!r} is "
            "installed. Upgrade it with: pip install 'temporalcv[arch]'"
        )
    return module
