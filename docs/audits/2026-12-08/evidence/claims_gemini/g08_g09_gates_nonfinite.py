"""G8 and G9: non-finite inputs to every public gate_* function, and the AR(1) oracle WARN.

G8 question: Gemini (02 C-06) says `gate_theoretical_bounds` (gates.py:1488) returns PASS on NaN
input, as do three siblings (`gate_suspicious_improvement`, `guardrails.check_suspicious_
improvement`, `validators.check_against_ar1_bounds`), and that `gate_residual_diagnostics`
checks only isnan, so inf passes.  Each public gate_* function (and the two non-gate
siblings) is first called on a finite input chosen so that it HALTs, then with one numeric
input replaced by NaN, +inf or -inf; the outcome (status, or the exception raised) is printed.
A NaN that turns HALT into PASS is a fail-open.

G9 question: does `check_against_ar1_bounds` (validators/theoretical.py:328, `ratio < 1.2` ->
WARN) WARN on an exact oracle?  Two checks: (a) model_mse equal to the theoretical bound;
(b) Monte Carlo: AR(1) phi = 0.9, sigma = 1, oracle forecasts phi * y_{t-1} on 200 test points,
2,000 replications; share of PASS / WARN / HALT when the bound is computed (i) from the true
phi and sigma^2 and (ii) from phi and sigma^2 estimated on a 500-point training sample.

The verdict depends on: the printed statuses (G8) and the WARN shares (G9).
"""

from __future__ import annotations

import os

# One OpenMP/BLAS thread: HistGradientBoosting on a 128-core host otherwise oversubscribes and
# runs for many minutes on 300 rows.  Thread count does not change any status printed here.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

import warnings  # noqa: E402
from collections import Counter  # noqa: E402
from collections.abc import Callable  # noqa: E402
from typing import Any  # noqa: E402

import numpy as np  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
from sklearn.linear_model import Ridge  # noqa: E402

from temporalcv import check_against_ar1_bounds, check_suspicious_improvement  # noqa: E402
from temporalcv.gates import (  # noqa: E402
    gate_residual_diagnostics,
    gate_signal_verification,
    gate_suspicious_improvement,
    gate_synthetic_ar1,
    gate_temporal_boundary,
    gate_theoretical_bounds,
)

SEED = 20261208
BAD = {"nan": float("nan"), "+inf": float("inf"), "-inf": float("-inf")}


def outcome(fn: Callable[..., Any], kwargs: dict[str, Any]) -> str:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = fn(**kwargs)
    except Exception as e:  # noqa: BLE001 - the exception type is the observation
        return f"raises {type(e).__name__}: {str(e).splitlines()[0][:60]}"
    if hasattr(res, "status"):
        return res.status.name
    return f"passed={res.passed}"


def ar1(rng: np.random.Generator, n: int, phi: float = 0.9) -> np.ndarray:
    y = np.zeros(n + 100)
    e = rng.standard_normal(n + 100)
    for t in range(1, n + 100):
        y[t] = phi * y[t - 1] + e[t]
    return y[100:]


def perturb(value: Any, bad: float) -> Any:
    if isinstance(value, np.ndarray):
        out = value.astype(float, copy=True)
        out.flat[10] = bad
        return out
    return bad


def probe(name: str, fn: Callable[..., Any], base: dict[str, Any], keys: list[str]) -> None:
    print(f"  {name}: finite baseline -> {outcome(fn, base)}")
    for key in keys:
        cells = []
        for tag, bad in BAD.items():
            cells.append(f"{tag}: {outcome(fn, {**base, key: perturb(base[key], bad)})}")
        print(f"      {key:20s} " + " | ".join(cells))


def run_g8() -> None:
    rng = np.random.default_rng(SEED)
    y = ar1(rng, 300)
    X = np.column_stack([np.r_[np.zeros(k), y[:-k]] for k in (1, 2, 3)])
    biased_resid = rng.standard_normal(200) + 0.5
    hgb = HistGradientBoostingRegressor(max_iter=20, random_state=0)
    print("=== G8: non-finite inputs (array inputs: one element replaced, index 10) ===")
    probe("gate_theoretical_bounds", gate_theoretical_bounds,
          {"model_mae": 0.5, "y_train": y}, ["model_mae", "y_train"])
    probe("gate_suspicious_improvement", gate_suspicious_improvement,
          {"model_metric": 0.5, "baseline_metric": 1.0}, ["model_metric", "baseline_metric"])
    probe("gate_residual_diagnostics (residual mean 0.5)", gate_residual_diagnostics,
          {"residuals": biased_resid}, ["residuals"])
    probe("gate_temporal_boundary", gate_temporal_boundary,
          {"train_end_idx": 100, "test_start_idx": 101, "horizon": 1},
          ["train_end_idx", "test_start_idx", "horizon"])
    sig = {"y": y, "n_shuffles": 99, "random_state": 0}
    probe("gate_signal_verification (Ridge)", gate_signal_verification,
          {"model": Ridge(), "X": X, **sig}, ["X", "y"])
    probe("gate_signal_verification (HistGradientBoosting)", gate_signal_verification,
          {"model": hgb, "X": X, **sig}, ["X", "y"])
    probe("gate_synthetic_ar1 (Ridge; cannot be made to HALT from outside)", gate_synthetic_ar1,
          {"model": Ridge(), "phi": 0.95, "sigma": 1.0, "tolerance": 1.5, "random_state": 0},
          ["phi", "sigma", "tolerance"])
    probe("guardrails.check_suspicious_improvement", check_suspicious_improvement,
          {"model_metric": 0.5, "baseline_metric": 1.0}, ["model_metric", "baseline_metric"])
    probe("validators.check_against_ar1_bounds", check_against_ar1_bounds,
          {"model_mse": 0.5, "phi": 0.5, "sigma_sq": 1.0}, ["model_mse", "phi", "sigma_sq"])


def run_g9() -> None:
    print("\n=== G9: check_against_ar1_bounds on an oracle ===")
    for phi in (0.0, 0.5, 0.9):
        r = check_against_ar1_bounds(model_mse=1.0, phi=phi, sigma_sq=1.0)
        print(f"  exact oracle: model_mse = bound = 1.0, phi={phi}: status={r.status.name},"
              f" ratio={r.metric_value:.3f}")
    rng = np.random.default_rng(SEED + 9)
    reps, n_train, n_test = 2000, 500, 200
    true_c: Counter[str] = Counter()
    est_c: Counter[str] = Counter()
    for _ in range(reps):
        z = ar1(rng, n_train + n_test + 1)
        train, test = z[:n_train], z[n_train - 1:]
        mse = float(np.mean((test[1:] - 0.9 * test[:-1]) ** 2))
        true_c[check_against_ar1_bounds(mse, 0.9, 1.0).status.name] += 1
        phi_hat = float(np.dot(train[1:], train[:-1]) / np.dot(train[:-1], train[:-1]))
        s2_hat = float(np.var(train[1:] - phi_hat * train[:-1], ddof=1))
        est_c[check_against_ar1_bounds(mse, phi_hat, s2_hat).status.name] += 1
    for label, c in (("true phi, sigma^2", true_c), ("estimated phi, sigma^2", est_c)):
        shares = ", ".join(
            f"{k} {c[k] / reps:.3f} +/- {np.sqrt(c[k] / reps * (1 - c[k] / reps) / reps):.3f}"
            for k in ("PASS", "WARN", "HALT")
        )
        print(f"  MC oracle (phi=0.9, n_test={n_test}, {reps} reps), bound from {label}: {shares}")


if __name__ == "__main__":
    run_g8()
    run_g9()
