"""G13: do the package doctests fail when statsforecast is absent?

Question: Gemini (01 §2) ran `pytest --doctest-modules src/temporalcv -o addopts=""` without the
[compare] extra and got 195 passed / 5 failed / 1 skipped, the 5 failures being
StatsforecastAdapter examples.  CI (.github/workflows/ci.yml:59-71) installs ".[compare]" and
then runs `pytest --doctest-modules src/temporalcv/ --override-ini="addopts=" -q` with
MPLBACKEND=Agg.

Method: run that CI command twice in $PY (statsforecast 2.1.1 is installed there):
  (1) as CI does;
  (2) with statsforecast made unimportable (`sys.modules["statsforecast"] = None` before pytest
      starts, so every `import statsforecast` raises ImportError, as when it is absent).
Both runs use `-p no:cacheprovider` and `-B` so nothing is written into the repository, and run
from this staging folder.

The verdict depends on: the pass/fail counts of run (2) and which doctests fail.
"""

from __future__ import annotations

from pathlib import Path

import os
import subprocess
import sys

REPO = str(Path(os.environ.get("TEMPORALCV_REPO", Path(__file__).resolve().parents[5])))
ARGS = [
    "--doctest-modules", f"{REPO}/src/temporalcv/", "--override-ini=addopts=", "-q",
    "-p", "no:cacheprovider", "--rootdir", REPO,
]
RUNNER = (
    "import sys\n"
    "{block}"
    "import pytest\n"
    "sys.exit(pytest.main({args!r}))\n"
)


def run(label: str, block_statsforecast: bool) -> None:
    block = 'sys.modules["statsforecast"] = None\n' if block_statsforecast else ""
    code = RUNNER.format(block=block, args=ARGS)
    env = {**os.environ, "MPLBACKEND": "Agg"}
    proc = subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True,
                          text=True, env=env, cwd=os.path.dirname(os.path.abspath(__file__)))
    lines = proc.stdout.strip().splitlines()
    print(f"=== {label}: exit code {proc.returncode} ===")
    print("  summary: " + (lines[-1] if lines else "(no output)"))
    for line in lines:
        if line.startswith(("FAILED", "ERROR")):
            print(f"  {line.split()[0]} src/temporalcv/{line.split('src/temporalcv/')[-1][:150]}")


def main() -> None:
    import statsforecast

    print(f"statsforecast in this interpreter: {statsforecast.__version__}")
    run("(1) CI command, statsforecast installed", block_statsforecast=False)
    run("(2) CI command, statsforecast made unimportable", block_statsforecast=True)


if __name__ == "__main__":
    main()
