"""
#89: the quadratic-spectral (QS) kernel weighs every lag, as R's sandwich does.

Writes the series to a temporary folder, runs qs_reference.R on them, and prints the value of
temporalcv beside R's for each case, with their relative difference. The first line is the
start of the SHA-256 of the hac.py that was imported. Run from this folder, with R's sandwich
installed:

    python qs_reference.py

The series:
- the audit's series x (n = 200, AR(1) with phi = 0.6), from
  ../../2026-12-08/evidence/replication/data/r_parity_in.csv; its r_parity.out gave 2.3943597144
  for QS against R's 2.4051446655;
- eight values whose Omega at bandwidth 1 was checked by hand;
- the alternating series 1, -1, ... of 12 and of 40 values, whose estimate was negative;
- the reference inputs of tests/test_hac.py (n = 120), as residuals of a regression on three
  columns, and two columns of scores.

R's bw is temporalcv's bandwidth + 1, since temporalcv weighs lag j with QS(j / (bandwidth + 1)).
Every R call has prewhite = FALSE and adjust = FALSE. R keeps the weights up to the last one
above 1e-7 in absolute value; the output says how many it kept. temporalcv takes a bandwidth of
n or more as n - 1 (and reports that in HACResult.bandwidth), so only bandwidths below n are
compared.
"""

from __future__ import annotations

import hashlib
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import temporalcv.hac as hac
from temporalcv.hac import long_run_covariance, newey_west_covariance, newey_west_se

HERE = Path(__file__).resolve().parent
AUDIT_CSV = HERE.parent.parent / "2026-12-08" / "evidence" / "replication" / "data" / "r_parity_in.csv"


def reference_inputs() -> tuple[np.ndarray, np.ndarray]:
    """The inputs of tests/test_hac.py, drawn the same way."""
    rng = np.random.default_rng(20260610)
    raw = rng.standard_normal(120)
    e = raw.copy()
    for t in range(1, 120):
        e[t] = 0.6 * e[t - 1] + raw[t]
    x = rng.standard_normal((120, 3))
    x[:, 0] = 1.0
    return e, x


def series() -> dict[str, np.ndarray]:
    return {
        "audit": pd.read_csv(AUDIT_CSV)["x"].dropna().to_numpy(),
        "hand": np.array([1.0, -2.0, 3.0, 0.5, -1.0, 2.0, -0.3, 0.7]),
        "alternating12": np.array([(-1.0) ** t for t in range(12)]),
        "alternating40": np.array([(-1.0) ** t for t in range(40)]),
    }


def run_r(data: dict[str, np.ndarray], e: np.ndarray, x: np.ndarray) -> dict[str, str]:
    with tempfile.TemporaryDirectory() as folder:
        frame = pd.DataFrame({"e": e, "x1": x[:, 0], "x2": x[:, 1], "x3": x[:, 2]})
        frame.to_csv(Path(folder) / "reference.csv", index=False, float_format="%.17g")
        for name, values in data.items():
            pd.DataFrame({"x": values}).to_csv(
                Path(folder) / f"{name}.csv", index=False, float_format="%.17g"
            )
        result = subprocess.run(
            ["Rscript", str(HERE / "qs_reference.R"), folder],
            capture_output=True,
            text=True,
            check=True,
        )
    pairs = (line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    return dict(pairs)


def line(label: str, ours: float, theirs: float) -> str:
    relative = abs(ours - theirs) / abs(theirs)
    return f"{label:<58} temporalcv {ours: .12f}  R {theirs: .12f}  rel {relative:.1e}"


def main() -> None:
    digest = hashlib.sha256(Path(hac.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the hac.py that was imported: {digest}")
    data = series()
    e, x = reference_inputs()
    ref = run_r(data, e, x)
    print(f"R sandwich {ref['sandwich_version']}")

    print("\nOmega of one series: long_run_covariance against lrvar() * n")
    for name, values in data.items():
        kept = int(float(ref[f"weights_kept_{name}_bw1"]))
        print(f"{name}: n = {values.size}; at bandwidth 1 R kept {kept} weights")
        for kernel in ("quadratic_spectral", "bartlett", "parzen"):
            for b in (b for b in (1, 3, 4, 8) if b < values.size):
                ours = float(long_run_covariance(values, bandwidth=b, kernel=kernel)[0, 0])
                theirs = float(ref[f"omega_{name}_{kernel}_{b}"])
                print(line(f"  {kernel}, bandwidth {b}", ours, theirs))

    print("\nReference inputs of tests/test_hac.py (n = 120), QS")
    for b in (3, 4, 8):
        kept = int(float(ref[f"weights_kept_reference_{b}"]))
        print(f"bandwidth {b}: R kept {kept} weights")
        se = newey_west_se(e, bandwidth=b, kernel="quadratic_spectral").se
        print(line("  newey_west_se(e).se", se, float(ref[f"se_reference_{b}"])))
        cov = newey_west_covariance(e, x, bandwidth=b, kernel="quadratic_spectral").covariance
        assert cov is not None
        for i in range(3):
            for j in range(i, 3):
                theirs = float(ref[f"sandwich_reference_{b}_{i}{j}"])
                print(line(f"  newey_west_covariance(e, X)[{i}, {j}]", float(cov[i, j]), theirs))
        scores = np.column_stack([e, e * x[:, 1]])
        omega = long_run_covariance(scores, bandwidth=b, kernel="quadratic_spectral")
        for i in range(2):
            for j in range(i, 2):
                theirs = float(ref[f"omega2_reference_{b}_{i}{j}"])
                print(line(f"  long_run_covariance(two columns)[{i}, {j}]", float(omega[i, j]), theirs))


if __name__ == "__main__":
    main()
