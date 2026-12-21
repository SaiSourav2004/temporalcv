"""
The docstring examples that need statsforecast are skipped, with the reason, where it is absent.

Five docstrings of ``temporalcv.compare`` build a ``StatsforecastAdapter``. statsforecast
comes with the ``compare`` extra, so on an install without it
``pytest --doctest-modules src/temporalcv`` used to fail on those five (finding G13 of the
2026-12-08 audits). The repository's ``conftest.py`` now skips them there and runs them
wherever statsforecast is installed, as CI does.

The ``conftest.py`` at the repository's root is not part of the source distribution, so
the module is skipped where it is absent.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONFTEST = ROOT / "conftest.py"
ADAPTER = ROOT / "src" / "temporalcv" / "compare" / "adapters" / "statsforecast_adapter.py"

pytestmark = pytest.mark.skipif(
    not (CONFTEST.exists() and ADAPTER.exists()),
    reason="the repository's conftest.py is not shipped in the source distribution",
)


@pytest.fixture(scope="module")
def hooks() -> ModuleType:
    spec = importlib.util.spec_from_file_location("repository_conftest", CONFTEST)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_an_example_that_builds_the_adapter_is_recognised(hooks: ModuleType) -> None:
    sources = ["import numpy as np\n", 'adapter = StatsforecastAdapter("AutoARIMA")\n']

    assert hooks.builds_statsforecast_adapter(sources)


def test_an_example_that_only_imports_the_adapter_is_not(hooks: ModuleType) -> None:
    """Importing the class needs no statsforecast; only building an adapter does."""
    sources = ["from temporalcv.compare.adapters import StatsforecastAdapter\n", "1 + 1\n"]

    assert not hooks.builds_statsforecast_adapter(sources)


def test_the_adapter_examples_run_or_are_skipped_with_the_reason(hooks: ModuleType) -> None:
    """
    The module's two docstring examples pass where statsforecast is installed and are
    skipped with the stated reason where it is not. In neither case does one fail.
    """
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "--doctest-modules",
            str(ADAPTER),
            "--override-ini=addopts=",
            "-p",
            "no:cacheprovider",
            "-q",
            "-rs",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    out = completed.stdout
    assert completed.returncode == 0, out + completed.stderr
    if hooks.statsforecast_installed():
        assert "2 passed" in out and "skipped" not in out, out
    else:
        assert "2 skipped" in out and "passed" not in out, out
        assert "statsforecast is not installed" in out, out
