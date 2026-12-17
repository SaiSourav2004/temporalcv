"""E7(b): gate_synthetic_ar1 and the forecast horizon.

Question
    Gemini 04 sec. 3.2 (B-20) says gate_synthetic_ar1 (gates.py:718) has no horizon parameter
    and that at phi = 0.95 the true h-step MAE is 1.38x, 1.86x and 2.40x the h = 1 bound.
    Claude 05:663-679 (CVG-25) calls the gate sound for its narrow use. Which horizons give
    Gemini's ratios, do the closed form and a simulation agree, and does the missing horizon
    create a leakage blind spot?

Parts
    1. Closed form: sigma_h / sigma = sqrt((1 - phi^(2h)) / (1 - phi^2));
       MAE_h = sigma_h sqrt(2/pi); compared with the library's theoretical_ar1_mae_bound.
    2. Simulation: one stationary Gaussian AR(1) path, phi = 0.95, sigma = 1, length 2,000,000;
       h-step oracle forecast phi^h y_{t-h}; MAE / sqrt(2/pi) with a batch-means SE (1,000 batches).
    3. The gate's signature (is there a horizon argument?) and its false-HALT rate for an honest
       Ridge on its own 1-step data (phi in {0, 0.5, 0.95}, 500 reps each).
    4. A horizon-aware prototype of the gate (features = lags h..h+4, bound sigma_h sqrt(2/pi),
       extra_gap = h - 1, same tolerance 1.5), run on three estimators at phi = 0.95:
         Ridge          honest;
         PeekAhead(1)   transductive leak: also regresses on the next row of its own batch;
         PeekAhead(h)   the same leak reaching h rows ahead.
       At h = 1 the prototype must reproduce the library's metric exactly (parity assert).
    5. The library's 1-step gate on PeekAhead(k), k in {2, 4, 8} (peeks longer than one row).

The verdict depends on
    whether Gemini's numbers are the closed form at h = 2, 4, 8, and whether a horizon-aware
    gate catches any estimator leak that the current 1-step gate misses.

Run: cd <staging> && $PY -I e7b_synthetic_ar1_horizon.py > e7b_synthetic_ar1_horizon.out 2>&1
"""

from __future__ import annotations

import os

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

import inspect  # noqa: E402
from multiprocessing import Pool  # noqa: E402

import numpy as np  # noqa: E402
from sklearn.linear_model import Ridge  # noqa: E402

from temporalcv.gates import GateStatus, _compute_cv_mae, gate_synthetic_ar1  # noqa: E402
from temporalcv.validators.theoretical import theoretical_ar1_mae_bound  # noqa: E402

SEED = 20261208
PHI = 0.95
SQ = np.sqrt(2.0 / np.pi)
GEMINI = {2: 1.38, 4: 1.86, 8: 2.40}


class PeekAhead:
    """Transductive leak: regress on each row and the row k places later in the same batch.

    >>> m = PeekAhead(1).fit(np.ones((5, 2)), np.ones(5))
    >>> m.predict(np.ones((3, 2))).shape
    (3,)
    """

    def __init__(self, k: int) -> None:
        self.k = k
        self.inner = Ridge(alpha=1.0)

    def _augment(self, X: np.ndarray) -> np.ndarray:
        idx = np.minimum(np.arange(len(X)) + self.k, len(X) - 1)
        return np.hstack([X, X[idx]])

    def fit(self, X: np.ndarray, y: np.ndarray) -> PeekAhead:
        self.inner = Ridge(alpha=1.0).fit(self._augment(X), y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.inner.predict(self._augment(X))


def ratio_closed(phi: float, h: int) -> float:
    """sigma_h / sigma for an AR(1) h-step forecast.

    >>> round(ratio_closed(0.95, 2), 4)
    1.3793
    """
    return float(np.sqrt((1 - phi ** (2 * h)) / (1 - phi**2)))


def simulate_ratios(n: int, hs: range) -> dict[int, tuple[float, float]]:
    """Empirical h-step oracle MAE / (sigma sqrt(2/pi)) with a batch-means SE."""
    rng = np.random.default_rng(SEED)
    e = rng.standard_normal(n)
    y = np.empty(n)
    y[0] = e[0] / np.sqrt(1 - PHI**2)
    for t in range(1, n):
        y[t] = PHI * y[t - 1] + e[t]
    out = {}
    for h in hs:
        err = np.abs(y[h:] - PHI**h * y[:-h]) / SQ
        batches = err[: len(err) // 1000 * 1000].reshape(1000, -1).mean(axis=1)
        out[h] = (float(err.mean()), float(batches.std(ddof=1) / np.sqrt(1000)))
    return out


def prototype_gate(
    model: object, h: int, seed: int, n_samples: int = 500, n_lags: int = 5
) -> float:
    """Ratio model MAE / (sigma_h sqrt(2/pi)) on synthetic AR(1) data with features lags h..h+4.

    Data generation copies gates.py:812-823 (same rng calls), extended by h - 1 rows.
    """
    rng = np.random.default_rng(seed)
    m = n_lags + h - 1  # deepest lag used
    y_full = np.zeros(n_samples + m)
    y_full[0] = rng.normal(0, 1.0 / np.sqrt(1 - PHI**2))
    for t in range(1, len(y_full)):
        y_full[t] = PHI * y_full[t - 1] + rng.normal()
    y = y_full[m:]
    X = np.column_stack([y_full[m - lag : len(y_full) - lag] for lag in range(h, h + n_lags)])
    mae = float(_compute_cv_mae(model, X, y, n_cv_splits=3, extra_gap=h - 1))
    return mae / theoretical_ar1_mae_bound(sigma=1.0, phi=PHI, h=h)


def proto_task(args: tuple[str, int, int]) -> float:
    """One prototype-gate ratio for (estimator, horizon, replicate)."""
    name, h, rep = args
    model = Ridge(alpha=1.0) if name == "Ridge" else PeekAhead(1 if name == "PeekAhead(1)" else h)
    return prototype_gate(model, h, seed=rep)


def lib_task(args: tuple[str, float, int]) -> tuple[int, float]:
    """One library gate_synthetic_ar1 call: (HALT, ratio)."""
    name, phi, rep = args
    model = Ridge(alpha=1.0) if name == "Ridge" else PeekAhead(int(name[10:-1]))
    res = gate_synthetic_ar1(model, phi=phi, random_state=rep)
    return int(res.status == GateStatus.HALT), float(res.metric_value)


def main() -> None:
    print("[1] closed form sigma_h/sigma = sqrt((1-phi^2h)/(1-phi^2)), phi = 0.95")
    for h in range(1, 9):
        lib = theoretical_ar1_mae_bound(sigma=1.0, phi=PHI, h=h) / SQ
        note = f"  <- Gemini reports {GEMINI[h]:.2f}" if h in GEMINI else ""
        print(f"  h={h}: closed form {ratio_closed(PHI, h):.4f}  library bound/h1 {lib:.4f}{note}")

    print("\n[2] simulation, n = 2,000,000, oracle phi^h y_{t-h}: MAE/(sigma sqrt(2/pi)) +- SE")
    for h, (m, se) in simulate_ratios(2_000_000, range(1, 9)).items():
        print(f"  h={h}: {m:.4f} +- {se:.4f}   (closed form {ratio_closed(PHI, h):.4f})")

    sig = inspect.signature(gate_synthetic_ar1)
    print(f"\n[3] gate_synthetic_ar1 parameters: {list(sig.parameters)}")
    print(f"    has a horizon argument: {'horizon' in sig.parameters}")
    with Pool(100) as pool:
        for name in ("Ridge", "PeekAhead(1)"):
            for phi in (0.0, 0.5, 0.95):
                out = np.array(pool.map(lib_task, [(name, phi, r) for r in range(500)]))
                rate = out[:, 0].mean()
                print(
                    f"    library gate, {name:12s} phi={phi:4.2f}: HALT {rate:.3f}"
                    f"+-{np.sqrt(rate * (1 - rate) / 500):.3f}, mean ratio {out[:, 1].mean():.3f}"
                    " (500 reps)"
                )

        lib = gate_synthetic_ar1(Ridge(alpha=1.0), phi=PHI, random_state=11).metric_value
        proto = prototype_gate(Ridge(alpha=1.0), 1, seed=11)
        assert abs(lib - proto) < 1e-12, (lib, proto)
        print(f"\n[4] prototype parity at h=1: library ratio {lib:.6f} == prototype {proto:.6f}")
        print("    horizon-aware prototype, phi = 0.95, tolerance 1.5 (HALT if ratio < 0.667),")
        print("    300 reps; cell = HALT rate (mean ratio)")
        for h in (1, 2, 4, 8):
            cells = []
            for name in ("Ridge", "PeekAhead(1)", "PeekAhead(h)"):
                r = np.array(pool.map(proto_task, [(name, h, rep) for rep in range(300)]))
                cells.append(f"{name}: {np.mean(r < 1 / 1.5):.3f} ({r.mean():.3f})")
            print(f"  h={h}: " + " | ".join(cells))
        print("  expected ratio for PeekAhead(1) at h>=2 if it recovers the (h-1)-step forecast:")
        print(
            "  "
            + ", ".join(
                f"h={h}: {ratio_closed(PHI, h - 1) / ratio_closed(PHI, h):.3f}" for h in (2, 4, 8)
            )
        )
        print("\n[5] library (1-step) gate, phi = 0.95, PeekAhead(k) for longer peeks, 300 reps")
        for k in (2, 4, 8):
            out = np.array(pool.map(lib_task, [(f"PeekAhead({k})", PHI, r) for r in range(300)]))
            print(f"  k={k}: HALT {out[:, 0].mean():.3f}, mean ratio {out[:, 1].mean():.3f}")


if __name__ == "__main__":
    main()
