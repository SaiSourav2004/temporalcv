"""
The time of one call of ``gw_test``, at one step and at horizons up to 100.

Usage, from the repository root (about fifteen seconds; ``--exact`` only on a tree that
has ``_gw_weighed``)::

    PYTHONPATH=src python docs/audits/evidence_2.6.0/gw_multistep/gw_timing.py [--exact]

Two independent normal series, of standard deviations 1 and 1.2, squared loss. Each time is
the best of five repeats of as many calls as take about 0.3 seconds, divided by their
number. With ``--exact`` every call at a horizon skips the floating-point weighing
(``_gw_weighed``) and weighs the products in exact arithmetic, the cost of the calls that
need it. Times depend on the machine; compare those of one run with another on the same one.
"""

from __future__ import annotations

import hashlib
import sys
import timeit
import warnings
from pathlib import Path

import numpy as np

from temporalcv import statistical_tests

CASES = [
    (250, 1, 1),
    (1000, 1, 1),
    (250, 4, 1),
    (1000, 4, 1),
    (2000, 12, 1),
    (2000, 12, 10),
    (10000, 30, 10),
    (10000, 100, 1),
]


def main() -> None:
    if "--exact" in sys.argv[1:]:
        statistical_tests._gw_weighed = lambda *_: None  # type: ignore[assignment]
    digest = hashlib.sha256(Path(statistical_tests.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the statistical_tests.py that was imported: {digest}")
    rng = np.random.default_rng(124)
    for n, horizon, lags in CASES:
        e1, e2 = rng.normal(size=n), 1.2 * rng.normal(size=n)

        def call(e1: np.ndarray = e1, e2: np.ndarray = e2, h: int = horizon, k: int = lags) -> None:
            statistical_tests.gw_test(e1, e2, n_lags=k, horizon=h)

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            call()
            once = min(timeit.repeat(call, number=1, repeat=3))
            number = max(1, int(0.3 / max(once, 1e-6)))
            best = min(timeit.repeat(call, number=number, repeat=5)) / number
        print(f"n={n:>6} h={horizon:>3} n_lags={lags:>2}: {best * 1e3:9.3f} ms")


if __name__ == "__main__":
    main()
