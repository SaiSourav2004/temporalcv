# Stationarity Tests

Unit root and stationarity tests with one result type, and a joint ADF + KPSS interpretation.

## Overview

`temporalcv.stationarity` wraps statsmodels' unit root tests and returns a `StationarityTestResult`
(`statistic`, `pvalue`, `is_stationary`, `test_name`, `lags_used`, `regression`, `critical_values`).
`check_stationarity` runs ADF and KPSS together and returns a `JointStationarityResult` with a
`conclusion` and a `recommended_action`.

## Tests

| Function | Null hypothesis | Notes |
|----------|-----------------|-------|
| `adf_test` | Unit root (non-stationary) | General purpose |
| `kpss_test` | Stationary | Complements ADF |
| `pp_test` | Unit root | Not yet Phillips–Perron: see [Known issues](../known_issues.md). Use `adf_test`, or `arch.unitroot.PhillipsPerron` |

Each function takes one series. An array that is not one-dimensional raises `ValueError`; through
2.4.1 a `(n, 2)` array was flattened into one series of `2n` values. A misspelled `regression`
raises `ValueError` naming the accepted codes.

## Joint Interpretation

`check_stationarity` reads ADF and KPSS at the same `alpha`:

| ADF rejects a unit root? | KPSS rejects stationarity? | `conclusion` |
|--------------------------|----------------------------|--------------|
| Yes | No | `StationarityConclusion.STATIONARY` |
| No | Yes | `StationarityConclusion.NON_STATIONARY` |
| Yes | Yes | `StationarityConclusion.DIFFERENCE_STATIONARY` |
| No | No | `StationarityConclusion.INSUFFICIENT_EVIDENCE` |

When both tests reject, the evidence conflicts; a structural break or strong persistence can cause it.
Read `recommended_action` and plot the series before differencing.

## Usage

```python
import numpy as np
from temporalcv.stationarity import (
    StationarityConclusion,
    adf_test,
    check_stationarity,
    kpss_test,
)

rng = np.random.default_rng(42)
series = rng.standard_normal(300)  # white noise: stationary

adf_result = adf_test(series)
kpss_result = kpss_test(series)
print(f"ADF p-value {adf_result.pvalue:.4f}, KPSS p-value {kpss_result.pvalue:.4f}")

joint = check_stationarity(series)
if joint.conclusion == StationarityConclusion.STATIONARY:
    print("Series is stationary")
```

## Complete Example: Testing and Differencing

```python
import numpy as np
from temporalcv.stationarity import (
    StationarityConclusion,
    adf_test,
    check_stationarity,
    difference_until_stationary,
)

rng = np.random.default_rng(42)
random_walk = np.cumsum(rng.standard_normal(500))

print("Original series:")
adf_result = adf_test(random_walk)
print(f"  ADF statistic: {adf_result.statistic:.4f}")
print(f"  p-value: {adf_result.pvalue:.4f}")
print(f"  is_stationary: {adf_result.is_stationary}")

joint = check_stationarity(random_walk)
print(f"  Joint conclusion: {joint.conclusion.name}")
print(f"  Recommended action: {joint.recommended_action}")

if joint.conclusion != StationarityConclusion.STATIONARY:
    differenced, n_diffs = difference_until_stationary(random_walk)
    print(f"\nDifferenced {n_diffs} time(s):")
    print(f"  Joint conclusion: {check_stationarity(differenced).conclusion.name}")
```

## When to Test Stationarity

1. **Before lag selection**: PACF and the AR fits behind AIC and BIC assume stationarity.
2. **Before AR modeling**: AR models require it.
3. **Model diagnostics**: check that residuals are stationary.
4. **Feature engineering**: decide whether to difference.

## See Also

- [Lag Selection](lag_selection.md): requires a stationary series
- [Diagnostics](diagnostics.md): residual checks

## References

- Dickey & Fuller (1979). JASA 74(366), 427-431.
- Kwiatkowski et al. (1992). J. Econometrics 54, 159-178.
- Phillips & Perron (1988). Biometrika 75(2), 335-346.
