"""E6b: is the circular-shift prototype's excess HALT rate caused by its minimum shift?

Question
    In E6, Gemini's circular shift of y (shifts s ~ U{15, ..., n - 15}) HALTs 7-8% of the time
    under nulls where the exact level is 4.95%, even for white noise, where any shift of an iid
    y has the same distribution as y. Hypothesis: excluding the shifts near 0 makes the real
    series less similar to the shifted copies than the copies are to each other, which breaks
    the exchangeability the Phipson-Smyth p-value needs. Drawing s from the whole cyclic group
    minus 0 (s ~ U{1, ..., n - 1}) should restore the exact level if the hypothesis is right.

Data-generating process
    As E6 (e6_signal_gate_calibration.py): n = 200, y AR(1)(phi), Ridge(alpha=1.0),
    n_cv_splits = 3, B = 100 (library default), alpha = 0.05.
    Cells: null_wn at phi in {0, 0.95} and null_ar at phi = 0.95; min_shift in {15, 1}; 1,000 reps.
    The data seeds are E6's, so the min_shift = 15 rows repeat E6's circ_y cells exactly.

The verdict depends on
    whether the HALT rate with min_shift = 1 falls to about 0.0495.

Run: cd <staging> && $PY -I -u e6b_circular_min_shift.py > e6b_circular_min_shift.out 2>&1
"""

from __future__ import annotations

import os

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

import sys  # noqa: E402
from multiprocessing import Pool  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script dir

import numpy as np  # noqa: E402
from sklearn.linear_model import Ridge  # noqa: E402

import e6_signal_gate_calibration as e6  # noqa: E402
from temporalcv.gates import _clone_model, _compute_cv_mae  # noqa: E402

REPS = 1000
B = 100
CELLS = (("null_wn", 0.0), ("null_wn", 0.95), ("null_ar", 0.95))


def circ_y_pvalue(X: np.ndarray, y: np.ndarray, seed: int, min_shift: int) -> float:
    """Circular-shift-of-y p-value with shifts drawn from U{min_shift, ..., n - min_shift}.

    >>> X, y = e6.make_data("null_wn", 0.0, np.random.default_rng(0))
    >>> 0.0 < circ_y_pvalue(X, y, 1, 1) <= 1.0
    True
    """
    rng = np.random.default_rng(seed)
    model = Ridge(alpha=1.0)
    mae_real = float(_compute_cv_mae(model, X, y, n_cv_splits=3))
    n = len(y)
    maes = np.empty(B)
    for b in range(B):
        shift = int(rng.integers(min_shift, n - min_shift + 1))
        maes[b] = float(_compute_cv_mae(_clone_model(model), X, np.roll(y, shift), n_cv_splits=3))
    return (1.0 + float(np.sum(maes <= mae_real))) / (1.0 + B)


def one_task(args: tuple[str, float, int]) -> tuple[float, float]:
    """p-values for min_shift 15 and 1 on E6's data set for (scenario, phi, rep)."""
    sc, phi, rep = args
    si, pi = e6.SCENARIOS.index(sc), e6.PHIS.index(phi)
    X, y = e6.make_data(sc, phi, np.random.default_rng([e6.SEED, si, pi, rep]))
    seed = int(np.random.SeedSequence([e6.SEED, 7, si, pi, rep]).generate_state(1)[0])
    return circ_y_pvalue(X, y, seed, 15), circ_y_pvalue(X, y, seed, 1)


def main() -> None:
    print(f"circular shift of y, B = {B}, exact level 5/101 = {5 / 101:.4f}, reps = {REPS}")
    with Pool(60) as pool:
        for sc, phi in CELLS:
            p = np.array(pool.map(one_task, [(sc, phi, r) for r in range(REPS)], chunksize=5))
            for j, ms in enumerate((15, 1)):
                rate = float(np.mean(p[:, j] < 0.05))
                se = np.sqrt(rate * (1 - rate) / REPS)
                lo, hi = float(np.mean(p[:, j] <= 0.10)), float(np.mean(p[:, j] >= 0.90))
                print(
                    f"  {sc} phi={phi:4.2f} min_shift={ms:2d}: HALT {rate:.3f}+-{se:.3f} | "
                    f"mean p {p[:, j].mean():.3f} | P(p<=0.10) {lo:.3f} | P(p>=0.90) {hi:.3f}"
                )
    print("done")


if __name__ == "__main__":
    main()
