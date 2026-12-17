"""E7(a): how often does gate_theoretical_bounds HALT the oracle (the true conditional mean)?

Question
    Claude 05:246-265 (CVG-08) reports an oracle HALT rate of 56-100%. Does
    gate_theoretical_bounds (temporalcv 55b87d9, gates.py:1358, tolerance 0.10) HALT an oracle
    predictor on AR(1) data, and on which data-generating processes?

Data-generating processes (burn-in 300 from zero; total length n; y_train = first half;
the oracle's out-of-sample errors are the true innovations on the second half)
    AR(1), phi in {0, 0.5, 0.7, 0.9, 0.95}, unit-variance innovations that are
        normal, Laplace, or Student t(3) scaled to unit variance; n in {200, 1000, 4000}.
    Claude's extra cases at n = 1000: AR(2) (0.5, 0.3), AR(2) (1.2, -0.5), and an exogenous
        model y_t = 0.8 x_t + 0.6 e_t (x iid N(0,1) known at t), oracle error 0.6 e_t.

The verdict depends on
    whether the oracle HALT rate is near zero for Gaussian AR(1) (the case the gate's bound is
    derived for) and how far it rises for non-Gaussian innovations, higher-order dynamics or
    exogenous information (cases the docstring's "any predictor" wording covers).

Run: cd <staging> && $PY -I e7a_theoretical_bounds_oracle.py \\
         > e7a_theoretical_bounds_oracle.out 2>&1
"""

from __future__ import annotations

import os

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

import warnings  # noqa: E402
import zlib  # noqa: E402
from multiprocessing import Pool  # noqa: E402

import numpy as np  # noqa: E402

from temporalcv.gates import GateStatus, gate_theoretical_bounds  # noqa: E402

SEED = 20261208
REPS = 2000
BURN = 300
PHIS = (0.0, 0.5, 0.7, 0.9, 0.95)
NS = (200, 1000, 4000)
INNOVS = ("normal", "laplace", "t3")


def innovations(kind: str, size: int, rng: np.random.Generator) -> np.ndarray:
    """Unit-variance innovations of the given family.

    >>> innovations("t3", 4, np.random.default_rng(0)).shape
    (4,)
    """
    if kind == "normal":
        return rng.standard_normal(size)
    if kind == "laplace":
        return rng.laplace(scale=1.0 / np.sqrt(2.0), size=size)
    if kind == "t3":
        return rng.standard_t(3, size=size) / np.sqrt(3.0)
    raise ValueError(f"unknown innovation family {kind!r}")


def ar_path(coefs: tuple[float, ...], kind: str, n: int, rng: np.random.Generator) -> tuple:
    """AR(p) path of length n after burn-in, with its innovations.

    >>> y, e = ar_path((0.5,), "normal", 10, np.random.default_rng(0))
    >>> y.shape == e.shape == (10,)
    True
    """
    e = innovations(kind, n + BURN, rng)
    x = np.zeros(n + BURN)
    for t in range(len(coefs), n + BURN):
        x[t] = sum(c * x[t - i - 1] for i, c in enumerate(coefs)) + e[t]
    return x[BURN:], e[BURN:]


def oracle_halt(spec: tuple[str, tuple[float, ...], str, int, int]) -> tuple[int, float, int]:
    """One replicate: (oracle HALT, oracle MAE / gate theoretical MAE, Ljung-Box warning flag).

    >>> oracle_halt(("ar", (0.5,), "normal", 200, 0))[0] in (0, 1)
    True
    """
    kind, coefs, innov, n, rep = spec
    cell_key = zlib.crc32(repr((kind, coefs, innov, n)).encode())  # stable per-cell stream
    rng = np.random.default_rng([SEED, cell_key, rep])
    if kind == "ar":
        y, e = ar_path(coefs, innov, n, rng)
        oracle_mae = float(np.mean(np.abs(e[n // 2 :])))
    elif kind == "exog":
        x, e = rng.standard_normal(n), rng.standard_normal(n)
        y = 0.8 * x + 0.6 * e
        oracle_mae = float(np.mean(np.abs(0.6 * e[n // 2 :])))
    else:
        raise ValueError(kind)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = gate_theoretical_bounds(oracle_mae, y[: n // 2])
    ratio = oracle_mae / float(res.details["theoretical_mae"])
    return int(res.status == GateStatus.HALT), ratio, int(res.details["ar1_assumption_warning"])


def run(specs: list[tuple], pool: Pool) -> tuple[float, float, float, float]:
    """HALT rate, its SE, mean MAE ratio and Ljung-Box warning rate over the replicates."""
    out = np.array(pool.map(oracle_halt, specs, chunksize=50), dtype=float)
    rate = float(out[:, 0].mean())
    return (
        rate,
        float(np.sqrt(rate * (1 - rate) / len(out))),
        float(out[:, 1].mean()),
        float(out[:, 2].mean()),
    )


def main() -> None:
    print(
        "gate_theoretical_bounds, tolerance 0.10 (HALT if oracle MAE < 0.9 * sigma_hat*sqrt(2/pi))"
    )
    print(f"oracle = true conditional mean; reps per cell = {REPS}; y_train = first half of n\n")
    print("Exact E|e|/(sigma*sqrt(2/pi)) for unit-variance innovations: normal 1.000, ", end="")
    lap, t3 = np.sqrt(0.5) / np.sqrt(2 / np.pi), (2 / np.pi) / np.sqrt(2 / np.pi)
    print(f"Laplace {lap:.3f}, t(3) {t3:.3f}")
    with Pool(120) as pool:
        print("\n[AR(1)]  cell = oracle HALT rate +- SE (mean oracle MAE / gate theoretical MAE)")
        for innov in INNOVS:
            for n in NS:
                cells = []
                for phi in PHIS:
                    specs = [("ar", (phi,), innov, n, r) for r in range(REPS)]
                    rate, se, ratio, _ = run(specs, pool)
                    cells.append(f"phi={phi:4.2f}: {rate:.3f}+-{se:.3f} ({ratio:.3f})")
                print(f"  {innov:7s} n={n:5d} | " + " | ".join(cells))
        print("\n[Claude's other cases, n = 1000]  HALT rate +- SE, mean ratio, LB-warning rate")
        cases = (
            ("AR(2) 0.5, 0.3 normal", "ar", (0.5, 0.3)),
            ("AR(2) 1.2, -0.5 normal", "ar", (1.2, -0.5)),
            ("exogenous y=0.8x+0.6e", "exog", ()),
        )
        for label, kind, coefs in cases:
            specs = [(kind, coefs, "normal", 1000, r) for r in range(REPS)]
            rate, se, ratio, lb = run(specs, pool)
            print(
                f"  {label:24s}: HALT {rate:.3f}+-{se:.3f}  ratio {ratio:.3f}  LB-warning {lb:.3f}"
            )


if __name__ == "__main__":
    main()
