"""
``GWTestResult.mean_loss_diff`` where the exact mean is below the smallest normal float.

Usage, from the repository root (about twenty seconds)::

    PYTHONPATH=src python docs/audits/evidence_2.6.0/gw_multistep/gw_subnormal_mean.py

Two designs of series of absolute loss differentials, 6,000 each, in random order after one
period that is an instrument only:

- ``cancelling``: large values that cancel exactly (pairs ``a, -a`` and triples
  ``a, b, -(a + b)``, with ``a`` of about ``2**L`` for a random ``L`` from -1060 to 999),
  small values that cancel to a subnormal float or are subnormal (``x * (1 + 2**-52)`` and
  ``-x``, or ``x``, for ``x`` from ``2**-1073`` to ``2**-970``), and 50 to 119 zeros, so that
  every series has the 50 periods the test needs.
- ``one-sided rounding``: a pair ``2**L, -2**L`` for ``L`` from 52 to 55, 30 to 45 copies of
  ``a * 2**(L - 1073)`` with ``a`` from 9/16 to 15/16, half as many to as many copies of
  ``-b * 2**(L - 1073)`` with ``b`` from 4/16 to 8/16, and zeros up to 50 periods and 0 to 5
  more. In the unit of the largest differential, ``2**(L + 1)``, the small values are ``a``
  and ``b`` times ``2**-1074``, below the normal floats: each copy of the first rounds up to
  ``2**-1074`` and each of the second down to zero (``b`` of one half is a tie, which goes to
  the even neighbour, zero). The mean of two passes in that unit is then about the share of
  the first values, which rounds to ``2**-1074`` where it is above one half (at one half, to
  zero), and gives a mean of at least ``2**-1021``, where the exact mean is below
  ``2**-1022``. The seventh review of the change found such a series: 16 times the smallest
  normal float, where the exact mean is 0.7578 times it.

The errors are the differential and zero, so each period's differential is exact, unless it
is within its precision of zero, where ``gw_test`` takes it as zero. The exact mean of the
differentials as the function forms them (``_gw_differential``) over the periods tested is
computed in rational arithmetic. Where it is below ``2**-1022`` in magnitude,
``mean_loss_diff`` should be the nearest float to it, and of the same sign: each series is
tested in both orders of the two models, which changes the sign of the mean, and a result
counts as wrong unless it equals the nearest float and has its sign bit. The warnings of
``gw_test`` are counted, not hidden: most series have products that do not vary.
"""

from __future__ import annotations

import hashlib
import math
import warnings
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np

from temporalcv import statistical_tests
from temporalcv.statistical_tests import gw_test

TRIALS = 3000
SEEDS = (1, 2)
DESIGNS = ("cancelling", "one-sided rounding")


def cancelling(rng: np.random.Generator) -> list[float]:
    """Large values that cancel exactly, and small ones that cancel to a subnormal or are."""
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
    return large + small


def one_sided_rounding(rng: np.random.Generator) -> list[float]:
    """A large pair, and small values that round one way in its unit."""
    scale = int(rng.integers(52, 56))
    a = float(rng.integers(9, 16)) / 16
    b = float(rng.integers(4, 9)) / 16
    count = int(rng.integers(30, 46))
    other = int(rng.integers(count // 2, count + 1))
    pair = [math.ldexp(1.0, scale), -math.ldexp(1.0, scale)]
    small = [math.ldexp(a, scale - 1073)] * count + [-math.ldexp(b, scale - 1073)] * other
    zeros = max(0, 50 - len(pair) - len(small)) + int(rng.integers(0, 6))
    return pair + small + [0.0] * zeros


def series(rng: np.random.Generator, design: str) -> list[float]:
    """Return loss differentials: the instrument period, then the periods tested."""
    if design == "cancelling":
        tested = cancelling(rng) + [0.0] * int(rng.integers(50, 120))
    else:
        tested = one_sided_rounding(rng)
    rng.shuffle(tested)
    return [0.0, *tested]


def exact_mean(errors_1: np.ndarray, errors_2: np.ndarray) -> Fraction:
    """The exact mean of the differentials as gw_test forms them, over the periods tested."""
    values, powers, _, _ = statistical_tests._gw_differential(errors_1, errors_2, "absolute")
    terms = (Fraction(float(v)) * Fraction(2) ** int(p) for v, p in zip(values[1:], powers[1:]))
    return sum(terms, Fraction(0)) / (values.size - 1)


def same_float(got: float, expected: float) -> bool:
    """Equal, and with the same sign bit: -0.0 and 0.0 differ here."""
    return got == expected and math.copysign(1.0, got) == math.copysign(1.0, expected)


def main() -> None:
    checked: Counter[str] = Counter()
    wrong: Counter[str] = Counter()
    negative: Counter[str] = Counter()
    warned: Counter[str] = Counter()
    examples = []
    for design in DESIGNS:
        for seed in SEEDS:
            rng = np.random.default_rng(seed)
            for _ in range(TRIALS):
                d = np.array(series(rng, design))
                for errors_1, errors_2 in [
                    (np.maximum(d, 0.0), np.maximum(-d, 0.0)),
                    (np.maximum(-d, 0.0), np.maximum(d, 0.0)),
                ]:
                    exact = exact_mean(errors_1, errors_2)
                    if abs(exact) >= Fraction(2) ** -1022:
                        continue
                    expected = float(exact)
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        result = gw_test(errors_1, errors_2, loss="absolute")
                    for warning in caught:
                        warned[str(warning.message)[:60]] += 1
                    checked[design] += 1
                    negative[design] += exact < 0
                    if not same_float(result.mean_loss_diff, expected):
                        wrong[design] += 1
                        if len(examples) < 6:
                            examples.append((design, expected, result.mean_loss_diff))
    digest = hashlib.sha256(Path(statistical_tests.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the statistical_tests.py that was imported: {digest}")
    for design in DESIGNS:
        print(
            f"{design}: exact mean below 2**-1022 in {checked[design]} calls "
            f"({negative[design]} negative); mean_loss_diff not the nearest float to it, "
            f"with its sign: {wrong[design]}"
        )
    for design, expected, got in examples:
        print(f"  {design}: exact mean {expected!r}, mean_loss_diff {got!r}")
    print("warnings, by their first 60 characters:")
    for message, count in sorted(warned.items()):
        print(f"  {count:6}  {message}")


if __name__ == "__main__":
    main()
