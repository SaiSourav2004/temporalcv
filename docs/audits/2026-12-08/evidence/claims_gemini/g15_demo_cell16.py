"""G15: is notebooks/demo.ipynb cell 16 off by one?

Question: Gemini (08) says cell 16 of the Colab demo calls
`gate_temporal_boundary(train_end_idx=350, test_start_idx=362, horizon=12)`, which gives
actual_gap = 11 < 12 and so HALTs on the "clean" multi-gate demo; 363 would be needed.

Method: execute the notebook's code cells 0-16 in order (matplotlib on the Agg backend, plt.show
a no-op; the notebook is stored unexecuted), then print each gate's status in cell 16's report.
Also: the gate with test_start_idx=363; what WalkForwardCV(horizon=12) itself produces and
whether the gate accepts it; and the gate docstring's stated rule.

The verdict depends on: the temporal_boundary gate status in cell 16.
"""

from __future__ import annotations

import os
from pathlib import Path

import contextlib
import inspect
import io
import json

import matplotlib

matplotlib.use("Agg")

NB = str(Path(os.environ.get("TEMPORALCV_REPO", Path(__file__).resolve().parents[5])) / "notebooks/demo.ipynb")


def main() -> None:
    cells = json.load(open(NB, encoding="utf-8"))["cells"]
    ns: dict[str, object] = {"__name__": "__demo__"}
    for i, c in enumerate(cells[:17]):
        if c["cell_type"] != "code":
            continue
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile("".join(c["source"]), f"demo.ipynb[cell {i}]", "exec"), ns)
    report = ns["report"]
    print("=== G15: demo.ipynb cell 16, executed after cells 0-15 ===")
    print(f"  report.status = {report.status}")
    for g in report.gates:
        print(f"  gate {g.name:22s} status={g.status.name:5s} message={g.message!r}")
    from temporalcv.cv import WalkForwardCV
    from temporalcv.gates import gate_temporal_boundary

    r = gate_temporal_boundary(train_end_idx=350, test_start_idx=363, horizon=12, extra_gap=0)
    print(f"  same call with test_start_idx=363: {r.status.name} ({r.message})")
    X = ns["X"]
    cv = WalkForwardCV(n_splits=3, horizon=12, test_size=12)
    for info in cv.get_split_info(X):
        g = gate_temporal_boundary(info.train_end, info.test_start, horizon=12)
        print(f"  WalkForwardCV(horizon=12) split {info.split_idx}: train_end={info.train_end}"
              f" test_start={info.test_start} gap={info.gap} -> gate {g.status.name}")
    doc = inspect.getdoc(gate_temporal_boundary) or ""
    print("  gate docstring rule: "
          + next(line.strip() for line in doc.splitlines() if line.strip().startswith("Required")))
    print("  gate code rule: actual_gap = test_start_idx - train_end_idx - 1 >= horizon + extra_gap")


if __name__ == "__main__":
    main()
