"""X11 (Codex BENCH-02): do pooled DM and direction accuracy depend on the order of the series?

Question: Codex 04-tests-and-benchmarks.md:57-59 says run_comparison flattens the series-by-lead
matrix before the DM test (compare/runner.py:253-274) and compute_comparison_metrics takes np.diff
of the flattened arrays (compare/base.py:560-564), so adjacent series are treated as adjacent in
time. Codex's case: e1, e2 = two sequential default_rng(42).normal(size=(16, 4)) arrays; two-sided
absolute-loss DM p at h=4 is 0.85184 in row order and 0.85471 after reordering both arrays by
np.argsort(np.mean(np.abs(e1) - np.abs(e2), axis=1)).

Part A: Codex's case through dm_test directly.
Part B (independent, through the public runner): 30 seeded random-walk series of 60 points, last
12 held out (h=12). Model A = last value; model B = actual + N(0, 1) noise. The same forecasts are
passed with the series in their original order and in a seeded random order. Per-series direction
accuracy (np.diff within each row) is the order-free reference.

Verdict depends on: whether DM p and pooled direction accuracy change when only the row order does.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from temporalcv.benchmarks import DatasetMetadata, TimeSeriesDataset
from temporalcv.compare import run_comparison
from temporalcv.statistical_tests import dm_test


class Fixed:
    """Adapter returning a fixed (n_series, test_size) prediction matrix."""

    package_name = "fixture"

    def __init__(self, name: str, values: np.ndarray) -> None:
        self.model_name = name
        self.values = values

    def fit_predict(self, train: np.ndarray, test_size: int, horizon: int) -> np.ndarray:
        return self.values

    def get_params(self) -> dict[str, Any]:
        return {}


def part_a() -> None:
    print("Part A: Codex's case (16 series x 4 leads, h=4, absolute loss, two-sided)")
    rng = np.random.default_rng(42)
    e1 = rng.normal(size=(16, 4))
    e2 = rng.normal(size=(16, 4))
    p_row = dm_test(e1.ravel(), e2.ravel(), h=4, loss="absolute").pvalue
    order = np.argsort(np.mean(np.abs(e1) - np.abs(e2), axis=1))
    p_sorted = dm_test(e1[order].ravel(), e2[order].ravel(), h=4, loss="absolute").pvalue
    print(f"  p (row order)={p_row:.5f}  p (sorted rows)={p_sorted:.5f}")
    perm_rng = np.random.default_rng(0)
    ps = []
    for _ in range(1000):
        idx = perm_rng.permutation(16)
        ps.append(dm_test(e1[idx].ravel(), e2[idx].ravel(), h=4, loss="absolute").pvalue)
    print(f"  1,000 random row orders (seed 0): p min={min(ps):.5f} max={max(ps):.5f}")


def run(values: np.ndarray, a: np.ndarray, b: np.ndarray) -> tuple[dict[str, Any], Any]:
    meta = DatasetMetadata("panel", "D", 12, values.shape[0], values.shape[1], 48)
    data = TimeSeriesDataset(meta, values)
    res = run_comparison(data, [Fixed("last", a), Fixed("noisy", b)], primary_metric="mae")
    da = {m.model_name: m.metrics["direction_accuracy"] for m in res.models}
    return da, res.statistical_tests


def per_series_da(pred: np.ndarray, test: np.ndarray) -> float:
    same = np.sign(np.diff(pred, axis=1)) == np.sign(np.diff(test, axis=1))
    return float(same.mean())


def part_b() -> None:
    print("Part B: independent, public run_comparison (30 series x 60, test 12, h=12)")
    rng = np.random.default_rng(20261208)
    values = np.cumsum(rng.normal(size=(30, 60)), axis=1) + rng.normal(scale=20, size=(30, 1))
    test = values[:, 48:]
    last = np.repeat(values[:, 47:48], 12, axis=1)
    noisy = test + rng.normal(size=test.shape)
    perm = rng.permutation(30)
    for label, idx in (("original order", np.arange(30)), ("permuted order", perm)):
        da, dm = run(values[idx], last[idx], noisy[idx])
        dm_txt = {k: (round(v["statistic"], 4), round(v["p_value"], 5)) for k, v in dm.items()}
        print(f"  {label}: pooled direction_accuracy={da}; DM (stat, p)={dm_txt}")
    print(
        f"  per-series direction accuracy (order-free): last={per_series_da(last, test):.4f} "
        f"noisy={per_series_da(noisy, test):.4f}"
    )


if __name__ == "__main__":
    part_a()
    part_b()
