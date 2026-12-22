"""The conformance checks still check under ``python -O`` (#137, audit 03 CODE-08).

``python -O`` removes every ``assert`` statement. Until 2.5.0 the four ``check_*``
functions of ``temporalcv.conformance`` were written with ``assert``, so under ``-O``
each returned ``None`` for any object: a shuffled ``KFold`` passed as a temporal
splitter. The checks now raise ``AssertionError`` themselves.

Each case runs in a subprocess started with ``-O``, against the same copy of the
package that this test process imported.
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import temporalcv
import temporalcv.conformance

_PACKAGE_ROOT = str(Path(temporalcv.__file__).resolve().parents[1])

_SCRIPT = """
import json, sys
from sklearn.model_selection import KFold
from temporalcv import (
    WalkForwardCV,
    check_bootstrap_strategy,
    check_forecast_adapter,
    check_temporal_estimator,
    check_temporal_splitter,
)

assert_statements_run = False
try:
    assert False
except AssertionError:
    assert_statements_run = True

cases = {{
    "shuffled_kfold": lambda: check_temporal_splitter(KFold(3, shuffle=True, random_state=0)),
    "not_a_splitter": lambda: check_temporal_splitter(object()),
    "not_an_estimator": lambda: check_temporal_estimator(object()),
    "not_a_strategy": lambda: check_bootstrap_strategy(object()),
    "not_an_adapter": lambda: check_forecast_adapter(object()),
    "walk_forward": lambda: check_temporal_splitter(WalkForwardCV(n_splits=3, test_size=5)),
}}
try:
    cases[{case!r}]()
    outcome = {{"raised": None, "message": ""}}
except Exception as error:
    outcome = {{"raised": type(error).__name__, "message": str(error)}}
outcome["optimize"] = sys.flags.optimize
outcome["assert_statements_run"] = assert_statements_run
print(json.dumps(outcome))
"""


def _run_optimized(case: str) -> dict[str, object]:
    """Run one conformance check under ``python -O`` and return what it raised."""
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [_PACKAGE_ROOT, env.get("PYTHONPATH", "")]))
    done = subprocess.run(
        [sys.executable, "-O", "-W", "ignore", "-c", _SCRIPT.format(case=case)],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    outcome: dict[str, object] = json.loads(done.stdout.strip().splitlines()[-1])
    # The subprocess really ran without assert statements.
    assert outcome["optimize"] == 1
    assert outcome["assert_statements_run"] is False
    return outcome


@pytest.mark.parametrize(
    ("case", "message"),
    [
        ("shuffled_kfold", "lookahead"),
        ("not_a_splitter", "does not satisfy the Splitter Protocol"),
        ("not_an_estimator", "has no callable fit()"),
        ("not_a_strategy", "does not satisfy the SupportsBootstrap Protocol"),
        ("not_an_adapter", "does not satisfy the SupportsForecast Protocol"),
    ],
)
def test_a_violation_raises_assertion_error_under_dash_o(case: str, message: str) -> None:
    outcome = _run_optimized(case)
    assert outcome["raised"] == "AssertionError"
    assert message in str(outcome["message"])


def test_a_conforming_splitter_passes_under_dash_o() -> None:
    assert _run_optimized("walk_forward")["raised"] is None


def test_the_module_holds_no_assert_statement() -> None:
    """A new ``assert`` in the module would be a check that ``-O`` removes."""
    source = Path(temporalcv.conformance.__file__).read_text()
    lines = [node.lineno for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Assert)]
    assert lines == [], f"conformance.py has assert statements at lines {lines}"
