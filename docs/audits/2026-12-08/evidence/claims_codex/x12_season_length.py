"""X12 (Codex BENCH-03): does the benchmark runner use season_length=12 for every frequency?

Question: Codex 04-tests-and-benchmarks.md:65-67 says benchmarks/scripts/run_benchmark.py:406-409
builds one adapter set with season_length=12 for all frequencies, and that on the official M4
hourly origins (all 414 series, train -> 48-step test) seasonal naive gives MAE 1,452.53 with a
12-step season and 353.86 with the 24-step season given in M4-info.csv; last value gives 1,218.06.

Method: (1) print the runner lines and check that build_adapters is called once, outside any
per-dataset loop; (2) read the cached official CSVs (Hourly-train.csv, Hourly-test.csv,
M4-info.csv; sha256 printed), forecast np.resize(train[-period:], 48) for every series and pool
the absolute errors over all series and horizons. No randomness: hourly has 414 < 1,000 series,
so Codex's sampling step keeps all of them.

Verdict depends on: the code lines, and on whether the recomputed MAEs match Codex's numbers.
"""

from __future__ import annotations

import os
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(os.environ.get("TEMPORALCV_REPO", Path(__file__).resolve().parents[5]))
M4 = Path(os.environ.get("M4_DIR", Path.home() / ".cache/datasetsforecast/m4/datasets"))


def show_code() -> None:
    lines = (REPO / "benchmarks/scripts/run_benchmark.py").read_text().splitlines()
    print("run_benchmark.py:406-409")
    for i in range(405, 409):
        print(f"  {i + 1}: {lines[i]}")
    calls = [i + 1 for i, line in enumerate(lines) if "build_adapters(" in line]
    print(f"  lines containing 'build_adapters(': {calls}")


def load_rows(name: str) -> dict[str, np.ndarray]:
    path = M4 / name
    print(f"  {name} sha256={hashlib.sha256(path.read_bytes()).hexdigest()}")
    df = pd.read_csv(path, index_col=0)
    return {sid: row.dropna().to_numpy(dtype=float) for sid, row in df.iterrows()}


def main() -> None:
    show_code()
    print("M4 hourly, official origins")
    info = pd.read_csv(M4 / "M4-info.csv")
    print(f"  M4-info.csv sha256={hashlib.sha256((M4 / 'M4-info.csv').read_bytes()).hexdigest()}")
    hourly = info[info["SP"] == "Hourly"]
    print(
        f"  M4-info hourly rows={len(hourly)}, Frequency values={sorted(hourly['Frequency'].unique())}"
    )
    print(f"  Horizon values={sorted(hourly['Horizon'].unique())}")
    train, test = load_rows("Hourly-train.csv"), load_rows("Hourly-test.csv")
    ids = sorted(train)
    assert ids == sorted(test) and len(ids) == 414
    h = 48
    for period in (1, 12, 24):
        errs = [np.abs(test[s] - np.resize(train[s][-period:], h)) for s in ids]
        print(
            f"  season {period:>2}: pooled MAE over {len(ids)} series x {h} = {np.mean(errs):.2f}"
        )


if __name__ == "__main__":
    main()
