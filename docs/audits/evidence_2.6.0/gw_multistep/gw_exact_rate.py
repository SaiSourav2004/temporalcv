"""
How often ordinary series send the weighing of ``gw_test`` at a horizon to exact arithmetic.

Usage, from the repository root (about ten seconds)::

    PYTHONPATH=src python docs/audits/evidence_2.6.0/gw_multistep/gw_exact_rate.py

At a horizon above 1, ``gw_test`` weighs the products of instruments and loss differential
in floating point, and in exact arithmetic (``_gw_exact_wald``) where a bound on the
rounding does not show the choice of weights and the statistic to within ``2**-30``. This
script counts the calls that reach exact arithmetic, and those that use Bartlett weights, on
four designs of errors, for 100, 250, 1,000 and 2,000 errors, horizons 2, 3, 4, 6, 12 and
24 and ``n_lags`` 1, 2, 3 and 10, ten series each, with squared or absolute loss at random:

- ``independent``: two independent normal series, of standard deviations 1 and 1.1.
- ``moving average``: two independent moving averages of order ``h - 1`` with unit
  weights of standard normal shocks, as forecast errors ``h`` steps ahead are.
- ``heavy tails``: two series of Student's t with 2 degrees of freedom.
- ``one better``: errors of a common normal shock, ``c + 0.01 z`` and ``1.5 c``.

A call that raises a ``ValueError`` other than a ``LinAlgError`` (too few periods for the
lags at the horizon) is counted, by the start of its message, and left out; a
``LinAlgError`` stops the script.
"""

from __future__ import annotations

import hashlib
import warnings
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from temporalcv import statistical_tests

SEED = 124
DESIGNS = ("independent", "moving average", "heavy tails", "one better")


def moving_average(rng: np.random.Generator, n: int, order: int) -> np.ndarray:
    """A moving average of the given order, with unit weights, of standard normal shocks."""
    shocks = rng.standard_normal(n + order)
    return np.convolve(shocks, np.ones(order + 1), mode="valid")[:n]


def errors(
    rng: np.random.Generator, design: str, n: int, horizon: int
) -> tuple[np.ndarray, np.ndarray]:
    """Return two series of errors of the design."""
    if design == "independent":
        return rng.standard_normal(n), 1.1 * rng.standard_normal(n)
    if design == "moving average":
        return moving_average(rng, n, horizon - 1), moving_average(rng, n, horizon - 1)
    if design == "heavy tails":
        return rng.standard_t(2, n), rng.standard_t(2, n)
    common = rng.standard_normal(n)
    return common + 0.01 * rng.standard_normal(n), 1.5 * common


def count(calls: Counter[str]) -> tuple[Counter[str], Counter[str], Counter[str], Counter[str]]:
    """Run the calls; return the calls run, exact and with Bartlett weights, and those left out."""
    rng = np.random.default_rng(SEED)
    runs: Counter[str] = Counter()
    exact: Counter[str] = Counter()
    bartlett: Counter[str] = Counter()
    left_out: Counter[str] = Counter()
    for design in DESIGNS:
        for n in (100, 250, 1000, 2000):
            for horizon in (2, 3, 4, 6, 12, 24):
                for lags in (1, 2, 3, 10):
                    for _ in range(10):
                        e1, e2 = errors(rng, design, n, horizon)
                        loss = str(rng.choice(["squared", "absolute"]))
                        before = calls["exact"]
                        with warnings.catch_warnings(record=True) as caught:
                            warnings.simplefilter("always")
                            try:
                                statistical_tests.gw_test(
                                    e1,
                                    e2,
                                    horizon=horizon,
                                    n_lags=lags,
                                    loss=loss,  # type: ignore[arg-type]
                                )
                            except np.linalg.LinAlgError:
                                raise
                            except ValueError as error:
                                left_out[str(error)[:70]] += 1
                                continue
                        runs[design] += 1
                        exact[design] += calls["exact"] - before
                        bartlett[design] += any(
                            "Bartlett weights are used" in str(w.message) for w in caught
                        )
    return runs, exact, bartlett, left_out


def main() -> None:
    exact_wald = statistical_tests._gw_exact_wald
    calls: Counter[str] = Counter()

    def counted(*args: Any) -> Any:
        calls["exact"] += 1
        return exact_wald(*args)

    statistical_tests._gw_exact_wald = counted
    try:
        runs, exact, bartlett, left_out = count(calls)
    finally:
        statistical_tests._gw_exact_wald = exact_wald

    digest = hashlib.sha256(Path(statistical_tests.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the statistical_tests.py that was imported: {digest}")
    print("design          calls  exact arithmetic  Bartlett weights")
    for design in DESIGNS:
        print(f"{design:<15} {runs[design]:5} {exact[design]:17} {bartlett[design]:17}")
    total = sum(runs.values())
    print(f"{'all':<15} {total:5} {sum(exact.values()):17} {sum(bartlett.values()):17}")
    for reason, number in sorted(left_out.items()):
        print(f"left out, {number:4}: {reason}")


if __name__ == "__main__":
    main()
