"""E5a: temporalcv vs arch 9.0.0 vs a Hansen (2005) prototype on shared loss matrices.

Question
--------
On the same forecast errors, how far are temporalcv's `spa_test` / `reality_check_test`
(statistical_tests.py:3217 and :3059, commit 55b87d9) from arch 9.0.0's `SPA` /
`RealityCheck` and from a prototype that implements Hansen's equations (spa_hansen.py)?
Does arch give the same answers as the prototype?

Data (DGP in e5_common.py, n = 500, squared loss, one fixed data seed per dataset)
------------------------------------------------------------------------------
D1 "all equal": 10 models with c_k = 1 (every model equal to the benchmark).
D2 "one better": c = (0.9, 1, 1, 1, 1).
D3 "many poor + one slightly better": c = 0.95 for one model and 1.2 for 40 models.

Method
------
Each implementation is run with B = 10,000 bootstrap draws and mean block length 10 on
S = 20 bootstrap seeds; the table reports the mean p-value over seeds +- its standard error
(sd / sqrt(S)). Because the implementations draw different bootstrap indices, differences are
judged against this Monte Carlo error. Also checks that temporalcv's statistic is sqrt(n)
times Hansen's studentized statistic computed with temporalcv's own variance.

What the verdict depends on: whether arch and the prototype agree within Monte Carlo error,
and how far temporalcv's three p-values and RC p-value are from both.

Run: cd <staging> && $PY -I e5_spa_compare.py > e5_spa_compare.out 2>&1
"""

from __future__ import annotations

import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e5_common import make_errors, run_all  # noqa: E402

from temporalcv.statistical_tests import compute_hac_variance, spa_test  # noqa: E402

N = 500
REPS = 10_000
BLOCK = 10
SEEDS = 20
DATA_SEED = 20261208
DATASETS = {
    "D1 all equal (10 models)": np.ones(10),
    "D2 one better (5 models)": np.array([0.9, 1.0, 1.0, 1.0, 1.0]),
    "D3 40 poor + 1 slightly better": np.array([0.95] + [1.2] * 40),
}
KEYS = (
    "tcv_main tcv_consistent tcv_lower tcv_rc "
    "arch_lower arch_consistent arch_upper arch_rc "
    "hansen_lower hansen_consistent hansen_upper hansen_rc "
    "protoarch_lower protoarch_consistent protoarch_upper"
).split()


def dataset(name: str) -> tuple[np.ndarray, np.ndarray]:
    """Return the fixed errors of one dataset.

    Example: ``dataset("D2 one better (5 models)")[1].shape`` is (500, 5).
    """
    offset = list(DATASETS).index(name)
    return make_errors(DATASETS[name], N, np.random.default_rng(DATA_SEED + offset))


def task(args: tuple[str, int]) -> tuple[str, dict]:
    """Run all implementations on one dataset with one bootstrap seed.

    Example: ``task(("D2 one better (5 models)", 0))``.
    """
    name, s = args
    e0, em = dataset(name)
    return name, run_all(e0, em, REPS, BLOCK, 1000 * s + 1)


def describe(name: str) -> None:
    """Print each model's mean loss differential and Hansen t statistic, and the sqrt(n) check.

    Example: ``describe("D2 one better (5 models)")``.
    """
    from spa_hansen import long_run_var, sb_kappa

    e0, em = dataset(name)
    d = e0[:, None] ** 2 - em**2
    t = np.sqrt(N) * d.mean(0) / np.sqrt(long_run_var(d, sb_kappa(N, BLOCK)))
    order = np.argsort(-t)[:3]
    print(f"  top t = sqrt(n) dbar / omega: {np.round(t[order], 3)} (models {order.tolist()})")
    print(f"  dbar range [{d.mean(0).min():.3f}, {d.mean(0).max():.3f}]; max t {t.max():.3f}")
    models = {f"m{k}": em[:, k] for k in range(em.shape[1])}
    r = spa_test(e0, models, n_bootstrap=10, block_size=BLOCK, random_state=0)
    k = int(np.argmax([r.individual_statistics[f"m{j}"] for j in range(em.shape[1])]))
    hansen_with_tcv_var = d[:, k].mean() / np.sqrt(N * compute_hac_variance(d[:, k]))
    hansen_with_tcv_var *= np.sqrt(N)
    ratio = r.individual_statistics[f"m{k}"] / hansen_with_tcv_var
    print(
        f"  temporalcv statistic {r.statistic:.3f}; Hansen form with temporalcv's variance "
        f"{hansen_with_tcv_var:.3f}; ratio {ratio:.4f} vs sqrt(n) = {np.sqrt(N):.4f}"
    )


def main() -> None:
    """Run every dataset on every seed and print mean p-values with Monte Carlo errors.

    Example: ``main()``.
    """
    t0 = time.time()
    jobs = [(name, s) for name in reversed(list(DATASETS)) for s in range(SEEDS)]
    results: dict[str, list[dict]] = {name: [] for name in DATASETS}
    with ProcessPoolExecutor(max_workers=48) as pool:
        for name, out in pool.map(task, jobs):
            results[name].append(out)
    for name in DATASETS:
        print(f"\n=== {name}: n={N}, B={REPS}, block={BLOCK}, {SEEDS} bootstrap seeds ===")
        describe(name)
        rows = results[name]
        print(f"  {'p-value':24s}{'mean':>9s}{'+-se':>9s}{'min':>8s}{'max':>8s}")
        means = {}
        for key in KEYS:
            v = np.array([r[key] for r in rows])
            means[key] = (v.mean(), v.std(ddof=1) / np.sqrt(v.size))
            print(f"  {key:24s}{v.mean():9.4f}{means[key][1]:9.4f}{v.min():8.4f}{v.max():8.4f}")
        print("  differences (mean +- combined se):")
        pairs = [
            ("protoarch_lower", "arch_lower"),
            ("protoarch_consistent", "arch_consistent"),
            ("protoarch_upper", "arch_upper"),
            ("hansen_rc", "arch_rc"),
            ("hansen_lower", "arch_lower"),
            ("hansen_consistent", "arch_consistent"),
            ("hansen_upper", "arch_upper"),
            ("tcv_main", "hansen_consistent"),
            ("tcv_consistent", "hansen_upper"),
            ("tcv_lower", "hansen_lower"),
            ("tcv_rc", "hansen_rc"),
        ]
        for a, b in pairs:
            diff = means[a][0] - means[b][0]
            se = np.hypot(means[a][1], means[b][1])
            print(f"    {a:22s} - {b:18s} = {diff:+.4f} +- {se:.4f}")
    print(f"\nelapsed {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
