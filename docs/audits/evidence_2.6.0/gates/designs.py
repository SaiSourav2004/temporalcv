"""Data designs and the runner shared by the evidence scripts of this folder.

A design is a tuple whose first entry names the generator: ``("ar", (0.7,), "normal")``,
``("season", 0.8, 12)``, ``("walk",)``. ``series`` returns the series of a design and the
errors of the best one-step forecast of it. Every generator has unit-variance noise and
a burn-in of 300 values from zero where the series has memory.

``run_cells`` calls a script's ``measure`` once per replicate, on every core. A
replicate's generator is seeded by the script's seed, the number of the cell and the
number of the replicate, so any cell can be rerun alone and a rerun gives the same
numbers. Warnings are errors while it runs, except the ``FutureWarning`` notices of the
gates themselves (``EXPECTED_NOTICES``): a numerical warning stops the run.
"""

from __future__ import annotations

import ast
import hashlib
import sys
import warnings
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import numpy as np

import temporalcv
from temporalcv import gates

BURN_IN = 300
CHUNKS = 16

# The notices of release 2.6.0 that the calls of 2.5.0 trigger, by their first words
EXPECTED_NOTICES = (
    "gate_suspicious_improvement was called without actuals",
    "gate_theoretical_bounds was called without n_test",
    "gate_theoretical_bounds: tolerance=",
)


@contextmanager
def strict_warnings():
    """Turn every warning into an error, except the notices in ``EXPECTED_NOTICES``.

    Example: inside the block ``np.log(0.0)`` raises ``RuntimeWarning`` as an error.
    """
    with warnings.catch_warnings(), np.errstate(all="warn"):
        warnings.simplefilter("error")
        for notice in EXPECTED_NOTICES:
            warnings.filterwarnings("ignore", message=notice, category=FutureWarning)
        yield


def innovations(kind: str, size: int, rng: np.random.Generator) -> np.ndarray:
    """Return ``size`` innovations with mean 0 and, but for the last kind, variance 1.

    ``kind`` is "normal", "laplace", "t3", "exponential" (an exponential variable
    less 1: skewed, with median ``log(2) - 1``) or "three_point" (-1, 0 and 1 with
    probabilities 0.45, 0.10 and 0.45: variance 0.9).

    Example: ``innovations("laplace", 3, np.random.default_rng(0)).shape`` is ``(3,)``.
    """
    if kind == "normal":
        return rng.standard_normal(size)
    if kind == "laplace":
        return rng.laplace(scale=1.0 / np.sqrt(2.0), size=size)
    if kind == "t3":
        return rng.standard_t(3, size=size) / np.sqrt(3.0)
    if kind == "exponential":
        return rng.exponential(1.0, size=size) - 1.0
    if kind == "three_point":
        return rng.choice([-1.0, 0.0, 1.0], size=size, p=[0.45, 0.10, 0.45])
    raise ValueError(f"unknown kind of innovations {kind!r}")


def recursion(coefficients: tuple[float, ...], shocks: np.ndarray) -> np.ndarray:
    """Return the AR(p) path that ``shocks`` drive from zero, as long as ``shocks``.

    Example: ``recursion((0.5,), np.ones(3))`` is ``[0.0, 1.0, 1.5]``.
    """
    path = np.zeros(len(shocks))
    lags = [(lag + 1, c) for lag, c in enumerate(coefficients) if c != 0.0]
    for t in range(len(coefficients), len(shocks)):
        path[t] = sum(c * path[t - lag] for lag, c in lags) + shocks[t]
    return path


def ar_path(
    coefficients: tuple[float, ...], n: int, rng: np.random.Generator, kind: str = "normal"
) -> tuple[np.ndarray, np.ndarray]:
    """Return an AR(p) path of ``n`` values after the burn-in, and its innovations.

    Example: ``ar_path((0.5,), 10, np.random.default_rng(0))[0].shape`` is ``(10,)``.
    """
    shocks = innovations(kind, n + BURN_IN, rng)
    return recursion(coefficients, shocks)[BURN_IN:], shocks[BURN_IN:]


def switching_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Return Gaussian noise whose standard deviation is 1 or 3.

    The state changes with probability 0.02 per row, so a spell lasts 50 rows on
    average: the absolute values are strongly autocorrelated, the values are not.

    Example: ``switching_noise(5, np.random.default_rng(0)).shape`` is ``(5,)``.
    """
    state = np.cumsum(rng.random(n + BURN_IN) < 0.02) % 2
    return (rng.standard_normal(n + BURN_IN) * np.where(state == 1, 3.0, 1.0))[BURN_IN:]


def garch_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Return GARCH(1,1) noise with coefficients 0.15 and 0.80 and variance 1.

    Example: ``garch_noise(5, np.random.default_rng(0)).shape`` is ``(5,)``.
    """
    draws = rng.standard_normal(n + BURN_IN)
    noise, variance = np.zeros(n + BURN_IN), 1.0
    for t in range(n + BURN_IN):
        noise[t] = np.sqrt(variance) * draws[t]
        variance = 0.05 + 0.15 * noise[t] ** 2 + 0.80 * variance
    return noise[BURN_IN:]


def series(design: tuple, n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Return ``n`` values of ``design`` and the errors of its best one-step forecast.

    "Best" is for the absolute error: the conditional median. The designs:

    - ``("ar", coefficients, kind)``: an autoregression; the errors are the innovations,
      less their median ``log(2) - 1`` when ``kind`` is "exponential".
    - ``("season", c, lag)``: ``y[t] = c * y[t - lag] + e[t]``.
    - ``("walk",)``: a Gaussian random walk; the errors are its steps.
    - ``("exogenous",)``: ``y = 0.8 x + 0.6 e``; the errors, ``0.6 e``, are those of a
      model that knows ``x``.
    - ``("bernoulli", p)``: independent draws, 1 with probability ``p`` below one half;
      the best forecast is 0 and its errors are the series.
    - ``("switching",)``: ``switching_noise``; the best forecast is 0.
    - ``("garch", c)``: an AR(1) with ``garch_noise`` innovations.
    - ``("shift", c, size, row)``: an AR(1) plus ``size`` from ``row`` on; the errors
      are those of a forecaster who knows the level.
    - ``("trend", slope)``: a centred line plus Gaussian noise.
    - ``("moving_sum", width)``: sums of ``width`` consecutive Gaussian shocks, the
      errors of a ``width``-step forecast; mean zero.
    - ``("halves", gap)``: Gaussian noise about ``-gap / 2`` in the first half of the
      rows and ``+gap / 2`` in the second; the sample mean is near zero.

    Example: ``series(("walk",), 4, np.random.default_rng(0))[0].shape`` is ``(4,)``.
    """
    name = design[0]
    if name == "ar":
        y, shocks = ar_path(design[1], n, rng, design[2])
        median = np.log(2.0) - 1.0 if design[2] == "exponential" else 0.0
        return y, shocks - median
    if name == "season":
        coefficients = (0.0,) * (design[2] - 1) + (design[1],)
        return ar_path(coefficients, n, rng)
    if name == "walk":
        steps = rng.standard_normal(n)
        return np.cumsum(steps), steps
    if name == "exogenous":
        x, e = rng.standard_normal(n), rng.standard_normal(n)
        return 0.8 * x + 0.6 * e, 0.6 * e
    if name == "bernoulli":
        y = rng.binomial(1, design[1], n).astype(float)
        return y, y
    if name == "switching":
        y = switching_noise(n, rng)
        return y, y
    if name == "garch":
        shocks = garch_noise(n + BURN_IN, rng)
        return recursion((design[1],), shocks)[BURN_IN:], shocks[BURN_IN:]
    if name == "shift":
        y, shocks = ar_path((design[1],), n, rng)
        return y + design[2] * (np.arange(n) >= design[3]), shocks
    if name == "trend":
        noise = rng.standard_normal(n)
        return design[1] * (np.arange(n) - (n - 1) / 2.0) + noise, noise
    if name == "moving_sum":
        shocks = rng.standard_normal(n + design[1] - 1)
        return np.convolve(shocks, np.ones(design[1]), mode="valid"), shocks[design[1] - 1 :]
    if name == "halves":
        noise = rng.standard_normal(n)
        return noise + design[1] * ((np.arange(n) >= n // 2) - 0.5), noise
    raise ValueError(f"unknown design {design!r}")


def code_digest(source: str) -> str:
    """Return 12 hexadecimal digits that identify the code of ``source``, not its words.

    The digest is of the syntax tree with the docstrings removed, so that a change to
    a docstring or a comment leaves it alone and a change to a statement does not. It
    depends on the Python version that parses the source.

    Example: ``code_digest("x = 1  # one")`` equals ``code_digest("x = 1")``.
    """
    tree = ast.parse(source)
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr):
            value = body[0].value
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                node.body = body[1:] or [ast.Pass()]
    return hashlib.sha256(ast.dump(tree).encode()).hexdigest()[:12]


def header(series_per_cell: int, **keywords: bool) -> None:
    """Print which source was measured: its version, a digest of its code, its keywords.

    The version number changes only at a release, so two sources can print the same
    one; the digest of ``gates.py`` tells them apart without naming a path.

    Example: ``header(100, n_test=True)`` prints two lines.
    """
    digest = code_digest(Path(gates.__file__).read_text())
    python = ".".join(str(part) for part in sys.version_info[:2])
    print(
        f"temporalcv {temporalcv.__version__}; code of gates.py {digest} (Python {python}); "
        f"{series_per_cell} series per cell"
    )
    if keywords:
        listed = ", ".join(f"{name} {'yes' if has else 'no'}" for name, has in keywords.items())
        print(f"the installed source has: {listed}")


def _one_chunk(job: tuple) -> tuple[int, np.ndarray]:
    """Return the cell and the sum of ``measure`` over one chunk of its replicates."""
    measure, seed, index, cell, series_per_cell, chunk = job
    total = None
    with strict_warnings():
        for replicate in range(chunk, series_per_cell, CHUNKS):
            flags = np.asarray(measure(cell, np.random.default_rng([seed, index, replicate])))
            total = flags.astype(float) if total is None else total + flags
    return index, total


def run_cells(
    measure: Callable[[tuple, np.random.Generator], Sequence[float]],
    cells: Sequence[tuple],
    series_per_cell: int,
    seed: int,
) -> np.ndarray:
    """Return, per cell, the mean of ``measure(cell, rng)`` over the replicates.

    ``measure`` returns one number per column, usually 0 or 1, and ``nan`` for a
    column that does not apply to the cell or to the installed source.

    Example: ``run_cells(lambda cell, rng: [rng.random() < 0.5], [("coin",)], 1000, 1)``
    is near ``[[0.5]]`` (with a ``measure`` defined at module level, so it can be sent
    to the worker processes).
    """
    jobs = [
        (measure, seed, index, cell, series_per_cell, chunk)
        for index, cell in enumerate(cells)
        for chunk in range(min(CHUNKS, series_per_cell))
    ]
    totals: list[np.ndarray | None] = [None] * len(cells)
    with ProcessPoolExecutor() as pool:
        for index, total in pool.map(_one_chunk, jobs, chunksize=1):
            totals[index] = total if totals[index] is None else totals[index] + total
    return np.array(totals) / series_per_cell


def shown(rate: float) -> str:
    """Format a rate to five decimals, in seven characters, and ``nan`` as a dash.

    Five decimals show the count exactly for up to 100,000 series per cell: one series
    in 20,000 is 0.00005.

    Example: ``shown(0.05)`` is ``"0.05000"`` and ``shown(float("nan"))`` is ``"-      "``.
    """
    return "-      " if np.isnan(rate) else f"{rate:.5f}"


def standard_error_line(series_per_cell: int) -> str:
    """Return the line that states the standard error of a rate of 0.05.

    Example: ``standard_error_line(10_000)`` ends with ``0.0022``.
    """
    return f"standard error of a rate of 0.05: {np.sqrt(0.05 * 0.95 / series_per_cell):.4f}"
