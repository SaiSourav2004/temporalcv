"""
How close the samples of the size study come to the threshold of ``dm_test``.

``dm_test`` takes the sum of autocovariances with unit weights as positive when it exceeds
how far it could fall if every error moved by one unit in its last place (the threshold
``T``, the closer of the bound by Cauchy-Schwarz and the bound from the gradient of the
sum). Where the sum computed in floating point is within its own rounding bound ``R`` of
``T``, or ``R`` is more than 2**-20 of the sum, the sum is computed again in exact
arithmetic, which is slow. This script draws the loss differentials of the audit's size
study (E1: three designs, n = 50, 100, 200 and 1,000, h = 2, 4 and 8) and counts, per cell:

- the samples whose sum ``dm_test`` did not take as positive (they use Bartlett weights),
  and among them those whose sum is positive (the threshold, not the sign, sent them to
  Bartlett weights). The decision is ``dm_test``'s own, exact arithmetic included, and so
  is the sign where the rounding of the sum leaves it open;
- the samples whose sum is within ``R`` of ``T`` (they need exact arithmetic);
- the smallest distance of any sum from ``T``, in units of ``R``.

It calls ``dm_test`` as the audit's script does, and counts the calls of the exact
arithmetic inside it.

    PYTHONPATH=<source tree> python threshold_margin.py
"""

from __future__ import annotations

import hashlib
import importlib.util
import math
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from temporalcv import statistical_tests as st

HERE = Path(__file__).resolve().parent
AUDIT_SCRIPT = HERE.parents[1] / "2026-12-08" / "evidence" / "multistep" / "e1_dm_size.py"
SEED = 20261222
REPS = 20_000


def load_audit_script():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location("e1_dm_size", AUDIT_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sums_and_bounds(d: np.ndarray, h: int) -> tuple[float, float, float, float, float]:
    """
    The unit and Bartlett sums of ``dm_test``'s differential, the threshold of each and
    the rounding bound, as ``_dm_variance_of_mean`` computes them.
    """
    eps = float(np.finfo(float).eps)
    differential = st._scaled_loss_differential(np.maximum(d, 0), np.maximum(-d, 0), "absolute")
    centring = st._centred(differential.values)
    c, n = centring.values, centring.values.size
    lags = [float(np.einsum("i,i->", c[k:], c[: n - k])) for k in range(1, h)]
    unit = centring.sum_of_squares + 2.0 * sum(lags)
    bartlett = centring.sum_of_squares + 2.0 * sum((1 - k / h) * s for k, s in enumerate(lags, 1))
    squares = differential.uncertainty_max * (1.0 + 8.0 * eps) * differential.uncertainty_sum
    quick, rounding = st._precision_bounds(n, h, centring, squares)
    each = differential.uncertainty()
    thresholds = [min(quick, st._gradient_threshold(centring, each, h, b)) for b in (False, True)]
    return unit, bartlett, thresholds[0], thresholds[1], rounding


def is_positive(d: np.ndarray, h: int, unit: float, rounding: float) -> bool:
    """
    Whether the sum with unit weights is positive: from ``unit`` where its sign is beyond
    the rounding bound, and otherwise from the exact sums.

    Examples
    --------
    A sum that cancels: in floating point it is 0, exactly it is positive.

    >>> d = np.array([2.0**30 + 1, 1 - 2.0**30, 1, 2, 1, 0] + [1.0] * 26)
    >>> unit, _, _, _, rounding = sums_and_bounds(d, 2)
    >>> unit, is_positive(d, 2, unit, rounding)
    (0.0, True)
    """
    if abs(unit) > rounding:
        return unit > 0
    differential = st._scaled_loss_differential(np.maximum(d, 0), np.maximum(-d, 0), "absolute")
    return bool(st._exact_long_run_sums(differential.values, h)[0] > 0)


def run_cell(job: tuple[str, int, int, int]) -> tuple[str, int, int, int, int, int, int, float]:
    dgp, n, h, seed = job
    audit = load_audit_script()
    calls = [0]
    counting = [False]
    exact = st._exact_long_run_sums

    def counted(d: np.ndarray, lag: int):  # type: ignore[no-untyped-def]
        calls[0] += counting[0]
        return exact(d, lag)

    st._exact_long_run_sums = counted  # type: ignore[assignment]
    rng = np.random.default_rng(seed)
    not_above = positive_not_above = near = 0
    closest = math.inf
    for _ in range(REPS):
        d = audit.draw_d(rng, dgp, n, h)
        e1, e2 = np.maximum(d, 0), np.maximum(-d, 0)
        counting[0] = True
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            st.dm_test(e1, e2, h=h, loss="absolute")
        counting[0] = False
        # dm_test's decision: was the sum with unit weights taken as positive?
        differential = st._scaled_loss_differential(e1, e2, "absolute")
        variance, used_bartlett = st._dm_variance_of_mean(
            differential.values, h, differential, st._centred(differential.values)
        )
        unit_taken = variance > 0 and not used_bartlett
        unit, bartlett, threshold_unit, threshold_bartlett, rounding = sums_and_bounds(d, h)
        not_above += not unit_taken
        # the sign, exactly where the rounding leaves it open: outside the count of calls
        positive_not_above += not unit_taken and is_positive(d, h, unit, rounding)
        for value, threshold in ((unit, threshold_unit), (bartlett, threshold_bartlett)):
            near += abs(value - threshold) <= rounding
            closest = min(closest, abs(value - threshold) / rounding)
            if unit_taken:
                break  # the Bartlett sum is not consulted
    return dgp, n, h, not_above, positive_not_above, near, calls[0], closest


def main() -> None:
    source = Path(st.__file__).read_bytes()
    print(f"statistical_tests.py sha256 {hashlib.sha256(source).hexdigest()[:16]}")
    cells = [
        (g, n, h) for g in ("flat", "decay", "sqerr") for h in (2, 4, 8) for n in (50, 100, 200)
    ]
    cells += [(g, 1000, h) for g in ("flat", "sqerr") for h in (2, 4, 8)]
    seeds = np.random.SeedSequence(SEED).generate_state(len(cells))
    with Pool(len(cells)) as pool:
        results = pool.map(run_cell, [(*cell, int(s)) for cell, s in zip(cells, seeds)])
    print(f"{REPS:,} samples per cell; T is the threshold, R the rounding bound of the sum")
    print("   dgp  h    n  not above T  of them > 0  within R of T  exact calls  min |S - T| / R")
    for dgp, n, h, not_above, positive, near, calls, closest in results:
        print(
            f"{dgp:>6} {h:>2} {n:>4} {not_above:>12} {positive:>12} {near:>14} {calls:>12}"
            f"  {closest:>15.3g}"
        )
    print(f"samples: {REPS * len(cells):,}")
    print(
        f"not above T: {sum(r[3] for r in results)}, of which positive: {sum(r[4] for r in results)}"
    )
    print(f"calls of the exact arithmetic: {sum(r[6] for r in results)}")
    print(f"closest of all: {min(r[7] for r in results):.3g} times R")


if __name__ == "__main__":
    main()
