"""E6: calibration and power of gate_signal_verification under three permutation schemes.

Question
    Is the shuffled-target gate (temporalcv 55b87d9, gates.py:302) calibrated under a null of no
    association, and is a circular-shift permutation (Gemini 04 sec. 3.1, B-16) better calibrated
    than the library's iid and block schemes? How often does the gate HALT a legitimate model,
    and how often does it HALT a model with planted leakage?

Data-generating process (n = 200 rows after alignment, Gaussian innovations, stationary start)
    y_t is AR(1) with coefficient phi in {0, 0.5, 0.9, 0.95} and unit innovation variance.
    null_wn  : X = 3 iid N(0, 1) columns, independent of y                (H0 true)
    null_ar  : X = 3 independent AR(1)(phi) columns, independent of y     (H0 true; spurious regression)
    legit    : X = [y_{t-1}, y_{t-2}, y_{t-3}]                            (no leakage; H0 true at phi=0)
    leak_yt  : X = [y_t + 3 sd(y) e_t]                                    (planted leak, corr ~ 0.32)
    leak_fwd : X = [(y_{t-1} + y_t + y_{t+1}) / 3]                        (planted leak, centred mean)

Schemes
    iid, block : the library function itself (block = library default, block size round(n^(1/3)) = 6)
    circ_y     : Gemini's prototype: y_perm = np.roll(y, s), s ~ U{15, ..., n - 15}
    circ_x     : the same shifts applied to the rows of X instead; y stays in time order
    The circular schemes reuse the library's own CV helper and Phipson-Smyth p-value; a parity
    check below proves the harness reproduces the library's p-value exactly for iid and block.

Settings
    model = sklearn Ridge(alpha=1.0); n_cv_splits = 3; alpha = 0.05;
    n_shuffles in {None (library default -> 100), 99}.

The verdict depends on
    the HALT rate under null_wn / null_ar (and legit at phi = 0) against the exact level of a valid
    permutation test (5/101 = 0.0495 for B = 100; 4/100 = 0.040 for B = 99) and the mean p-value
    against 0.505; and on whether legit and leak scenarios can be told apart.

Run: cd <staging> && $PY -I -u e6_signal_gate_calibration.py [reps] \\
         > e6_signal_gate_calibration.out 2>&1
Re-print saved tables: $PY -I e6_signal_gate_calibration.py --report
"""

from __future__ import annotations

import os

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from multiprocessing import Pool  # noqa: E402

import numpy as np  # noqa: E402
from sklearn.linear_model import Ridge  # noqa: E402

from temporalcv.gates import (  # noqa: E402
    GateStatus,
    _clone_model,
    _compute_cv_mae,
    gate_signal_verification,
)

SEED = 20261208
N_OBS = 200
ALPHA = 0.05
MIN_SHIFT = 15
PHIS = (0.0, 0.5, 0.9, 0.95)
SCENARIOS = ("null_wn", "null_ar", "legit", "leak_yt", "leak_fwd")
SCHEMES = ("iid", "block", "circ_y", "circ_x")
B_SETTINGS = (None, 99)


def ar1_path(n: int, phi: float, rng: np.random.Generator) -> np.ndarray:
    """Stationary Gaussian AR(1) path of length n with unit innovation variance.

    >>> ar1_path(5, 0.5, np.random.default_rng(0)).shape
    (5,)
    """
    s = np.empty(n)
    s[0] = rng.standard_normal() / np.sqrt(1.0 - phi**2)
    e = rng.standard_normal(n)
    for t in range(1, n):
        s[t] = phi * s[t - 1] + e[t]
    return s


def make_data(scenario: str, phi: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Build (X, y) for one scenario; rows are t = 3, ..., n + 2 of a path of length n + 4.

    >>> X, y = make_data("legit", 0.5, np.random.default_rng(0))
    >>> X.shape, y.shape
    ((200, 3), (200,))
    """
    n = N_OBS
    s = ar1_path(n + 4, phi, rng)
    y = s[3 : n + 3]
    if scenario == "null_wn":
        X = rng.standard_normal((n, 3))
    elif scenario == "null_ar":
        X = np.column_stack([ar1_path(n, phi, rng) for _ in range(3)])
    elif scenario == "legit":
        X = np.column_stack([s[2 : n + 2], s[1 : n + 1], s[0:n]])
    elif scenario == "leak_yt":
        sd_y = 1.0 / np.sqrt(1.0 - phi**2)
        X = (y + 3.0 * sd_y * rng.standard_normal(n)).reshape(-1, 1)
    elif scenario == "leak_fwd":
        X = ((s[2 : n + 2] + s[3 : n + 3] + s[4 : n + 4]) / 3.0).reshape(-1, 1)
    else:
        raise ValueError(f"unknown scenario {scenario!r}")
    return X, y


def block_permute(arr: np.ndarray, block: int, rng: np.random.Generator) -> np.ndarray:
    """Exact copy of the library's inner block_permute (gates.py:554-581), for the parity check.

    >>> block_permute(np.arange(4.0), 2, np.random.default_rng(0)).shape
    (4,)
    """
    n_arr = len(arr)
    n_blocks = max(1, n_arr // block)
    blocks = [list(range(i * block, min((i + 1) * block, n_arr))) for i in range(n_blocks)]
    if n_blocks * block < n_arr:
        blocks.append(list(range(n_blocks * block, n_arr)))
    rng.shuffle(blocks)
    return arr[[i for b in blocks for i in b]]


def harness_pvalue(
    X: np.ndarray, y: np.ndarray, n_shuffles: int, scheme: str, seed: int
) -> tuple[float, float]:
    """Permutation p-value and improvement ratio using the library's CV helper and p-value form.

    >>> X, y = make_data("null_wn", 0.0, np.random.default_rng(0))
    >>> p, _ = harness_pvalue(X, y, 19, "circ_y", 1)
    >>> 0.0 < p <= 1.0
    True
    """
    rng = np.random.default_rng(seed)
    model = Ridge(alpha=1.0)
    mae_real = float(_compute_cv_mae(model, X, y, n_cv_splits=3))
    n = len(y)
    block = max(1, int(round(n ** (1 / 3))))
    maes = np.empty(n_shuffles)
    for b in range(n_shuffles):
        Xb, yb = X, y
        if scheme == "iid":
            yb = rng.permutation(y)
        elif scheme == "block":
            yb = block_permute(y, block, rng)
        else:
            shift = int(rng.integers(MIN_SHIFT, n - MIN_SHIFT + 1))
            if scheme == "circ_y":
                yb = np.roll(y, shift)
            elif scheme == "circ_x":
                Xb = np.roll(X, shift, axis=0)
            else:
                raise ValueError(f"unknown scheme {scheme!r}")
        maes[b] = float(_compute_cv_mae(_clone_model(model), Xb, yb, n_cv_splits=3))
    pvalue = (1.0 + float(np.sum(maes <= mae_real))) / (1.0 + n_shuffles)
    return pvalue, 1.0 - mae_real / float(np.mean(maes))


def run_cell(X: np.ndarray, y: np.ndarray, scheme: str, b: int | None, seed: int) -> tuple:
    """One gate decision: (halt, p-value, improvement ratio).

    >>> X, y = make_data("null_wn", 0.0, np.random.default_rng(0))
    >>> len(run_cell(X, y, "iid", 19, 1))
    3
    """
    if scheme in ("iid", "block"):
        res = gate_signal_verification(
            Ridge(alpha=1.0), X, y, n_shuffles=b, permutation=scheme, random_state=seed
        )
        p, imp = float(res.details["pvalue"]), float(res.details["improvement_ratio"])
        return int(res.status == GateStatus.HALT), p, imp
    p, imp = harness_pvalue(X, y, 100 if b is None else b, scheme, seed)
    return int(p < ALPHA), p, imp


def one_task(task: tuple[int, int, int]) -> list[tuple]:
    """All schemes and B settings on one simulated data set (common random numbers).

    >>> len(one_task((0, 0, 0))) == len(SCHEMES) * len(B_SETTINGS)
    True
    """
    si, pi, rep = task
    rng = np.random.default_rng([SEED, si, pi, rep])
    X, y = make_data(SCENARIOS[si], PHIS[pi], rng)
    seed = int(np.random.SeedSequence([SEED, 7, si, pi, rep]).generate_state(1)[0])
    out = []
    for b in B_SETTINGS:
        for scheme in SCHEMES:
            out.append((si, pi, scheme, b, *run_cell(X, y, scheme, b, seed)))
    return out


def parity_check() -> None:
    """Assert the harness reproduces the library p-value bit-for-bit for iid and block."""
    for k in range(4):
        X, y = make_data(SCENARIOS[k % 3], PHIS[k], np.random.default_rng([SEED, 99, k]))
        for scheme in ("iid", "block"):
            lib = gate_signal_verification(
                Ridge(alpha=1.0), X, y, n_shuffles=40, permutation=scheme, random_state=k
            )
            p, imp = harness_pvalue(X, y, 40, scheme, k)
            assert p == lib.details["pvalue"], (scheme, k, p, lib.details["pvalue"])
            assert abs(imp - lib.details["improvement_ratio"]) < 1e-12
    print("parity check: harness p-values equal the library's for iid and block (8/8 cases)")


def summarise(rows: list[tuple], reps: int) -> dict:
    """Aggregate HALT rate, mean p and mean improvement ratio per cell, with MC standard errors."""
    table: dict = {}
    for si, sc in enumerate(SCENARIOS):
        for pi, phi in enumerate(PHIS):
            for b in B_SETTINGS:
                for scheme in SCHEMES:
                    sel = [r for r in rows if r[:4] == (si, pi, scheme, b)]
                    h = np.array([r[4] for r in sel], dtype=float)
                    p = np.array([r[5] for r in sel])
                    imp = np.array([r[6] for r in sel])
                    assert len(h) == reps
                    rate = float(h.mean())
                    table[f"{sc}|{phi}|{b}|{scheme}"] = {
                        "halt": rate,
                        "halt_se": float(np.sqrt(rate * (1 - rate) / reps)),
                        "mean_p": float(p.mean()),
                        "mean_p_se": float(p.std(ddof=1) / np.sqrt(reps)),
                        "mean_imp": float(imp.mean()),
                    }
    return table


def print_table(table: dict, reps: int) -> None:
    """Print one block per scenario: HALT rate +- SE and mean p (+- SE) for each scheme."""
    for b in B_SETTINGS:
        label = "None (default -> 100)" if b is None else str(b)
        exact = 5 / 101 if b is None else 4 / 100
        print(f"\n=== n_shuffles = {label}; exact level of a valid test = {exact:.4f}; ", end="")
        print(f"mean p under exchangeability = 0.505; reps per cell = {reps} ===")
        for sc in SCENARIOS:
            print(f"\n[{sc}]")
            print(f"{'phi':>5} | " + " | ".join(f"{s:^30}" for s in SCHEMES))
            for phi in PHIS:
                cells = []
                for scheme in SCHEMES:
                    c = table[f"{sc}|{phi}|{b}|{scheme}"]
                    cells.append(
                        f"HALT {c['halt']:.3f}±{c['halt_se']:.3f} p {c['mean_p']:.3f}±"
                        f"{c['mean_p_se']:.3f}"
                    )
                print(f"{phi:5.2f} | " + " | ".join(cells))
    print("\nMean improvement ratio (1 - MAE_real / mean MAE_shuffled), n_shuffles = default:")
    for sc in SCENARIOS:
        for phi in PHIS:
            vals = [f"{table[f'{sc}|{phi}|None|{s}']['mean_imp']:+.3f}" for s in SCHEMES]
            print(
                f"  {sc:9s} phi={phi:4.2f}: " + "  ".join(f"{s}={v}" for s, v in zip(SCHEMES, vals))
            )


def main() -> None:
    """Run the Monte Carlo (argv[1] = reps), or with --report re-print the saved JSON tables."""
    header = f"n = {N_OBS}, Ridge(alpha=1.0), n_cv_splits = 3, alpha = {ALPHA}, "
    header += f"min_shift = {MIN_SHIFT}"
    if "--report" in sys.argv:
        with open("e6_signal_gate_calibration.json") as fh:
            saved = json.load(fh)
        print("tables re-printed from e6_signal_gate_calibration.json (written by the full run)")
        print(header)
        print_table(saved["table"], saved["reps"])
        return
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    t0 = time.time()
    parity_check()
    tasks = [
        (si, pi, r) for si in range(len(SCENARIOS)) for pi in range(len(PHIS)) for r in range(reps)
    ]
    with Pool(120) as pool:
        rows = [row for chunk in pool.imap_unordered(one_task, tasks, chunksize=4) for row in chunk]
    table = summarise(rows, reps)
    print(header)
    print_table(table, reps)
    with open("e6_signal_gate_calibration.json", "w") as fh:
        json.dump({"reps": reps, "table": table}, fh, indent=1)
    print(f"\nelapsed {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
