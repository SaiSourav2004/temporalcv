"""S1: family-wise error of compare_multiple_models when every model is equally good.

Null: k models with independent N(0, 1) errors, n = 100, so no pair truly differs. The code orders
each pair by sample loss and then runs a one-sided DM test ("less") at alpha/m, m = k(k-1)/2
(statistical_tests.py:1990-2003). Choosing the direction from the same data doubles each pair's
rejection probability. The family-wise error rate (FWER) is the share of replications with at least
one significant pair. The repair tested here: two-sided DM p-values with Holm's step-down at 0.05.
"""

import itertools
import warnings

import numpy as np

warnings.simplefilter("ignore")
from temporalcv.statistical_tests import compare_multiple_models, dm_test

REPS, N, ALPHA = 2000, 100, 0.05


def holm_any(pvalues: list[float], alpha: float) -> bool:
    """Return True if Holm's step-down rejects at least one hypothesis: min p <= alpha / m."""
    return min(pvalues) <= alpha / len(pvalues)


rng = np.random.default_rng(20261208)
print(f"n={N}, reps={REPS}, nominal FWER {ALPHA}")
for k in (2, 3, 5):
    cur = rep = 0
    for _ in range(REPS):
        errs = {f"m{j}": rng.standard_normal(N) for j in range(k)}
        cur += bool(compare_multiple_models(errs, alpha=ALPHA).significant_pairs)
        p2 = [dm_test(errs[a], errs[b], alternative="two-sided").pvalue
              for a, b in itertools.combinations(errs, 2)]
        rep += holm_any(p2, ALPHA)
    se = lambda x: np.sqrt(x * (1 - x) / REPS)  # noqa: E731
    fc, fr = cur / REPS, rep / REPS
    print(f"k={k} models ({k * (k - 1) // 2} pairs): current FWER {fc:.3f} +/- {se(fc):.3f} | "
          f"two-sided + Holm {fr:.3f} +/- {se(fr):.3f}")
