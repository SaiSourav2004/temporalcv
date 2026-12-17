"""E14: what changes if the AIC/BIC lag search includes lag 0?

Question
    select_lag_aic / select_lag_bic (lag_selection.py:184/276) search lags 1..max_lag only,
    although their docstrings say p = 0, 1, ..., max_lag (:190, :282). Gemini 04 sec. 3.3 (B-17)
    reports 0% AR(0) recovery and proposes adding lag 0 in code; Claude 04 STAT-18 proposes fixing
    the docstrings. suggest_cv_gap (:413) returns max(horizon, optimal_lag) (:455). Does adding
    lag 0 change any suggest_cv_gap output, or only the reported lag?

Data-generating processes (Gaussian, unit innovation variance, burn-in 200; 2,000 reps per cell)
    AR(0) white noise; AR(1) phi = 0.5; AR(2) (0.5, 0.3); AR(3) sparse (0.5, 0, 0.3) (Gemini's).
    n in {100, 300}; horizons {1, 3}; max_lag = the library default used by suggest_cv_gap.

Prototype
    Lag 0 = AutoReg(series, lags=0, hold_back=max_lag) (an intercept-only fit on the same common
    sample as lags 1..max_lag); its AIC/BIC is added to the library's criterion_values and the
    argmin is taken over {0, ..., max_lag}. Gap = max(horizon, lag). A parity block checks that
    lag 0 shares the common sample and that statsmodels' IC differences match a hand computation.

The verdict depends on
    the fraction of replicates in which the prototype's suggest_cv_gap differs from the library's.

Run: cd <staging> && $PY -I e14_lag_zero.py > e14_lag_zero.out 2>&1
"""

from __future__ import annotations

import os

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

import warnings  # noqa: E402
from multiprocessing import Pool  # noqa: E402

import numpy as np  # noqa: E402
import statsmodels  # noqa: E402
from statsmodels.tsa.ar_model import AutoReg  # noqa: E402

from temporalcv.lag_selection import (  # noqa: E402
    _compute_max_lag,
    auto_select_lag,
    select_lag_aic,
    select_lag_bic,
    suggest_cv_gap,
)

SEED = 20261208
REPS = 2000
NS = (100, 300)
HS = (1, 3)
DGPS = {"AR(0)": (), "AR(1)": (0.5,), "AR(2)": (0.5, 0.3), "AR(3)": (0.5, 0.0, 0.3)}


def ar_series(coefs: tuple[float, ...], n: int, rng: np.random.Generator) -> np.ndarray:
    """Gaussian AR(p) series of length n after a burn-in of 200.

    >>> ar_series((0.5,), 50, np.random.default_rng(0)).shape
    (50,)
    """
    e = rng.standard_normal(n + 200)
    x = np.zeros(n + 200)
    for t in range(len(coefs), n + 200):
        x[t] = sum(c * x[t - i - 1] for i, c in enumerate(coefs)) + e[t]
    return x[200:]


def lag0_ic(series: np.ndarray, max_lag: int) -> tuple[float, float]:
    """AIC and BIC of the intercept-only AR(0) fit on the common sample.

    >>> a, b = lag0_ic(np.random.default_rng(0).standard_normal(50), 5)
    >>> b > a
    True
    """
    res = AutoReg(series, lags=0, hold_back=max_lag).fit()
    return float(res.aic), float(res.bic)


def one_task(args: tuple[str, int, int]) -> list[int]:
    """Per replicate: [cur_aic, proto_aic, cur_bic, proto_bic] lags, then for h in HS and
    method in (aic, bic): [current suggest_cv_gap, prototype gap]."""
    name, n, rep = args
    y = ar_series(DGPS[name], n, np.random.default_rng([SEED, n, len(DGPS[name]), rep]))
    max_lag = _compute_max_lag(n, None)
    aic0, bic0 = lag0_ic(y, max_lag)
    out: list[int] = []
    protos = {}
    for method, fn, ic0 in (("aic", select_lag_aic, aic0), ("bic", select_lag_bic, bic0)):
        res = fn(y)
        assert res.all_lags_tested == list(range(1, max_lag + 1))
        values = {0: ic0, **res.criterion_values}
        protos[method] = (res.optimal_lag, min(values, key=lambda k: values[k]))
        out += list(protos[method])
    for h in HS:
        for method in ("aic", "bic"):
            current = suggest_cv_gap(y, horizon=h, method=method)
            assert current == max(h, protos[method][0])
            out += [current, max(h, protos[method][1])]
    return out


def parity_block() -> None:
    """Lag 0 uses the same sample as lags >= 1, and IC differences match a hand computation."""
    y = ar_series((0.5,), 300, np.random.default_rng(SEED))
    L = _compute_max_lag(300, None)
    fits = {p: AutoReg(y, lags=p, hold_back=L).fit() for p in range(0, 4)}
    print(f"statsmodels {statsmodels.__version__}; n=300, default max_lag={L}")
    print("  nobs by lag: " + ", ".join(f"{p}: {f.nobs}" for p, f in fits.items()))
    target = y[L:]
    hand = {}
    for p in range(0, 4):
        Z = np.column_stack(
            [np.ones(len(target))] + [y[L - k : len(y) - k] for k in range(1, p + 1)]
        )
        rss = float(np.sum((target - Z @ np.linalg.lstsq(Z, target, rcond=None)[0]) ** 2))
        m = len(target)
        llf = -0.5 * m * (np.log(2 * np.pi * rss / m) + 1)
        hand[p] = (-2 * llf + 2 * (p + 2), -2 * llf + np.log(m) * (p + 2))  # k = p + 1 + sigma^2
    d_sm = [fits[p].aic - fits[0].aic for p in range(1, 4)] + [
        fits[p].bic - fits[0].bic for p in range(1, 4)
    ]
    d_hand = [hand[p][0] - hand[0][0] for p in range(1, 4)] + [
        hand[p][1] - hand[0][1] for p in range(1, 4)
    ]
    gap = float(np.max(np.abs(np.subtract(d_sm, d_hand))))
    print(f"  max |IC(p)-IC(0)| difference, statsmodels vs hand: {gap:.2e}")


def side_note_constant() -> None:
    """Gemini's 'lag 4 with suggest_cv_gap = 3' pair for np.ones(100) (G01:87, G04:171)."""
    y = np.ones(100)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lag5 = select_lag_bic(y, max_lag=5).optimal_lag
        lag_default = auto_select_lag(y, method="bic")
        gap = suggest_cv_gap(y, horizon=1, method="bic")
    print(
        f"\nside note np.ones(100): select_lag_bic(max_lag=5) -> {lag5}; default max_lag="
        f"{_compute_max_lag(100, None)} -> {lag_default}; suggest_cv_gap(h=1) -> {gap}"
    )


def main() -> None:
    parity_block()
    tasks = [(name, n, r) for name in DGPS for n in NS for r in range(REPS)]
    with Pool(120) as pool:
        out = dict(zip(tasks, pool.map(one_task, tasks, chunksize=20)))
    print(f"\n{REPS} reps per cell. 'recover' = selected lag equals the true order.")
    for name, coefs in DGPS.items():
        p_true = len(coefs)
        for n in NS:
            a = np.array([out[(name, n, r)] for r in range(REPS)])
            print(f"\n[{name}, n={n}, max_lag={_compute_max_lag(n, None)}]")
            for j, method in enumerate(("aic", "bic")):
                cur, pro = a[:, 2 * j], a[:, 2 * j + 1]
                print(
                    f"  {method}: recover current {np.mean(cur == p_true):.3f} prototype "
                    f"{np.mean(pro == p_true):.3f} | mean lag {cur.mean():.2f} -> {pro.mean():.2f}"
                    f" | lag changed {np.mean(cur != pro):.3f} | prototype picks 0 "
                    f"{np.mean(pro == 0):.3f}"
                )
            col = 4
            for h in HS:
                for method in ("aic", "bic"):
                    cur, pro = a[:, col], a[:, col + 1]
                    col += 2
                    ch = np.mean(cur != pro)
                    print(
                        f"  suggest_cv_gap h={h} {method}: mean {cur.mean():.3f} -> "
                        f"{pro.mean():.3f}"
                        f" | changed {ch:.4f}+-{np.sqrt(ch * (1 - ch) / REPS):.4f}"
                        f" | max reduction {int(np.max(cur - pro))}"
                    )
    side_note_constant()


if __name__ == "__main__":
    main()
