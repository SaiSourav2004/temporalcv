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
script counts the calls of exact arithmetic and stops unless every call it timed made one.
Every product varies in these series, so exact arithmetic works on the products themselves,
not along a basis of fewer directions.

The last line times a series whose products vary in fewer directions than there are
products: ten values, repeated a thousand times, at horizon 2 with ten lags. Its calls reach
exact arithmetic without ``--exact``, along a basis of ten directions (the case of the ninth
review, which took 1.96 seconds a call at commit 510d8f1). Times depend on the machine;
compare those of one run with another on the same one.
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

        best, made = best_time(call, calls)
        if exact and horizon > 1 and made["exact"] != made["calls"]:
            raise SystemExit(
                f"n={n} h={horizon}: {made['exact']} of {made['calls']} calls reached exact "
                "arithmetic"
            )
        print(f"n={n:>6} h={horizon:>3} n_lags={lags:>2}: {best * 1e3:9.3f} ms")


def best_time(call: Any, calls: Counter[str]) -> tuple[float, Counter[str]]:
    """The best time of one call, and the number of calls made and of exact arithmetic."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        before = calls["exact"]
        call()
        once = min(timeit.repeat(call, number=1, repeat=3))
        number = max(1, int(0.3 / max(once, 1e-6)))
        best = min(timeit.repeat(call, number=number, repeat=5)) / number
    return best, Counter(calls=1 + 3 + 5 * number, exact=calls["exact"] - before)


def time_fewer_directions(calls: Counter[str]) -> None:
    """Print the time of one call on products that vary in fewer directions than there are."""
    d = np.tile(1 + 1e-8 * np.random.default_rng(124).standard_normal(10), 1000)
    e1, e2 = np.where(d > 0, d, 0.0), np.where(d < 0, -d, 0.0)

    def call() -> None:
        statistical_tests.gw_test(e1, e2, n_lags=10, loss="absolute", horizon=2)

    best, made = best_time(call, calls)
    if made["exact"] != made["calls"]:
        raise SystemExit(f"{made['exact']} of {made['calls']} calls reached exact arithmetic")
    print(f"ten values repeated, n=10000 h=2 n_lags=10, absolute loss: {best * 1e3:9.3f} ms")


def main() -> None:
    exact = "--exact" in sys.argv[1:]
    calls: Counter[str] = Counter()
    if exact and not all(
        hasattr(statistical_tests, name) for name in ("_gw_weighed", "_gw_exact_wald")
    ):
        raise SystemExit("--exact needs a tree with _gw_weighed and _gw_exact_wald")
    digest = hashlib.sha256(Path(statistical_tests.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the statistical_tests.py that was imported: {digest}")
    weighed = getattr(statistical_tests, "_gw_weighed", None)
    exact_wald = getattr(statistical_tests, "_gw_exact_wald", None)

    def discarded(*args: Any, **kwargs: Any) -> None:
        weighed(*args, **kwargs)  # the floating-point attempt, as a call that needs exact

    def counted(*args: Any, **kwargs: Any) -> Any:
        calls["exact"] += 1
        return exact_wald(*args, **kwargs)

    if exact_wald is not None:
        statistical_tests._gw_exact_wald = counted
    if exact:
        statistical_tests._gw_weighed = discarded
    try:
        time_cases(calls, exact)
        if exact_wald is not None:
            time_fewer_directions(calls)
    finally:
        if weighed is not None:
            statistical_tests._gw_weighed = weighed
        if exact_wald is not None:
            statistical_tests._gw_exact_wald = exact_wald


if __name__ == "__main__":
    main()
