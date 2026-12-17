"""X2 (Codex ENG-02): does the comparison runner rank direction accuracy backwards?

Question: Codex 02-code-and-release-quality.md:29 says _best_model_by_metric always takes the
minimum (compare/base.py:113-134), so with primary_metric="direction_accuracy" the reverse-order
predictor (score 0.0) beats the perfect one (score 1.0); compare_to_baseline makes the same
assumption.

Part A: Codex's inline probe, run as written (held-out values 16..19).
Part B (independent): a seeded random walk of length 120 with the last 60 points held out. Model
"good" = actual + N(0, 0.05^2) noise; model "bad" = 2 * mean(actual) - actual (mirrors every move).
Checks best_model, get_ranking, the DM anchor, and compare_to_baseline's improvement and flag.

Verdict depends on: whether the lower-direction-accuracy model is declared best and "better".
"""

from __future__ import annotations

from typing import Any

import numpy as np

from temporalcv.benchmarks import DatasetMetadata, TimeSeriesDataset
from temporalcv.compare import run_comparison
from temporalcv.compare.runner import compare_to_baseline


class Fixed:
    """Adapter that returns fixed predictions (Codex's fixture)."""

    package_name = "fixture"

    def __init__(self, name: str, values: Any) -> None:
        self.model_name = name
        self.values = values

    def fit_predict(self, train: np.ndarray, test_size: int, horizon: int) -> np.ndarray:
        return np.asarray(self.values, dtype=float)

    def get_params(self) -> dict[str, Any]:
        return {}


def part_a() -> None:
    print("Part A: Codex's inline probe")
    data = TimeSeriesDataset(DatasetMetadata("up", "D", 4, 1, 20, 16), np.arange(20.0))
    models = [Fixed("up", [16, 17, 18, 19]), Fixed("down", [19, 18, 17, 16])]
    res = run_comparison(data, models, primary_metric="direction_accuracy", include_dm_test=False)
    for m in res.models:
        print(f"  {m.model_name}: direction_accuracy={m.metrics['direction_accuracy']}")
    print(f"  best_model={res.best_model}")


def part_b() -> None:
    print("Part B: independent random-walk check (n=120, test=60, seed 20261208)")
    rng = np.random.default_rng(20261208)
    series = np.cumsum(rng.normal(size=120))
    test = series[60:]
    good = test + rng.normal(scale=0.05, size=60)
    bad = 2 * test.mean() - test
    data = TimeSeriesDataset(DatasetMetadata("rw", "D", 1, 1, 120, 60), series)
    adapters = [Fixed("good", good), Fixed("bad", bad)]
    res = run_comparison(data, adapters, primary_metric="direction_accuracy")
    for m in res.models:
        print(
            f"  {m.model_name}: direction_accuracy={m.metrics['direction_accuracy']:.4f} "
            f"mae={m.metrics['mae']:.4f}"
        )
    print(f"  best_model={res.best_model}")
    print(f"  get_ranking()={res.get_ranking()}")
    print(f"  DM tests anchored on best model, compared against: {list(res.statistical_tests)}")
    out = compare_to_baseline(data, Fixed("good", good), Fixed("bad", bad), "direction_accuracy")
    print(
        f"  compare_to_baseline(model=good, baseline=bad): model_da={out['model_direction_accuracy']:.4f}"
        f" baseline_da={out['baseline_direction_accuracy']:.4f}"
        f" improvement_pct={out['improvement_pct']:.2f} model_is_better={out['model_is_better']}"
    )
    noisy = test + rng.normal(scale=1.0, size=60)
    out2 = compare_to_baseline(
        data, Fixed("good", good), Fixed("noisy", noisy), "direction_accuracy"
    )
    print(
        f"  compare_to_baseline(model=good, baseline=noisy): model_da={out2['model_direction_accuracy']:.4f}"
        f" baseline_da={out2['baseline_direction_accuracy']:.4f}"
        f" improvement_pct={out2['improvement_pct']:.2f} model_is_better={out2['model_is_better']}"
    )
    res_mae = run_comparison(data, adapters, primary_metric="mae", include_dm_test=False)
    print(f"  control, primary_metric='mae': best_model={res_mae.best_model}")


if __name__ == "__main__":
    part_a()
    part_b()
