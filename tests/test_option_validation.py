"""
Every option that is typed ``Literal[...]`` must reject a value outside its list.

Until 2.4.1 the dispatch was ``if x == "two-sided": ... elif x == "less": ... else:``, so a
misspelled string took the last branch: ``dm_test(..., alternative="two_sided")`` returned
the one-sided p-value (#94).

``CALLS`` holds one call per ``Literal`` parameter. ``test_table_is_complete`` scans the
public API and fails when a ``Literal`` parameter of a covered module has no entry.
Modules still to be covered are listed in ``PENDING_MODULES``, each with the 2.5.0 group
that will clear it; the list must be empty when 2.5.0 is released.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
import typing
from collections.abc import Callable
from typing import Any

import numpy as np
import pytest

import temporalcv
from temporalcv import statistical_tests as st

BOGUS = "two_sided"  # the misspelling of the issue; not a member of any option list

_RNG = np.random.default_rng(0)
_E1 = _RNG.standard_normal(80)
_E2 = _RNG.standard_normal(80)
_Y = _RNG.standard_normal(80)
_MODELS = {"a": _E1, "b": _E2}

# (module, callable, parameter) -> a call that passes ``value`` for that parameter.
CALLS: dict[tuple[str, str, str], Callable[[Any], object]] = {
    ("temporalcv.statistical_tests", "dm_test", "alternative"): lambda v: st.dm_test(
        _E1, _E2, alternative=v
    ),
    ("temporalcv.statistical_tests", "dm_test", "loss"): lambda v: st.dm_test(_E1, _E2, loss=v),
    ("temporalcv.statistical_tests", "dm_test", "variance_method"): lambda v: st.dm_test(
        _E1, _E2, variance_method=v
    ),
    ("temporalcv.statistical_tests", "cw_test", "alternative"): lambda v: st.cw_test(
        _E1, _E2, _Y - _E1, _Y - _E2, alternative=v
    ),
    ("temporalcv.statistical_tests", "cw_test", "loss"): lambda v: st.cw_test(
        _E1, _E2, _Y - _E1, _Y - _E2, loss=v
    ),
    ("temporalcv.statistical_tests", "cw_test", "variance_method"): lambda v: st.cw_test(
        _E1, _E2, _Y - _E1, _Y - _E2, variance_method=v
    ),
    ("temporalcv.statistical_tests", "gw_test", "alternative"): lambda v: st.gw_test(
        _E1, _E2, alternative=v
    ),
    ("temporalcv.statistical_tests", "gw_test", "loss"): lambda v: st.gw_test(_E1, _E2, loss=v),
    (
        "temporalcv.statistical_tests",
        "forecast_encompassing_test",
        "alternative",
    ): lambda v: st.forecast_encompassing_test(_Y, _Y - _E1, _Y - _E2, alternative=v),
    (
        "temporalcv.statistical_tests",
        "compare_multiple_models",
        "loss",
    ): lambda v: st.compare_multiple_models(_MODELS, loss=v),
    ("temporalcv.statistical_tests", "compare_horizons", "alternative"): lambda v: (
        st.compare_horizons(_E1, _E2, horizons=(1, 2), alternative=v)
    ),
    ("temporalcv.statistical_tests", "compare_horizons", "loss"): lambda v: st.compare_horizons(
        _E1, _E2, horizons=(1, 2), loss=v
    ),
    ("temporalcv.statistical_tests", "compare_horizons", "variance_method"): lambda v: (
        st.compare_horizons(_E1, _E2, horizons=(1, 2), variance_method=v)
    ),
    (
        "temporalcv.statistical_tests",
        "compare_models_horizons",
        "loss",
    ): lambda v: st.compare_models_horizons(_MODELS, horizons=(1, 2), loss=v),
    ("temporalcv.statistical_tests", "reality_check_test", "loss"): lambda v: st.reality_check_test(
        _E1, {"b": _E2}, loss=v, n_bootstrap=20, random_state=0
    ),
    ("temporalcv.statistical_tests", "spa_test", "loss"): lambda v: st.spa_test(
        _E1, {"b": _E2}, loss=v, n_bootstrap=20, random_state=0
    ),
}

# Modules whose ``Literal`` parameters are not yet in ``CALLS``, with the 2.5.0 group that
# adds them (docs/plans/active/2026-12-21_program_to_3.0.0.md, stage 2).
PENDING_MODULES: dict[str, str] = {
    "temporalcv.bagging.base": "group 2, bootstrap and conformal",
    "temporalcv.inference.wild_bootstrap": "group 2, bootstrap and conformal",
    "temporalcv.metrics.core": "group 3, metrics",
    "temporalcv.metrics.event": "group 3, metrics",
    "temporalcv.metrics.volatility_weighted": "group 3, metrics",
    "temporalcv.compare.runner": "group 3, metrics",
    "temporalcv.compare.adapters.statsforecast_adapter": "group 3, metrics",
    "temporalcv.persistence": "group 3, metrics",
    "temporalcv.cv": "group 4, splitters",
    "temporalcv.gates": "group 5, gates, regimes and changepoints",
    "temporalcv.regimes": "group 5, gates, regimes and changepoints",
    "temporalcv.changepoint": "group 5, gates, regimes and changepoints",
    "temporalcv.diagnostics.influence": "group 5, gates, regimes and changepoints",
    "temporalcv.diagnostics.sensitivity": "group 5, gates, regimes and changepoints",
    "temporalcv.lag_selection": "group 6, lag selection and loaders",
    "temporalcv.benchmarks.fred": "group 6, lag selection and loaders",
    "temporalcv.benchmarks.monash": "group 6, lag selection and loaders",
    "temporalcv.hac": "group 1 follow-up, with the HAC work",
    "temporalcv.stationarity": "group 5, gates, regimes and changepoints",
}


def _literal_args(annotation: object) -> list[tuple[object, ...]]:
    """The argument lists of every ``Literal`` inside ``annotation``."""
    if typing.get_origin(annotation) is typing.Literal:
        return [typing.get_args(annotation)]
    found: list[tuple[object, ...]] = []
    for arg in typing.get_args(annotation):
        found += _literal_args(arg)
    return found


def _public_literal_parameters() -> dict[tuple[str, str, str], tuple[object, ...]]:
    """Every ``Literal`` parameter of every callable named in a module's ``__all__``."""
    found: dict[tuple[str, str, str], tuple[object, ...]] = {}
    names = ["temporalcv"] + [
        m.name for m in pkgutil.walk_packages(temporalcv.__path__, "temporalcv.")
    ]
    for module_name in names:
        try:
            module = importlib.import_module(module_name)
        except ImportError:  # an optional dependency is absent
            continue
        for name in getattr(module, "__all__", []):
            obj = getattr(module, name, None)
            if obj is None or not callable(obj):
                continue
            if inspect.isclass(obj):
                targets = [(f"{name}.__init__", obj.__init__)]
                targets += [
                    (f"{name}.{attr}", fn)
                    for attr, fn in vars(obj).items()
                    if inspect.isfunction(fn) and not attr.startswith("_")
                ]
            else:
                targets = [(name, obj)]
            for qualified, fn in targets:
                try:
                    hints = typing.get_type_hints(fn)
                except Exception:  # noqa: BLE001 - an unresolvable annotation is not this test's subject
                    continue
                for parameter, annotation in hints.items():
                    if parameter == "return":
                        continue
                    for args in _literal_args(annotation):
                        key = (getattr(fn, "__module__", module_name), qualified, parameter)
                        found.setdefault(key, args)
    return found


@pytest.mark.parametrize("key", sorted(CALLS), ids=lambda k: f"{k[1]}({k[2]})")
def test_unknown_option_raises(key: tuple[str, str, str]) -> None:
    """A value outside the list raises ``ValueError`` naming the parameter and the list."""
    _, _, parameter = key
    accepted = _public_literal_parameters()[key]

    with pytest.raises(ValueError, match=parameter) as excinfo:
        CALLS[key](BOGUS)

    message = str(excinfo.value)
    assert repr(BOGUS) in message
    for value in accepted:
        assert repr(value) in message, f"{value!r} is not named in: {message}"


@pytest.mark.parametrize("key", sorted(CALLS), ids=lambda k: f"{k[1]}({k[2]})")
@pytest.mark.parametrize("value", [None, 1, "TWO-SIDED"])
def test_wrong_type_or_case_raises(key: tuple[str, str, str], value: object) -> None:
    """``None``, a number and a differently cased string are refused too."""
    with pytest.raises(ValueError, match=key[2]):
        CALLS[key](value)


def test_the_issue_example() -> None:
    """``dm_test(..., alternative="two_sided")`` raises and names the accepted values (#94)."""
    with pytest.raises(ValueError) as excinfo:
        st.dm_test(_E1, _E2, alternative="two_sided")  # type: ignore[arg-type]

    assert str(excinfo.value) == (
        "alternative must be one of 'two-sided', 'less', 'greater'; got 'two_sided'."
    )


def test_table_is_complete() -> None:
    """Each ``Literal`` parameter of a covered module has an entry in ``CALLS``."""
    public = _public_literal_parameters()
    missing = sorted(key for key in public if key[0] not in PENDING_MODULES and key not in CALLS)
    stale = sorted(key for key in CALLS if key not in public)

    assert not missing, f"Literal parameters without a call in CALLS: {missing}"
    assert not stale, f"entries of CALLS that match no public Literal parameter: {stale}"


def test_pending_modules_still_have_literal_parameters() -> None:
    """A module leaves ``PENDING_MODULES`` when its parameters are in ``CALLS``."""
    modules_with_literals = {key[0] for key in _public_literal_parameters()}
    try:
        importlib.import_module("statsforecast")
        optional_missing: set[str] = set()
    except ImportError:
        optional_missing = {"temporalcv.compare.adapters.statsforecast_adapter"}

    unknown = set(PENDING_MODULES) - modules_with_literals - optional_missing
    assert not unknown, f"PENDING_MODULES names modules with no Literal parameter: {unknown}"
