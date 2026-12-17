"""E8: does the move-conditional skill score (MC-SS) reward an inflated forecast?

Question
    Claude 05:316 (CVG-11) says scaling a forecast up raises MC-SS; Gemini 04:178 calls the
    score sound; Gemini 08:28 says the README's mc_skill_score call computes the move threshold
    on the test set. Targets: mc_skill_score (metrics/__init__.py:115) and
    compute_move_conditional_metrics (persistence.py:326), temporalcv 55b87d9.

Data-generating processes (series of changes a_t; 20 replicates, each 100,000 points split
50/50 into train and test; the "reasonable forecast" is fitted by OLS on the train half)
    ar1_0.1, ar1_0.3, ar1_0.6 : a_t = phi a_{t-1} + e_t, e ~ N(0,1); forecast phi_hat a_{t-1}
    ar1_0.3_t3                : as above with t(3) innovations (unit variance)
    exog_r2_0.1, exog_r2_0.5  : a_t = beta x_t + e_t, x ~ N(0,1) known at t; forecast beta_hat x_t
    ar1_0.3_break             : ar1_0.3 with innovation s.d. 2 on the test half (variance break)
    Forecasts are scaled by c in {0, 1, 1.5, 2, 3}; c = 0 is the persistence forecast.

Reported, on the test half
    overall MAE and overall skill 1 - MAE / mean|a| (the persistence baseline on all points);
    MC-SS with the threshold from the train half (the documented use) and MC-SS from
    mc_skill_score's default (threshold=None); the fraction of points counted as moves.

The verdict depends on
    whether MC-SS rises with c beyond 1 while overall MAE worsens, and where the default
    threshold comes from.

Run: cd <staging> && $PY -I e8_mcss_inflation.py > e8_mcss_inflation.out 2>&1
"""

from __future__ import annotations

import os

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

from multiprocessing import Pool  # noqa: E402

import numpy as np  # noqa: E402

from temporalcv.metrics import mc_skill_score  # noqa: E402
from temporalcv.persistence import (  # noqa: E402
    compute_move_conditional_metrics,
    compute_move_threshold,
)

SEED = 20261208
N = 100_000
REPS = 20
CS = (0.0, 1.0, 1.5, 2.0, 3.0)
DGPS = (
    "ar1_0.1",
    "ar1_0.3",
    "ar1_0.6",
    "ar1_0.3_t3",
    "exog_r2_0.1",
    "exog_r2_0.5",
    "ar1_0.3_break",
)


def simulate(dgp: str, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (train changes, test changes, test forecast fitted by OLS on the train half).

    >>> tr, te, f = simulate("ar1_0.3", np.random.default_rng(0))
    >>> te.shape == f.shape
    True
    """
    half = N // 2
    if dgp.startswith("ar1"):
        phi = float(dgp.split("_")[1])
        e = (
            rng.standard_t(3, size=N) / np.sqrt(3.0)
            if dgp.endswith("t3")
            else rng.standard_normal(N)
        )
        if dgp.endswith("break"):
            e[half:] *= 2.0
        a = np.empty(N)
        a[0] = e[0]
        for t in range(1, N):
            a[t] = phi * a[t - 1] + e[t]
        lag_tr, cur_tr = a[: half - 1], a[1:half]
        phi_hat = float(lag_tr @ cur_tr / (lag_tr @ lag_tr))
        return a[:half], a[half:], phi_hat * a[half - 1 : -1]
    if dgp.startswith("exog"):
        r2 = float(dgp.split("_")[2])
        x = rng.standard_normal(N)
        a = np.sqrt(r2 / (1 - r2)) * x + rng.standard_normal(N)
        beta_hat = float(x[:half] @ a[:half] / (x[:half] @ x[:half]))
        return a[:half], a[half:], beta_hat * x[half:]
    raise ValueError(f"unknown dgp {dgp!r}")


def one_task(args: tuple[str, int]) -> np.ndarray:
    """One replicate: per c, [overall MAE, overall skill, MC-SS (train threshold), MC-SS
    (default), move fraction (train thr), move fraction (default), default thr == 70th pct |test|].

    >>> one_task(("ar1_0.3", 0)).shape
    (5, 7)
    """
    dgp, rep = args
    a_train, a_test, f = simulate(dgp, np.random.default_rng([SEED, DGPS.index(dgp), rep]))
    thr_train = compute_move_threshold(a_train, percentile=70.0)
    rows = []
    for c in CS:
        pred = c * f
        mae = float(np.mean(np.abs(a_test - pred)))
        skill = 1.0 - mae / float(np.mean(np.abs(a_test)))
        r_train = compute_move_conditional_metrics(pred, a_test, threshold=thr_train)
        mc_default = mc_skill_score(a_test, pred)
        r_default = compute_move_conditional_metrics(pred, a_test)
        assert r_default.skill_score == mc_default
        same_thr = r_default.move_threshold == float(np.percentile(np.abs(a_test), 70.0))
        rows.append(
            [
                mae,
                skill,
                r_train.skill_score,
                mc_default,
                r_train.move_fraction,
                r_default.move_fraction,
                float(same_thr),
            ]
        )
    return np.array(rows)


def main() -> None:
    tasks = [(d, r) for d in DGPS for r in range(REPS)]
    with Pool(len(tasks)) as pool:
        res = dict(zip(tasks, pool.map(one_task, tasks)))
    print(f"{REPS} replicates x {N:,} points (train/test 50/50); mean over replicates +- SE")
    print("cells: overall MAE | overall skill vs persistence | MC-SS, threshold from train half |")
    print("       MC-SS from mc_skill_score default | move fraction (train thr / default thr)")
    for dgp in DGPS:
        arr = np.stack([res[(dgp, r)] for r in range(REPS)])  # reps x c x metric
        mean, se = arr.mean(axis=0), arr.std(axis=0, ddof=1) / np.sqrt(REPS)
        print(f"\n[{dgp}]")
        for i, c in enumerate(CS):
            m, s = mean[i], se[i]
            print(
                f"  c={c:3.1f}: MAE {m[0]:.4f}+-{s[0]:.4f} | skill {m[1]:+.4f}+-{s[1]:.4f} | "
                f"MC-SS(train) {m[2]:+.4f}+-{s[2]:.4f} | MC-SS(default) {m[3]:+.4f}+-{s[3]:.4f}"
                f" | moves {m[4]:.3f} / {m[5]:.3f}"
            )
        print(
            f"  argmax over c of MC-SS(train): c = {CS[int(np.argmax(mean[:, 2]))]}; "
            f"argmin over c of overall MAE: c = {CS[int(np.argmin(mean[:, 0]))]}; "
            f"default threshold == 70th pct of |test actuals| in {mean[:, 6].mean():.0%} of calls"
        )


if __name__ == "__main__":
    main()
