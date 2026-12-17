# Literature and public tools

**Audit date** 2026-12-08. **Tested checkout** `930c86a`, package metadata 2.3.0. The strongest case for temporalcv is the ability to combine inspectable sklearn-style folds, a boundary check, a signal diagnostic, persistence benchmarks, and forecast comparison in a single workflow. Four current libraries reproduced its fold schedule on the same task. Two conformal claims need attention before users rely on the advertised coverage. [README](../../../README.md) · [Gate implementations](../../../src/temporalcv/gates.py) · [Statistical tests](../../../src/temporalcv/statistical_tests.py)

## EXT-01 · Replace the feature matrix with a worked comparison

**Verified, medium priority.** The README describes competing horizon settings as manual and gives sktime a “Partial” for conformal prediction. A relative forecasting horizon is a first-class input to sktime. It also offers explicit conformal and Bonferroni-adjusted horizon modes. Darts exposes conformal model wrappers, and MLForecast documents calibration through historical windows. Users choosing a library need to know which objects the library returns, which observations it can see, and what interval it constructs. Presence of an API says little about coverage under dependence. [README comparison](../../../README.md#feature-comparison) · [sktime intervals](https://www.sktime.net/docs/api-reference/sktimeforecastingconformalconformalintervals/) · [Darts intervals](https://unit8co.github.io/darts/generated_api/darts.models.forecasting.conformal_models.html) · [MLForecast intervals](https://nixtlaverse.nixtla.io/mlforecast/docs/how-to-guides/prediction_intervals.html)

**Executed on identical forecast origins.** We used CPython 3.12.13, the latest stable versions reported by PyPI on the audit date, and a separate temporary environment for each external package. The local package ran from `src` in the scikit-learn environment. On one regularly spaced series with observations equal to their positions 0 through 19, each forecast used the last observed value. We scored leads three and four at each origin. Two intervening observations separate the last training row from the first scored outcome. Here an origin is the last observed response used for fitting. A supervised dataset with forward-shifted labels requires its own mapping from row positions to availability times. [Local split arithmetic](../../../src/temporalcv/cv.py#L787)

| Tested implementation | Parameters that produced the schedule | What the caller gets |
|---|---|---|
| temporalcv 2.3.0 checkout | `WalkForwardCV(n_splits=3, horizon=2, test_size=2)` | Train/test row indices. In this unshifted series, the first scored outcome is three periods after the last training row. [Implementation](../../../src/temporalcv/cv.py#L751) |
| scikit-learn 1.9.1 | `TimeSeriesSplit(n_splits=3, gap=2, test_size=2)` | The same indices from a manual excluded-row count. [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) |
| sktime 1.3.0 | `ExpandingWindowSplitter(initial_window=12, fh=[3,4], step_length=2)` and `NaiveForecaster(strategy="last")` | Indices plus forecast values if a forecaster is fitted on each training fold. The requested leads are explicit. [ExpandingWindowSplitter](https://www.sktime.net/docs/api-reference/sktimesplitexpandingwindowexpandingwindowsplitter/) |
| Darts 0.48.1 | `NaiveSeasonal(K=1).historical_forecasts` with `start=12, start_format="position", forecast_horizon=4, stride=2, retrain=True, last_points_only=False` | A four-step forecast path per origin. Retain its final two points. [Historical forecast implementation](https://unit8co.github.io/darts/_modules/darts/models/forecasting/forecasting_model.html) |
| MLForecast 1.1.0 | `MLForecast(models=[Persistence()], freq=1, lags=[1]).cross_validation(df, n_windows=3, h=4, step_size=2, refit=True)` | Prediction rows with series ID, cutoff and target timestamp. Retain the last two rows per cutoff. [MLForecast CV](https://nixtlaverse.nixtla.io/mlforecast/docs/how-to-guides/cross_validation.html) |

| Last training row | Scored outcomes | Persistence forecasts from all five |
|---:|---|---|
| 11 | 14, 15 | 11, 11 |
| 13 | 16, 17 | 13, 13 |
| 15 | 18, 19 | 15, 15 |

**Reproduction.** Install each pinned peer version from the table in its own environment. The core loop below reconstructs the local result. For scikit-learn and sktime, substitute the splitters in the table. For sktime, fit the listed forecaster to `pd.Series(y).iloc[train]` and call `predict(fh=[3,4])`. For Darts, pass `TimeSeries.from_values(y.astype(float))` to the listed call. For MLForecast, pass the frame and estimator below. A second MLForecast run with `LinearRegression` and lag one also returned the same cutoff/target pairs.

```python
import numpy as np
from temporalcv import WalkForwardCV

y = np.arange(20)
cv = WalkForwardCV(n_splits=3, horizon=2, test_size=2)
for train, test in cv.split(y):
    print(train[-1], test.tolist(), np.repeat(y[train[-1]], len(test)).tolist())
```

```python
import numpy as np
import pandas as pd
from mlforecast import MLForecast
from sklearn.base import BaseEstimator, RegressorMixin

class Persistence(RegressorMixin, BaseEstimator):
    def fit(self, X, y):
        self.last_ = np.asarray(y)[-1]
        return self

    def predict(self, X):
        return np.full(len(X), self.last_)

df = pd.DataFrame(dict(unique_id="a", ds=range(20), y=range(20)))
out = MLForecast(models=[Persistence()], freq=1, lags=[1]).cross_validation(
    df, n_windows=3, h=4, step_size=2, refit=True
)
print(out.groupby("cutoff").tail(2)[["cutoff", "ds", "Persistence"]])
```

The run establishes agreement on this grid, expanding refits, and this baseline. It does not measure throughput, probabilistic calibration, panel behavior, irregular timestamps or exhaustive feature parity. List additional peer capabilities only with a named public API and an identifiable version. Where a comparable feature cannot be established, mark it unverified.

### Financial cross-validation with skfolio

**Executed separately on skfolio 1.15.10.** For 20 ordered observations, five consecutive groups, two held-out groups per split and zero purge and embargo, both packages produced exactly the same ten train/test memberships. We compared the pairs as sets after concatenating skfolio’s two held-out groups within each split. The first split held out rows 0–7 and trained on rows 8–19. This procedure tests robustness across historical group combinations. A forecaster issuing predictions in time order would have lacked that later training data. [Local financial splitter](../../../src/temporalcv/cv_financial.py#L465) · [skfolio CombinatorialPurgedCV](https://skfolio.org/generated/skfolio.model_selection.CombinatorialPurgedCV.html)

There are **ten fitted splits** (choose two of five groups) and **four full-history test paths** (each group appears in four held-out pairs). skfolio returns `get_n_splits() == 10`, `n_test_paths == 4` and exposes `get_path_ids()` for assigning held-out predictions to paths. temporalcv returns one flat test-index array per split and calls the ten combinations “paths” in the public docstring. Correct that term and give both counts before interpreting the dispersion of backtest results. This fixture exercises the combinatorics with equally sized groups. Purging, embargo boundaries and uneven group sizes require their own comparisons. [Local example and path claim](../../../src/temporalcv/cv_financial.py#L488) · [skfolio path API](https://skfolio.org/generated/skfolio.model_selection.CombinatorialPurgedCV.html)

```python
import numpy as np
from skfolio.model_selection import CombinatorialPurgedCV as PeerCV
from temporalcv.cv_financial import CombinatorialPurgedCV as LocalCV

x = np.arange(20)
peer = PeerCV(n_folds=5, n_test_folds=2, purged_size=0, embargo_size=0)
local = LocalCV(n_splits=5, n_test_splits=2, purge_gap=0, embargo_pct=0)
peer_pairs = {(tuple(a), tuple(np.concatenate(b))) for a, b in peer.split(x)}
local_pairs = {(tuple(a), tuple(b)) for a, b in local.split(x)}
assert len(local_pairs) == 10 and local_pairs == peer_pairs
assert peer.n_test_paths == 4
```

## EXT-02 · Correct the adaptive conformal attribution

**Verified, high priority.** The README recommends `AdaptiveConformalPredictor` for distribution shift and its class docstring attributes the algorithm to Gibbs and Candès (2021). Equation 2 in that paper updates a **miscoverage probability** and applies the resulting probability to a score quantile function. The package adds a constant to an **absolute-residual threshold** and clamps at zero. With `alpha=.1, gamma=.05`, 20 calibration errors of one followed by an error of two moved the half-width from 1 to 1.045. Multiplying all errors by 100 moved it from 100 to 100.045. This test distinguishes the units of the update directly. [Implementation](../../../src/temporalcv/conformal.py#L515) · [README claim](../../../README.md#why-temporalcv) · [Gibbs and Candès, 2021, Eq. 2](https://papers.neurips.cc/paper_files/paper/2021/file/0d441de75945e5acbc865406fc9a2559-Paper.pdf#page=3) · [Existing issue 55](https://github.com/brandon-behring/temporalcv/issues/55)

The closest comparison is quantile tracking with a step size in score units. The projection at zero matters when scores tie there. Apply guarantees only after checking the paper's update, boundary conventions and assumptions against the implementation. The 2024 adaptive-step-size extension studies regret over local windows. SPCI models conditional score quantiles and derives asymptotic conditional coverage under its assumptions. These are separate methods and evaluation targets. Document the currently implemented rule and its units first. For an implementation advertised as 2021 ACI, test the evolving probability and interval against Eq. 2 on a fixed sequence, at two response scales, with repeated misses and ties. [Conformal PID Control, 2023, §1.1](https://proceedings.neurips.cc/paper_files/paper/2023/file/47f2fad8c1111d07f83c91be7870f8db-Paper-Conference.pdf#page=2) · [Gibbs and Candès, 2024](https://www.jmlr.org/papers/v25/22-1218.html) · [Xu and Xie, 2023](https://proceedings.mlr.press/v202/xu23r.html)

## EXT-03 · Split conformal loses the advertised finite-sample bound on accepted inputs

**Verified, high priority.** The upper cutoff of ordinary split conformal with absolute residuals uses rank `k = ceil((n + 1) * (1 - alpha))`. If k is n + 1, a method promising that bound needs an unbounded interval or a documented refusal for insufficient calibration data. The implementation accepts n=10 at 95%, caps the quantile at the largest observed score, and emits a warning that the guarantee holds. Exchangeability alone gives a new continuous score equal probability of each of the eleven ranks. Its chance of falling below the largest calibration score is exactly 10/11, about 90.9%. Enumerating every held-out rank from 1 to 11 using the public API confirmed ten covered. With n=20, alpha=.25 and calibration scores 1 through 20, the implementation instead returns 17 although k=16. This second error is conservative and unnecessarily widens the interval. [Calibration and warning](../../../src/temporalcv/conformal.py#L285) · [Existing simulation test](../../../tests/test_conformal.py#L223) · [Split-conformal rank definition](https://academic.oup.com/jrsssb/article/87/4/1100/8058684)

```python
import numpy as np
from temporalcv.conformal import SplitConformalPredictor

scores = np.arange(1, 12)
covered = []
for i, held_out in enumerate(scores):
    cal = SplitConformalPredictor(alpha=.05)
    cal.calibrate(np.zeros(10), np.delete(scores, i))
    covered.append(held_out <= cal.quantile_)
assert sum(covered) == 10
```

**Decision.** Fix the rank arithmetic and define the k=n+1 case explicitly. Test small n, feasible ranks, ties, and the threshold on either side of `1/(n+1)`. Audit other callers of the same quantile idiom separately. Even a corrected finite-sample rule needs exchangeable scores for its ordinary marginal guarantee. Time-series dependence and updating a model on calibration observations each require separate analysis. [Calibration implementation](../../../src/temporalcv/conformal.py#L313) · [Adaptive initialization](../../../src/temporalcv/conformal.py#L476) · [Xu and Xie](https://proceedings.mlr.press/v202/xu23r.html)

## EXT-04 · Make the leakage claim testable at the forecast origin

**Verified, high priority for documentation.** The September README correctly gives two interpretations of a signal-gate HALT. The same page says a horizon gap gives “no lag-feature contamination,” and opens with the assertion that standard CV shuffles. Scikit-learn's KFold defaults to ordered folds with no shuffle, but can still train on later observations. Bergmeir, Hyndman and Koo show conditions under which ordinary K-fold estimates are meaningful for purely autoregressive models with uncorrelated errors. The package should explain that a forward-only evaluation reproduces what a particular forecaster could have known at each origin. Rows separated by a gap cannot repair a feature already computed with future observations. [README](../../../README.md#why-temporalcv) · [Default KFold behavior](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.KFold.html) · [Bergmeir et al., 2018](https://robjhyndman.com/publications/cv-time-series/) · [Forecast evaluation pitfalls](https://doi.org/10.1007/s10618-022-00894-5)

We generated 160 observations of an AR(1) with coefficient .85, standard normal innovations from `np.random.default_rng(42)`, and initial value zero. With `y[1:]` as target, `LinearRegression`, default block permutation, 39 shuffles and gate seed 42, both a legitimate predictor `y[:-1]` and a leaked predictor `y[1:]` produced HALT with p=.025. One deterministic example establishes this ambiguity. It cannot estimate the size or power of the test. The add-one Monte Carlo p-value also makes the implementation's strict p<.05 unreachable with only 19 shuffles (minimum .05). The corresponding minimum for strict p<.01 is 100 shuffles. The docstring currently suggests 19 and 99. These minima determine attainable resolution. Dependence, effect size and the test statistic govern power. [Gate and claimed minima](../../../src/temporalcv/gates.py#L347) · [Decision rule](../../../src/temporalcv/gates.py#L668) · [Phipson and Smyth, 2010](https://doi.org/10.2202/1544-6115.1585) · [Romano and Tirlea on exchangeability and serial dependence](https://arxiv.org/abs/2009.03170)

**New evidence since September 8.** Jeon et al. (October 9, 2026) hold the target, chronological splits and models fixed while varying which observations a decomposition sees. On four hourly series, full-series decomposition materially changed forecast error. This supplies a reproducible teaching case for a failure the row-gap check cannot see. For the existing lag episode, declare the target timestamp and issue time before calling a rolling mean leaky. A trailing mean through today can be available for tomorrow’s forecast and unavailable for a forecast issued yesterday. Test causality by changing observations after issue time and verifying that the already-issued prediction and features do not change. [Jeon et al., experimental protocol](https://onlinelibrary.wiley.com/doi/10.1155/er/4433079) · [Lag leakage episode](../../knowledge/episodes/episode_01_lag_leakage.md) · [Boundary gate](../../../src/temporalcv/gates.py#L988)

Auer et al.'s CREF locks forecasts before outcomes arrive and delays scoring for sources subject to revision. This distinction applies to the package’s FRED loader, which requests observation dates with no vintage parameter. FRED's default real-time period is today. Label this loader as a retrospective view when using revised series. A prospective example should record issue time, release time, vintage and the cutoff used to score outcomes. The date argument alone cannot establish the historical information set. [CREF, NeurIPS 2026, protocol](https://cdn.amazon.science/9a/f3/797b15cf48f0971b7b506724351a/scipub-approval152129-47371840-cref-forecasting-benchmarks-for-the-age-of-agents.pdf#page=5) · [FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) · [Loader call](../../../src/temporalcv/benchmarks/fred.py#L149)

## EXT-05 · Separate benchmark results, metric definitions and inference targets

**High priority before publishing a model-ranking claim.** The repository's benchmark methodology acknowledges a single train/test split. One committed M4 report records six wins for Naive against SeasonalNaive_12, including yearly and quarterly data. A single period of 12 across frequencies and a raw MAE table give little evidence about ranking stability. Publish results by series, appropriate seasonal period, horizon and forecast origin. State how each unit contributes to the aggregate and show uncertainty at the unit of inference. Preserve the existing run for reproducibility. [M4 run](../../../benchmarks/results/run_00b8ab66/results.md) · [Repo benchmark limitations](../../benchmarks/methodology.md#limitations)

| Reference and status | Decision it informs |
|---|---|
| Shchur et al., fev-bench. Original preprint September 2025, revision November 4, 2026, listed at NeurIPS 2026. [Revision history](https://arxiv.org/abs/2509.26468) · [Author publication](https://www.amazon.science/publications/fev-bench-a-realistic-benchmark-for-time-series-forecasting) | Its 100 tasks span seven domains and include 46 with covariates. Adopt its practice of reporting win rates alongside skill and bootstrap uncertainty. Start with one pinned univariate task and one covariate task, using available-at-origin features. Document the resampling unit. A comprehensive leaderboard would answer a different question. |
| Grant, Mrazik and Satchell, peer-reviewed March 22, 2026. [Joint multi-horizon evaluation](https://doi.org/10.1002/for.70150) | The local DM function compares two loss series at a specified horizon. Say whether a claim is about lead four, a predeclared average over leads, or a vector of lead-specific differences. Pooling overlapping errors into a single stream can change the estimand and serial dependence. Keep joint inference a separate capability, with its own reference implementation and size tests. [Local DM contract](../../../src/temporalcv/statistical_tests.py#L657) |
| Hyndman and Koehler, peer-reviewed 2006. [MASE definition](https://doi.org/10.1016/j.ijforecast.2006.03.001) | MASE scales test errors by an in-sample naïve error. An out-of-sample head-to-head win against persistence requires evaluating both forecasts on the same test targets. Give training levels and seasonal period for MASE. MC-SS instead accepts changes and thresholds large moves. Give the threshold source, number of qualifying outcomes and errors relative to a no-change forecast. Freeze thresholds on training data when comparing results across windows. [Local MASE](../../../src/temporalcv/metrics/core.py#L330) · [MC-SS inputs](../../../src/temporalcv/metrics/__init__.py#L115) |
| Saleem et al., published December 3, 2026. [Forecast-origin phase support](https://www.mdpi.com/2571-9394/8/6/124) | Include a sensitivity check for which seasonal phases train and test origins actually cover. A fixed stride can repeatedly score the same phase. Summarize phase counts and rerun with an offset on a periodic fixture. The study concerns periodic support and cannot establish effects for every nonstationary series. |

## Evidence selection and limits

This was a targeted state-of-practice review conducted December 8, 2026. We searched the public web and scholarly indexes for combinations of “forecast origin leakage rolling evaluation,” “time series decomposition leakage 2026,” “real time forecasting benchmark agents,” “forecast evaluation multi horizon Diebold Mariano,” “adaptive conformal quantile tracking,” and the names of the four comparator APIs. We followed citations and cross-checked paper dates against author, publisher, or proceedings pages. We distinguished work first available before the September 8 checkout from a later publication or revision. Selection favored sources with an identifiable method, empirical comparison, guarantee, or API that could change a specific repository claim. Search-engine rankings, English-language coverage and the absence of a systematic bibliographic screen limit any claim to completeness.

We executed the common-origin comparison, two conformal arithmetic checks, and the signal-gate contrast. The intervals in competing products and the full external benchmarks were inspected through documentation and papers. The peer runs used a single univariate series, a synthetic persistence model, and default dependency resolution on the audit date. Their evidence supports comparisons of forecast timing on this example. Reassess the table against pinned releases when library APIs change.
