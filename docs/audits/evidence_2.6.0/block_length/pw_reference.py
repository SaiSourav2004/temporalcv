"""
#135: temporalcv's Politis-White block length against the authors' R code.

Writes the series to a temporary folder, runs pw_reference.R on them, and prints for each
series the block length of the R code before rounding beside temporalcv's, with their relative
difference. The first line is the start of the SHA-256 of the block_bootstrap_ci.py that was
imported. Run from this folder, with R and the authors' R code saved locally:

    curl -sSL -o ppwR.txt https://mathweb.ucsd.edu/~politis/SOFT/ppwR.txt
    python pw_reference.py ppwR.txt

The script checks the SHA-256 of the R code against that of the copy it was written for, and
stops before running R where they differ. R's source() runs the bytes that were checked, copied
into a temporary folder, not the path given.

The R code is the translation of Andrew Patton's code by C. Parmeter and J. Racine
(ppw.R v1.47), which Patton, Politis and White (2009) name as the R version of their code.
It is called with c = 2, the value of footnote c of Politis and White (2004); its own default
is qnorm(0.975). Its K_N, max(5, ceiling(log10(n))), is temporalcv's
max(5, ceiling(sqrt(log10(n)))) for n up to 10**5. Its comments say that Patton's MATLAB
code computes the correlations and covariances after dropping the first m_max observations,
where it uses all of them, as temporalcv does.

Columns:
- "R": BstarCB with round = FALSE, which the R code caps at Bmax = ceiling(min(3 sqrt(n), n/3));
- "temporalcv": _politis_white_estimate capped at the same bound, and the relative difference;
- "R, rounded up" and "temporalcv, block": the whole numbers. The R code rounds up
  (round = TRUE); temporalcv rounds to the nearest whole number, as equation (14) of Politis and
  White (2004) does;
- "arch" and "arch, rel. diff.": arch.bootstrap.optimal_block_length's "circular" column,
  where arch is installed (9.0 here), and its relative difference from temporalcv. Two of its
  choices can give another bandwidth M: it divides the sum of products at lag k by the root of
  the sums of squares of the series without its first and without its last k + 1 values, and
  its K_N is max(5, floor(log10(n))), 5 below 10**6 rows. Two cannot: it does not look at the
  last run, from lag m_max - K_N + 1, and where it finds no run M is m_max; in both cases the
  R code's M is m_max too, as 2 m-hat is at least m_max. It refuses fewer than 11 rows ("-");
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

# ppwR.txt (ppw.R v1.47) as served on 2026-12-22, over HTTPS and over HTTP alike
R_CODE_SHA256 = "7fe57b4a7da6cbb48aa367b8768fdd760546a456fb176ee9e66f792251f556ce"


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


def relative(value: float, reference: float) -> float:
    """``|value - reference| / |reference|``: 0 where both are equal, infinite where only the
    reference is 0, and NaN where either is."""
    if value == reference:
        return 0.0
    if reference == 0.0:
        return math.inf
    return abs(value - reference) / abs(reference)


def margin(x: np.ndarray) -> float:
    n = x.size
    m_max = math.ceil(math.sqrt(n)) + 5
    centred = x - x.mean()
    covariances = np.array([centred[: n - k] @ centred[k:] for k in range(m_max + 1)]) / n
    band = 2 * math.sqrt(math.log10(n) / n)
    return float(np.min(np.abs(np.abs(covariances[1:] / covariances[0]) - band)) / band)


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python pw_reference.py path/to/ppwR.txt")
    code = Path(sys.argv[1]).read_bytes()
    found = hashlib.sha256(code).hexdigest()
    if found != R_CODE_SHA256:
        raise SystemExit(
            f"{sys.argv[1]} has SHA-256 {found}, not that of ppw.R v1.47 ({R_CODE_SHA256}): "
            "not run."
        )
    data = series()
    with tempfile.TemporaryDirectory() as folder:
        checked = Path(folder) / "ppw.R"  # R runs the bytes that were checked
        checked.write_bytes(code)
        source, target = Path(folder) / "series.csv", Path(folder) / "r.csv"
        with source.open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["name", "value"])
            for name, x in data.items():
                writer.writerows([name, repr(float(v))] for v in x)
        subprocess.run(
            ["Rscript", str(HERE / "pw_reference.R"), str(checked), str(source), str(target)],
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
        f"{'R, rounded up':>15}{'temporalcv, block':>19}{'arch':>22}{'arch, rel. diff.':>18}"
        f"{'margin':>9}"
    )
    worst, worst_arch = 0.0, 0.0
    for name, x in data.items():
        n = x.size
        largest = math.ceil(min(3 * math.sqrt(n), n / 3))
        estimate = bbci._politis_white_estimate(x)
        if math.isnan(estimate):  # min() below would take the bound for it
            raise SystemExit(f"{name}: temporalcv's estimate is not a number")
        ours = min(estimate, largest)
        theirs = float(r_values[name]["cb"])
        difference = relative(ours, theirs)
        # A difference that is not a number fails: max() would keep the last finite one.
        worst = max(worst, difference) if math.isfinite(difference) else math.inf
        if optimal_block_length is not None and n >= 11:
            value = float(optimal_block_length(x)["circular"].iloc[0])
            from_arch = relative(value, ours)
            worst_arch = max(worst_arch, from_arch) if math.isfinite(from_arch) else math.inf
            arch = f"{value:22.15f}{from_arch:18.1e}"
        else:
            arch = f"{'-':>22}{'-':>18}"
        print(
            f"{name:<15}{n:>5}{theirs:22.15f}{ours:22.15f}{difference:11.1e}"
            f"{float(r_values[name]['cb_rounded']):15.0f}"
            f"{bbci._politis_white_block_length(x):19d}{arch}{margin(x):9.3f}"
        )
    print(f"largest relative difference from the R code: {worst:.1e}")
    if optimal_block_length is not None:
        print(f"largest relative difference of arch from temporalcv: {worst_arch:.1e}")
    # arch's differences are reported, and fail only where they are not a finite number
    return 0 if worst < 1e-12 and math.isfinite(worst_arch) else 1


if __name__ == "__main__":
    sys.exit(main())
