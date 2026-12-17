"""E15 / reference: what does scikit-learn's TimeSeriesSplit do with the same requests?

Question. scikit-learn's `TimeSeriesSplit(n_splits, max_train_size, test_size, gap)` is the
reference for a forward-only splitter with a bounded window. Its docstring says max_train_size is
the "Maximum size for a single training set" and gap the "Number of samples to exclude from the
end of each train set before the test set"; split() raises ValueError when
n_samples - gap - test_size * n_splits <= 0. On the WalkForwardCV(window_type="sliding") grid of
e15_walkforward.py, we compare the folds of
    WalkForwardCV(n_splits, horizon, "sliding", window_size=W, extra_gap, test_size)
    TimeSeriesSplit(n_splits, max_train_size=W, test_size=test_size, gap=horizon + extra_gap)
and print TimeSeriesCrossValidator(expanding=False) beside TimeSeriesSplit for the configuration
of temporalcv#62.
Data. No randomness.
Verdict depends on: whether sklearn ever yields fewer folds than requested, and how the two
libraries differ where WalkForwardCV drops folds.
"""

from __future__ import annotations

import itertools
from collections import Counter

import numpy as np
import sklearn
import temporalcv
from sklearn.model_selection import TimeSeriesSplit
from temporalcv import TimeSeriesCrossValidator, WalkForwardCV

NS = (2, 3, 5, 8, 10, 13, 20, 30, 50, 60, 100, 120, 200, 500)
KS = (2, 3, 5, 10)
HORIZONS = (None, 1, 3)
EXTRA = (0, 2, 10)
TEST_SIZES = (1, 5, 20)
WINDOW = (10, 50, 80)


def folds_or_error(cv, n: int) -> list | None:
    """Folds as (start, end, length, test_start, test_end) tuples, or None on ValueError."""
    try:
        return [
            (int(tr[0]), int(tr[-1]), len(tr), int(te[0]), int(te[-1]))
            for tr, te in cv.split(np.zeros((n, 1)))
        ]
    except ValueError:
        return None


def main() -> None:
    """Compare the two splitters on the sliding grid and print the #62 configuration."""
    print("temporalcv", temporalcv.__version__, "| scikit-learn", sklearn.__version__)
    outcome: Counter = Counter()
    sk_faults: Counter = Counter()
    examples: dict[str, str] = {}
    for n, k, h, eg, ts, w in itertools.product(NS, KS, HORIZONS, EXTRA, TEST_SIZES, WINDOW):
        gap = (h or 0) + eg
        wf = folds_or_error(WalkForwardCV(k, h, "sliding", w, eg, ts), n)
        sk = folds_or_error(TimeSeriesSplit(k, max_train_size=w, test_size=ts, gap=gap), n)
        if sk is not None:
            sk_faults["sklearn configs yielding folds"] += 1
            sk_faults["sklearn fold count != n_splits"] += len(sk) != k
            sk_faults["sklearn train length > max_train_size"] += any(f[2] > w for f in sk)
            sk_faults["sklearn train length < max_train_size (early folds)"] += any(
                f[2] < w for f in sk
            )
            sk_faults["sklearn separation != gap"] += any(f[3] - f[1] - 1 != gap for f in sk)
            sk_faults["sklearn test size != test_size"] += any(f[4] - f[3] + 1 != ts for f in sk)
        if wf is None and sk is None:
            key = "both raise"
        elif wf is None:
            key = "WalkForwardCV raises, sklearn yields"
        elif sk is None:
            key = f"sklearn raises, WalkForwardCV yields {'all' if len(wf) == k else 'fewer'} folds"
        elif wf == sk:
            key = "identical folds"
        elif len(wf) < k:
            key = "WalkForwardCV drops folds; sklearn yields n_splits with shorter early windows"
        else:
            key = "both yield n_splits folds but differ"
        outcome[key] += 1
        examples.setdefault(key, f"n={n} k={k} horizon={h} extra_gap={eg} test_size={ts} W={w}")
    total = sum(outcome.values())
    print(f"sliding grid: {total} configurations")
    for key, cnt in outcome.most_common():
        print(f"  {key}: {cnt}   e.g. {examples[key]}")
    for key, cnt in sk_faults.items():
        print(f"  {key}: {cnt}")
    n = 100
    print("n=100, n_splits=10, window 50, test_size=10, gap 0:")
    print("  WalkForwardCV :", folds_or_error(WalkForwardCV(10, None, "sliding", 50, 0, 10), n))
    print(
        "  TimeSeriesSplit:",
        folds_or_error(TimeSeriesSplit(10, max_train_size=50, test_size=10), n),
    )
    n = 120
    print("n=120, n_splits=5, min_train_size / max_train_size = 30 (temporalcv#62 configuration):")
    for exp in (True, False):
        tscv = TimeSeriesCrossValidator(n_splits=5, min_train_size=30, expanding=exp)
        print(f"  TimeSeriesCrossValidator(expanding={exp}):", folds_or_error(tscv, n))
    print(
        "  TimeSeriesSplit(5, max_train_size=30):",
        folds_or_error(TimeSeriesSplit(5, max_train_size=30), n),
    )


if __name__ == "__main__":
    main()
