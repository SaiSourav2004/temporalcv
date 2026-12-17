"""Does temporalcv reproduce the published M4 Naive2 sMAPE and MASE?

Question: the M4 competition (Makridakis, Spiliotis & Assimakopoulos 2020, IJF 36(1)) publishes
overall and per-frequency sMAPE and MASE for the Naive2 benchmark. Computing those scores from the
official Naive2 submission with temporalcv's compute_smape / compute_mase / compute_naive_error is
a candidate replication target for the scoring metrics.

Data: the official M4 train/test CSVs and submission-Naive2.csv, cached by datasetsforecast at
~/.cache/datasetsforecast/m4/datasets/. No randomness (deterministic).

Method: per series, sMAPE = compute_smape(forecast, test). MASE = compute_mase(forecast, test,
naive_mae), where naive_mae is the in-sample seasonal-naive MAE with the M4 period m (Y=1, Q=4,
M=12, W=1, D=1, H=24). temporalcv's compute_naive_error only offers lag 1, so for m=1 it is used
directly, and for m>1 the scale is computed here by hand (and the lag-1 version is also reported, to
show what a user calling compute_naive_error would get). Scores are averaged over series, as M4 does.

Verdict depends on: whether the averages match the published Naive2 rows to the printed 3 decimals.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from temporalcv import compute_mase, compute_naive_error, compute_smape

ROOT = Path.home() / ".cache/datasetsforecast/m4/datasets"
FREQS = {"Yearly": 1, "Quarterly": 4, "Monthly": 12, "Weekly": 1, "Daily": 1, "Hourly": 24}


def seasonal_naive_mae(train: np.ndarray, m: int) -> float:
    """In-sample MAE of the seasonal naive forecast y[t] = y[t-m]."""
    return float(np.mean(np.abs(train[m:] - train[:-m])))


def load_rows(path: Path) -> dict[str, np.ndarray]:
    """Read an M4 wide CSV into {id: values without trailing NaN}."""
    df = pd.read_csv(path, index_col=0)
    return {sid: row[~np.isnan(row)] for sid, row in zip(df.index, df.to_numpy(dtype=float))}


def main() -> None:
    sub = pd.read_csv(ROOT / "submission-Naive2.csv", index_col=0)
    all_smape: list[float] = []
    all_mase: list[float] = []
    for freq, m in FREQS.items():
        train = load_rows(ROOT / f"{freq}-train.csv")
        test = load_rows(ROOT / f"{freq}-test.csv")
        smapes, mases, mases_lag1 = [], [], []
        for sid, y_test in test.items():
            fc = sub.loc[sid].to_numpy(dtype=float)[: len(y_test)]
            y_train = train[sid]
            smapes.append(compute_smape(fc, y_test))
            scale = compute_naive_error(y_train) if m == 1 else seasonal_naive_mae(y_train, m)
            mases.append(compute_mase(fc, y_test, scale))
            mases_lag1.append(compute_mase(fc, y_test, compute_naive_error(y_train)))
        all_smape += smapes
        all_mase += mases
        print(
            f"{freq:9s} n={len(smapes):6d}  sMAPE={np.mean(smapes):.3f}  MASE(m={m})="
            f"{np.mean(mases):.3f}  MASE(lag-1 compute_naive_error)={np.mean(mases_lag1):.3f}"
        )
    print(f"{'Total':9s} n={len(all_smape):6d}  sMAPE={np.mean(all_smape):.3f}  MASE={np.mean(all_mase):.3f}")


if __name__ == "__main__":
    main()
