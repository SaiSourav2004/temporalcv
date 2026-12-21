"""Pytest hooks for the repository: docstring examples that need an optional dependency.

The examples that build a ``StatsforecastAdapter`` need statsforecast, which comes
with the ``compare`` extra (``pip install temporalcv[compare]``). Where statsforecast
is installed they run like every other example. Where it is not, they are skipped
with that reason, so ``pytest --doctest-modules src/temporalcv`` passes on an
install without the extra. CI installs the extra and checks that statsforecast
imports before its doctest step, so the examples cannot be skipped there unnoticed.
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


def builds_statsforecast_adapter(sources: Iterable[str]) -> bool:
    """Whether any line of a docstring example constructs a ``StatsforecastAdapter``."""
    return any(STATSFORECAST_MARK in source for source in sources)


def statsforecast_installed() -> bool:
    """Whether statsforecast can be imported in this environment."""
    return importlib.util.find_spec("statsforecast") is not None


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Skip the statsforecast examples, with the reason, where statsforecast is absent."""
    if statsforecast_installed():
        return
    for item in items:
        # Only a doctest item has ``dtest``. The attribute is read by name because
        # ``pytest.DoctestItem`` is not public in pytest 7.0, the declared floor.
        dtest = getattr(item, "dtest", None)
        if dtest is None:
            continue
        if builds_statsforecast_adapter(example.source for example in dtest.examples):
            item.add_marker(pytest.mark.skip(reason=STATSFORECAST_REASON))
