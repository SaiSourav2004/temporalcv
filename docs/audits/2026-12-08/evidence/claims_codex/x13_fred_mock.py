"""X13 (Codex BENCH-04): does the FRED multi-series loader transpose the time axis?

Question: Codex 04-tests-and-benchmarks.md:71-73 says load_fred_rates stacks columns into a
(time, series) matrix (benchmarks/fred.py:157), while TimeSeriesDataset reads the last axis as time
(benchmarks/base.py:252 and :285), so two daily series of length 20 fail with
"train_end_idx (16) leaves only -14 test observations"; and the dates are discarded before stacking.

Method: no network. A fake `fredapi` module is placed in sys.modules; its Fred.get_series returns
date-indexed pandas Series (deterministic values: series k at day t = 100*k + t).
Part A: Codex's case, two aligned daily series of length 20.
Part B: control, one series of length 20; and two series of length 200.
Part C: the matrix the loader builds, captured by replacing TimeSeriesDataset in the fred module
with a recorder; then two series of equal length but dates shifted by 2 days.

Verdict depends on: the error for aligned multi-series input, and the captured matrix layout.
"""

from __future__ import annotations

import sys
import types
from typing import Any

import numpy as np
import pandas as pd

SERIES: dict[str, pd.Series] = {}


class FakeFred:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def get_series(self, s: str, observation_start: Any = None, observation_end: Any = None):
        return SERIES[s]


fake = types.ModuleType("fredapi")
fake.Fred = FakeFred  # type: ignore[attr-defined]
sys.modules["fredapi"] = fake

import temporalcv.benchmarks.fred as fred  # noqa: E402


def make(k: int, n: int, start: str) -> pd.Series:
    idx = pd.date_range(start, periods=n, freq="D")
    return pd.Series(100.0 * k + np.arange(n), index=idx)


def try_load(ids: list[str]) -> str:
    try:
        ds = fred.load_fred_rates(ids, frequency="D", api_key="dummy")
    except ValueError as exc:
        return f"ValueError: {exc}"
    train, test = ds.get_train_test_split()
    return f"ok: values.shape={ds.values.shape} train={train.shape} test={test.shape}"


class Recorder:
    captured: list[np.ndarray] = []

    def __init__(self, metadata: Any, values: np.ndarray) -> None:
        Recorder.captured.append(np.asarray(values))
        self.metadata = metadata


def main() -> None:
    SERIES.update(A=make(1, 20, "2024-01-01"), B=make(2, 20, "2024-01-01"))
    print(f"Part A: two aligned daily series, n=20 -> {try_load(['A', 'B'])}")
    print(f"Part B: one series, n=20 -> {try_load(['A'])}")
    SERIES.update(A=make(1, 200, "2024-01-01"), B=make(2, 200, "2024-01-01"))
    print(f"Part B: two aligned daily series, n=200 -> {try_load(['A', 'B'])}")

    original_cls, original_val = fred.TimeSeriesDataset, fred.validate_dataset
    fred.TimeSeriesDataset, fred.validate_dataset = Recorder, lambda ds: None
    try:
        SERIES.update(A=make(1, 20, "2024-01-01"), B=make(2, 20, "2024-01-03"))
        fred.load_fred_rates(["A", "B"], frequency="D", api_key="dummy")
        v = Recorder.captured[-1]
        print(f"Part C: matrix passed to TimeSeriesDataset: shape={v.shape}")
        print(f"  first row={v[0].tolist()} (A on 2024-01-01 paired with B on 2024-01-03)")
        print(f"  base.py reads n_obs = values.shape[-1] = {v.shape[-1]}")
    finally:
        fred.TimeSeriesDataset, fred.validate_dataset = original_cls, original_val


if __name__ == "__main__":
    main()
