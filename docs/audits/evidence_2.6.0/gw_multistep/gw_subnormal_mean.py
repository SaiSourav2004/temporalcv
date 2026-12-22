"""
``GWTestResult.mean_loss_diff`` where the exact mean is below the smallest normal float.

Usage, from the repository root (about a minute)::

    PYTHONPATH=src python docs/audits/evidence_2.6.0/gw_multistep/gw_subnormal_mean.py

Each of 12,000 series of absolute loss differentials mixes large values that cancel exactly
(pairs ``a, -a`` and triples ``a, b, -(a + b)``, with ``a`` of about ``2**L`` for a random
``L`` from -1060 to 999), small values that cancel to a subnormal float or are subnormal
(``x * (1 + 2**-52)`` and ``-x``, or ``x``, for ``x`` from ``2**-1073`` to ``2**-970``) and
50 to 119 zeros, so that every series has the 50 periods the test needs, in random order,
after one period that is an instrument only. The errors are the differential and zero, so
each period's differential is exact, unless it is within its precision of zero, where
``gw_test`` takes it as zero. The exact mean of the differentials as the function forms them
(``_gw_differential``) over the periods tested is computed in rational arithmetic. Where it
is below ``2**-1022`` in magnitude, ``mean_loss_diff`` should be the nearest float to it.
"""

from __future__ import annotations

import hashlib
import math
import warnings
from fractions import Fraction
from pathlib import Path

import numpy as np

from temporalcv import statistical_tests
from temporalcv.statistical_tests import gw_test

TRIALS = 4000
SEEDS = (1, 2, 3)


def series(rng: np.random.Generator) -> list[float]:
    """Return loss differentials: the instrument period, then the periods tested."""
    scale = int(rng.integers(-1060, 1000))
    large: list[float] = []
    for _ in range(int(rng.integers(0, 4))):
        a = math.ldexp(float(rng.uniform(0.5, 1)), scale)
        b = math.ldexp(float(rng.uniform(0.5, 1)), scale - int(rng.integers(0, 60)))
        total = a + b
        large += [a, b, -total] if Fraction(total) == Fraction(a) + Fraction(b) else [a, -a]
    small: list[float] = []
    for _ in range(int(rng.integers(1, 6))):
        x = math.ldexp(1.0, -int(rng.integers(970, 1074)))
        kind = int(rng.integers(0, 3))
        if kind == 0:
            small += [x * (1 + 2.0**-52), -x]
        elif kind == 1:
            small += [x]
        else:
            small += [math.ldexp(float(rng.integers(1, 2**20)), -1074)]
    tested = large + small + [0.0] * int(rng.integers(50, 120))
    rng.shuffle(tested)
    return [0.0] + tested


def exact_mean(errors_1: np.ndarray, errors_2: np.ndarray) -> Fraction:
    """The exact mean of the differentials as gw_test forms them, over the periods tested."""
    values, powers, _, _ = statistical_tests._gw_differential(errors_1, errors_2, "absolute")
    terms = (Fraction(float(v)) * Fraction(2) ** int(p) for v, p in zip(values[1:], powers[1:]))
    return sum(terms, Fraction(0)) / (values.size - 1)


def main() -> None:
    checked = wrong = 0
    examples = []
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for _ in range(TRIALS):
            d = np.array(series(rng))
            errors_1, errors_2 = np.maximum(d, 0.0), np.maximum(-d, 0.0)
            exact = exact_mean(errors_1, errors_2)
            if abs(exact) >= Fraction(2) ** -1022:
                continue
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # the products that vary are not the subject
                result = gw_test(errors_1, errors_2, loss="absolute")
            checked += 1
            if result.mean_loss_diff != float(exact):
                wrong += 1
                if len(examples) < 5:
                    examples.append((float(exact), result.mean_loss_diff))
    digest = hashlib.sha256(Path(statistical_tests.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the statistical_tests.py that was imported: {digest}")
    print(f"series whose exact mean is below 2**-1022: {checked}")
    print(f"mean_loss_diff not the nearest float to it: {wrong}")
    for exact, got in examples:
        print(f"  exact mean {exact!r}, mean_loss_diff {got!r}")


if __name__ == "__main__":
    main()
