"""G3 and G4: compute_hit_rate zero handling and compute_max_drawdown period-0 loss.

G3 question: does `compute_hit_rate` (metrics/financial.py:441) count a zero prediction as a
hit, and is that documented (Gemini: documented as "conservative")?  Is the effect
conservative (lowers the hit rate) or the opposite?

DGP (G3): actual changes N(0, 1), n = 1000 (seeded); predictors: all zeros, a coin-flip
sign predictor, and a coin-flip predictor with 30% of its entries set to 0.

G4 question: does `compute_max_drawdown(returns=...)` (financial.py, `curve = cumprod(1+r)`)
miss a loss in the first period?

DGP (G4): fixed return vectors; the reference drawdown is computed on the wealth path that
starts at 1.0 before the first return.

The verdict depends on: G3 - the all-zero predictor's hit rate and the docstring text;
G4 - the drawdown reported for returns [-0.20, 0, 0].
"""

from __future__ import annotations

import inspect

import numpy as np

from temporalcv.metrics.financial import compute_hit_rate, compute_max_drawdown

SEED = 20261208


def reference_mdd(returns: np.ndarray) -> float:
    """Max drawdown of the wealth path 1, (1+r1), (1+r1)(1+r2), ..."""
    wealth = np.r_[1.0, np.cumprod(1.0 + returns)]
    peak = np.maximum.accumulate(wealth)
    return float(np.max((peak - wealth) / peak))


def run_g3() -> None:
    print("=== G3: compute_hit_rate ===")
    rng = np.random.default_rng(SEED)
    actual = rng.standard_normal(1000)
    coin = rng.choice([-1.0, 1.0], size=1000)
    coin_with_zeros = coin.copy()
    coin_with_zeros[rng.random(1000) < 0.30] = 0.0
    strict = lambda p: float(np.mean(np.sign(p) == np.sign(actual)))  # noqa: E731
    for name, pred in [
        ("all-zero predictor", np.zeros(1000)),
        ("coin-flip signs", coin),
        ("coin-flip, 30% zeros", coin_with_zeros),
    ]:
        print(f"  {name:22s} compute_hit_rate={compute_hit_rate(pred, actual):.3f}"
              f"  strict sign match={strict(pred):.3f}")
    print("  tiny case: compute_hit_rate([0, 0, 0], [1, -1, 2]) ="
          f" {compute_hit_rate(np.zeros(3), np.array([1.0, -1.0, 2.0]))}")
    doc = inspect.getdoc(compute_hit_rate) or ""
    print("  Docstring lines mentioning sign(0):")
    for line in doc.splitlines():
        if "sign(" in line:
            print(f"    | {line.strip()}")
    src, start = inspect.getsourcelines(compute_hit_rate)
    for i, line in enumerate(src):
        if "hits =" in line:
            print(f"  financial.py:{start + i}: {line.strip()}")


def run_g4() -> None:
    print("\n=== G4: compute_max_drawdown(returns=...) ===")
    cases = {
        "[-0.20, 0, 0]": np.array([-0.20, 0.0, 0.0]),
        "[0, -0.20, 0]": np.array([0.0, -0.20, 0.0]),
        "[-0.50, +0.10]": np.array([-0.50, 0.10]),
        "[-0.10, -0.10]": np.array([-0.10, -0.10]),
    }
    for name, r in cases.items():
        print(f"  returns={name:15s} library={compute_max_drawdown(returns=r):.4f}"
              f"  reference (wealth starts at 1)={reference_mdd(r):.4f}")
    print("  cumulative_returns path [1.0, 0.8, 0.8] ->"
          f" {compute_max_drawdown(cumulative_returns=np.array([1.0, 0.8, 0.8])):.4f}")


if __name__ == "__main__":
    run_g3()
    run_g4()
