"""
#135: Tables 2 and 3 of Patton, Politis and White (2009), from temporalcv's block length.

Table 3 gives the mean, standard deviation and root mean squared error of b-hat_CB / b_CB over
1,000 AR(1) series, x_t = phi x_{t-1} + z_t with z standard normal, for phi in {0.7, 0.1, -0.4}
and N in {200, 800}. b_CB is the optimal block length of the circular bootstrap, which is that of
the moving block bootstrap: (1.5 (G / g(0))**2)**(1/3) N**(1/3), and for an AR(1),
G / g(0) = 2 phi / (1 - phi**2) (Table 1 of the correction). Table 2 gives the same for the
stationary bootstrap, whose optimal length is b_CB / 1.5**(1/3); so is its estimate, with the same
G and g(0). Before rounding and below the upper bound, b-hat_SB / b_SB is therefore b-hat_CB / b_CB
for every series. Two tables drawn from the same series differ only where the bound cuts an
estimate: the bound is the same for both, and the optimal lengths are not, so that a capped
estimate gives two ratios. The published tables differ more. The correction does not
say how its simulations rounded, or whether they drew one set of series for both tables. The
authors' R code, with round = TRUE, rounds the circular length up and the stationary one to the
nearest whole number ("BstarCB is rounded up, BstarSB simply rounded"), which would put Table 3
above Table 2; the columns below test that reading. Patton's MATLAB code, which the correction
names as its corrected code and which this script does not model (its host did not answer on
2026-12-22), computes the correlations and the covariances after dropping the first m_max
observations, as the comments of the R code say.

Columns of Table 3, each "mean sd rmse" over RUNS series drawn with seed 2009 per row, after 500
periods of burn-in:
- "temporalcv": _politis_white_estimate, at most ceil(min(3 sqrt(N), N / 3)), not rounded;
- "rounded": temporalcv's block length, rounded to the nearest whole number, at least 1;
- "rounded up": the estimate rounded up, as the authors' R code does for the circular length
  with round = TRUE;
- "footnote c": m-hat as footnote c of Politis and White (2004) defines it, the smallest
  positive integer after which K_N autocorrelations lie inside the band: the lag before the
  first run that starts at lag 2 or later (temporalcv and the authors' R code take the first lag
  of the first run). Everything else as temporalcv, not rounded.

Columns of Table 2, "mean sd rmse" of b-hat_SB / b_SB on the same series: the estimate not
rounded, rounded to the nearest whole number, ties to even (the R code's rounding of the
stationary length, R's round()),
and rounded up; each at most ceil(min(3 sqrt(N), N / 3)), and the rounded ones at least 1.

Under each table, the distance of the published mean from the mean of each column, in standard
errors of the difference of two independent means: (published - ours) / sqrt(s_p**2 / 1000 +
s**2 / RUNS), with s_p the published standard deviation, over the 1,000 series of the
correction, and s that of the column (ddof = 1). Last, the number of estimates of each row above
the bound, circular and stationary.

The first line is the start of the SHA-256 of the block_bootstrap_ci.py that was imported. Run
from this folder:

    python pw_table3.py [runs]
"""

from __future__ import annotations

import hashlib
import math
import sys
from pathlib import Path

import numpy as np

import temporalcv.inference.block_bootstrap_ci as bbci

TABLE2 = {  # (phi, N): mean, sd and rmse of b-hat_SB / b_SB
    (0.7, 200): (0.859, 0.342, 0.370),
    (0.7, 800): (0.927, 0.244, 0.254),
    (0.1, 200): (0.959, 0.943, 0.943),
    (0.1, 800): (0.881, 0.323, 0.344),
    (-0.4, 200): (1.062, 0.644, 0.646),
    (-0.4, 800): (1.081, 0.368, 0.377),
}

TABLE3 = {  # (phi, N): mean, sd and rmse of b-hat_CB / b_CB
    (0.7, 200): (0.896, 0.329, 0.345),
    (0.7, 800): (0.951, 0.244, 0.249),
    (0.1, 200): (1.142, 0.911, 0.922),
    (0.1, 800): (1.022, 0.336, 0.337),
    (-0.4, 200): (1.135, 0.638, 0.652),
    (-0.4, 800): (1.128, 0.369, 0.391),
}


def optimal(phi: float, n: int) -> float:
    return (1.5 * (2 * phi / (1 - phi**2)) ** 2) ** (1 / 3) * n ** (1 / 3)


def footnote_c(x: np.ndarray) -> float:
    """
    The estimate with m-hat the smallest positive integer after which K_N autocorrelations lie
    inside the band: the lag before the first run that starts at lag 2 or later. A run from lag
    1 alone would give m-hat = 0, which is not positive.
    """
    n = x.size
    run = max(5, math.ceil(math.sqrt(math.log10(n))))
    m_max = math.ceil(math.sqrt(n)) + run
    centred = x - x.mean()
    centred -= centred.mean()  # as temporalcv centres
    covariances = np.array([centred[: n - k] @ centred[k:] for k in range(m_max + 1)]) / n
    inside = np.abs(covariances[1:] / covariances[0]) < 2 * math.sqrt(math.log10(n) / n)
    runs = np.lib.stride_tricks.sliding_window_view(inside, run).all(axis=1)
    if runs[1:].any():  # a run from lag m + 1, m >= 1
        bandwidth = min(2 * (int(np.argmax(runs[1:])) + 1), m_max)
    else:  # the last lag outside the band is then at least m_max - K_N + 1, as in temporalcv
        bandwidth = m_max
    return bbci._flat_top_block_length(covariances[: bandwidth + 1], n)


def ar1(rng: np.random.Generator, phi: float, n: int) -> np.ndarray:
    shocks = rng.standard_normal(n + 500)
    x = np.empty_like(shocks)
    x[0] = shocks[0] / math.sqrt(1 - phi**2)
    for t in range(1, shocks.size):
        x[t] = phi * x[t - 1] + shocks[t]
    return x[500:]


def summary(ratios: list[float]) -> str:
    r = np.asarray(ratios)
    return f"{r.mean():.3f} {r.std():.3f} {math.sqrt(np.mean((r - 1) ** 2)):.3f}"


PUBLISHED_RUNS = 1000  # the series of each row of Tables 2 and 3 of the correction

Row = tuple[float, int, tuple[float, float, float], list[list[float]]]


def distance(published: tuple[float, float, float], ratios: list[float]) -> str:
    """The published mean minus ours, in standard errors of the difference of the two means."""
    r = np.asarray(ratios)
    error = math.sqrt(published[1] ** 2 / PUBLISHED_RUNS + r.var(ddof=1) / r.size)
    return f"{(published[0] - r.mean()) / error:+.2f}"


def show(title: str, names: list[str], rows: list[Row]) -> None:
    """Print one table: its published row and the columns, then the distances."""
    print(title)
    print(f"{'phi':>5}{'N':>5}   {'published':<20}" + "".join(f"{n:<20}" for n in names))
    for phi, n, published, columns in rows:
        table = " ".join(f"{v:.3f}" for v in published)
        cells = "".join(f"{summary(c):<20}" for c in columns)
        print(f"{phi:>5}{n:>5}   {table:<20}{cells}")
    print("  published mean minus ours, in standard errors of the difference")
    for phi, n, published, columns in rows:
        cells = "".join(f"{distance(published, c):<20}" for c in columns)
        print(f"{phi:>5}{n:>5}   {'':<20}{cells}")


def main() -> None:
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    if runs < 2:
        raise SystemExit(f"runs must be at least 2, for a standard deviation; got {runs}")
    digest = hashlib.sha256(Path(bbci.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the block_bootstrap_ci.py that was imported: {digest}")
    print(f"{runs} series per row")
    circular: list[Row] = []
    stationary: list[Row] = []
    capped: list[tuple[float, int, int, int]] = []
    for (phi, n), published in TABLE3.items():
        rng = np.random.default_rng(2009)
        truth = optimal(phi, n)
        largest = math.ceil(min(3 * math.sqrt(n), n / 3))
        ours, rounded, up, text, sb, sb_nearest, sb_up = [], [], [], [], [], [], []
        cut_cb = cut_sb = 0
        for _ in range(runs):
            x = ar1(rng, phi, n)
            estimate = bbci._politis_white_estimate(x)
            text_estimate = footnote_c(x)
            if math.isnan(estimate) or math.isnan(text_estimate):  # min() would hide it
                raise SystemExit(f"phi {phi}, N {n}: an estimate is not a number")
            ours.append(min(largest, estimate) / truth)
            rounded.append(bbci._politis_white_block_length(x) / truth)
            up.append(max(1, math.ceil(min(largest, estimate))) / truth)
            text.append(min(largest, text_estimate) / truth)
            estimate_sb, truth_sb = estimate / 1.5 ** (1 / 3), truth / 1.5 ** (1 / 3)
            cut_cb += estimate > largest
            cut_sb += estimate_sb > largest
            sb.append(min(largest, estimate_sb) / truth_sb)
            sb_nearest.append(max(1, round(min(largest, estimate_sb))) / truth_sb)  # as R
            sb_up.append(max(1, math.ceil(min(largest, estimate_sb))) / truth_sb)
        print(f"phi {phi}, N {n}: b_CB = {truth:.2f}")
        circular.append((phi, n, published, [ours, rounded, up, text]))
        stationary.append((phi, n, TABLE2[(phi, n)], [sb, sb_nearest, sb_up]))
        capped.append((phi, n, cut_cb, cut_sb))
    show(
        "Table 3: mean, sd and rmse of b-hat_CB / b_CB",
        ["temporalcv", "rounded", "rounded up", "footnote c"],
        circular,
    )
    show(
        "Table 2: mean, sd and rmse of b-hat_SB / b_SB",
        ["not rounded", "rounded", "rounded up"],
        stationary,
    )
    print("Estimates above the bound ceil(min(3 sqrt(N), N / 3)), circular and stationary")
    for phi, n, cut_cb, cut_sb in capped:
        print(f"{phi:>5}{n:>5}   {cut_cb:>4d}{cut_sb:>5d}")


if __name__ == "__main__":
    main()
