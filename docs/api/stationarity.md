# Stationarity Tests

Unit root and stationarity tests with one result type, and a joint ADF + KPSS interpretation.

## Overview

`temporalcv.stationarity` wraps the unit root tests of statsmodels (ADF, KPSS) and of arch
(Phillips–Perron), and returns a `StationarityTestResult`
(`statistic`, `pvalue`, `is_stationary`, `test_name`, `lags_used`, `regression`, `critical_values`).
`check_stationarity` runs ADF and KPSS together and returns a `JointStationarityResult` with a
`conclusion` and a `recommended_action`.

## Tests

| Function | Null hypothesis | Notes |
|----------|-----------------|-------|
| `adf_test` | Unit root (non-stationary) | General purpose |
| `kpss_test` | Stationary | Complements ADF |
| `pp_test` | Unit root | Phillips–Perron Z-tau, computed by `arch.unitroot.PhillipsPerron`. Needs the `arch` extra |

Each function takes one series. An array that is not one-dimensional raises `ValueError`; through
2.4.1 a `(n, 2)` array was flattened into one series of `2n` values. A misspelled `regression`
raises `ValueError` naming the accepted codes.

## Phillips–Perron

`pp_test` needs arch: `pip install "temporalcv[arch]"`. Without it the function raises `ImportError`
naming the extra.

The test runs the Dickey–Fuller regression without lagged differences and corrects its t statistic
with a Newey–West estimate of the long-run variance. `bandwidth` is the number of lags of that
estimate; the default is arch's, `12 · (n / 100)^(1/4)` rounded up, and the result reports it as
`lags_used`.

```python
import numpy as np
from temporalcv.stationarity import pp_test

rng = np.random.default_rng(42)
random_walk = np.cumsum(rng.standard_normal(200))

result = pp_test(random_walk)
print(result.is_stationary, result.lags_used)     # False 15
print(pp_test(random_walk, bandwidth=4).lags_used)  # 4
```

Through 2.5.0 `pp_test` returned a Dickey–Fuller test with zero lags and no correction. On 1,000
unit-root series of 200 values whose differences are AR(1) with coefficient 0.8, that test
rejected the true unit root in 10.4% of series at a nominal 5%; the Phillips–Perron test rejects
in 2.9%.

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
