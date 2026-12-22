"""
The time of one call of ``gw_test``, at one step and at horizons up to 100.

Usage, from the repository root (about fifteen seconds; ``--exact`` only on a tree that
has ``_gw_weighed`` and ``_gw_exact_wald``)::

    PYTHONPATH=src python docs/audits/evidence_2.6.0/gw_multistep/gw_timing.py [--exact]

Two independent normal series, of standard deviations 1 and 1.2, squared loss. Each time is
the best of five repeats of as many calls as take about 0.3 seconds, divided by their
number. With ``--exact`` every call at a horizon runs the floating-point weighing
(``_gw_weighed``) and then discards its result, so that it also weighs the products in
exact arithmetic (``_gw_exact_wald``): the cost of a call that needs exact arithmetic. The
script checks that each such call reached exact arithmetic. Every product varies in these
series, so exact arithmetic works on the products themselves, not along a basis of fewer
directions. Times depend on the machine; compare those of one run with another on the same
one.
"""

from __future__ import annotations

import hashlib
import sys
import timeit
import warnings
from collections import Counter
from pathlib import Path
from typing import Any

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


def time_cases(calls: Counter[str], exact: bool) -> None:
    """Print the time of one call for each case."""
    rng = np.random.default_rng(124)
    for n, horizon, lags in CASES:
        e1, e2 = rng.normal(size=n), 1.2 * rng.normal(size=n)

        def call(e1: np.ndarray = e1, e2: np.ndarray = e2, h: int = horizon, k: int = lags) -> None:
            statistical_tests.gw_test(e1, e2, n_lags=k, horizon=h)

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            before = calls["exact"]
            call()
            if exact and horizon > 1 and calls["exact"] == before:
                raise SystemExit(f"n={n} h={horizon}: the call did not reach exact arithmetic")
            once = min(timeit.repeat(call, number=1, repeat=3))
            number = max(1, int(0.3 / max(once, 1e-6)))
            best = min(timeit.repeat(call, number=number, repeat=5)) / number
        print(f"n={n:>6} h={horizon:>3} n_lags={lags:>2}: {best * 1e3:9.3f} ms")


def main() -> None:
    exact = "--exact" in sys.argv[1:]
    calls: Counter[str] = Counter()
    if exact and not all(
        hasattr(statistical_tests, name) for name in ("_gw_weighed", "_gw_exact_wald")
    ):
        raise SystemExit("--exact needs a tree with _gw_weighed and _gw_exact_wald")
    digest = hashlib.sha256(Path(statistical_tests.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the statistical_tests.py that was imported: {digest}")
    if not exact:
        time_cases(calls, exact)
        return
    weighed = statistical_tests._gw_weighed
    exact_wald = statistical_tests._gw_exact_wald

    def discarded(*args: Any) -> None:
        weighed(*args)  # the floating-point attempt, as a call that needs exact arithmetic

    def counted(*args: Any) -> Any:
        calls["exact"] += 1
        return exact_wald(*args)

    statistical_tests._gw_weighed = discarded
    statistical_tests._gw_exact_wald = counted
    try:
        time_cases(calls, exact)
    finally:
        statistical_tests._gw_weighed = weighed
        statistical_tests._gw_exact_wald = exact_wald


if __name__ == "__main__":
    main()
