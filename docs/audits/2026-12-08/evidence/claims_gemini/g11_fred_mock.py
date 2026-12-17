"""G11: does load_fred_rates return a transposed multi-series array?  (mocked, no network)

Question: `load_fred_rates` (benchmarks/fred.py:158) stacks several series with
`np.column_stack`, giving shape (n_obs, n_series), while `TimeSeriesDataset` documents and
slices (n_series, n_obs) (benchmarks/base.py:211-212, 250, 288).  What does a user get?

Method: a fake `fredapi` module is placed in sys.modules before the call; its `Fred.get_series`
returns a seeded pandas Series of daily data.  No network, no API key.
  (1) one series, 300 weeks          (2) two series, 300 weeks
  (3) 60 series, 40 monthly points   (more series than observations)

The verdict depends on: the shape of `values`, and what `get_train_test_split` slices.
"""

from __future__ import annotations

import sys
import types

import numpy as np
import pandas as pd

SEED = 20261208


class FakeFred:
    def __init__(self, api_key: str) -> None:
        self.rng = np.random.default_rng(SEED)

    def get_series(self, s: str, observation_start: str, observation_end: str) -> pd.Series:
        idx = pd.date_range(observation_start, observation_end, freq="D")
        return pd.Series(4.0 + np.cumsum(self.rng.normal(0, 0.01, len(idx))), index=idx)


def main() -> None:
    sys.modules["fredapi"] = types.SimpleNamespace(Fred=FakeFred)  # type: ignore[assignment]
    from temporalcv.benchmarks.fred import load_fred_rates

    print("=== G11: load_fred_rates with a mocked fredapi ===")
    cases = [
        ("1 series, weekly", ["DGS10"], "2015-01-01", "2020-09-30", "W"),
        ("2 series, weekly", ["DGS10", "DGS2"], "2015-01-01", "2020-09-30", "W"),
        ("60 series, monthly", [f"S{i}" for i in range(60)], "2017-01-01", "2020-04-30", "M"),
    ]
    for name, series, start, end, freq in cases:
        arg = series[0] if len(series) == 1 else series
        try:
            ds = load_fred_rates(arg, start=start, end=end, api_key="x", frequency=freq)
        except Exception as e:  # noqa: BLE001 - the exception is the observation
            print(f"  {name:20s} raises {type(e).__name__}: {e}")
            continue
        tr, te = ds.get_train_test_split()
        md = ds.metadata
        print(f"  {name:20s} values.shape={ds.values.shape}  metadata.n_series={md.n_series}"
              f"  total_observations={md.total_observations}  train_end_idx={md.train_end_idx}"
              f"\n  {'':20s} train.shape={tr.shape}  test.shape={te.shape}  ds.n_obs={ds.n_obs}")


if __name__ == "__main__":
    main()
