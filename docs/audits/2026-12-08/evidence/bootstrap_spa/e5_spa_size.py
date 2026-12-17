"""E5b: rejection rates at 5% of temporalcv, arch 9.0.0 and the Hansen prototype.

Question
--------
Under the null (no model better than the benchmark), how often does each SPA / Reality Check
p-value fall at or below 0.05, for k in {1, 5, 20} alternatives? And with one better model,
how often does each reject (power)?

Data (DGP in e5_common.py: n = 500, squared loss, AR(1) errors correlated with the benchmark)
-----------------------------------------------------------------------------------------
N1-k: k models all equal to the benchmark (c = 1): the least favourable null, mu = 0.
N2-k: one model equal (c = 1) and k - 1 poor models (c = 1.2): an interior null.
A5:   one better model (c = 0.9) and four equal ones: power.
A20:  one slightly better model (c = 0.95) and 19 poor ones (c = 1.2): power.

Method
------
500 replications per design, B = 999, mean block length 10, a fresh data seed per
replication. Rejection = p <= 0.05. Rates carry the binomial standard error.

What the verdict depends on: size near 0.05 for the consistent and upper p-values at N1, the
lower p-value being liberal, the upper p-value losing power with poor models, and whether
temporalcv's p-values behave like any of Hansen's.

Run: cd <staging> && $PY -I e5_spa_size.py > e5_spa_size.out 2>&1
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import sys  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e5_common import make_errors, run_all  # noqa: E402

N = 500
REPS = 999
BLOCK = 10
MC = 500
SEED = 20261209
DESIGNS = {
    "N1-k1": np.ones(1),
    "N1-k5": np.ones(5),
    "N1-k20": np.ones(20),
    "N2-k5": np.array([1.0] + [1.2] * 4),
    "N2-k20": np.array([1.0] + [1.2] * 19),
    "A5": np.array([0.9] + [1.0] * 4),
    "A20": np.array([0.95] + [1.2] * 19),
}
KEYS = (
    "tcv_main tcv_consistent tcv_lower tcv_rc "
    "arch_lower arch_consistent arch_upper arch_rc "
    "hansen_lower hansen_consistent hansen_upper hansen_rc "
    "protoarch_lower protoarch_consistent protoarch_upper"
).split()


def task(args: tuple[str, int, np.random.SeedSequence]) -> tuple[str, dict]:
    """Simulate one data set of one design and run every implementation on it.

    Example: ``task(("N1-k1", 0, np.random.SeedSequence(1)))``.
    """
    name, rep, seq = args
    rng = np.random.default_rng(seq)
    e0, em = make_errors(DESIGNS[name], N, rng)
    return name, run_all(e0, em, REPS, BLOCK, 10_000 * rep + 1)


def main() -> None:
    """Run all designs and print rejection rates with binomial standard errors.

    Example: ``main()``.
    """
    t0 = time.time()
    seqs = np.random.SeedSequence(SEED).spawn(len(DESIGNS) * MC)
    jobs = [
        (name, r, seqs[i * MC + r])
        for i, name in sorted(enumerate(DESIGNS), key=lambda x: -DESIGNS[x[1]].size)
        for r in range(MC)
    ]
    results: dict[str, list[dict]] = {name: [] for name in DESIGNS}
    with ProcessPoolExecutor(max_workers=64) as pool:
        for name, out in pool.map(task, jobs, chunksize=4):
            results[name].append(out)
    print(f"n={N}, B={REPS}, block={BLOCK}, {MC} replications per design; rate = P(p <= 0.05)")
    print("key".ljust(22) + "".join(f"{d:>16s}" for d in DESIGNS))
    for key in KEYS:
        line = key.ljust(22)
        for name in DESIGNS:
            v = np.array([r[key] for r in results[name]]) <= 0.05
            line += f"{v.mean():8.3f}+-{np.sqrt(v.mean() * (1 - v.mean()) / v.size):.3f}".rjust(16)
        print(line)
    print("\nmean p-value".ljust(22))
    for key in KEYS:
        line = key.ljust(22)
        for name in DESIGNS:
            line += f"{np.mean([r[key] for r in results[name]]):16.3f}"
        print(line)
    print(f"\nelapsed {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
