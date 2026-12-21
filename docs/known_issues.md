# Known issues

The functions below return a number or a decision that is wrong for some inputs, and most of them do so
without an error or a warning. The audits of 2026-12-08 found and measured each one; the
[audit records](https://github.com/brandon-behring/temporalcv/tree/main/docs/audits/2026-12-08) hold the
evidence scripts. Each defect is scheduled for a named release, and this page shrinks as they ship.

- **2.5.0** carries the small numeric fixes. Each ships with a reference test, and the CHANGELOG gives its
  old and new values.
- **2.6.0** carries the methods that are rewritten from their papers or delegated to `arch`.

The column "Until then" says how to avoid the defect with the current release. Issue numbers link to the
tracker; rows without one are tracked in the [release plan](https://github.com/brandon-behring/temporalcv/blob/main/docs/plans/active/2026-12-21_program_to_3.0.0.md).

## Fixed in 2.5.0

### Forecast comparison

| Function | What is wrong | Until then | Issue |
|---|---|---|---|
| `dm_test`, `cw_test` with `variance_method="self_normalized"` | The statistic lacks a factor of √n and is compared with the wrong critical values. At 5% it rejected 0 of 2,000 null samples, and its power falls as n grows | Use the default `variance_method="hac"` | [#78](https://github.com/brandon-behring/temporalcv/issues/78) |
| `pt_test` (2 classes) | The variance adds V(P*) where Pesaran and Timmermann subtract it. Size 0.1–1.1% at a nominal 5%: the test rarely rejects | Read a non-rejection as uninformative | [#79](https://github.com/brandon-behring/temporalcv/issues/79) |
| `gw_test` (h = 1) | The loss differential is demeaned, so the test cannot detect an unconditional difference (it rejects 1–2.5% of the time where DM rejects 91–100%) | Use `dm_test` for an unconditional difference | [#80](https://github.com/brandon-behring/temporalcv/issues/80) |
| `forecast_encompassing_test` (h > 1) | The statistic depends on the units of y, and rejects a true null 84% of the time at unit scale | Use h = 1 | [#82](https://github.com/brandon-behring/temporalcv/issues/82) |
| `compare_multiple_models` | It picks the best model, then tests it one-sided against the others: family-wise error 0.113 with two null models at a nominal 0.05 | Run two-sided `dm_test` for each pair and adjust the p-values with Holm's method | [#96](https://github.com/brandon-behring/temporalcv/issues/96) |
| `cw_test(loss="absolute")` | The Clark–West adjustment is defined for squared loss; with absolute loss the statistic depends on the units of y | Use `loss="squared"` | [#97](https://github.com/brandon-behring/temporalcv/issues/97) |
| `dm_test`, `cw_test`, `gw_test`, `forecast_encompassing_test`, `reality_check_test`, `spa_test`, `gap_sensitivity_analysis` | A misspelled option is accepted silently and takes the last branch: `alternative="two_sided"` returns a one-sided p-value (0.98 where the two-sided one is 0.03); `metric="MAE"` computes MSE | Spell options exactly as documented, for example `"two-sided"` and `"mae"` | [#94](https://github.com/brandon-behring/temporalcv/issues/94) |

### Conformal prediction and bootstrap

| Function | What is wrong | Until then | Issue |
|---|---|---|---|
| `SplitConformalPredictor` (and the initial quantile of `AdaptiveConformalPredictor` and `BellmanConformalPredictor`) | The cutoff is one rank too high. When ⌈(n+1)(1−α)⌉ > n the interval should be unbounded but is finite, and covers n/(n+1): 90.9% for a 95% target at n = 10 | Calibrate on at least 1/α − 1 points (19 at α = 0.05) | [#76](https://github.com/brandon-behring/temporalcv/issues/76) |
| `wild_cluster_bootstrap` | The interval is centred at zero rather than at the estimate, and the Webb weights have variance 7/6, not 1. The p-value is roughly valid | Use the p-value, not the interval | [#83](https://github.com/brandon-behring/temporalcv/issues/83) |
| `BootstrapUncertainty` | It covers 92.45% for a 95% target; about 1.7 of the 2.55 missing points come from the default `n_bootstrap=100` | Raise `n_bootstrap`, and expect some under-coverage even then (the method is replaced in 2.6.0) | — |
| `TimeSeriesBagger` | It draws a seed for each estimator and never passes it on, so a stochastic base model with `random_state=None` gives different results on every fit | Set the base model's own `random_state` | — |
| `FeatureBagging` | One strategy object shared by two baggers lets the second fit change the first bagger's predictions | Give each bagger its own strategy object | — |

### Metrics

| Function | What is wrong | Until then | Issue |
|---|---|---|---|
| `compute_crps` | It returns the mean of √(2·CRPS), not the CRPS (0.684 where the closed form gives 0.2337), and the score is improper | Use another CRPS implementation | [#84](https://github.com/brandon-behring/temporalcv/issues/84) |
| The point metrics (`compute_mae` and others) | A column of predictions, shape (n, 1), broadcasts against a flat target, shape (n,): two perfect predictions give MAE 1.0 | Pass 1-D arrays of equal length | [#98](https://github.com/brandon-behring/temporalcv/issues/98) |
| `compute_pr_auc` | With tied scores the result depends on the order of the rows (0.875 or 0.292 for the same pairs) | Use `sklearn.metrics.average_precision_score` | — |
| `compute_hit_rate` | A zero prediction counts as a hit: an all-zero predictor scores 1.0 | Drop rows whose prediction is zero | — |
| `compute_max_drawdown` | A loss in the first period is missed: returns [−0.2, 0, 0] give 0.0, not 0.2 | Prepend a zero return | — |
| `compare_to_baseline` | Direction accuracy is ranked as if lower were better: a model with accuracy 0.97 loses to one with 0.00 | Do not rank by direction accuracy | — |

### Cross-validation splitters

| Function | What is wrong | Until then | Issue |
|---|---|---|---|
| `TimeSeriesCrossValidator(expanding=False)` | The training window never slides, and `min_train_size` is not enforced. Both warn since 2.4.0 | Use `WalkForwardCV(window_type="sliding")`, whose windows are exact | [#62](https://github.com/brandon-behring/temporalcv/issues/62) |
| `WalkForwardCV` | It can yield fewer folds than `n_splits`, or an expanding first fold shorter than `window_size`. Both warn since 2.4.0, and will raise | Read the warnings | [#62](https://github.com/brandon-behring/temporalcv/issues/62) |
| `PurgedKFold`, `CombinatorialPurgedCV` | The embargo overlaps the purge band instead of following it, and is one row too large when `embargo_pct·n` overshoots in floating point (0.14% of cases; conservative) | Size `embargo_pct` with the overlap in mind | [#62](https://github.com/brandon-behring/temporalcv/issues/62) |

### Gates, diagnostics, regimes and lag selection

| Function | What is wrong | Until then | Issue |
|---|---|---|---|
| `run_gates_stratified(regimes="auto")` | It HALTs the exact oracle forecast on AR(1) data in 32 of 50 seeds at φ = 0.5, and in every seed at φ ≥ 0.9 | Do not read a HALT under `regimes="auto"` as evidence | [#85](https://github.com/brandon-behring/temporalcv/issues/85) |
| `check_against_ar1_bounds` | It WARNs on an exact oracle 97% of the time | Do not read its WARN as evidence | — |
| `gap_sensitivity_analysis` | When the model cannot be cloned it fits your own object, and the results depend on the order of `gap_range` | Pass an estimator that `sklearn.base.clone` accepts | — |
| `compute_dm_influence` | The last `n mod h` rows never enter a block, so a spike there flags every block instead | Use a length divisible by h | — |
| `create_regime_indicators` | Rows are flagged as a recent regime change when no changepoint exists, and NaN is labelled DOWN | Ignore the indicators when no changepoint was found | — |
| `classify_regimes_from_changepoints` | The default thresholds invert for a negative mean: −10 is LOW where +10 is MEDIUM | Pass `thresholds` computed on training data | — |
| `detect_changepoints_pelt` | The `"bic"` penalty ignores the variance (white noise at scale 100 gives 38 false changepoints out of 39 possible), and every breakpoint lies on a multiple of 5 | Standardise the series first; expect breakpoints rounded to multiples of 5 | — |
| `select_lag_aic`, `select_lag_bic` | Lag 0 is never considered, so on white noise the suggested gap is one lag too large (conservative) | None needed for leakage; the gap errs on the safe side | — |

## Fixed in 2.6.0

| Function | What is wrong | Until then | Issue |
|---|---|---|---|
| `spa_test`, `reality_check_test` | The SPA p-value recentres in the wrong direction and its labels are swapped: a clearly better model is never found significant (0 of 300 runs) | Use `arch.bootstrap.SPA` | [#81](https://github.com/brandon-behring/temporalcv/issues/81) |
| `pp_test` | It is a Dickey–Fuller regression with zero lags, not Phillips–Perron: size 0.091 at 5% with persistent errors, where arch's test has 0.025 | Use `arch.unitroot.PhillipsPerron`, or `adf_test` | [#93](https://github.com/brandon-behring/temporalcv/issues/93) |
| `dm_test` (h > 1) | The Bartlett weights over-reject: size 0.067–0.144 at 5% for n ≤ 200, and still 0.072–0.108 at n = 1,000 | Expect over-rejection at h > 1 | — |
| `gw_test` (h > 1) | It rejects 87–100% of the time under the null at h = 4 | Do not use it at h > 1 | [#80](https://github.com/brandon-behring/temporalcv/issues/80) |
| `pt_test` with `move_threshold` (3 classes) | The variance formula is ad hoc, not the published one | Use the 2-class test, and see its row above | [#79](https://github.com/brandon-behring/temporalcv/issues/79) |
| `AdaptiveConformalPredictor` | It adapts in the units of y, so its coverage depends on them (0.90, 0.84 and 0.54 across three scales after a variance shift) | Standardise y before fitting | [#55](https://github.com/brandon-behring/temporalcv/issues/55) |
| `BellmanConformalPredictor` | It does not recover after a break: late coverage 0.518 for a 0.90 target | Do not use it on data with breaks | — |
| `ResidualBootstrap` | It attenuates the autoregressive slope (mean ratio 0.611 with lagged y, 0.325 with exogenous X) | Use `MovingBlockBootstrap` | — |
| `gate_theoretical_bounds` | Its bound has no sampling margin: the Gaussian oracle HALTs 13–15% of the time at n = 200, and far more under non-Gaussian or AR(2) data | Read a HALT as a prompt to investigate, not as proof | — |
| HAC with `kernel="quadratic_spectral"` | The kernel's sum stops at the bandwidth, so the covariance can fail to be positive semi-definite | Use `kernel="bartlett"` | [#89](https://github.com/brandon-behring/temporalcv/issues/89) |
| The M4 benchmark table | 94.7% of its series are scored before M4's official forecast origin | Read the table as historical | [#99](https://github.com/brandon-behring/temporalcv/issues/99) |
