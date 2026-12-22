"""
#135: temporalcv's Politis-White block length against the authors' R code.

Writes the series to a temporary folder, runs pw_reference.R on them, and prints for each
series the block length of the R code before rounding beside temporalcv's, with their relative
difference. The first line is the start of the SHA-256 of the block_bootstrap_ci.py that was
imported. Run from this folder, with R and the authors' R code saved locally:

    python pw_reference.py path/to/ppw.R

The R code is the translation of Andrew Patton's code by C. Parmeter and J. Racine
(ppw.R v1.47), which Patton, Politis and White (2009) name as the R version of their code:
http://www.math.ucsd.edu/~politis/SOFT/ppwR.txt. It is called with c = 2, the value of
footnote c of Politis and White (2004); its own default is qnorm(0.975). Its K_N,
max(5, ceiling(log10(n))), is temporalcv's max(5, ceiling(sqrt(log10(n)))) for n up to 10**5.

Columns:
- "R": BstarCB with round = FALSE, which the R code caps at Bmax = ceiling(min(3 sqrt(n), n/3));
- "temporalcv": _politis_white_estimate capped at the same bound, and the relative difference;
- "R, rounded up" and "temporalcv, block": the whole numbers. The R code rounds up
  (round = TRUE); temporalcv rounds to the nearest whole number, as equation (14) of Politis and
  White (2004) does;
- "arch": arch.bootstrap.optimal_block_length's "circular" column, where arch is installed (9.0
  here). It chooses m-hat differently in four ways, which can give another bandwidth M: it
  divides the sum of products at lag k by the root of the sums of squares of the series without
  its first and without its last k + 1 values; it does not look at the last run, from lag
  m_max - K_N + 1; where it finds no run, M is m_max; and K_N = max(5, floor(log10(n))). It
  refuses fewer than 11 rows ("-");
- "margin": the smallest distance of an absolute autocorrelation, to lag ceil(sqrt(n)) + 5,
  from the band 2 sqrt(log10(n) / n), relative to the band. Where it is small, a rounding could
  change m-hat.
"""

from __future__ import annotations

import csv
import hashlib
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

import temporalcv.inference.block_bootstrap_ci as bbci

HERE = Path(__file__).resolve().parent


def ar1(seed: int, phi: float, n: int) -> np.ndarray:
    """An AR(1) series of standard normal shocks, after 500 periods of burn-in."""
    shocks = np.random.default_rng(seed).standard_normal(n + 500)
    x = np.empty_like(shocks)
    x[0] = shocks[0]
    for t in range(1, shocks.size):
        x[t] = phi * x[t - 1] + shocks[t]
    return x[500:]


def series() -> dict[str, np.ndarray]:
    ma = np.random.default_rng(135).standard_normal(303)
    return {
        "ar1 0.7, 200": ar1(1, 0.7, 200),
        "ar1 0.7, 800": ar1(2, 0.7, 800),
        "ar1 0.1, 200": ar1(3, 0.1, 200),
        "ar1 0.1, 800": ar1(4, 0.1, 800),
        "ar1 -0.4, 200": ar1(5, -0.4, 200),
        "ar1 -0.4, 800": ar1(6, -0.4, 800),
        "ar1 0.9, 200": ar1(7, 0.9, 200),
        "ar1 0.95, 500": ar1(8, 0.95, 500),
        "ar1 0.99, 100": ar1(9, 0.99, 100),
        "ar1 -0.8, 150": ar1(10, -0.8, 150),
        "ma3, 300": ma[3:] + ma[2:-1] + ma[1:-2] + ma[:-3],
        "noise, 200": np.random.default_rng(11).standard_normal(200),
        "ar1 0.5, 30": ar1(12, 0.5, 30),
        "ar1 0.5, 9": ar1(13, 0.5, 9),
    }


def margin(x: np.ndarray) -> float:
    n = x.size
    m_max = math.ceil(math.sqrt(n)) + 5
    centred = x - x.mean()
    covariances = np.array([centred[: n - k] @ centred[k:] for k in range(m_max + 1)]) / n
    band = 2 * math.sqrt(math.log10(n) / n)
    return float(np.min(np.abs(np.abs(covariances[1:] / covariances[0]) - band)) / band)


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python pw_reference.py path/to/ppw.R")
    data = series()
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder) / "series.csv", Path(folder) / "r.csv"
        with source.open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["name", "value"])
            for name, x in data.items():
                writer.writerows([name, repr(float(v))] for v in x)
        subprocess.run(
            ["Rscript", str(HERE / "pw_reference.R"), sys.argv[1], str(source), str(target)],
            check=True,
        )
        with target.open() as handle:
            r_values = {row["name"]: row for row in csv.DictReader(handle)}
    try:
        from arch.bootstrap import optimal_block_length
    except ImportError:
        optimal_block_length = None

    digest = hashlib.sha256(Path(bbci.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the block_bootstrap_ci.py that was imported: {digest}")
    print(
        f"{'series':<15}{'n':>5}{'R':>22}{'temporalcv':>22}{'rel. diff.':>11}"
        f"{'R, rounded up':>15}{'temporalcv, block':>19}{'arch':>10}{'margin':>9}"
    )
    worst = 0.0
    for name, x in data.items():
        n = x.size
        largest = math.ceil(min(3 * math.sqrt(n), n / 3))
        ours = min(bbci._politis_white_estimate(x), largest)
        theirs = float(r_values[name]["cb"])
        difference = abs(ours - theirs) / theirs
        worst = max(worst, difference)
        arch = (
            f"{float(optimal_block_length(x)['circular'].iloc[0]):10.3f}"
            if optimal_block_length is not None and n >= 11
            else f"{'-':>10}"
        )
        print(
            f"{name:<15}{n:>5}{theirs:22.15f}{ours:22.15f}{difference:11.1e}"
            f"{float(r_values[name]['cb_rounded']):15.0f}"
            f"{bbci._politis_white_block_length(x):19d}{arch}{margin(x):9.3f}"
        )
    print(f"largest relative difference from the R code: {worst:.1e}")
    return 0 if worst < 1e-12 else 1


if __name__ == "__main__":
    sys.exit(main())
