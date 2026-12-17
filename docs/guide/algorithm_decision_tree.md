# Algorithm Decision Tree

```{admonition} Quick Reference
:class: tip

This guide helps you choose:
1. **Which cross-validation method** for your data
2. **Which performance metric** for your problem
3. **Which statistical test** to compare models
4. **What to do** when a gate returns HALT
```

## Part 1: Choosing Your Cross-Validation Method

### Decision Flowchart

```
START: Do you have time series data?
│
├─ NO → Use standard sklearn KFold
│
└─ YES → Is your training data limited?
         │
         ├─ YES (small data) → Use WalkForwardCV (expanding window)
         │   • Training set grows with each fold
         │   • Maximizes training data usage
         │   • Best for: < 500 observations
         │
         └─ NO (large data) → Is the data generating process stable?
              │
              ├─ YES (stable) → Use SlidingWindowCV (fixed window)
              │   • Fixed-size training window
              │   • Downweights old data
              │   • Best for: stable relationships
              │
              └─ NO (regime changes) → Does overlap matter?
                   │
                   ├─ YES (financial) → Use PurgedKFold + embargo
                   │   • Removes label overlap
                   │   • Gap prevents info leakage
                   │   • Best for: finance, trading
                   │
                   └─ NO → Use BlockingTimeSeriesSplit
                        • No overlap between folds
                        • Simpler than purging
```

### Quick Selection Table

| Scenario | CV Method | Key Parameters |
|----------|-----------|----------------|
| Standard forecasting | `WalkForwardCV` | `min_train_periods`, `gap` |
| Non-stationary data | `SlidingWindowCV` | `train_size`, `test_size`, `gap` |
| Financial returns | `PurgedKFold` | `n_splits`, `embargo`, `pct_embargo` |
| Irregular timestamps | `GapCrossValidator` | `gap_before`, `gap_after` |
| Multi-horizon | `MultiHorizonCV` | `horizons=[1, 5, 20]` |

### Code Examples

```python
from temporalcv import WalkForwardCV
from temporalcv.cv_financial import PurgedKFold

# Expanding window (default choice)
cv = WalkForwardCV(
    n_splits=5,
    min_train_periods=100,
    horizon=1,       # 1-step ahead forecast
    extra_gap=0,
)

# Fixed sliding window (for regime-changing data)
cv = WalkForwardCV(
    window_type="sliding",
    window_size=252,  # 1 year of daily data
    test_size=21,     # 1 month test
    horizon=5,        # 5-step ahead forecast
    extra_gap=0,
)

# Financial data (label overlap concerns)
cv = PurgedKFold(
    n_splits=5,
    embargo_days=5,
    pct_embargo=0.01
)
```

---

## Part 2: Choosing Your Performance Metric

### Decision Flowchart

```
START: What are you predicting?
│
├─ Point forecast → Is the series highly autocorrelated?
│   │
│   ├─ YES (persistence > 0.9) → Use MASE or Skill Score
│   │   • Compares to naive (random walk) baseline
│   │   • MASE < 1 means better than naive
│   │
│   └─ NO → Use RMSE or MAE
│       • Consider asymmetric loss if errors have different costs
│       • RMSE penalizes large errors more
│
├─ Direction/Sign → Use Directional Accuracy
│   │
│   └─ Also run PT test to verify statistical significance
│
├─ Quantile/Interval → Use Pinball Loss or Coverage
│   │
│   ├─ Point-in-interval: Use coverage (should be ~95% for 95% CI)
│   └─ Quantile accuracy: Use pinball loss (asymmetric)
│
└─ Probability → Use Log Loss or Brier Score
```

### Metric Selection Table

| Prediction Type | Primary Metric | Why |
|-----------------|----------------|-----|
| Price level | **MASE** | Naive-adjusted, scale-free |
| Returns | **Sharpe-weighted MSE** | Penalizes volatility-adjusted errors |
| Direction (up/down) | **Directional Accuracy** | + PT test for significance |
| Volatility | **QLIKE** | Penalizes underestimation |
| Quantiles | **Pinball Loss** | Proper scoring rule |
| Intervals | **Coverage + Width** | Both calibration and precision |

### Code Examples

```python
from temporalcv.persistence import compute_persistence_metrics
from temporalcv.metrics import mase, directional_accuracy
from temporalcv.statistical_tests import pt_test

# For persistent series (stock prices, etc.)
metrics = compute_persistence_metrics(y_test, predictions)
print(f"MASE: {metrics['mase']:.3f}")  # < 1 is better than naive

# For direction prediction
da = directional_accuracy(y_test, predictions)
pt_result = pt_test(y_test, predictions)
print(f"Directional Accuracy: {da:.1%}")
print(f"PT test p-value: {pt_result.pvalue:.4f}")

# For quantile forecasts
from temporalcv.metrics import pinball_loss
loss = pinball_loss(y_test, quantile_preds, tau=0.95)
```

---

## Part 3: Choosing Your Statistical Test

### Decision Flowchart

```
START: Comparing forecast accuracy?
│
├─ Equal complexity models → Use DM test
│   │
│   └─ Is h > 1 (multi-step)? → Apply Harvey adjustment
│       cv = dm_test(e1, e2, h=h, harvey_correction=True)
│
├─ Nested models (Model B = Model A + features)
│   │
│   └─ Use Clark-West test (CW)
│       • DM test is biased for nested models
│       • CW adjusts for "noise estimation" under null
│
├─ Multiple models (>2) → Use Model Confidence Set (MCS)
│   │
│   └─ Returns set of "best" models (statistically equivalent)
│
└─ Conditional accuracy → Use Giacomini-White test
    │
    └─ Tests if accuracy varies by conditioning variable
        • E.g., "Is model A better during recessions?"
```

### Test Selection Table

| Comparison | Test | When to Use |
|------------|------|-------------|
| Model A vs B (equal) | **DM test** | Standard pairwise comparison |
| Model A vs B (nested) | **CW test** | B = A + extra features |
| Models A, B, C, ... | **MCS** | Multiple comparison |
| Conditional | **GW test** | Accuracy varies by state |
| Direction only | **PT test** | Sign prediction |

### Code Examples

```python
from temporalcv.statistical_tests import dm_test, cw_test, pt_test

# Standard comparison (non-nested models)
result = dm_test(
    errors_model_a,
    errors_model_b,
    h=5,  # 5-step ahead
    harvey_correction=True
)
print(f"DM statistic: {result.statistic:.3f}")
print(f"p-value: {result.pvalue:.4f}")

# Nested models (Model B adds features to Model A)
result = cw_test(
    y_true,
    predictions_model_a,
    predictions_model_b,
    h=1
)
print(f"CW statistic: {result.statistic:.3f}")

# Directional accuracy
result = pt_test(y_true, predictions)
print(f"PT statistic: {result.statistic:.3f}")
```

---

## Part 4: When Gates Return HALT

### HALT Decision Tree

```
Gate returns HALT
│
├─ gate_temporal_boundary → Train/test overlap
│   │
│   └─ FIX: Ensure max(train_time) < min(test_time) - gap
│       • Check your CV split logic
│       • Verify date indexing is correct
│       • Add gap parameter if h-step forecast
│
├─ gate_suspicious_improvement → More than 20% better than persistence
│   │
│   └─ INVESTIGATE: Look for a feature that sees the future
│       • Leave each feature out in turn
│       • Check rolling calculations (need .shift(1), never center=True)
│       • Check that the baseline is y[t-h], not zero
│
├─ gate_synthetic_ar1 → Model beats the best possible error
│   │
│   └─ FIX: The model or its fitting code sees the future
│
└─ gate_signal_verification → The model has signal
    │
    └─ EXPECTED of a model that works
        • It is not a verdict of leakage
        • A PASS is the result to worry about: nothing was learned
```

### HALT Response Protocol

```python
from temporalcv import run_gates
from temporalcv.gates import gate_suspicious_improvement, gate_temporal_boundary

report = run_gates([
    gate_suspicious_improvement(model_mae, persistence_mae),
    gate_temporal_boundary(train[-1], test[0], horizon=1),
])

if report.status == "HALT":
    for failure in report.failures:
        print(f"{failure.name}: {failure.message}. {failure.recommendation}")
    raise ValueError(report.summary())
elif report.status == "WARN":
    # Go on, but verify on other data
    print(report.summary())
```

### Common HALT Causes and Fixes

| Gate | Common Cause | Fix |
|------|--------------|-----|
| `gate_temporal_boundary` | `horizon` not set in the splitter | `WalkForwardCV(horizon=h)` |
| `gate_suspicious_improvement` | `.rolling(center=True)`, or a baseline of zeros | Shift before rolling; use persistence |

---

## Part 5: Complete Decision Workflow

```
1. PREPARE DATA
   │
   └─ Run gates early → Fix any HALT issues

2. CHOOSE CV METHOD
   │
   ├─ Small data? → WalkForwardCV (expanding)
   ├─ Regime changes? → SlidingWindowCV (fixed)
   └─ Financial? → PurgedKFold (with embargo)

3. CHOOSE METRIC
   │
   ├─ Persistent series? → MASE (vs naive)
   ├─ Direction matters? → Directional Accuracy
   └─ Standard? → MAE/RMSE

4. EVALUATE
   │
   └─ Run CV → Get fold-wise scores

5. COMPARE MODELS
   │
   ├─ Two equal models? → DM test
   ├─ Nested models? → CW test
   └─ Many models? → MCS

6. DEPLOY
   │
   └─ Monitor for regime changes → Consider adaptive retraining
```

## Quick Reference Card

```{list-table} Algorithm Selection Summary
:header-rows: 1

* - Decision
  - Default Choice
  - Alternative When
* - CV Method
  - `WalkForwardCV`
  - `PurgedKFold` for finance
* - Gap Parameter
  - `gap = forecast_horizon`
  - `gap = 0` only for h=1
* - Primary Metric
  - MASE
  - Directional Accuracy for sign prediction
* - Statistical Test
  - DM test + Harvey
  - CW test for nested models
* - On HALT
  - Stop, investigate, fix
  - Never proceed with HALT
```

## Next Steps

- **[Why Time Series Is Different](why_time_series_is_different.md)**: Conceptual foundation
- **[Common Pitfalls](common_pitfalls.md)**: Avoid these 8 mistakes
- **[API Reference](../api/cv.md)**: Full class documentation
