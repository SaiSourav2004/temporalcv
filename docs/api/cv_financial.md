# Financial Cross-Validation

Cross-validation with purging and embargo for financial data.

## Overview

Implements CV techniques for financial ML where labels often overlap
(e.g., 5-day forward returns share 4 days of data). Standard CV leaks
information through this overlap.

## Key Concepts

- **Purging**: Remove training samples within `purge_gap` of any test sample
- **Embargo**: A further `ceil(embargo_pct * n_samples)` training samples removed after each
  contiguous block of test samples. The embargo follows the purged rows, so
  `purge_gap + ceil(embargo_pct * n_samples)` rows are excluded after a block and `purge_gap` rows
  before it. The ceiling is exact: `embargo_pct=0.07` with 100 samples embargoes 7 rows
- **Label overlap**: When labels use future data (e.g., forward returns)

**Changed in 2.5.0.** Through 2.4.1 the embargo began at the row after the test block, inside the
purge band, so `max(purge_gap, embargo)` rows were excluded after a block. It was also one row too
large where `embargo_pct * n_samples` overshoots an integer in floating point (`0.07 * 100`).

## Classes

### `PurgedKFold`

K-fold with purging and embargo:

```python
import numpy as np
from temporalcv.cv_financial import PurgedKFold

X = np.zeros((500, 3))  # one row per period, in time order

cv = PurgedKFold(
    n_splits=5,
    purge_gap=5,    # Rows to purge around the test set (5 days of daily data)
    embargo_pct=0.01,  # 1% of the rows embargoed after each test block
)

for train_idx, test_idx in cv.split(X):
    # train_idx has samples purged that overlap with test_idx
    pass
```

`split` works on row positions: it takes `X` (and `y` and `groups`, which it ignores) and has
no `times` argument. `purge_gap` and the embargo count rows, so the rows must be in time
order, and a gap in days is a gap in rows only when each row is one day.

`PurgedKFold(shuffle=True)` is deprecated and will be removed in 3.0.0. Shuffling scatters the test
blocks over the series, so the purge and the embargo no longer separate training rows from the test
rows in time. It has warned since 2.2.0; from 2.5.0 the warning is a `FutureWarning`, which Python
shows wherever the splitter is built (a `DeprecationWarning` was shown only for code run in
`__main__`). Use the default `shuffle=False`, or `PurgedWalkForward`.

### `CombinatorialPurgedCV`

All (n choose k) combinations with purging:

```python
from temporalcv.cv_financial import CombinatorialPurgedCV

cv = CombinatorialPurgedCV(
    n_splits=5,
    purge_gap=5,
)
```

### `PurgedWalkForward`

Walk-forward with purging:

```python
from temporalcv.cv_financial import PurgedWalkForward

cv = PurgedWalkForward(
    n_splits=5,
    purge_gap=5,
    embargo_pct=0.01,
)
```

Without `test_size`, each test window has `(n_samples - train - extra_gap) // n_splits` rows, where
`train` is `train_size` or, for an expanding window, `n_samples // (n_splits + 1)`. Where that
leaves the first fold without room for its training window, `purge_gap` is reserved as well
(since 2.5.0; such a configuration raised before).

## Data Classes

### `PurgedSplit`

```python
@dataclass(frozen=True)
class PurgedSplit:
    train_indices: np.ndarray   # Indices after purging
    test_indices: np.ndarray    # Test indices
    n_purged: int              # Samples removed by purging
    n_embargoed: int           # Samples removed by embargo
```

## Usage Example

```python
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from temporalcv.cv_financial import PurgedKFold

# Daily data: one row per day, in time order
rng = np.random.default_rng(0)
X = rng.normal(size=(500, 3))
y = X @ np.array([0.5, -0.2, 0.1]) + rng.normal(scale=0.5, size=500)

# Label uses 5-day forward returns → purge_gap=5 rows
cv = PurgedKFold(n_splits=5, purge_gap=5, embargo_pct=0.01)

model = Ridge(alpha=1.0)
scores = []
for train_idx, test_idx in cv.split(X, y):
    model.fit(X[train_idx], y[train_idx])
    pred = model.predict(X[test_idx])
    scores.append(mean_absolute_error(y[test_idx], pred))
```

## References

- De Prado (2018). "Advances in Financial Machine Learning." Wiley. Chapter 7.
- Lopez de Prado & Lewis (2019). "Detection of False Investment Strategies."
