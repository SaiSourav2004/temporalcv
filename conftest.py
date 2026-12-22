"""Pytest hooks for the repository: docstring examples that need an optional dependency.

Two extras bring a package that some docstring examples need:

- ``compare`` brings statsforecast, for the examples that build a ``StatsforecastAdapter``.
- ``arch`` brings arch, for the examples that call ``spa_test``, ``reality_check_test`` or
  ``pp_test``.

Where the package is installed the examples run like every other example. Where it is not,
they are skipped with that reason, so ``pytest --doctest-modules src/temporalcv`` passes on
an install without the extra. CI installs both extras and checks that statsforecast and arch
import before its doctest step, so the examples cannot be skipped there unnoticed.
"""

from __future__ import annotations

import importlib.util
from collections.abc import Iterable

import pytest

STATSFORECAST_MARK = "StatsforecastAdapter("
STATSFORECAST_REASON = (
    "the example builds a StatsforecastAdapter and statsforecast is not installed "
    "(pip install temporalcv[compare])"
)

ARCH_MARKS = ("spa_test(", "reality_check_test(", "pp_test(")
ARCH_REASON = (
    "the example calls a test that is delegated to arch, and arch is not installed "
    "(pip install temporalcv[arch])"
)


def builds_statsforecast_adapter(sources: Iterable[str]) -> bool:
    """Whether any line of a docstring example constructs a ``StatsforecastAdapter``."""
    return any(STATSFORECAST_MARK in source for source in sources)


def calls_an_arch_test(sources: Iterable[str]) -> bool:
    """Whether any line of a docstring example calls a test that is delegated to arch."""
    return any(mark in source for source in sources for mark in ARCH_MARKS)


def statsforecast_installed() -> bool:
    """Whether statsforecast can be imported in this environment."""
    return importlib.util.find_spec("statsforecast") is not None


def arch_installed() -> bool:
    """Whether arch can be imported in this environment."""
    return importlib.util.find_spec("arch") is not None


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Skip, with the reason, the examples whose optional dependency is absent."""
    checks = []
    if not statsforecast_installed():
        checks.append((builds_statsforecast_adapter, STATSFORECAST_REASON))
    if not arch_installed():
        checks.append((calls_an_arch_test, ARCH_REASON))
    if not checks:
        return
    for item in items:
        # Only a doctest item has ``dtest``. The attribute is read by name because
        # ``pytest.DoctestItem`` is not public in pytest 7.0, the declared floor.
        dtest = getattr(item, "dtest", None)
        if dtest is None:
            continue
        sources = [example.source for example in dtest.examples]
        for needs, reason in checks:
            if needs(sources):
                item.add_marker(pytest.mark.skip(reason=reason))
