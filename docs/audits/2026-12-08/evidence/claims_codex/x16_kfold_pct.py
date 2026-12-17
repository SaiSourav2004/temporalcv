"""X16 (Codex DOC-04): which denominator does the README's "47.8% fake improvement" use?

Question: Codex 05-documentation-and-examples.md:80 says example 20 printed shuffled-KFold MAE
0.5854 and walk-forward MAE 0.8653, and that "47.8%" divides the difference by the KFold MAE;
"32.3% below the walk-forward estimate" is the fairer phrasing. README.md:160 quotes 47.8%.

Method: (1) print the README line and the example lines that compute the figure (:245-248, :404);
(2) run examples/20_failure_kfold.py unchanged with runpy (seeded; Agg backend; stdout saved to
x16_example20_stdout.txt) and recompute both ratios from its kfold_scores and wfcv_scores;
(3) independent recomputation of both MAEs with explicit fit/predict loops on the example's X, y,
using fresh RandomForestRegressor(n_estimators=50, max_depth=5, random_state=42) per fold.

Verdict depends on: whether 47.8% = (WF - KF) / KF and 32.3% = (WF - KF) / WF.
"""

from __future__ import annotations

import os
import contextlib
import runpy
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import KFold

from temporalcv import WalkForwardCV

REPO = Path(os.environ.get("TEMPORALCV_REPO", Path(__file__).resolve().parents[5]))
EXAMPLE = REPO / "examples/20_failure_kfold.py"
HERE = Path(__file__).resolve().parent


def loop_mae(X: np.ndarray, y: np.ndarray, splitter) -> float:
    maes = []
    for tr, te in splitter.split(X):
        m = RandomForestRegressor(n_estimators=50, max_depth=5, random_state=42).fit(X[tr], y[tr])
        maes.append(np.mean(np.abs(y[te] - m.predict(X[te]))))
    return float(np.mean(maes))


def main() -> None:
    readme = (REPO / "README.md").read_text().splitlines()
    print(f"README.md:160: {readme[159].strip()}")
    src = EXAMPLE.read_text().splitlines()
    for n in (245, 248, 404):
        print(f"examples/20_failure_kfold.py:{n}: {src[n - 1].strip()}")

    with open(HERE / "x16_example20_stdout.txt", "w") as fh, contextlib.redirect_stdout(fh):
        g = runpy.run_path(str(EXAMPLE), run_name="__main__")
    kf, wf = float(-g["kfold_scores"].mean()), float(-g["wfcv_scores"].mean())
    print(f"example run: KFold MAE={kf:.4f} walk-forward MAE={wf:.4f}")
    print(f"  example's own degradation variable={g['degradation']:.2f}%")
    print(f"  (WF - KF) / KF = {100 * (wf - kf) / kf:.1f}%  (walk-forward MAE is this much higher)")
    print(f"  (WF - KF) / WF = {100 * (wf - kf) / wf:.1f}%  (KFold MAE is this much lower)")

    X, y = g["X"], g["y"]
    kf2 = loop_mae(X, y, KFold(n_splits=5, shuffle=True, random_state=42))
    wfcv = WalkForwardCV(
        window_type="expanding", window_size=200, horizon=1, test_size=50, n_splits=5
    )
    wf2 = loop_mae(X, y, wfcv)
    print(f"independent loops: KFold MAE={kf2:.4f} walk-forward MAE={wf2:.4f}")
    print(
        f"  (WF - KF) / KF = {100 * (wf2 - kf2) / kf2:.1f}%; (WF - KF) / WF = {100 * (wf2 - kf2) / wf2:.1f}%"
    )

    tut = (REPO / "docs/tutorials/failure_cases.md").read_text().splitlines()
    for n in (220, 221, 223):
        print(f"docs/tutorials/failure_cases.md:{n}: {tut[n - 1].strip()}")
    kf3, wf3 = 0.52, 0.77  # the two MAEs quoted on lines 220-221
    print(
        f"  tutorial's MAEs: (WF - KF) / KF = {100 * (wf3 - kf3) / kf3:.1f}%; (WF - KF) / WF = {100 * (wf3 - kf3) / wf3:.1f}%"
    )


if __name__ == "__main__":
    main()
