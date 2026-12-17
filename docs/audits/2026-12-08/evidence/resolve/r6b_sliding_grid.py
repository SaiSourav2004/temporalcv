"""Does any configuration of TimeSeriesCrossValidator(expanding=False) slide?

A sliding window keeps the training length fixed and moves its start forward. This prints the
configuration that tests/test_cv_splitters_ported.py:312 uses to show that the modes differ, then
checks every configuration of a grid for a start that moves between folds.
"""
import itertools
import warnings

import numpy as np

warnings.simplefilter("ignore")
import temporalcv
from temporalcv import TimeSeriesCrossValidator as T

print("temporalcv", temporalcv.__version__)
X = np.arange(300).reshape(-1, 1)
for exp in (True, False):
    cv = T(n_splits=5, test_size=20, min_train_size=10, expanding=exp)
    rows = [(int(tr[0]), int(tr[-1]), len(tr)) for tr, _ in cv.split(X)]
    print(f"n=300 n_splits=5 test_size=20 min_train_size=10 expanding={exp}: (start, end, length) =", rows)

moving = 0
tried = 0
for n, k, gap, purge, ts, mts in itertools.product(
    (60, 100, 120, 125, 300, 1000), (2, 3, 5, 10), (0, 2, 10), (0, 3), (None, 5, 20), (None, 5, 10, 30, 60)
):
    try:
        folds = list(T(n_splits=k, gap=gap, purge_length=purge, test_size=ts, min_train_size=mts, expanding=False).split(np.zeros((n, 1))))
    except ValueError:
        continue
    tried += 1
    starts = {int(tr[0]) for tr, _ in folds}
    if len(starts) > 1:
        moving += 1
        print("start moves:", dict(n=n, k=k, gap=gap, purge=purge, ts=ts, mts=mts), [int(tr[0]) for tr, _ in folds])
print(f"valid configurations tried: {tried}; configurations whose training start moves: {moving}")

# min_train_size is not enforced on early folds: fold 0 below has fewer rows than requested.
cv = T(n_splits=5, min_train_size=30, expanding=False)
print("n=120 n_splits=5 min_train_size=30: training lengths =", [len(tr) for tr, _ in cv.split(np.zeros((120, 1)))])
