"""X14 (Codex 09-presentation-and-positioning.md:24): three flaws in examples/10_end_to_end_pipeline.py.

Claims: (a) the StandardScaler is fitted on all of X_train (:320-322) before the walk-forward CV
(:336-354) that scores folds inside X_train; (b) the baseline column shift(168) (:197) is the load
168 h before the issue time, but the target is shift(-24) (:204), so it is the load 192 h before
the target hour, 24 h earlier than "same hour last week"; (c) the printed "MASE" (:403) is test MAE
divided by the baseline's test MAE, not Hyndman-Koehler MASE (in-sample naive scaling).

Method: run the example unchanged with runpy (its seed 42 is fixed; its stdout goes to
x14_example10_stdout.txt), then inspect its globals: (a) scaler rows vs CV validation rows and the
Ridge CV MAE with a per-fold scaler; (b) look up the timestamps of the baseline value and of the
target; MAE of shift(168) vs shift(144) on the test rows; (c) the example's ratio next to MASE with
in-sample seasonal-naive scale (m = 24 and m = 168) computed on the training load.

Verdict depends on: the three code facts, each shown from the example's own objects.
"""

from __future__ import annotations

import os
import contextlib
import runpy
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.preprocessing import StandardScaler

EXAMPLE = (Path(os.environ.get("TEMPORALCV_REPO", Path(__file__).resolve().parents[5])) / "examples/10_end_to_end_pipeline.py")
HERE = Path(__file__).resolve().parent


def run_example() -> dict:
    with open(HERE / "x14_example10_stdout.txt", "w") as fh, contextlib.redirect_stdout(fh):
        return runpy.run_path(str(EXAMPLE), run_name="__main__")


def check_scaler(g: dict) -> None:
    X_train, y_train, cv, scaler = g["X_train"], g["y_train"], g["cv"], g["scaler"]
    folds = list(cv.split(g["X_train_scaled"]))
    print(f"(a) scaler.n_samples_seen_={scaler.n_samples_seen_}, len(X_train)={len(X_train)}")
    for k, (tr, va) in enumerate(folds, 1):
        print(f"    fold {k}: train rows 0..{tr.max()}, validation rows {va.min()}..{va.max()}")
    global_mae, fold_mae = [], []
    for tr, va in folds:
        m = Ridge(alpha=1.0).fit(g["X_train_scaled"][tr], y_train[tr])
        global_mae.append(mean_absolute_error(y_train[va], m.predict(g["X_train_scaled"][va])))
        s = StandardScaler().fit(X_train[tr])
        m = Ridge(alpha=1.0).fit(s.transform(X_train[tr]), y_train[tr])
        fold_mae.append(mean_absolute_error(y_train[va], m.predict(s.transform(X_train[va]))))
    print(f"    Ridge CV MAE, global scaler (as in example)={np.mean(global_mae):.4f}")
    print(f"    Ridge CV MAE, scaler fitted per fold      ={np.mean(fold_mae):.4f}")


def check_baseline(g: dict) -> None:
    df, feats, split = g["df"], g["df_features"], g["split_idx"]
    load_at = pd.Series(df["load"].to_numpy(), index=pd.DatetimeIndex(df["timestamp"]))
    ts = pd.DatetimeIndex(feats["timestamp"])
    hour = pd.Timedelta(hours=1)
    assert np.allclose(feats["target"].to_numpy(), load_at.loc[ts + 24 * hour].to_numpy())
    assert np.allclose(
        feats["load_same_hour_last_week"].to_numpy(), load_at.loc[ts - 168 * hour].to_numpy()
    )
    print("(b) verified for every row: target = load(issue + 24 h); baseline = load(issue - 168 h)")
    print("    so baseline time = target time - 192 h (same hour, 8 days earlier)")
    y_test = g["y_test"]
    b168 = feats["load_same_hour_last_week"].to_numpy()[split:]
    b144 = load_at.loc[ts[split:] - 144 * hour].to_numpy()
    print(f"    test MAE, shift(168) baseline (example)={mean_absolute_error(y_test, b168):.4f}")
    print(f"    test MAE, target - 168 h (shift(144))  ={mean_absolute_error(y_test, b144):.4f}")


def check_mase(g: dict) -> None:
    y_test, naive = g["y_test"], g["naive_predictions"]
    naive_mae = mean_absolute_error(y_test, naive)
    y_train = g["y_train"]
    print(
        f"(c) example: 'MASE' = test MAE / test MAE of baseline; baseline test MAE={naive_mae:.4f}"
    )
    for name, pred in g["predictions"].items():
        mae = mean_absolute_error(y_test, pred)
        hk = {m: mae / np.mean(np.abs(y_train[m:] - y_train[:-m])) for m in (24, 168)}
        print(
            f"    {name}: test MAE={mae:.4f} example ratio={mae / naive_mae:.3f} "
            f"MASE(m=24)={hk[24]:.3f} MASE(m=168)={hk[168]:.3f}"
        )


def main() -> None:
    g = run_example()
    out = (HERE / "x14_example10_stdout.txt").read_text().splitlines()
    for line in out:
        if "Temporal Boundary" in line or "Overall Gate Status" in line or "Note: Model" in line:
            print(f"example stdout | {line.strip()}")
    check_scaler(g)
    check_baseline(g)
    check_mase(g)


if __name__ == "__main__":
    main()
