"""
Where floating point settles the weighing of ``gw_test`` at a horizon, compare it with exact
arithmetic.

Usage, from the repository root (about ten seconds)::

    PYTHONPATH=src python docs/audits/evidence_2.6.0/gw_multistep/gw_certified.py

At a horizon above 1, ``gw_test`` first weighs the products of instruments and loss
differential in floating point (``_gw_weighed``). Where a bound on every rounding shows the
choice of weights, and the statistic to within ``2**-30`` of its size, it keeps that result;
otherwise it computes both in exact arithmetic (``_gw_exact_wald``). Here each call records
what the floating-point weighing returned and then discards it, so that the call goes on in
exact arithmetic: the result of the call is the exact one, and its warnings tell which
weights exact arithmetic chose. A case fails where floating point settled it with other
weights, or with a statistic farther than ``2**-30`` of its size from the exact one. Both
sides start from the same directions of the products (those that vary), which floating point
chooses. The script exits with status 1 where a case fails or none is settled.

4,000 series, 50 to 399 errors each, of five designs in turn:

- ``normal``: two independent normal series, of standard deviations 1 and 1.1.
- ``cancelling``: blocks ``[1, -1 + u, 0, 0]`` of loss differentials, 2 to 11 of them, with
  ``u = m * 2**-e`` for ``m`` from 1 to 4,095 and ``e`` from 12 to 51 (so ``u`` from
  ``2**-51`` to about 1), then a few in -1, 0, 1 and zeros, all times 1, 3, 0.1 or 7/3.
  Where ``u`` is small, lag covariances nearly cancel the variance, as in the seventh
  review of the change.
- ``near constant``: differentials of 1, 1,000 or 1,000,000 plus ``2**-k`` times normal
  noise, ``k`` from 10 to 44: the products are nearly collinear.
- ``alternating``: differentials of alternating sign and size ``1 + 2**-k`` times normal
  noise, ``k`` from 8 to 39: the first lag covariance is near minus the variance.
- ``heavy``: two series of Student's t with 1.5 degrees of freedom.

The horizon is 2, 3, 4, 6 or 12 and ``n_lags`` 1, 2 or 3. The loss is absolute for the three
designs of differentials (the errors are the differential's positive and negative parts, so
that the loss differential is the one built) and squared or absolute otherwise. A call that
raises a ``ValueError`` other than a ``LinAlgError`` (too few periods for the lags at the
horizon) is counted, by the start of its message, and left out; a ``LinAlgError`` stops the
script.
"""

from __future__ import annotations

import hashlib
import math
import sys
import warnings
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from temporalcv import statistical_tests

TRIALS = 4000
SEED = 7
DESIGNS = ("normal", "cancelling", "near constant", "alternating", "heavy")
ACCURACY = 2.0**-30


def differentials(d: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Errors whose absolute loss differential is ``d``."""
    return np.maximum(d, 0.0), np.maximum(-d, 0.0)


def series(rng: np.random.Generator, design: str) -> tuple[np.ndarray, np.ndarray]:
    """Return two series of errors of the design."""
    n = int(rng.integers(50, 400))
    if design == "normal":
        return rng.standard_normal(n), 1.1 * rng.standard_normal(n)
    if design == "cancelling":
        u = int(rng.integers(1, 2**12)) * 2.0 ** -int(rng.integers(12, 52))
        d = [0.0, 0.0] + [1.0, -1.0 + u, 0.0, 0.0] * int(rng.integers(2, 12))
        d += [float(x) for x in rng.integers(-1, 2, size=int(rng.integers(0, 4)))]
        d += [0.0] * (max(0, 60 - len(d)) + int(rng.integers(0, 30)))
        return differentials(np.array(d) * float(rng.choice([1.0, 3.0, 0.1, 7.0 / 3.0])))
    if design == "near constant":
        level = float(rng.choice([1.0, 1e3, 1e6]))
        return differentials(level + 2.0 ** -int(rng.integers(10, 45)) * rng.standard_normal(n))
    if design == "alternating":
        size = 1 + 2.0 ** -int(rng.integers(8, 40)) * rng.standard_normal(n)
        return differentials((-1.0) ** np.arange(n) * size)
    return rng.standard_t(1.5, n), rng.standard_t(1.5, n)


def relative_error(got: float, exact: float) -> float:
    """``|got - exact| / |exact|``: 0 for two zeros, infinity where only ``exact`` is zero."""
    if exact == 0.0:
        return 0.0 if got == 0.0 else math.inf
    return abs(got - exact) / abs(exact)


def compare(seen: dict[str, Any]) -> tuple[Counter[tuple[str, str]], list[Any], float, float]:
    """Run the trials; return the tallies, the failures and the largest relative errors."""
    rng = np.random.default_rng(SEED)
    tally: Counter[tuple[str, str]] = Counter()
    worst = worst_r_squared = 0.0
    failures = []
    for trial in range(TRIALS):
        design = DESIGNS[trial % len(DESIGNS)]
        e1, e2 = series(rng, design)
        horizon = int(rng.choice([2, 3, 4, 6, 12]))
        lags = int(rng.choice([1, 2, 3]))
        if design in ("cancelling", "near constant", "alternating"):
            loss = "absolute"
        else:
            loss = str(rng.choice(["squared", "absolute"]))
        seen.clear()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                result = statistical_tests.gw_test(
                    e1,
                    e2,
                    horizon=horizon,
                    n_lags=lags,
                    loss=loss,  # type: ignore[arg-type]
                )
            except np.linalg.LinAlgError:
                raise
            except ValueError as error:
                tally["left out", str(error)[:70]] += 1
                continue
        if "float" not in seen:
            tally["left out", "no product varies"] += 1
            continue
        tally[design, "run"] += 1
        weighing = seen["float"]
        if weighing is None:
            tally[design, "exact"] += 1
            continue
        tally[design, "settled"] += 1
        bartlett = any("Bartlett weights are used" in str(w.message) for w in caught)
        tally[design, "settled with Bartlett weights"] += weighing.used_bartlett
        error = relative_error(weighing.statistic, result.statistic)
        worst = max(worst, error)
        worst_r_squared = max(worst_r_squared, relative_error(weighing.r_squared, result.r_squared))
        if weighing.used_bartlett != bartlett or not error <= ACCURACY:
            failures.append((design, horizon, lags, loss, weighing, result.statistic, bartlett))
    return tally, failures, worst, worst_r_squared


def main() -> int:
    weighed = statistical_tests._gw_weighed
    seen: dict[str, Any] = {}

    def recording(*args: Any) -> None:
        seen["float"] = weighed(*args)

    statistical_tests._gw_weighed = recording  # type: ignore[assignment]
    try:
        tally, failures, worst, worst_r_squared = compare(seen)
    finally:
        statistical_tests._gw_weighed = weighed

    digest = hashlib.sha256(Path(statistical_tests.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the statistical_tests.py that was imported: {digest}")
    print("design         calls  settled in floating point (Bartlett weights)  exact")
    for design in DESIGNS:
        print(
            f"{design:<13} {tally[design, 'run']:6} {tally[design, 'settled']:9} "
            f"({tally[design, 'settled with Bartlett weights']:4}) {tally[design, 'exact']:34}"
        )
    for (kind, reason), count in sorted(tally.items()):
        if kind == "left out":
            print(f"left out, {count:4}: {reason}")
    print(f"largest relative error of a settled statistic: {worst:.3e} (allowed {ACCURACY:.3e})")
    print(f"largest relative error of a settled R-squared: {worst_r_squared:.3e}")
    print(f"settled with other weights, or a statistic beyond 2**-30: {len(failures)}")
    for failure in failures[:10]:
        print(f"  {failure}")
    settled = sum(tally[design, "settled"] for design in DESIGNS)
    return 1 if failures or not settled else 0


if __name__ == "__main__":
    sys.exit(main())
