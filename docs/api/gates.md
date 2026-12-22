# API Reference: Validation Gates

Checks that return HALT, WARN, PASS or SKIP, and a report that combines them.

---

## When to Use

| Question | Gate |
|----------|------|
| Does the model carry signal at all? | `predictive_signal_test` (`has_signal`), or `gate_signal_verification` (a HALT means yes) |
| Is the result too good to be true? | `gate_suspicious_improvement`, against persistence |
| Is the gap long enough for the horizon? | `gate_temporal_boundary` |
| Does the model beat a bound that no model can beat? | `gate_synthetic_ar1` |

### Common Mistakes

- **Using `n_shuffles=10`** for permutation testing
  - The smallest p-value is 1/11 ≈ 0.09, so the gate can never HALT at `alpha=0.05`; it warns
  - Use at least 20 at `alpha=0.05` and at least 100 at `alpha=0.01`

- **Stopping a pipeline when `gate_signal_verification` HALTs**
  - It HALTs on every model that works
  - Use it to ask where the signal comes from; stop on the other gates
  - To put the signal test in a report, use `predictive_signal_test(...).to_gate()`: there, signal
    is PASS

- **Reading PASS as clearance to deploy**
  - A PASS says that one check found nothing

- **Passing NaN or infinite values**
  - Every gate raises `ValueError` and names the input

**See Also**: [Guardrails Tutorial](../tutorials/guardrails.md), [Example 16-20](../tutorials/examples_index.md#failure-cases)

---

## Enums

### `GateStatus`

Validation gate status enumeration.

| Value | Meaning |
|-------|---------|
| `HALT` | Needs an explanation before going on. From the signal gate: the model has signal |
| `WARN` | Caution - continue but verify |
| `PASS` | The check found nothing. Not clearance to deploy |
| `SKIP` | Insufficient data to run gate |

Each member equals its name, so `result.status == "HALT"` and `result.status == GateStatus.HALT` are
the same test.

---

## Data Classes

### `GateResult`

Result from a validation gate.

```python
@dataclass
class GateResult:
    name: str                          # Gate identifier
    status: GateStatus                 # HALT, WARN, PASS, or SKIP
    message: str                       # Human-readable description
    metric_value: Optional[float]      # Primary metric for this gate
    threshold: Optional[float]         # Threshold used for decision
    details: dict[str, Any]            # Additional metrics and diagnostics
    recommendation: str                # What to do if not PASS
```

**String representation**: `[STATUS] name: message`

---

### `ValidationReport`

Complete validation report across all gates.

```python
@dataclass
class ValidationReport:
    gates: List[GateResult]
```

**Properties**:

| Property | Type | Description |
|----------|------|-------------|
| `status` | `str` | "HALT" if any gate HALTed, else "WARN" if any WARNed, else "PASS" if any PASSed, else "SKIP": every gate was skipped, or there was none |
| `failures` | `List[GateResult]` | Gates that HALTed |
| `warnings` | `List[GateResult]` | Gates that WARNed |

**Methods**:

- `summary() -> str`: Human-readable report summary

---

## Gate Functions

### `gate_signal_verification`

**Does the model have signal?** The gate compares the model's walk-forward MAE with the MAE it gets
when the target is shuffled.

- **HALT**: the model has signal. This is expected of a model that works, and is *not* evidence of
  leakage by itself. Check that the result is plausible with `gate_suspicious_improvement` against
  persistence.
- **PASS**: no detectable signal. Check the features and the horizon.

This gate never returns WARN or SKIP.

Every fit is made on a fresh copy of `model` (`sklearn.base.clone`, or `copy.deepcopy` for an object
without `get_params`): the object you pass is not fitted. Through 2.4.1 a model that `clone` refused
was fitted in place, 33 times for 10 shuffles.

```python
def gate_signal_verification(
    model: SupportsFitPredict,
    X: ArrayLike,
    y: ArrayLike,
    n_shuffles: Optional[int] = None,
    threshold: float = 0.05,
    n_cv_splits: int = 3,
    permutation: Literal["iid", "block"] = "block",
    block_size: Union[int, Literal["auto"]] = "auto",
    random_state: Optional[int] = None,
    *,
    method: Literal["effect_size", "permutation"] = "permutation",
    alpha: float = 0.05,
    strict: bool = False,
    # Bootstrap CI parameters
    bootstrap_ci: bool = False,
    n_bootstrap: int = 100,
    bootstrap_alpha: float = 0.05,
    bootstrap_block_length: Union[int, Literal["auto"]] = "auto",
) -> GateResult
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `model` | `SupportsFitPredict` | required | Model with `fit(X, y)` and `predict(X)` methods |
| `X` | `ArrayLike` | required | Feature matrix (n_samples, n_features) |
| `y` | `ArrayLike` | required | Target vector (n_samples,) |
| `n_shuffles` | `int` | `None` | Number of shuffles. Defaults to 100 for permutation mode, 5 for effect_size mode |
| `threshold` | `float` | `0.05` | Maximum allowed improvement ratio (effect_size mode only) |
| `n_cv_splits` | `int` | `3` | Number of CV splits for evaluation |
| `permutation` | `str` | `"block"` | Shuffle type: "iid" (random) or "block" (preserves autocorrelation) |
| `block_size` | `int\|"auto"` | `"auto"` | Block size for block permutation |
| `random_state` | `int` | `None` | Random seed for reproducibility |
| `method` | `str` | `"permutation"` | Decision method: "permutation" (p-value) or "effect_size" (improvement ratio) |
| `alpha` | `float` | `0.05` | Significance level for permutation mode (HALT if p < alpha) |
| `strict` | `bool` | `False` | In permutation mode, use at least 199 shuffles (smallest p-value 0.005) |
| `bootstrap_ci` | `bool` | `False` | Enable block bootstrap confidence intervals |
| `n_bootstrap` | `int` | `100` | Number of bootstrap replications |
| `bootstrap_alpha` | `float` | `0.05` | Significance level for CI (0.05 = 95% CI) |
| `bootstrap_block_length` | `int\|"auto"` | `"auto"` | Block length for MBB; "auto" uses n^(1/3) |

**Methods**:

| Method | `metric_value` | HALT condition |
|--------|----------------|----------------|
| `"permutation"` | p-value | `pvalue < alpha` |
| `"effect_size"` | improvement ratio | `improvement > threshold` |

**Important**: For permutation mode, keep `n_shuffles >= 100`, the default. The smallest achievable p-value is 1/(n_shuffles+1), so below 20 shuffles at `alpha=0.05` the gate can never HALT, and it warns.

**Returns**: `GateResult` with status HALT if the model beats the shuffled baseline, else PASS

**Details dict**:
- `mae_real`: MAE on real target
- `mae_shuffled_avg`: Mean MAE on shuffled targets
- `mae_shuffled_all`: List of all shuffled MAEs
- `n_shuffles`: Number of shuffles performed
- `improvement_ratio`: 1 - mae_real/mae_shuffled_avg
- `pvalue`: permutation p-value, `(1 + k) / (1 + n_shuffles)`; computed in both modes
- `signal_detected`: `True` when the gate HALTs (added in 2.5.0)
- `interpretation`: what the finding means and what to check next (added in 2.5.0)

**Additional fields when `bootstrap_ci=True`**:
- `ci_lower`: Lower bound of confidence interval for MAE
- `ci_upper`: Upper bound of confidence interval for MAE
- `ci_alpha`: Significance level used (e.g., 0.05)
- `bootstrap_std`: Bootstrap standard error
- `n_bootstrap`: Number of bootstrap samples
- `bootstrap_block_length`: Block length used

---

### `predictive_signal_test`

**The same test, returned as a finding.** `gate_signal_verification` reports signal as HALT, so a
report that contains it is HALT for every model that works. `predictive_signal_test` runs the same
computation with the same arguments and returns a `SignalTestResult`: `has_signal` is the finding,
and `to_gate()` turns it into a gate under which signal is a pass. Added in 2.5.0;
`gate_signal_verification` is unchanged.

```python
def predictive_signal_test(
    model: SupportsFitPredict,
    X: ArrayLike,
    y: ArrayLike,
    *,
    n_shuffles: Optional[int] = None,
    threshold: float = 0.05,
    n_cv_splits: int = 3,
    permutation: Literal["iid", "block"] = "block",
    block_size: Union[int, Literal["auto"]] = "auto",
    random_state: Optional[int] = None,
    method: Literal["effect_size", "permutation"] = "permutation",
    alpha: float = 0.05,
    strict: bool = False,
    bootstrap_ci: bool = False,
    n_bootstrap: int = 100,
    bootstrap_alpha: float = 0.05,
    bootstrap_block_length: Union[int, Literal["auto"]] = "auto",
) -> SignalTestResult
```

The parameters are those of `gate_signal_verification`. Everything after `y` is keyword-only.

**`SignalTestResult`**:

| Field | Meaning |
|-------|---------|
| `has_signal` | `pvalue < alpha` in permutation mode, `improvement_ratio > threshold` in effect-size mode |
| `pvalue` | `(1 + k) / (1 + n_shuffles)`, with `k` the shuffles on which the model did at least as well |
| `improvement_ratio` | `1 - mae_model / mae_shuffled` |
| `mae_model`, `mae_shuffled` | Walk-forward MAE on the target, and its mean over the shuffled targets |
| `method`, `alpha`, `threshold`, `n_shuffles` | The rule and its settings |
| `details` | The `details` of the gate |
| `interpretation` | Property: what the finding means and what to check next |

**`to_gate(on_signal="pass")`**:

| `on_signal` | Gate name | Model has signal | No signal |
|-------------|-----------|------------------|-----------|
| `"pass"` (default) | `predictive_signal` | PASS | WARN |
| `"halt"` | `signal_verification` | HALT | PASS |

`"halt"` gives exactly what `gate_signal_verification` returns. Under `"pass"`, no signal is WARN
and not HALT: a test with few shuffles or little data can miss signal that is there, and a model
without signal is of no use but leaks nothing.

The test cannot tell a model that works from a model that sees the future: both have signal. The
second gate below does that.

```python
import numpy as np
from sklearn.linear_model import LinearRegression
from temporalcv import gate_suspicious_improvement, predictive_signal_test, run_gates

rng = np.random.default_rng(3)
series = np.zeros(203)
for t in range(1, 203):
    series[t] = 0.95 * series[t - 1] + rng.standard_normal()

y = series[2:-1]
lags = np.column_stack([series[1:-2], series[:-3]])            # y[t-1], y[t-2]
centred_mean = (series[1:-2] + series[2:-1] + series[3:]) / 3  # holds y[t] itself: a leak
starts = (50, 100, 150)                                        # the three test folds, 50 rows each


def walk_forward_mae(X):
    errors = []
    for start in starts:
        model = LinearRegression().fit(X[:start], y[:start])
        errors.extend(np.abs(y[start : start + 50] - model.predict(X[start : start + 50])))
    return float(np.mean(errors))


persistence_mae = float(np.mean([np.abs(y[s : s + 50] - y[s - 1 : s + 49]).mean() for s in starts]))

for name, X in (("clean", lags), ("leaking", np.column_stack([lags, centred_mean]))):
    signal = predictive_signal_test(LinearRegression(), X, y, n_shuffles=99, random_state=0)
    report = run_gates(
        [signal.to_gate(), gate_suspicious_improvement(walk_forward_mae(X), persistence_mae)]
    )
    print(f"{name:8s} has_signal={signal.has_signal}  p={signal.pvalue:.2f}  report={report.status}")
```

```text
clean    has_signal=True  p=0.01  report=PASS
leaking  has_signal=True  p=0.01  report=HALT
```

With `gate_signal_verification` in the report, both reports are HALT.

---

### `gate_synthetic_ar1`

Test model on synthetic AR(1) where theoretical optimum is known.

```python
def gate_synthetic_ar1(
    model: SupportsFitPredict,
    phi: float = 0.95,
    sigma: float = 1.0,
    n_samples: int = 500,
    n_lags: int = 5,
    tolerance: float = 1.5,
    n_cv_splits: int = 3,
    random_state: Optional[int] = None,
    *,
    # Bootstrap CI parameters (keyword-only)
    bootstrap_ci: bool = False,
    n_bootstrap: int = 100,
    bootstrap_alpha: float = 0.05,
    bootstrap_block_length: Union[int, Literal["auto"]] = "auto",
) -> GateResult
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `model` | `SupportsFitPredict` | required | Model to test |
| `phi` | `float` | `0.95` | AR(1) coefficient |
| `sigma` | `float` | `1.0` | Innovation standard deviation |
| `n_samples` | `int` | `500` | Samples to generate |
| `n_lags` | `int` | `5` | Lag features to create |
| `tolerance` | `float` | `1.5` | How much better model can be than theoretical |
| `n_cv_splits` | `int` | `3` | Walk-forward splits for the out-of-sample MAE |
| `random_state` | `int` | `None` | Random seed |
| `bootstrap_ci` | `bool` | `False` | Enable block bootstrap confidence intervals |
| `n_bootstrap` | `int` | `100` | Number of bootstrap replications |
| `bootstrap_alpha` | `float` | `0.05` | Significance level for CI (0.05 = 95% CI) |
| `bootstrap_block_length` | `int\|"auto"` | `"auto"` | Block length for MBB; "auto" uses n^(1/3) |

**Returns**: `GateResult` with status HALT if model beats theoretical by too much

**Details dict when `bootstrap_ci=True`**:
- `ci_lower`: Lower bound of CI for model MAE
- `ci_upper`: Upper bound of CI for model MAE
- `ci_alpha`: Significance level used
- `bootstrap_std`: Bootstrap standard error
- `n_bootstrap`: Number of bootstrap samples
- `bootstrap_block_length`: Block length used

**Theoretical bound**: MAE_optimal = σ × √(2/π) ≈ 0.798 × σ

---

### `gate_suspicious_improvement`

Flag an improvement over persistence that is larger than the series allows.

```python
def gate_suspicious_improvement(
    model_metric: float,
    baseline_metric: float,
    threshold: float = 0.20,
    warn_threshold: float = 0.10,
    metric_name: str = "MAE",
    *,
    actuals: ArrayLike | None = None,
    horizon: int = 1,
) -> GateResult
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `model_metric` | `float` | required | Model's error metric (lower = better) |
| `baseline_metric` | `float` | required | Error metric of the persistence forecast `y[t - horizon]` on the same rows |
| `threshold` | `float` | `0.20` | HALT above this (see the two rules below) |
| `warn_threshold` | `float` | `0.10` | WARN above this |
| `metric_name` | `str` | `"MAE"` | Metric name for messages. With `actuals`: `"MAE"`, `"RMSE"` or `"MSE"` |
| `actuals` | `ArrayLike` | `None` | The observed series, consecutive in time, at least `30 + horizon` values |
| `horizon` | `int` | `1` | Forecast horizon of the persistence baseline; used with `actuals` |

**Returns**: `GateResult`; `metric_value` is the improvement `1 - model_metric / baseline_metric`.

**How much improvement is suspicious depends on the series.** On a random walk, persistence is the
best forecast from the series' own past, and a model 20% better deserves a look. On a series with
little persistence a correct model beats persistence by a wide margin. The conditional mean of an
AR(1) with coefficient φ improves on persistence by `1 - sqrt((1 + φ) / 2)`:

| φ | 0.0 | 0.3 | 0.5 | 0.9 | 0.99 |
|---|-----|-----|-----|-----|------|
| Improvement of the best forecast | 29.3% | 19.4% | 13.4% | 2.5% | 0.3% |

**Without `actuals`** the gate compares the improvement with the thresholds directly: HALT above
20%, WARN above 10%. That rule was calibrated on one series with a lag-1 autocorrelation above
0.99. It HALTs the best forecast there is whenever the autocorrelation is below about 0.28.

**With `actuals`** the gate fits an autoregression to the series (order by AIC, up to 10 lags) and
takes `expected_improvement`, `E`: one minus the ratio of the metric of its residuals to the metric
of the persistence errors. The model is then measured against that forecast from the series' own
past, and HALTed when its error is more than `threshold` below that forecast's:

```
model_metric < baseline_metric * (1 - E) * (1 - threshold)
```

`details` holds `expected_improvement`, `halt_above` and `warn_above` (the two levels, as
improvements over the baseline), `improvement_beyond_expected`, `ar_order` and
`lag_autocorrelation`. With `E = 0` the rule is the one without `actuals`.

```python
import numpy as np
from temporalcv.gates import gate_suspicious_improvement

y = np.random.default_rng(0).standard_normal(500)   # no persistence at all
predictions = np.zeros(499)                         # the mean: the best forecast there is
model_mae = float(np.mean(np.abs(y[1:] - predictions)))
persistence_mae = float(np.mean(np.abs(y[1:] - y[:-1])))

print(gate_suspicious_improvement(model_mae, persistence_mae).message)
# Model 29.8% better than baseline (max: 20%)
print(gate_suspicious_improvement(model_mae, persistence_mae, actuals=y).message)
# Improvement 29.8% is reasonable (a forecast from the series' own past is expected to be
# 29.8% better than persistence)
```

Measured on 4,000 AR(1) series of 500 rows per coefficient, the conditional mean was HALTed in
100.0% (φ = 0), 37.4% (0.3), 0.0% (0.5) and 0.0% (0.9) of series without `actuals`, and in 0.0%
with it. A forecast with half its weight on the outcome was HALTed in every series both ways.

The autoregression sees 10 lags at most. For a series with a longer season, persistence is the
wrong baseline: compare with the seasonal naive forecast.

```{versionadded} 2.6.0
`actuals` and `horizon`. A call without `actuals` gives the results of 2.5.0.
```

---

### `gate_temporal_boundary`

Verify proper gap between training and test for h-step forecasts.

```python
def gate_temporal_boundary(
    train_end_idx: int,
    test_start_idx: int,
    horizon: int,
    extra_gap: int = 0,
) -> GateResult
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `train_end_idx` | `int` | required | Last training index (inclusive) |
| `test_start_idx` | `int` | required | First test index |
| `horizon` | `int` | required | Forecast horizon (h) |
| `extra_gap` | `int` | `0` | Additional gap beyond horizon |

**Returns**: `GateResult` with status HALT if boundary violated

**Requirement**: `test_start_idx - train_end_idx - 1 >= horizon + extra_gap`

**Raises**: `ValueError` if one of the four values is not an integer, if `horizon < 1`, or if
`extra_gap < 0`. A test block that starts at or before `train_end_idx` is a HALT.

---

### `gate_theoretical_bounds`

Check whether a model's MAE is below what the series' own past allows.

```python
def gate_theoretical_bounds(
    model_mae: float,
    y_train: ArrayLike,
    tolerance: float = 1.1,
    *,
    n_test: int | None = None,
    alpha: float = 0.05,
) -> GateResult
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `model_mae` | `float` | required | Out-of-sample MAE of the model's one-step forecasts |
| `y_train` | `ArrayLike` | required | Training series, consecutive in time; at least 30 rows |
| `tolerance` | `float` | `1.1` | A ratio of at least 1: the gate can HALT only below `bound / tolerance` |
| `n_test` | `int` | `None` | Number of forecasts behind `model_mae`. Without it the gate warns, and HALTs too often when the test period is short |
| `alpha` | `float` | `0.05` | One-sided level of the sampling margin |

**Rule**: HALT when `model_mae < bound / tolerance - z * s * sqrt(1 / m + 1 / n_test)`.

- `bound` is the mean absolute residual of an autoregression fitted to `y_train`, its order
  chosen by AIC. It estimates the expected absolute error of the best one-step forecast from the
  series' own past, whatever the shape of the innovations.
- `s` is the standard deviation of the absolute residuals, `m` their number, and `z` the normal
  quantile of `1 - alpha`. The term `1 / m` is the sampling error of the bound, and `1 / n_test`
  that of `model_mae`.

**Returns**: PASS; HALT when the MAE is below the threshold; WARN when it is below the threshold
but the residuals of the autoregression are autocorrelated, so the bound may not apply; SKIP
below 30 rows. `details` holds `theoretical_mae` (the bound), `threshold`, `margin`,
`standard_error`, `ar_order`, `ar_coefficients` and the inputs.

```python
import numpy as np
from temporalcv.gates import gate_theoretical_bounds

rng = np.random.default_rng(0)
y = np.zeros(400)
for t in range(1, 400):
    y[t] = 0.7 * y[t - 1] + rng.standard_normal()
y_train, y_test = y[:300], y[300:]

predictions = 0.7 * y[299:399]                 # the best one-step forecast
model_mae = float(np.mean(np.abs(y_test - predictions)))
result = gate_theoretical_bounds(model_mae, y_train, n_test=len(y_test))
print(result.status.name)                      # PASS
```

**What the bound does not cover.** It is a bound for a one-step forecast from the series' own
past. A correct model that uses another regressor can fall below it and will be HALTed: do not
run this gate on such a model. Read a HALT as a reason to look, not as proof of leakage.

**How often it HALTs a correct forecast.** The forecast whose errors are the true innovations
was HALTed in 0.2% of Gaussian AR(1) series with 100 training and 100 test rows, in 0.4% to 0.5%
with Laplace innovations, and in 0.4% with 1,000 training and 50 test rows (20,000 series per
case).

```{versionchanged} 2.6.0
The threshold has a sampling margin, the bound comes from an autoregression with its order by
AIC, and `tolerance` is a ratio (it was a fraction, default `0.10`). Through 2.5.0 the threshold
was `0.90 * sigma * sqrt(2 / pi)` from an AR(1): the forecast above was HALTed in 13% to 14% of
Gaussian series with 100 training and 100 test rows, in 50% to 67% of series with Laplace
innovations, and in 76% of series from an AR(2).
```

---

### `gate_residual_diagnostics`

Three tests on a model's residuals: autocorrelation (Ljung–Box), normality (Jarque–Bera) and a
zero mean.

```python
def gate_residual_diagnostics(
    residuals: ArrayLike,
    max_lag: int = 10,
    significance: float = 0.05,
    halt_on_autocorr: bool = False,
    halt_on_normality: bool = False,
    *,
    halt_on_bias: bool = True,
) -> GateResult
```

**Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `residuals` | `ArrayLike` | required | Actuals minus predictions, consecutive in time |
| `max_lag` | `int` | `10` | Lags of the Ljung–Box test; also the largest autoregressive order tried in the test of the mean, capped there at `n // 10` |
| `significance` | `float` | `0.05` | Level of each of the three tests |
| `halt_on_autocorr` | `bool` | `False` | HALT on autocorrelation; otherwise WARN |
| `halt_on_normality` | `bool` | `False` | HALT on non-normality; otherwise WARN |
| `halt_on_bias` | `bool` | `True` | HALT on a mean that differs from zero; otherwise WARN |

**Returns**: PASS when no test rejects; HALT when a test rejects whose flag is set; WARN when
only tests without a flag reject; SKIP below 30 rows. `details["failing_tests"]` names the tests
that rejected, and `details["tests"]` holds each statistic and p-value.

**The test of the mean allows autocorrelated residuals.** The residuals are regressed on a
constant and their own lags, with the order chosen by AIC, and the test is the t test of the
intercept: the mean of an autoregression is zero exactly when its intercept is. When AIC chooses
no lag, it is the one-sample t test. On zero-mean AR(1) residuals of 200 rows it rejects at the
5% level in 5.5% of series at coefficient 0, 6.0% at 0.6 and 7.2% at 0.9. Close to a unit root
and with few rows it rejects too often: 12.8% at coefficient 0.9 with 50 rows.

**The three tests are not corrected for one another.** Each runs at `significance`. On Gaussian
white noise of 200 rows the gate is WARN or HALT in 14.3% of series, and HALT in 5.5%.

```{versionchanged} 2.6.0
Through 2.5.0 the mean was tested with the one-sample t test, which assumes independent
residuals. Zero-mean AR(1) residuals of 200 rows were HALTed in 32.5% of series at coefficient
0.6 and in 65.7% at 0.9.
```

---

## Runner

### `run_gates`

Aggregate gate results into a validation report.

```python
def run_gates(gates: List[GateResult]) -> ValidationReport
```

**Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `gates` | `List[GateResult]` | Pre-computed gate results |

**Returns**: `ValidationReport` with overall status and summary

**Example**:

```python
from temporalcv.gates import (
    run_gates,
    gate_suspicious_improvement,
    gate_temporal_boundary,
)

# Gates whose HALT means that something is wrong
results = [
    gate_suspicious_improvement(model_mae, persistence_mae),
    gate_temporal_boundary(train[-1], test[0], horizon=1),
]

report = run_gates(results)

if report.status == "HALT":
    print(report.summary())
    for failure in report.failures:
        print(f"  - {failure.name}: {failure.recommendation}")
```

---

### `run_gates_stratified`

The overall report, and one comparison with persistence per regime.

```python
def run_gates_stratified(
    overall_gates: list[GateResult],
    actuals: ArrayLike,
    predictions: ArrayLike,
    regimes: np.ndarray | Literal["auto"] | None = None,
    min_n_per_regime: int = 10,
    volatility_window: int = 13,
    improvement_threshold: float = 0.20,
    warning_threshold: float = 0.10,
) -> StratifiedValidationReport
```

For each regime the function runs `gate_suspicious_improvement` on two mean absolute errors over the
rows of that regime: the model's, and that of the persistence forecast `actuals[t - 1]`. `actuals`
must therefore be consecutive in time, and row 0 enters no regime. The gate receives the whole of
`actuals`, so each regime's improvement is judged against what a forecast from the series' own past
gains over persistence (a series shorter than 31 rows is judged against the thresholds directly).
A regime with fewer than `min_n_per_regime` rows is listed in `masked_regimes` and not judged. The
report's `status` is the worst of the overall report and the regimes.

| `regimes` | Labels |
|-----------|--------|
| `None` | No stratification: the overall report only |
| `"auto"` | The volatility regime (`"LOW"`, `"MED"`, `"HIGH"`) of each row, from the `volatility_window` changes that end one row earlier |
| an array | One label per row. Labels chosen with a row's own outcome make the comparison conditional on that outcome |

**Example**:

```python
import numpy as np
from temporalcv.gates import run_gates_stratified

rng = np.random.default_rng(0)
y = np.zeros(601)
for t in range(1, 601):
    y[t] = 0.5 * y[t - 1] + rng.normal()
actuals, predictions = y[1:], 0.5 * y[:-1]  # the conditional mean: the best forecast there is

report = run_gates_stratified([], actuals, predictions, regimes="auto")
print(report.status)  # PASS
for regime, regime_report in report.by_regime.items():
    gate = regime_report.gates[0]
    print(regime, gate.status.value, round(gate.details["improvement_ratio"], 3))
# HIGH PASS 0.185
# LOW PASS 0.132
# MED PASS 0.094
print(round(gate.details["expected_improvement"], 3), round(gate.details["warn_above"], 3))
# 0.138 0.224
```

A regime is a subset of the rows, so its improvement is noisier than the overall one, and the report
takes the worst of several: here 9% to 19%, around the 13.8% that a forecast from the series' own
past is expected to gain, with WARN above 22.4% and HALT above 31.0%. For the conditional mean of an
AR(1), over 4,000 series per case, the report was HALT in at most 0.1% of series; it was WARN in
15.6% of series of 200 rows and 4.3% of series of 500 rows at coefficient 0, and in 2.5% and 0.0%
at coefficient 0.5.

```{versionchanged} 2.6.0
The per-regime gate allows for the persistence of the series. In 2.5.0 each regime's improvement
was compared with 20% directly: the example above was WARN, and the report was HALT for the
conditional mean in 100% of series at coefficient 0 and in 85% to 87% at coefficient 0.3.
```

```{versionchanged} 2.5.0
Three corrections. The persistence error of a regime is `|actuals[t] - actuals[t - 1]|` over its
rows; it was the mean absolute difference between consecutive rows *of the regime*, which can be
many periods apart. With `regimes="auto"` a row's regime comes from the changes before it; the
window used to include the row's own change, so each regime was selected on the persistence error
it was compared with. `gate_theoretical_bounds` is no longer run per regime: it fitted an AR(1) to
the scattered rows of a regime. Through 2.4.1 the report was HALT for the conditional mean in 32 of
those 50 series of 600 rows. A string other than `"auto"` raises `ValueError`.
```

---

## Bootstrap Confidence Intervals

Gates that support `bootstrap_ci=True` provide uncertainty quantification for their metrics using Moving Block Bootstrap (Kunsch 1989). This preserves temporal dependence while computing confidence intervals.

### Usage Example

```python
from temporalcv.gates import gate_signal_verification

result = gate_signal_verification(
    model=my_model,
    X=X_train,
    y=y_train,
    bootstrap_ci=True,
    n_bootstrap=200,
    bootstrap_alpha=0.05,  # 95% CI
    random_state=42,
)

# Access CI from details
print(f"MAE: {result.details['mae_real']:.3f}")
print(f"95% CI: [{result.details['ci_lower']:.3f}, {result.details['ci_upper']:.3f}]")
print(f"SE: {result.details['bootstrap_std']:.3f}")
```

### When to Use

- **Reporting results**: Provides uncertainty bounds for publication
- **Comparing models**: Check if CIs overlap before declaring winner
- **Small samples**: When asymptotic inference is unreliable

### Block Length Selection

The `"auto"` setting uses the asymptotically optimal n^(1/3) rule. Override when:
- Multi-step forecasting: `block_length = max(horizon, n^(1/3))`
- Known autocorrelation structure: Match to decorrelation time

---

## References

**[T1] Permutation Testing**:

- Phipson, B. & Smyth, G.K. (2010). "Permutation P-values Should Never Be Zero: Calculating Exact P-values When Permutations Are Randomly Drawn." *Statistical Applications in Genetics and Molecular Biology*, 9(1), Article 39. [DOI: 10.2202/1544-6115.1585](https://doi.org/10.2202/1544-6115.1585)

**[T1] Block Bootstrap for Time Series**:

- Künsch, H.R. (1989). "The Jackknife and the Bootstrap for General Stationary Observations." *The Annals of Statistics*, 17(3), 1217-1241. [DOI: 10.1214/aos/1176347265](https://doi.org/10.1214/aos/1176347265)

**[T1] Optimal Block Length Selection**:

- Politis, D.N. & Romano, J.P. (1994). "The Stationary Bootstrap." *Journal of the American Statistical Association*, 89(428), 1303-1313.

**[T1] Theoretical AR(1) Bounds**:

- MAE of N(0, σ) = σ√(2/π) ≈ 0.798σ: Standard result from order statistics. For AR(1) with innovation variance σ², the 1-step forecast error is σ·ε_t, hence MAE = E[|σ·ε|] = σ·√(2/π) when ε ~ N(0,1).
