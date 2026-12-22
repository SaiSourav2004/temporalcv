"""
#135: Tables 2 and 3 of Patton, Politis and White (2009), from temporalcv's block length.

Table 3 gives the mean, standard deviation and root mean squared error of b-hat_CB / b_CB over
1,000 AR(1) series, x_t = phi x_{t-1} + z_t with z standard normal, for phi in {0.7, 0.1, -0.4}
and N in {200, 800}. b_CB is the optimal block length of the circular bootstrap, which is that of
the moving block bootstrap: (1.5 (G / g(0))**2)**(1/3) N**(1/3), and for an AR(1),
G / g(0) = 2 phi / (1 - phi**2) (Table 1 of the correction). Table 2 gives the same for the
stationary bootstrap, whose optimal length is b_CB / 1.5**(1/3); so is its estimate, with the same
G and g(0). Before rounding and below the upper bound, b-hat_SB / b_SB is therefore b-hat_CB / b_CB
for every series, and the two tables would be equal; that they differ means the simulations of
the correction rounded the estimates, in a way it does not state.

Columns of Table 3, each "mean sd rmse" over RUNS series drawn with seed 2009 per row, after 500
periods of burn-in:
- "temporalcv": _politis_white_estimate, at most ceil(min(3 sqrt(N), N / 3)), not rounded;
- "rounded": temporalcv's block length, rounded to the nearest whole number, at least 1;
- "rounded up": the estimate rounded up, as the authors' R code does with round = TRUE;
- "footnote c": m-hat as footnote c of Politis and White (2004) defines it, the lag before the
  first run of K_N autocorrelations inside the band (temporalcv and the authors' R code take the
  first lag of the run). Everything else as temporalcv, not rounded.

Columns of Table 2, the mean of b-hat_SB / b_SB on the same series: the estimate not rounded,
and rounded up; each at most ceil(min(3 sqrt(N), N / 3)).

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

TABLE2 = {  # (phi, N): mean of b-hat_SB / b_SB
    (0.7, 200): 0.859,
    (0.7, 800): 0.927,
    (0.1, 200): 0.959,
    (0.1, 800): 0.881,
    (-0.4, 200): 1.062,
    (-0.4, 800): 1.081,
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
    """The estimate with m-hat the lag before the first run inside the band."""
    n = x.size
    run = max(5, math.ceil(math.sqrt(math.log10(n))))
    m_max = math.ceil(math.sqrt(n)) + run
    centred = x - x.mean()
    covariances = np.array([centred[: n - k] @ centred[k:] for k in range(m_max + 1)]) / n
    inside = np.abs(covariances[1:] / covariances[0]) < 2 * math.sqrt(math.log10(n) / n)
    runs = np.lib.stride_tricks.sliding_window_view(inside, run).all(axis=1)
    if runs[1:].any():  # a run from lag m + 1, m >= 1
        m = int(np.argmax(runs[1:])) + 1
    else:
        m = int(np.flatnonzero(~inside).max()) + 1 if (~inside).any() else 1
    return bbci._flat_top_block_length(covariances[: min(2 * m, m_max) + 1], n)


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


def main() -> None:
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    digest = hashlib.sha256(Path(bbci.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the block_bootstrap_ci.py that was imported: {digest}")
    print(f"{runs} series per row")
    print("Table 3: mean, sd and rmse of b-hat_CB / b_CB")
    print(
        f"{'phi':>5}{'N':>5}{'b_CB':>7}   {'Table 3':<20}{'temporalcv':<20}"
        f"{'rounded':<20}{'rounded up':<20}{'footnote c':<20}"
    )
    stationary = []
    for (phi, n), published in TABLE3.items():
        rng = np.random.default_rng(2009)
        truth = optimal(phi, n)
        largest = math.ceil(min(3 * math.sqrt(n), n / 3))
        ours, rounded, up, text, sb, sb_up = [], [], [], [], [], []
        for _ in range(runs):
            x = ar1(rng, phi, n)
            estimate = bbci._politis_white_estimate(x)
            ours.append(min(largest, estimate) / truth)
            rounded.append(bbci._politis_white_block_length(x) / truth)
            up.append(max(1, math.ceil(min(largest, estimate))) / truth)
            text.append(min(largest, footnote_c(x)) / truth)
            estimate_sb, truth_sb = estimate / 1.5 ** (1 / 3), truth / 1.5 ** (1 / 3)
            sb.append(min(largest, estimate_sb) / truth_sb)
            sb_up.append(max(1, math.ceil(min(largest, estimate_sb))) / truth_sb)
        table = " ".join(f"{v:.3f}" for v in published)
        print(
            f"{phi:>5}{n:>5}{truth:>7.2f}   {table:<20}{summary(ours):<20}"
            f"{summary(rounded):<20}{summary(up):<20}{summary(text):<20}"
        )
        stationary.append((phi, n, TABLE2[(phi, n)], float(np.mean(sb)), float(np.mean(sb_up))))
    print("Table 2: mean of b-hat_SB / b_SB")
    print(f"{'phi':>5}{'N':>5}   {'Table 2':>8}{'not rounded':>13}{'rounded up':>12}")
    for phi, n, published_sb, mean_sb, mean_up in stationary:
        print(f"{phi:>5}{n:>5}   {published_sb:>8.3f}{mean_sb:>13.3f}{mean_up:>12.3f}")


if __name__ == "__main__":
    main()
