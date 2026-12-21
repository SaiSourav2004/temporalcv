# Known issues

The functions below return a number or a decision that is wrong for some inputs, and most of them do so
without an error or a warning. The audits of 2026-12-08 found and measured most of them; the
[audit records](https://github.com/brandon-behring/temporalcv/tree/main/docs/audits/2026-12-08) hold the
evidence scripts. This page shrinks as the fixes ship.

- **2.5.0** fixed the 29 entries that this page listed for it: in the forecast-comparison tests,
  conformal prediction and the bootstrap, the metrics, the splitters, the gates, the diagnostics and lag
  selection. The [changelog](https://github.com/brandon-behring/temporalcv/blob/main/CHANGELOG.md) gives
  the old and the new value of each on a stated case, and the reference the new value is tested against.
  Results computed with 2.4.1 or earlier can differ. Three entries were fixed in part, and what remains
  of them is in the table below: `BootstrapUncertainty`, the starting cutoff of the two adaptive
  conformal predictors, and `run_gates_stratified` on series with little persistence.
- **2.6.0 and 2.7.0** carry the rows below. Most are methods to be rewritten from their papers or
  delegated to `arch`. Which of the two releases takes a row is not fixed yet; a row that has an issue
  shows its release there.

The column "Until then" says how to avoid the defect with the current release. Issue numbers link to the
tracker; rows without one are tracked in the [release plan](https://github.com/brandon-behring/temporalcv/blob/main/docs/plans/active/2026-12-21_program_to_3.0.0.md).

## Open

| Function | What is wrong | Until then | Issue |
|---|---|---|---|
| `spa_test`, `reality_check_test` | The SPA p-value recentres in the wrong direction and its labels are swapped: a clearly better model is never found significant (0 of 300 runs) | Use `arch.bootstrap.SPA` | [#81](https://github.com/brandon-behring/temporalcv/issues/81) |
| `pp_test` | It is a Dickey–Fuller regression with zero lags, not Phillips–Perron: size 0.091 at 5% with persistent errors, where arch's test has 0.025 | Use `arch.unitroot.PhillipsPerron`, or `adf_test` | [#93](https://github.com/brandon-behring/temporalcv/issues/93) |
| `dm_test` (h > 1) | The Bartlett weights over-reject: size 0.067–0.144 at 5% for n ≤ 200, and still 0.072–0.108 at n = 1,000 | Expect over-rejection at h > 1 | — |
| `gw_test` (h > 1) | It rejects 87–100% of the time under the null at h = 4 | Do not use it at h > 1 | [#80](https://github.com/brandon-behring/temporalcv/issues/80) |
| `pt_test` with `move_threshold` (3 classes) | The variance formula is ad hoc, not the published one | Use the 2-class test | [#79](https://github.com/brandon-behring/temporalcv/issues/79) |
| `AdaptiveConformalPredictor` | It adapts in the units of y, so its coverage depends on them (0.90, 0.84 and 0.54 across three scales after a variance shift). It also starts from a cutoff one rank too high: 19 where split conformal takes 18, for residuals 1 to 19 at α = 0.1 | Standardise y before fitting | [#55](https://github.com/brandon-behring/temporalcv/issues/55) |
| `BellmanConformalPredictor` | It does not recover after a break: late coverage 0.518 for a 0.90 target. It starts from the same cutoff, one rank too high | Do not use it on data with breaks | — |
| `ResidualBootstrap` | It attenuates the autoregressive slope (mean ratio 0.611 with lagged y, 0.325 with exogenous X) | Use `MovingBlockBootstrap` | — |
| `gate_theoretical_bounds` | Its bound has no sampling margin: the Gaussian oracle HALTs 13–15% of the time at n = 200, and far more under non-Gaussian or AR(2) data | Read a HALT as a prompt to investigate, not as proof | — |
| HAC with `kernel="quadratic_spectral"` | The kernel's sum stops at the bandwidth, so the covariance can fail to be positive semi-definite | Use `kernel="bartlett"` | [#89](https://github.com/brandon-behring/temporalcv/issues/89) |
| The M4 benchmark table | 94.7% of its series are scored before M4's official forecast origin | Read the table as historical | [#99](https://github.com/brandon-behring/temporalcv/issues/99) |
| `gate_suspicious_improvement`, and `run_gates_stratified`, which applies it within each regime | It HALTs the best possible forecast of a series with little persistence, because that forecast improves on persistence by more than the 20% threshold. The conditional mean of an AR(1) is HALTed in 99–100% of series at coefficient 0.0 and in 34–43% at 0.3; with `regimes="auto"`, in 18% of series at coefficient 0.5 with 200 rows, and 4% with 500 | On a series with low autocorrelation, read a HALT as "better than persistence by more than 20%", not as leakage, or raise `threshold` | [#113](https://github.com/brandon-behring/temporalcv/issues/113) |
| `compare_horizons`, `compare_models_horizons` | They test one pair of error series at every horizon; only the bandwidth and the small-sample factor change with h. A "degrading" pattern or a first insignificant horizon can come from one series alone (47 of 400 seeds in the audit's case) | Compute the errors of each horizon and call `dm_test(..., h=h)` for each | [#118](https://github.com/brandon-behring/temporalcv/issues/118) |
| `BootstrapUncertainty` | With the 10,000 draws of 2.5.0 it covers 94.14% for a 95% target with 100 calibration residuals: the interval is the percentiles of the residuals, with no finite-sample correction | Use `SplitConformalPredictor` where the coverage must hold | — |
| `compute_pr_auc` | The area is a trapezoidal integral of the precision–recall curve, not average precision: 0.5244 against 0.5979 on one case of 40 rows | Use `sklearn.metrics.average_precision_score` where average precision is meant | — |
