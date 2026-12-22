"""Imports of optional dependencies, with one error message that names the extra."""

from __future__ import annotations

import importlib
from types import ModuleType

ARCH_MINIMUM = "9.0"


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
        If arch is not installed.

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
        return importlib.import_module(f"arch.{submodule}")
    except ImportError as error:
        raise ImportError(
            f"{needed_by} needs the arch package (version {ARCH_MINIMUM} or later), which is "
            "not installed. Install it with: pip install 'temporalcv[arch]'"
        ) from error
