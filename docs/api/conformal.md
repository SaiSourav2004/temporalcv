# API Reference: Conformal Prediction

Distribution-free prediction intervals with coverage guarantees.

**⚠️ Time Series Caveat**: Conformal prediction provides *exact* coverage guarantees only under exchangeability (i.i.d. data). For time series, coverage is *approximate* because temporal dependence violates exchangeability. Use `AdaptiveConformalPredictor` for distribution shift, and expect coverage to be within ±5% of nominal for well-behaved series.

---

## When to Use

```{mermaid}
graph TD
    A[Need prediction intervals?] --> B{Data stationarity?}

    B -->|Stationary| C[SplitConformalPredictor]
    B -->|Non-stationary/drift| D[AdaptiveConformalPredictor]
    B -->|Unknown| E[Start with Adaptive]

    C --> F{Coverage sufficient?}
    D --> F

    F -->|Yes| G[Deploy]
    F -->|No, undercoverage| H[Increase alpha or use Adaptive]
    F -->|Regime-dependent| I[Check per-regime coverage]
```

### Method Comparison

| Method | Best For | Tradeoff |
|--------|----------|----------|
| `SplitConformalPredictor` | Stationary data | Tighter intervals, coverage guarantee |
| `AdaptiveConformalPredictor` | Regime shifts, drift | Adapts to changes, no finite-sample guarantee |
| `BootstrapUncertainty` | Skewed or biased errors | Same guarantee as split conformal; finite bounds need `2 / alpha - 1` residuals |

### Common Mistakes

- **Using Split conformal during regime changes**
  - Fixed quantile fails when volatility spikes
  - Example 15 shows Adaptive maintaining coverage during crashes

- **Evaluating coverage on calibration set**
  - Coverage must be evaluated on holdout only
  - `walk_forward_conformal()` handles this correctly

- **Ignoring `undercoverage_warning`**
  - Check `CoverageDiagnostics.undercoverage_warning`
  - Persistent undercoverage indicates distribution shift

**See Also**: [Uncertainty Tutorial](../tutorials/uncertainty.md), [Example 05](../tutorials/examples_index.md#05-conformal-prediction), [Example 15](../tutorials/examples_index.md#15-crypto-volatility)

---

## Data Classes

### `PredictionInterval`

Container for prediction intervals.

```python
@dataclass
class PredictionInterval:
    point: np.ndarray       # Point predictions
    lower: np.ndarray       # Lower bounds
    upper: np.ndarray       # Upper bounds
    confidence: float       # Nominal confidence (1 - alpha)
    method: str             # Method used
```

**Properties**:

| Property | Type | Description |
|----------|------|-------------|
| `width` | `np.ndarray` | Interval width at each point |
| `mean_width` | `float` | Mean interval width |

**Methods**:

- `coverage(actuals) -> float`: Empirical coverage
- `to_dict() -> dict`: Convert to dictionary

---

## Classes

### `SplitConformalPredictor`

Split Conformal Prediction for regression.

```python
class SplitConformalPredictor:
    def __init__(self, alpha: float = 0.05)
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `alpha` | `float` | `0.05` | Miscoverage rate (0.05 = 95% intervals) |

**Attributes**:
- `quantile_`: Calibrated cutoff (after `calibrate()`): the k-th smallest absolute
  calibration residual, with k = ⌈(n+1)(1−α)⌉; `inf` when k > n

**Warning**: Assumes exchangeability. For time series, consider `AdaptiveConformalPredictor`.

**Cutoff rank**: with residuals 1, 2, ..., n the cutoff is 18 at n = 19, α = 0.1;
90 at n = 99, α = 0.1; and 38 at n = 39, α = 0.05. Under exchangeability the
coverage is at least 1 − α, and at most 1 − α + 1/(n+1) when ties have probability
zero (Lei et al. 2018).

**Unbounded intervals**: when ⌈(n+1)(1−α)⌉ exceeds n, which happens for
n < (1−α)/α (n < 19 at α = 0.05), no finite cutoff gives the guarantee.
`calibrate()` then warns, `quantile_` is `inf`, and `predict_interval()` returns
(−inf, inf) for every point. Use more calibration data or a larger α.

**Changed in 2.5.0**: the cutoff was one rank higher (19, 91 and 39 in the three
cases above), and the largest residual when the rank exceeded n, which covers
n/(n+1), for example 90.9% at n = 10 for a 95% target. `AdaptiveConformalPredictor`
and `BellmanConformalPredictor` still start from the old cutoff.

#### Methods

##### `calibrate(predictions, actuals)`

Calibrate on held-out data.

```python
def calibrate(
    self,
    predictions: np.ndarray,
    actuals: np.ndarray,
) -> SplitConformalPredictor
```

**Requires**: At least 10 calibration samples

**Warns**: `UserWarning` when the intervals are unbounded (see above)

**Returns**: self (for chaining)

##### `predict_interval(predictions)`

Construct prediction intervals.

```python
def predict_interval(
    self,
    predictions: np.ndarray,
) -> PredictionInterval
```

**Returns**: `PredictionInterval` with coverage guarantee

**Example**:

```python
from temporalcv import SplitConformalPredictor

conformal = SplitConformalPredictor(alpha=0.10)  # 90% intervals
conformal.calibrate(cal_preds, cal_actuals)

intervals = conformal.predict_interval(test_preds)
print(f"Coverage: {intervals.coverage(test_actuals):.1%}")
print(f"Mean width: {intervals.mean_width:.4f}")
```

---

### `AdaptiveConformalPredictor`

Adaptive Conformal Inference for time series with distribution shift.

```python
class AdaptiveConformalPredictor:
    def __init__(
        self,
        alpha: float = 0.05,
        gamma: float = 0.1,
    )
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `alpha` | `float` | `0.05` | Target miscoverage rate |
| `gamma` | `float` | `0.1` | Adaptation rate (higher = faster) |

**Attributes**:
- `quantile_history`: List of adaptive quantiles
- `current_quantile`: Current quantile

#### Methods

##### `initialize(initial_predictions, initial_actuals)`

Initialize with calibration data.

##### `update(prediction, actual)`

Update quantile based on coverage feedback.

```python
def update(self, prediction: float, actual: float) -> float
```

**Returns**: Updated quantile

##### `predict_interval(prediction)`

Construct interval for single prediction.

```python
def predict_interval(self, prediction: float) -> Tuple[float, float]
```

**Returns**: `(lower, upper)` tuple

**Example**:

```python
from temporalcv import AdaptiveConformalPredictor

adaptive = AdaptiveConformalPredictor(alpha=0.10, gamma=0.05)
adaptive.initialize(cal_preds, cal_actuals)

for pred, actual in zip(test_preds, test_actuals):
    lower, upper = adaptive.predict_interval(pred)
    adaptive.update(pred, actual)
    print(f"Interval: [{lower:.3f}, {upper:.3f}]")
```

---

### `BootstrapUncertainty`

Prediction intervals from the ranks of signed calibration residuals.

```python
class BootstrapUncertainty:
    def __init__(
        self,
        n_bootstrap: int | None = ...,  # deprecated, without effect
        alpha: float = 0.05,
        random_state: int | None = ...,  # deprecated, without effect
    )
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `n_bootstrap` | `int \| None` | not given | Deprecated in 2.6.0, no effect on the bounds; any value passed, `None` included, issues a `FutureWarning`, and a value below 1 raises `ValueError` as in 2.5.0. Removed in 3.0.0 |
| `alpha` | `float` | `0.05` | Miscoverage rate |
| `random_state` | `int \| None` | not given | Deprecated in 2.6.0, no effect; any value passed, `None` included, issues a `FutureWarning`. Removed in 3.0.0 |

With `n` calibration residuals `actual - prediction` sorted, the bounds are the
prediction plus the residuals of ranks `a = (n + 1 - k) // 2` and `b = a + k`,
where `k = ceil((n + 1)(1 - alpha))` is the rank `SplitConformalPredictor` uses.
A new exchangeable residual lies between them, bounds included, with probability at
least `k / (n + 1)`, which is at least `1 - alpha`, and exactly `k / (n + 1)` when
residuals cannot tie. With 100 residuals and `alpha=0.05`, the bounds are the 2nd
and 98th smallest residuals, and cover 96 / 101 = 95.05%. When `n + 1 - k` is odd,
the upper tail leaves out one rank more: here one residual lies below the lower
bound and two above the upper. The bounds of
`SplitConformalPredictor` lie at the same distance on both sides of the prediction;
these follow skewed or biased residuals.

| Residuals `n` | Lower bound | Upper bound |
|---------------|-------------|-------------|
| `2 / alpha - 1` or more (39 at `alpha=0.05`) | prediction + residual `a` | prediction + residual `b` |
| From `1 / alpha - 1` to below `2 / alpha - 1` (19 to 38), where `k = n` | `-inf` | prediction + the largest residual |
| Below `1 / alpha - 1` (18 or fewer), where `k = n + 1` | `-inf` | `inf` |

`fit` issues a `UserWarning` when a bound is infinite. It raises `TypeError` for complex numbers,
durations and dates, and `ValueError` for arrays that are not one-dimensional or
differ in length, for no residuals, for a NaN or infinite value, and for residuals
that overflow. `predict_interval` checks its predictions the same way.

**Changed in 2.6.0** ([#129](https://github.com/brandon-behring/temporalcv/issues/129)):
the bounds were the `alpha / 2` and `1 - alpha / 2` percentiles of `n_bootstrap`
residuals drawn with replacement for each prediction. Percentiles carry no
finite-sample correction: with 100 calibration residuals, 100 test points, i.i.d.
N(0, 1) errors and a 95% target, they covered 94.14% over 2,000 replications at the
default of 10,000 draws (92.45% at 100 draws, the default before 2.5.0), where the
ranks cover 96 / 101 = 95.05% (95.13% in the same simulation). The intervals no longer depend
on a seed, and a call no longer takes time in proportion to `n_bootstrap`.
`PredictionInterval.method` is still `"bootstrap"`.

#### Methods

##### `fit(predictions, actuals)`

Store the calibration residuals `actuals - predictions`.

##### `predict_interval(predictions)`

Add the residuals of ranks `a` and `b` to each prediction. The predictions must be
one-dimensional and finite: a column of predictions would broadcast against the
actuals in `PredictionInterval.coverage`.

---

## Functions

### `evaluate_interval_quality`

Evaluate prediction interval quality.

```python
def evaluate_interval_quality(
    intervals: PredictionInterval,
    actuals: np.ndarray,
) -> dict[str, object]
```

**Returns** dict with:

| Key | Description |
|-----|-------------|
| `coverage` | Empirical coverage |
| `target_coverage` | Nominal coverage (1 - α) |
| `coverage_gap` | coverage - target |
| `mean_width` | Average interval width |
| `interval_score` | Proper scoring rule (lower = better) |
| `conditional_gap` | Coverage difference by prediction magnitude |

**Interval Score**:
```
IS = width + (2/α) × (lower - y) × I(y < lower) + (2/α) × (y - upper) × I(y > upper)
```

---

### `walk_forward_conformal`

Apply conformal prediction to walk-forward results.

```python
def walk_forward_conformal(
    predictions: np.ndarray,
    actuals: np.ndarray,
    calibration_fraction: float = 0.3,
    alpha: float = 0.05,
) -> Tuple[PredictionInterval, dict[str, object]]
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `predictions` | `np.ndarray` | required | Walk-forward predictions |
| `actuals` | `np.ndarray` | required | Corresponding actuals |
| `calibration_fraction` | `float` | `0.3` | Fraction for calibration |
| `alpha` | `float` | `0.05` | Miscoverage rate |

**Returns**: `(intervals, quality_metrics)`

**CRITICAL**: Coverage computed ONLY on post-calibration holdout.

**Example**:

```python
from temporalcv import walk_forward_conformal

intervals, quality = walk_forward_conformal(
    predictions=all_preds,
    actuals=all_actuals,
    calibration_fraction=0.3,
    alpha=0.10
)

print(f"Calibration samples: {quality['calibration_size']}")
print(f"Holdout coverage: {quality['coverage']:.1%}")
print(f"Interval score: {quality['interval_score']:.4f}")
```

---

## Method Comparison

| Method | Pros | Cons |
|--------|------|------|
| Split Conformal | Coverage guarantee, simple | Needs separate calibration set |
| Adaptive Conformal | Handles drift | No finite-sample guarantee |
| Bootstrap (signed ranks) | Coverage guarantee, asymmetric bounds | Needs `2 / alpha - 1` residuals for finite bounds |

---

## Coverage Diagnostics

### `CoverageDiagnostics`

Detailed coverage diagnostics for conformal prediction intervals.

```python
@dataclass
class CoverageDiagnostics:
    overall_coverage: float           # Empirical coverage
    target_coverage: float            # Nominal coverage (1 - α)
    coverage_gap: float               # target - empirical
    undercoverage_warning: bool       # True if gap > threshold
    coverage_by_window: Dict[str, float]  # Window-based coverage
    coverage_by_regime: Optional[Dict[str, float]]  # Per-regime coverage
    n_observations: int               # Total observations
```

---

### `compute_coverage_diagnostics`

Compute detailed coverage diagnostics for prediction intervals.

```python
def compute_coverage_diagnostics(
    intervals: PredictionInterval,
    actuals: np.ndarray,
    *,
    target_coverage: Optional[float] = None,
    window_size: int = 50,
    regimes: Optional[np.ndarray] = None,
    undercoverage_threshold: float = 0.05,
) -> CoverageDiagnostics
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `intervals` | `PredictionInterval` | required | Intervals to evaluate |
| `actuals` | `np.ndarray` | required | Actual values |
| `target_coverage` | `float` | `None` | Target level (uses interval.confidence if None) |
| `window_size` | `int` | `50` | Rolling window size for time-based analysis |
| `regimes` | `np.ndarray` | `None` | Regime labels for stratified coverage |
| `undercoverage_threshold` | `float` | `0.05` | Warning threshold for undercoverage |

**Returns**: `CoverageDiagnostics` with detailed coverage analysis

**Example**:

```python
from temporalcv import (
    SplitConformalPredictor,
    compute_coverage_diagnostics,
)

conformal = SplitConformalPredictor(alpha=0.05)
conformal.calibrate(cal_preds, cal_actuals)
intervals = conformal.predict_interval(test_preds)

diag = compute_coverage_diagnostics(
    intervals,
    test_actuals,
    regimes=volatility_regime,  # Optional regime stratification
)

print(f"Coverage: {diag.overall_coverage:.1%}")
print(f"Target: {diag.target_coverage:.1%}")
print(f"Gap: {diag.coverage_gap:+.1%}")

if diag.undercoverage_warning:
    print("WARNING: Coverage significantly below target!")

if diag.coverage_by_regime:
    for regime, cov in diag.coverage_by_regime.items():
        print(f"  {regime}: {cov:.1%}")
```

**Use Cases**:
1. Production monitoring for coverage degradation
2. Identifying time periods with poor coverage
3. Regime-specific performance analysis
