"""
The one-sided alternatives of ``gw_test`` where one model's errors are the other's in another order.

Usage, from the repository root, once for each source tree (a few seconds)::

    PYTHONPATH=src python docs/audits/evidence_2.6.0/gw_multistep/gw_permutations.py

Each of 400 pairs repeats three errors, standard normal draws rounded to three decimals,
twenty times in one series and in the order rotated by one in the other. One period comes
first in each series, the first error of the other's cycle, and is an instrument only
(``n_lags=1`` at ``h = 1``). In the periods tested the two models have the same losses, so
the exact mean loss differential of those periods is zero, and it has no direction. Pairs
alternate between squared and absolute loss. A pair is counted where ``"less"`` and
``"greater"`` do not both return 1.0, the result for a mean without direction; a p-value
that is not a number from 0 to 1 stops the script. The warnings are counted and printed.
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

PAIRS = 400


def pair(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Return two series whose periods tested are the same errors in another order."""
    cycle = np.round(rng.standard_normal(3), 3)
    first, second = np.tile(cycle, 20), np.tile(np.roll(cycle, 1), 20)
    first = np.concatenate([[second[0]], first])
    second = np.concatenate([[first[1]], second])
    return first, second


def exact_mean_is_zero(first: np.ndarray, second: np.ndarray, loss: str) -> bool:
    """Whether the losses of the periods tested sum to zero, in exact arithmetic."""

    def value(error: float) -> Fraction:
        return Fraction(error) ** 2 if loss == "squared" else abs(Fraction(error))

    return sum(value(a) - value(b) for a, b in zip(first[1:], second[1:])) == 0


def main() -> None:
    rng = np.random.default_rng(7)
    directed = {"squared": 0, "absolute": 0}
    seen: Counter[str] = Counter()
    for index in range(PAIRS):
        loss = "squared" if index % 2 else "absolute"
        first, second = pair(rng)
        if not exact_mean_is_zero(first, second, loss):
            raise AssertionError(f"pair {index}: the exact mean is not zero")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            pvalues = [
                gw_test(first, second, loss=loss, alternative=alternative).pvalue
                for alternative in ("less", "greater")
            ]
        seen.update(str(warning.message)[:72] for warning in caught)
        if not all(math.isfinite(p) and 0.0 <= p <= 1.0 for p in pvalues):
            raise AssertionError(f"pair {index}: p-values {pvalues}")
        directed[loss] += pvalues != [1.0, 1.0]
    digest = hashlib.sha256(Path(statistical_tests.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the statistical_tests.py that was imported: {digest}")
    print(f"pairs whose exact mean loss differential is zero: {PAIRS}")
    for loss, count in directed.items():
        print(f"{loss:>8} loss: a direction taken in {count} of {PAIRS // 2}")
    for message, count in sorted(seen.items()):
        print(f"warning, {count} times: {message}")


if __name__ == "__main__":
    main()
