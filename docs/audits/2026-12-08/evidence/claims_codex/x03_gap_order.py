"""X3 (Codex ENG-04): does a stateful, non-cloneable model make gap sensitivity order-dependent?

Question: Codex 02-code-and-release-quality.md:31 says that with gap sensitivity a predictor
returning its fit count yields MAEs 2 and 5 in either gap order, because the clone fallback
(diagnostics/sensitivity.py:194-200) reuses the caller's instance. Codex also says the signal
gate fitted the caller's object 33 times on 2,640 rows (160 rows, 10 shuffles).

DGP: y = 0 (n=100), X = arange(n) as one column. CountingModel has fit/predict but no get_params,
so sklearn.base.clone raises TypeError; predict returns the number of fits so far. With
n_splits=3 the first experiment scores mean(1,2,3)=2 and the second mean(4,5,6)=5.
Control: the same model with get_params/set_params (cloneable) must give equal MAEs.
Part C reruns the gate count claim: gate_signal_verification on 160 rows, n_shuffles=10.

Verdict depends on: whether each gap's MAE depends on its position in gap_range.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from temporalcv.diagnostics.sensitivity import gap_sensitivity_analysis
from temporalcv.gates import gate_signal_verification


class CountingModel:
    """Stateful model: predicts its own cumulative fit count."""

    def __init__(self) -> None:
        self.n_fits = 0
        self.rows_seen = 0

    def fit(self, X: np.ndarray, y: np.ndarray) -> "CountingModel":
        self.n_fits += 1
        self.rows_seen += len(y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return np.full(len(X), float(self.n_fits))


class CloneableCountingModel(CountingModel):
    """Same model, but sklearn.clone can build a fresh copy."""

    def get_params(self, deep: bool = True) -> dict[str, Any]:
        return {}

    def set_params(self, **params: Any) -> "CloneableCountingModel":
        return self


def gap_run(model: CountingModel, gaps: list[int]) -> dict[int, float]:
    n = 100
    X = np.arange(n, dtype=float).reshape(-1, 1)
    y = np.zeros(n)
    res = gap_sensitivity_analysis(model, X, y, gap_range=gaps, n_splits=3)
    return {int(g): float(m) for g, m in zip(res.gap_values, res.metrics)}


def main() -> None:
    print("Part A: non-cloneable stateful model, n_splits=3")
    for gaps in ([0, 2], [2, 0]):
        model = CountingModel()
        print(
            f"  gap_range={gaps}: MAE by gap={gap_run(model, gaps)}; caller n_fits={model.n_fits}"
        )
    print("Part B (control): cloneable version")
    for gaps in ([0, 2], [2, 0]):
        model = CloneableCountingModel()
        print(
            f"  gap_range={gaps}: MAE by gap={gap_run(model, gaps)}; caller n_fits={model.n_fits}"
        )
    print("Part C: gate_signal_verification, 160 rows, n_shuffles=10, random_state=0")
    rng = np.random.default_rng(0)
    X = rng.normal(size=(160, 2))
    y = rng.normal(size=160)
    model = CountingModel()
    gate_signal_verification(model, X, y, n_shuffles=10, random_state=0)
    print(f"  caller's object: n_fits={model.n_fits}, rows_seen={model.rows_seen}")


if __name__ == "__main__":
    main()
