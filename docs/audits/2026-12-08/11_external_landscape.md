# External landscape: competitors, dependencies, integrations — temporalcv audit 2026-12-08
> Scope: the 2026 Python/R ecosystem that temporalcv competes with, depends on, or should integrate with; the README feature-comparison table; interoperability with current dependency releases · Commit: 55b87d9 · Auditor: Claude (subagent E) · Method: PyPI JSON / CRAN / GitHub API for every version and date; installed each peer at its latest version in scratch venvs and introspected its API; ran same-input numerical comparisons of temporalcv against statsmodels 0.15.0 and arch 9.0.0; WebFetch of vendor docs. All external facts accessed 2026-12-08.

## Summary
The ecosystem moved under temporalcv in 2026. **statsmodels 0.15.0 (2026-08-27) now ships a Diebold–Mariano test and a Pesaran–Timmermann test**, and statsmodels `main` has since added DM kernels/alternatives and a Clark–West test. **arch 9.0.0 (2026-11-11)** is the mature home for SPA/StepM/MCS, block bootstraps with Politis–White block lengths, and data-driven HAC bandwidths. Run on the same inputs, temporalcv's DM matches statsmodels. Its **PT statistic is about 0.70× the published one**: size 1.5% at nominal 5%. Its **SPA default p-value never rejected when one model had 25% lower MSE**; arch rejected in 71.5% of the same draws. Its `pp_test` is a plain Dickey–Fuller test. The README comparison table (README.md:64-74) is wrong in three places: sktime has no DM or PT test, sktime/Darts horizon handling is not "Manual", and sktime's splitters are not sklearn-compatible. It also leaves out statsmodels, arch, MAPIE and the new purged-CV package `purgedcv`. The defensible niche is narrow and real. It has four parts: horizon-parameterised **`BaseCrossValidator` splitters**, verified in `cross_validate`/`GridSearchCV` under sklearn 1.9.1; **leakage-suspicion gates**; **persistence-aware skill metrics**; and a **GW/CW/DM bundle wired to the folds**. Everything else should be delegated to the libraries above, not maintained in-house.

## Findings index
| ID | Severity | Confidence | One-line summary |
|---|---|---|---|
| EXT-01 | blocker | high | README feature table: wrong sktime/Darts cells; omits statsmodels, arch, MAPIE |
| EXT-02 | blocker | high | `pt_test` disagrees with PT-1992 and statsmodels 0.15: variance added, not subtracted |
| EXT-03 | blocker | high | `spa_test` default p-value has ~0 power; arch 9.0 does SPA/StepM/MCS correctly |
| EXT-04 | accepted-as-design | high | `dm_test` reproduces statsmodels 0.15 DM; keep it, add statsmodels as test oracle |
| EXT-05 | fix-recommended | high | `pp_test` is Dickey–Fuller with zero lags, not Phillips–Perron; arch has the real one |
| EXT-06 | fix-recommended | high | Block lengths/HAC bandwidths ignore dependence; borrow Politis–White and NW94 from arch |
| EXT-07 | fix-recommended | medium | Purged CV uses one integer gap, no label spans or path reconstruction |
| EXT-08 | fix-recommended | high | ACI is not Gibbs–Candès; MAPIE 1.6 has the α-update plus exchangeability tests |
| EXT-09 | fix-recommended | medium | Add adapters that take sktime/Darts/Nixtla backtest output into temporalcv tests |
| EXT-10 | accepted-as-design | high | Splitters interoperate with sklearn 1.9.1 (routing on/off); no 1.10.dev break seen |
| EXT-11 | fix-recommended | high | Python 3.10 is EOL and dropped upstream; `[changepoint]` has no 3.14 wheel |
| EXT-12 | minor-observation | medium | Benchmark loaders duplicate datasetsforecast/fev; adopt fev's reporting instead |
| EXT-13 | fix-recommended | medium | Positioning: own four things, delegate the rest; stop-maintaining list |

---

## 1. Dated landscape table (all versions from PyPI JSON / CRAN / GitHub API, accessed 2026-12-08)

"Open" = GitHub `open_issues_count`, which includes open PRs. "Rel/12mo" counts PyPI releases since 2025-12-08 (inflated by pre-releases for skfolio). Raw data: `$S/E/pypi_meta.tsv`, `$S/E/gh_meta.tsv`.

| Package | Latest · date | Relevant capability (verified how) | Overlap with temporalcv | Licence | Maintenance signal |
|---|---|---|---|---|---|
| scikit-learn | 1.9.1 · 2026-09-10 | `TimeSeriesSplit(n_splits, *, max_train_size, test_size, gap)`; gap/test_size since 0.24; no new temporal splitter in 1.9 or 1.10.dev [S1][S2][S3]. `permutation_test_score` permutes y (iid or within `groups`) [S4] | Splitters; shuffled-target primitive | BSD-3 | 5 rel/12mo; 2,174 open; requires Python ≥3.11 |
| sktime | 1.3.0 · 2026-11-08 | 11 temporal splitters (`ExpandingWindowSplitter(fh, initial_window, step_length)` etc.), `evaluate(..., return_data)`, `ConformalIntervals` (empirical, empirical_residual, conformal, conformal_bonferroni), `EnbPIForecaster`; stationarity/lag param-estimators; **no DM/PT** (installed-source grep) [S5][S6][S7] | CV, conformal | BSD-3 | 6 rel/12mo; 3,028 open; docs site still labelled v1.2.0 |
| Darts | 0.48.1 · 2026-10-16 | `historical_forecasts`/`backtest(forecast_horizon, stride, retrain, train_length, start, …)`, `output_chunk_shift`, `ConformalNaiveModel`, `ConformalQRModel`; stationarity/Granger helpers; **no DM** (introspected) [S8][S9][S10] | Backtesting, conformal | Apache-2.0 | 13 rel/12mo; 246 open; `u8darts` now a deprecated alias (0.41.0) |
| skforecast | 0.27.0 · 2026-11-11 | `TimeSeriesFold(steps, initial_train_size, …, gap, skip_folds, …)`, `OneStepAheadFold`, `backtesting_forecaster(interval_method='bootstrapping'\|'conformal')`, `backtesting_foundation` (introspected) [S11][S12] | Backtesting, conformal | BSD-3 | 10 rel/12mo; 23 open |
| statsforecast | 2.1.1 · 2026-07-16 | `cross_validation(h, df, n_windows, step_size, test_size, input_size, refit, prediction_intervals=ConformalIntervals(n_windows, h, method))` (introspected) [S13][S14] | Backtesting, conformal | Apache-2.0 | 2 rel/12mo; 206 open |
| mlforecast | 1.1.0 · 2026-07-10 | `cross_validation(df, n_windows, h, step_size, refit, …, prediction_intervals=PredictionIntervals(...))` (introspected) [S15] | Backtesting, conformal | Apache-2.0 | 5 rel/12mo; 48 open |
| neuralforecast | 3.4.0 · 2026-11-24 | `cross_validation` (doc page only, not introspected) [S16] | Backtesting | Apache-2.0 | 12 rel/12mo; 72 open |
| utilsforecast | 0.2.17 · 2026-10-05 | `evaluate(df, metrics, train_df, level, cutoff_col, …)`; losses incl. `mase`, `msse`, `rmae`, `scaled_crps`, `coverage`, `calibration`, `winkler_score`, `linex`; no forecast-comparison tests (introspected) [S17] | Metrics | Apache-2.0 | 2 rel/12mo; 36 open |
| MAPIE | 1.6.0 · 2026-10-19 | `TimeSeriesRegressor(method='enbpi'\|'aci')`, `update`, `adapt_conformal_inference(gamma)` updating α_t (`time_series_regression.py:329`), `BlockBootstrap`, `exchangeability_testing` (permutation tests, online martingales, risk monitoring) (introspected) [S18][S19] | Conformal (ACI, EnbPI) | BSD-3 | 6 rel/12mo; 53 open |
| crepes | 0.9.1 · 2026-06-12 | Conformal regressors/predictive systems, Mondrian; no time-series-specific method seen in its exports (introspected) [S20] | Conformal (generic) | BSD | 1 rel/12mo; last push 2026-07-08 |
| puncc | 0.9.3 · 2026-06-23 | SplitCP, CQR, CV+, EnbPI, AdaptiveEnbPI (docs show 0.9.1); **requires `numpy<2.0.0`** [S21] | Conformal | MIT | 3 rel/12mo; numpy pin is a red flag |
| online-cp / pyconformal / conformalopt | 0.4.0 · 2026-10-22 / 0.1.14 · 2026-12-07 / 0.1.0 · 2025-03-11 | Online conformal / tabular+time-series CP / online CP (PyPI summaries only) [S22] | Conformal | BSD / MIT / MIT | online-cp 9★; pyconformal repo created 2026-11-20 |
| skfolio | 1.15.10 · 2026-12-02 | `CombinatorialPurgedCV(n_folds, n_test_folds, purged_size, embargo_size)` with `n_test_paths`, `get_path_ids`, `optimal_folds_number`; `WalkForward(..., purged_size)`; works in `cross_val_score` (run) [S23] | Purged CV, CPCV | BSD-3 | frequent releases; 45 open |
| **purgedcv** (new 2026) | 1.0.6 · 2026-12-05 | Label-span purging via `prediction_times`/`evaluation_times`; `PurgedKFold`, `PurgedGroupKFold`, `WalkForwardSplit`, `CombinatorialPurgedCV` + `reconstruct_paths`, CSCV/PBO, deflated Sharpe, `audit_splitter`, `TemporalLeakageError` (introspected) [S24] | Purged CV, leakage audit | MIT | first release 2026-05-16; 32 releases; 63★, 2 open |
| mlfinlab | — (PyPI 404) | Proprietary; the public repo "exists for the sole purpose of providing users with an easy way to raise bugs" [S25] | Purged CV | proprietary | last push 2023-10-02 |
| mlfinpy | 0.1.2 · 2024-10-09 | Port of AFML tooling [S22] | Purged CV | MIT | 0 rel/12mo (stale) |
| arch | 9.0.0 · 2026-11-11 | `IID/Stationary/Circular/Moving/LocalBlockBootstrap`, `optimal_block_length`, `SPA`, `RealityCheck`, `StepM`, `MCS`; kernels Bartlett/Parzen/QS/Andrews/NeweyWest/…; `ADF/DFGLS/KPSS/PhillipsPerron/ZivotAndrews/VarianceRatio`. 9.0: SPA/StepM studentize by default; NW94 bandwidth now matches R `sandwich`; "last release that supports Python 3.10 and NumPy 1.x" [S26][S27] | HAC, bootstraps, SPA/RC, unit roots | NCSA | 1 rel/12mo (major); 40 open |
| statsmodels | 0.15.0 · 2026-08-27 | `tsa.stattools.diebold_mariano_test` (HLN option), `stats.diagnostic.pesaran_timmermann` (installed wheel + release notes); `main` adds DM `alternative`/`kernel` (PR 10755, merged 2026-11-16) and `clark_west_test` (PR 10756, merged 2026-11-17), unreleased [S28][S29][S30][S31] | DM, PT, CW, HAC, unit roots | BSD-3 | 2,889 open; 0.15 removed `old_names`, made `kpss(nlags=None)` raise |
| dieboldmariano | 1.1.0 · 2025-01-09 | DM only [S22] | DM | MIT | stale |
| feval | — (PyPI 404) | DM/GW/MCS (GitHub) [S32] | Tests | MIT | last push 2023-11-07 |
| macroforecast (new 2026) | 0.9.5 · 2026-06-26 | `dm_test`, `gw_test`, `clark_west_test`, ENC-NEW, PT/Anatolyev–Gerko, SPA, Reality Check, StepM, MCS, Giacomini–Rossi fluctuation [S33] | Forecast-comparison tests | MIT | 2★, 3 contributors, 43 open |
| model-confidence-set | 0.1.3 · 2024-10-21 | MCS [S22] | MCS | MIT | stale |
| R `forecast` | 9.0.2 · 2026-03-18 | `dm.test(e1, e2, alternative, h, power, varestimator=c("acf","bartlett"))` with HLN modification [S34] | DM (temporalcv's golden reference) | GPL-3 | CRAN |
| R `fable`/`fabletools` | 0.5.0 · 2026-01-23 / 0.8.0 · 2026-06-28 | `accuracy()`, `skill_score` (reference index) [S35] | Metrics | GPL-3 | CRAN |
| R `sandwich` | 3.1-3 · 2026-08-03 | `NeweyWest`, `kernHAC`, `lrvar`, `vcovBS` (CRAN HTML manual) [S36] | HAC | GPL-2\|3 | CRAN |
| R `multDM` / `MCS` / `forecastdom` / `conformalForecast` | 1.1.5 · 2025-03-08 / 0.2.1 · 2026-10-19 / 0.1.1 · 2026-11-01 / 0.2.1 · 2026-11-08 | Multivariate DM / Model Confidence Set / (un)conditional forecast dominance incl. GW / sequential conformal for time series (arXiv 2610.21648) [S37] | Tests, conformal | GPL | CRAN |
| deepchecks | 0.19.1 · 2024-12-15 | Train-test checks incl. Date Train Test Leakage Overlap/Duplicates, Train Test Samples Mix, Index Leakage, Feature Label Correlation Change [S38] | Leakage checks (tabular) | AGPL-3.0 | repo last push 2025-12-28; 272 open |
| evidently | 0.7.23 · 2026-09-11 | Drift, data quality, classification/regression metrics; **no** leakage or time-series CV metric on its all-metrics page [S39] | none | Apache-2.0 | 5 rel/12mo |
| ydata-profiling → fg-data-profiling | 4.18.4 · 2026-04-22 → 4.20.0 · 2026-09-11 | Data profiling; repo renamed `Data-Centric-AI-Community/fg-data-profiling` [S22] | none (leakage features not checked) | MIT | 332 open |
| Leakage static analysers | dataleaks 0.1.2 · 2026-09-06; LeakageDetector (arXiv 2503.14723, 2509.15971); leakray/leakaudit (0★, 2026) | Code-level leakage detection in scripts/notebooks [S40] | Complementary (static vs runtime) | MIT | nascent |
| Kapoor & Narayanan (2023) | Patterns, doi:10.1016/j.patter.2023.100804 | Leakage taxonomy + model info sheets [S41] | Conceptual basis for gates | — | — |
| fev / fev-bench | 0.10.0 · 2026-08-31; arXiv 2509.26468 v5 2026-11-04 | `Task` with rolling windows, `leaderboard()` with `skill_score` and `win_rate`; paper adds bootstrapped CIs over 100 tasks [S42][S43] | Benchmarks | Apache-2.0 | 4 rel/12mo |
| GIFT-Eval | GitHub only (PyPI 404); arXiv 2410.10393 | 97 configs; submissions declare `testdata_leakage`; GluonTS evaluation [S44] | Benchmarks | Apache-2.0 | push 2026-12-07 |
| Monash archive / TimeSeriesGym | arXiv 2105.06643 / 2505.13291 (NeurIPS 2025) | Dataset archive / ML-engineering-agent benchmark (34 challenges) [S45] | Benchmarks (indirect) | — | — |
| datasetsforecast / gluonts | 1.1.0 · 2026-10-27 / 0.17.0 · 2026-07-31 | M4/M5/Monash loaders used by `temporalcv[monash]`/`[gluonts]` [S22] | Loaders | MIT / Apache-2.0 | active |

---

## 2. Refreshed feature-comparison table

### 2a. Full matrix (for this audit; every cell sourced)

Legend: ✓ present · ✗ absent (searched the installed public API or vendor docs) · ~ partial · n/a not that kind of library. Bracketed keys resolve in the Sources list. "run" means I executed it; scripts are in `$S/E/`.

| Feature | temporalcv 2.3.0 | sklearn 1.9.1 | sktime 1.3.0 | Darts 0.48.1 | skforecast 0.27.0 | Nixtla (sf 2.1.1 / mlf 1.1.0) | statsmodels 0.15.0 | arch 9.0.0 | MAPIE 1.6.0 |
|---|---|---|---|---|---|---|---|---|---|
| Forecast horizon is a split parameter | ✓ `horizon` (cv.py:603) | ✗ `gap` only, user maps horizon→gap [S1] | ✓ `fh` offsets test window from cutoff [S6] | ✓ `forecast_horizon`; `output_chunk_shift` [S8][S9] | ✓ `steps` + explicit `gap` [S11] | ✓ `h`, `step_size`, `n_windows` [S13][S15] | n/a | n/a | n/a |
| Identical fold schedule for an h=2 example (run) | train≤11→test 14,15 | same with `gap=2` | same with `fh=[3,4]` | (not re-run; see 07 file) | same with `steps=2, gap=2` | (not re-run; see 07 file) | n/a | n/a | n/a |
| Splitters drop into `cross_validate`/`GridSearchCV` (run) | ✓ routing on and off | ✓ | ✗ `TypeError: split() got an unexpected keyword argument 'groups'` | n/a (own `TimeSeries` API) | ✗ `InvalidParameterError` | n/a (CV is a forecaster method) | n/a | n/a | ✓ accepts `BaseCrossValidator` as `cv` [S18] |
| Purge / embargo for overlapping labels | ~ one integer `purge_gap` + `embargo_pct` (cv_financial.py:304) | ✗ | ✗ none documented [S5] | ✗ | ✗ (no purge parameter in signature) | ✗ | n/a | n/a | n/a |
| Shuffled-target (permutation) test of a CV score | ✓ iid or block (gates.py:309) | ✓ `permutation_test_score`, iid or within groups [S4] | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ~ exchangeability tests on conformity scores [S19] |
| Packaged HALT/WARN/PASS leakage gates | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Conformal intervals | ✓ split, "adaptive", Bellman | ✗ | ✓ `ConformalIntervals`, `EnbPIForecaster` [S7] | ✓ `ConformalNaiveModel`, `ConformalQRModel` [S10] | ✓ `interval_method='conformal'` [S12] | ✓ `ConformalIntervals` / `PredictionIntervals` [S14][S15] | ✗ | ✗ | ✓ split, CV+, CQR, EnbPI [S18] |
| ACI as published (α_t update, Gibbs & Candès 2021) | ✗ threshold updated in y-units (conformal.py:515-526; issue #55) | ✗ | ✗ not among `ConformalIntervals` methods | ✗ not found | ✗ not found | ✗ not found | ✗ | ✗ | ✓ (`time_series_regression.py:329`) |
| Diebold–Mariano | ✓ HAC or self-normalised | ✗ | ✗ (installed-source grep) | ✗ | ✗ | ✗ (utilsforecast has losses only) | ✓ [S28] | ✗ | ✗ |
| Pesaran–Timmermann | ✓ but mis-specified variance (EXT-02) | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ [S29] | ✗ | ✗ |
| Clark–West / Giacomini–White | ✓ / ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | CW on `main`, unreleased [S31] / ✗ | ✗ | ✗ |
| SPA / Reality Check / StepM / MCS | SPA (defective, EXT-03), RC / ✗ / ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ all four [S26] | ✗ |
| Data-driven block length (Politis–White) | ✗ n^(1/3) rule | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ `optimal_block_length` [S26] | ✗ |
| MASE | ✓ | ✗ | ✓ | ✓ `mase`, `msse` | not checked | ✓ `mase`, `msse` [S17] | ✗ | ✗ | ✗ |
| Persistence-move skill (MC-SS, move-conditional) | ✓ | ✗ | not found | not found | not found | not found | ✗ | ✗ | ✗ |

Purged CV outside the columns: skfolio ✓ CPCV with integer `purged_size`/`embargo_size` and path reconstruction [S23]; purgedcv ✓ label-span purging, CPCV, path reconstruction, PBO and deflated Sharpe [S24].

### 2b. Which current README claims (README.md:64-74) are wrong or unsupported

| README cell | Verdict | Evidence |
|---|---|---|
| Horizon-derived gap: sktime "Manual" | **Wrong.** sktime's `fh` places the test window relative to the cutoff. `fh=[3,4]` reproduces `WalkForwardCV(horizon=2)` exactly. | run (section 2a); [S6] |
| Horizon-derived gap: Darts "Manual" | **Unfair.** `historical_forecasts(forecast_horizon=…)` and model-level `output_chunk_shift` encode the horizon. | [S8][S9]; signature introspected |
| Horizon-derived gap: sklearn "Manual¹" | **Fair.** One integer either way, but sklearn makes the user translate horizon to `gap`. | [S1] |
| Leakage gates: all ✗ | **Fair for "packaged gates".** It hides that sklearn's `permutation_test_score` is the shuffled-target primitive and accepts temporalcv splitters (run: p=0.010). `docs/plans/reference/ecosystem_gaps.md:12` says "Shuffled target test ❌ Python", which is false. | [S4]; `$S/E/tc_interop.py` |
| Conformal: sktime "Partial" | **Undersells.** `ConformalIntervals` has four methods, including Stankeviciute et al.'s Bonferroni variant, plus `EnbPIForecaster`. | [S7]; installed source `sktime/forecasting/conformal.py:143-147` |
| Conformal: Darts ✓ | **Correct** (`ConformalNaiveModel`, `ConformalQRModel`). | [S10] |
| Conformal: temporalcv ✓ | **Needs a caveat.** The "adaptive" predictor is not the published ACI (EXT-08). | conformal.py:515-526 |
| sklearn-compatible API: sktime ✓ | **Misleading for splitters.** The estimators are sklearn-like, but sktime splitters raise `TypeError` inside `cross_val_score`. | run: `$S/E/sk_interop.py` |
| Statistical tests (DM, PT): sktime "Partial" | **Wrong.** sktime 1.3.0 has no DM or PT test. Its `param_est` family covers stationarity, lag order and seasonality only. | installed-source grep; `all_estimators("param_est")` |
| Missing column | **Omission.** statsmodels 0.15.0 ships DM and PT. arch ships SPA/StepM/MCS. MAPIE ships ACI/EnbPI. These are the tools a reader should compare against. | [S26][S28][S29][S18] |

### 2c. README-ready replacement (proposed text)

```markdown
| | temporalcv | scikit-learn | sktime | Darts | statsmodels / arch | MAPIE |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| Forecast horizon is a split parameter | ✓ `horizon` | `gap` (you compute it) | ✓ `fh` | ✓ `forecast_horizon` | n/a | n/a |
| Splitters work in `cross_validate` / `GridSearchCV` | ✓ | ✓ | ✗ | n/a (own API) | n/a | n/a |
| Purging / embargo for overlapping labels | ✓ (fixed horizon) | ✗ | ✗ | ✗ | n/a | n/a |
| Shuffled-target test of a CV score | ✓ block or iid | ✓ `permutation_test_score` (iid) | ✗ | ✗ | ✗ | ~ exchangeability tests |
| Pre-flight leakage-suspicion gates | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Conformal intervals | ✓ | ✗ | ✓ | ✓ | ✗ | ✓ (incl. ACI) |
| DM / PT tests | ✓ | ✗ | ✗ | ✗ | ✓ statsmodels ≥ 0.15 | ✗ |
| SPA / MCS | see note | ✗ | ✗ | ✗ | ✓ arch | ✗ |
| Persistence-aware skill (MC-SS) | ✓ | ✗ | MASE only | MASE only | ✗ | ✗ |

Versions compared: scikit-learn 1.9.1, sktime 1.3.0, Darts 0.48.1, statsmodels 0.15.0, arch 9.0.0, MAPIE 1.6.0 (checked 2026-12-08).
For purged CV with variable label horizons see also skfolio and purgedcv.
```
Keep "SPA" out of the temporalcv column until EXT-03 is fixed.

---

## 3. Findings

### EXT-01: README feature table has wrong cells and omits the real comparators

**Axis:** Big-picture coherence
**File(s):** `README.md:64-74`; `docs/plans/reference/ecosystem_gaps.md:7-23,29-42`
**Severity:** blocker
**Confidence:** high
**Evidence:** Section 2b. Key runs: `$S/E/sk_interop.py`:
```
sktime ExpandingWindowSplitter(fh=[3,4]): sklearn cross_val_score FAILS -> TypeError: BaseSplitter.split() got an unexpected keyword argument 'groups'
skforecast TimeSeriesFold(steps=2,gap=2): sklearn cross_val_score FAILS -> InvalidParameterError ...
```
Fold schedules: temporalcv `WalkForwardCV(horizon=2,test_size=2)`, sklearn `TimeSeriesSplit(gap=2,test_size=2)`, sktime `ExpandingWindowSplitter(fh=[3,4])` and skforecast `TimeSeriesFold(steps=2,gap=2)` all give `[(11,[14,15]), (13,[16,17]), (15,[18,19])]`.

**Observation**: The README credits sktime with "Partial" DM/PT support; sktime 1.3.0 has none. It calls sktime and Darts horizon handling "Manual", yet both take the horizon as a first-class argument. It gives sktime a ✓ for sklearn compatibility, but sktime splitters fail inside sklearn CV. It omits statsmodels 0.15 (DM, PT), arch (SPA/MCS/bootstraps) and MAPIE (ACI). `ecosystem_gaps.md` claims "No solution anywhere" for a shuffled-target test, but `sklearn.model_selection.permutation_test_score` is one. It also names `dieboldmariano` and `feval` as the DM alternatives, though `feval` is not on PyPI and was last pushed 2023-11-07.

**Reasoning**: The table is the first comparative claim a prospective user reads. Two cells overstate temporalcv's edge, one is factually wrong, and the omissions hide the libraries a careful reader will find within minutes. That costs credibility the gates framework depends on.

**Options**: A. Replace with the README-ready table in 2c, versions and date included. B. Drop the table and keep a prose "When to use something else" section. C. Status quo.
**Recommendation**: A. It keeps temporalcv's real advantages: sklearn drop-in splitters, gates and MC-SS. Re-date the table at every release. Also update `ecosystem_gaps.md`, or mark it superseded.

### EXT-02: `pt_test` disagrees with Pesaran–Timmermann (1992) and statsmodels 0.15

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), Q4, P3).** Option A stands for the 2-class test, which ships in 2.3.2 with statsmodels parity. The recommendation to keep the 3-class mode as a labelled exploratory extension is superseded. The owner chose to repair and replicate it (Q4). The source is Pesaran and Timmermann (1992), §2, pp. 462–463: the m×m test with a multinomial delta-method variance. The 2009 paper is a different test (canonical-correlation tests of independence). Placement: 2.4.0, with a replication of a published contingency-table result.

**Axis:** Correctness
**File(s):** `src/temporalcv/statistical_tests.py:1716-1727` (2-class variance), `:1751` (p-value)
**Severity:** blocker
**Confidence:** high
**Evidence:** Code:
```python
var_p_hat = p_star * (1 - p_star) / n_effective                                   # 1720
term3 = 4 * p_y_pos * p_x_pos * (1 - p_y_pos) * (1 - p_x_pos) / n_effective       # 1723
var_p_star = term1 + term2 + term3                                                # 1724
var_total = var_p_hat + var_p_star                                                # 1727
```
Monte Carlo, 2,000 reps, n=100, Gaussian actuals, predictions with correlation ρ, one-sided 5% (`$S/E/pt_power.py`, dev313 venv):
```
rho=0.0: rejection temporalcv=0.015 statsmodels=0.053  median stat ratio tc/sm=0.702
rho=0.2: rejection temporalcv=0.143 statsmodels=0.333  median stat ratio tc/sm=0.702
rho=0.4: rejection temporalcv=0.592 statsmodels=0.826  median stat ratio tc/sm=0.702
```
Primary source: Pesaran & Timmermann (1992), JBES 10(4):461-465, doi:10.1080/07350015.1992.10509922 (Crossref-verified). The research-kb chunk `5b87f2dd-…` (p. 3) frames S_n as a Hausman-type statistic with P̂* efficient. That gives Var(P̂−P̂*) = V(P̂) − V(P̂*). statsmodels 0.15 implements `v_hat - w_hat` (`statsmodels/stats/diagnostic.py:368`, installed wheel).

**Observation**: temporalcv **adds** V̂(P̂*) to V̂(P̂) instead of subtracting it. Its cross term is O(1/n) instead of the paper's O(1/n²). With balanced signs the denominator roughly doubles, so the statistic shrinks by 1/√2 (observed ratio 0.702).

**Reasoning**: The test is conservative. Size is 1.5% at nominal 5%, and power at ρ=0.2 is under half the reference's. Users conclude "no directional skill" when the published test finds it. A reference implementation now ships in a hard dependency, so the discrepancy can be checked by anyone with temporalcv installed.

**Options**: A. Fix the 2-class variance to PT (1992) and add a statsmodels-oracle test, with `statsmodels>=0.15` imported conditionally in tests. B. Delegate 2-class PT to `statsmodels.stats.diagnostic.pesaran_timmermann` when available, keeping 3-class as the temporalcv extension. C. Status quo.
**Recommendation**: A now, with B's oracle test. The 3-class mode uses an acknowledged ad hoc "×4" variance (`:1686`). Keep it labelled exploratory, as its docstring already says. The statistics auditor (04) should confirm and own the fix.

### EXT-03: SPA default p-value has ~zero power; arch 9.0 does SPA/StepM/MCS correctly

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E5, Q2).** Option A is confirmed by measurement. A prototype written from Hansen (2005) matches arch 9.0 within Monte Carlo error (largest gap −0.0014 ± 0.0007), and the owner chose delegation (Q2). The wrapper must handle four points that this finding does not list:
> - White's RC needs `RealityCheck(studentize=False)`, because arch studentizes by default.
> - arch does not floor the statistic at 0.
> - arch's default block length is √n, against temporalcv's n^(1/3).
> - MCS needs a choice between the R rule and the max rule.
>
> Placement: 2.4.0.

**Axis:** Correctness / Big-picture coherence
**File(s):** `src/temporalcv/statistical_tests.py:3217-3392` (`spa_test`), `:3059` (`reality_check_test`), `:1882` (`compare_multiple_models`, pairwise DM + Bonferroni)
**Severity:** blocker
**Confidence:** high
**Evidence:** `$S/E/spa_power.py`, 200 reps, n=250, 499 bootstraps, benchmark plus three competitors (one equal or better, two clearly worse), rejection at 5%:
```
delta=0.0 : temporalcv {pvalue:0.0, pvalue_consistent:0.03, pvalue_lower:0.0} | arch {lower:0.07, consistent:0.07, upper:0.015}
delta=0.25: temporalcv {pvalue:0.0, pvalue_consistent:0.59, pvalue_lower:0.0} | arch {lower:0.715, consistent:0.715, upper:0.505}
```
Code: `recenter = max(0.0, √n·d̄/σ̂)` is **added** to the bootstrap statistic (`:3363`). Hansen (2005, doi:10.1198/073500105000000063) subtracts g(d̄) from the resampled mean. The "lower" variant recentres every model by the single minimum mean (`:3368`). The observed statistic is not floored at 0 (`:3330`).

**Observation**: The documented "recommended" `pvalue` and the "liberal" `pvalue_lower` both rejected 0 of 200 times when a competitor had 25% lower MSE. Only `pvalue_consistent`, which is actually the Reality-Check-style upper bound, has power, close to arch's `upper`. This independently confirms STAT-11 in `03-statistical-validity.md` (same folder, other audit run), which used a dominating-model example.

**Reasoning**: arch 9.0 provides `SPA` (lower/consistent/upper, studentised by default since 9.0), `RealityCheck`, `StepM` and `MCS`, with a stationary bootstrap and automatic block length [S26][S27]. Maintaining a second, wrong SPA has negative value. Pairwise DM with Bonferroni in `compare_multiple_models` is also a weaker substitute for MCS (Hansen, Lunde & Nason 2011, doi:10.3982/ECTA5771).

**Options**: A. Make `spa_test`/`reality_check_test` thin wrappers over `arch.bootstrap` (optional extra `temporalcv[inference]`), mapping result fields, and add `model_confidence_set` the same way. B. Fix the recentring in-house and add a same-input arch oracle test. C. Deprecate both and point to arch.
**Recommendation**: A. arch is NCSA-licensed, actively maintained (9.0.0 on 2026-11-11) and already in the dev environment. Pin `arch>=9.0`, because 9.0 changed SPA's default studentization and therefore its p-values [S27]. Until then, remove SPA from README and docs claims.

### EXT-04: `dm_test` reproduces statsmodels 0.15 — keep it, add statsmodels as oracle

**Axis:** Domain methodology
**File(s):** `src/temporalcv/statistical_tests.py:657-960`
**Severity:** accepted-as-design
**Confidence:** high
**Evidence:** `$S/E/compare_dup.py` (AR(1), n=200; statsmodels with `lags=h-1, harvey_adj=True`):
```
DM h=1: temporalcv stat=2.088118 p=0.038060 | statsmodels(lags=h-1) stat=2.088118 p=0.038060
DM h=3: temporalcv stat=2.138291 p=0.033712 | statsmodels(lags=h-1) stat=2.137952 p=0.033740
DM statsmodels default lags=6 stat=2.141767
```

**Observation**: At h=1 the two agree to six decimals. At h=3 they agree to four significant figures; I did not investigate the residual difference. statsmodels' **default** bandwidth is `max(h−1, ⌈T^{1/3}⌉)`, not DM's h−1 [S28]. temporalcv's h−1 default follows the original paper and R `forecast::dm.test`. temporalcv adds a self-normalised variance option and one-sided alternatives. statsmodels gains `alternative`/`kernel` only in unreleased `main` [S30].

**Reasoning**: DM is no longer unique to temporalcv, but this implementation is correct and wired to gates and folds. Keeping it is defensible.

**Options**: A. Keep it, add a parametrised oracle test against `statsmodels.tsa.stattools.diebold_mariano_test(lags=h-1, harvey_adj=True)`, and document the bandwidth-default difference. B. Replace it with the statsmodels call.
**Recommendation**: A. Mention in the docs that statsmodels ≥ 0.15 offers the same test with a different default bandwidth. Users comparing the two must otherwise reconcile different p-values themselves.

### EXT-05: `pp_test` is Dickey–Fuller with zero lags, not Phillips–Perron

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S17, Q2, Q4).** Option A is adopted: an arch wrapper in 2.4.0, accepted on parity with `arch.unitroot.PhillipsPerron`. The owner chose delegation (Q2) and replication (Q4). The fallback to option C is not needed, because arch becomes the optional extra that the wrappers for SPA, Reality Check, MCS and PP share.

**Axis:** Correctness
**File(s):** `src/temporalcv/stationarity.py:282-345` (call at `:328`)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** The code says: "statsmodels doesn't have a dedicated PP test, but we can approximate using ADF with maxlag=0". Run (`$S/E/pp_cmp.py`, random walk with MA(1) innovations, n=399):
```
temporalcv pp_test stat=-0.6421 p=0.8612 | plain DF(maxlag=0) stat=-0.6421 | arch PhillipsPerron tau stat=-1.1790 p=0.6859 lags=17
```

**Observation**: The function returns the plain DF statistic with `test_name="PP"`. It applies no Newey–West correction. `arch.unitroot.PhillipsPerron` exists, and sktime wraps it as `StationarityPhillipsPerron`.

**Reasoning**: DF without augmentation or a PP correction is mis-sized under serially correlated innovations, the case PP exists for. Labelling it "PP" with a Phillips & Perron (1988) citation misleads users. `check_stationarity` callers inherit the problem; I did not trace them.

**Options**: A. Call `arch.unitroot.PhillipsPerron` when arch is installed; otherwise raise `ImportError` with install advice. B. Implement the PP Z-tau correction in-house. C. Rename it `df_test` and deprecate `pp_test`.
**Recommendation**: A, falling back to C if no optional arch dependency is wanted. Do not ship a test under a name it does not implement.

### EXT-06: Block lengths and HAC bandwidths ignore dependence; borrow arch's selectors

**Axis:** Domain methodology
**File(s):** `src/temporalcv/inference/block_bootstrap_ci.py:103-134`; `src/temporalcv/gates.py:546`; `src/temporalcv/statistical_tests.py:3181,3335`; `src/temporalcv/bagging/strategies/block_bootstrap.py:115`; `…/stationary_bootstrap.py:152`; `…/residual_bootstrap.py:206`; `src/temporalcv/hac.py:312-355`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** Runs (`compare_dup.py`, plus an inline bandwidth script in the dev313 venv):
```
block length n=100 AR(0.9): temporalcv n^(1/3)=4 | arch Politis-White stationary=12.83 circular=14.69
block length n=500 AR(0.9): temporalcv n^(1/3)=7 | arch Politis-White stationary=20.15 circular=23.07
AR(0.0) n=500: temporalcv newey_west=7 andrews=3  | arch 9.0 Bartlett NW94 auto bandwidth=0.14
AR(0.5) n=500: temporalcv newey_west=7 andrews=11 | arch 9.0 Bartlett NW94 auto bandwidth=8.94
AR(0.9) n=500: temporalcv newey_west=7 andrews=37 | arch 9.0 Bartlett NW94 auto bandwidth=15.32
```
Politis & White (2004), doi:10.1081/ETC-120028836 (Crossref-verified); arch `optimal_block_length` [S26].

**Observation**: Every bootstrap and block-permutation default uses n^{1/3}, whatever the persistence. Persistent series are exactly the high-ACF(1) series temporalcv targets. `optimal_bandwidth(method="newey_west")` returns floor(T^{1/3}). That is not the Newey–West (1994) automatic selector; the docstring at `hac.py:325-328` concedes it is a heuristic. arch 9.0's NW94 bandwidth "now matches the R package sandwich" [S27].

**Reasoning**: n^{1/3} is a rate, not a constant. At ρ=0.9 the data-driven block is about 3× longer. Blocks that are too short under-represent dependence, which shrinks bootstrap CIs and makes block permutations closer to iid. That inflates gate HALT rates on legitimately persistent series. Separately, STAT-07 / issue #59 report a floating-point cube-root off-by-one in the same expressions.

**Options**: A. Add `block_size="auto"` backed by `arch.bootstrap.optimal_block_length` (optional dependency), and rename the HAC heuristic `"cube_root"` with `"newey_west"` mapped to arch's NW94 when available. B. Port Politis–White (about 60 lines) in-house with an arch oracle test. C. Status quo, documented.
**Recommendation**: A for bandwidths and block lengths. Keep the n^{1/3} rule only as an explicit, correctly named option.

### EXT-07: Purged CV uses one integer gap, with no label spans or path reconstruction

**Axis:** API design / Domain methodology
**File(s):** `src/temporalcv/cv_financial.py:260-334` (`PurgedKFold`), `:465-630` (`CombinatorialPurgedCV`; "number of paths is C(n_splits, n_test_splits)" at `:498`; "[T1] De Prado (2018), Chapter 7.4" at `:496`)
**Severity:** fix-recommended
**Confidence:** medium
**Evidence:** Variable label horizons (geometric, median 4, max 27; N=600, K=6), counting training rows whose label span overlaps a test label span (`$S/E/purge_tc.py`, `purge_pc.py`):
```
temporalcv PurgedKFold purge_gap= 4 (median): leaking rows closed-span=29 half-open=22; mean train=493.3
temporalcv PurgedKFold purge_gap= 9 (p90):    leaking rows closed-span=4  half-open=2;  mean train=485.0
temporalcv PurgedKFold purge_gap=27 (max):    leaking rows closed-span=0  half-open=0;  mean train=455.0
purgedcv  PurgedKFold label spans:            leaking rows closed-span=9  half-open=0;  mean train=490.5
```
skfolio `CombinatorialPurgedCV(n_folds=6, n_test_folds=2)` reports `n_splits=15, n_test_paths=5` (run). purgedcv documents `n_paths = C(n_splits-1, n_test_groups-1)` and cites AFML "chapter 12 section 12.4" (`purgedcv/_paths.py:4,45`).

**Observation**: temporalcv can only purge a constant index distance. With variable horizons, such as triple-barrier labels, users choose between leaking (median gap) and discarding about 7% more training rows than needed (max gap). purgedcv purges by each row's own label span with zero leaks under its half-open convention. temporalcv calls the C(N,k) splits "paths". Two independent implementations reserve "paths" for the C(N−1,k−1) reconstructed backtest paths, and temporalcv offers no path reconstruction, which is CPCV's purpose. The Chapter 7.4 citation for CPCV also differs from purgedcv's 12.4; I could not check the book itself.

**Reasoning**: Purged CV is the area where a 2026 competitor (purgedcv, MIT, sklearn-compatible, 32 releases since May 2026) and a mature one (skfolio) now exceed temporalcv's scope. temporalcv's advantage is that it raises on emptied folds. purgedcv's `PurgedKFold` docstring says excess folds are left empty and "handle empty arrays gracefully".

**Options**: A. Accept an optional per-sample label end (`t1`) array, purge by span overlap, add `CombinatorialPurgedCV.reconstruct_paths(...)`, and fix the terminology. B. Keep the integer gap, document the variable-horizon limitation, fix the terminology, and point to skfolio/purgedcv for spans and paths. C. Status quo.
**Recommendation**: B now, because it is cheap and honest. Consider A only if financial ML is a target audience; otherwise this module is duplication.

### EXT-08: ACI isn't Gibbs–Candès; MAPIE 1.6 has the α-update plus exchangeability tests

**Axis:** Domain methodology / API design
**File(s):** `src/temporalcv/conformal.py:365-526` (`AdaptiveConformalPredictor.update`, `:521-526`); `README.md:60`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** temporalcv: `self._current_quantile = max(0.0, self._current_quantile + update)`, with `update = ±gamma·…`, i.e. the threshold moves in units of y (`:526`). MAPIE 1.6.0 installed source: `new_alpha_t = alpha_t + gamma * (alpha_0 - is_not_bounded)` and then `np.clip(new_alpha_t, 0, 1)` (`mapie/regression/time_series_regression.py:329-330`), which is the published miscoverage update. MAPIE 1.6.0 also exports `mapie.exchangeability_testing` (`PermutationTest`, `SequentialMonteCarloTest`, `OnlineMartingaleTest`, `RiskMonitoring`) [S19]. Open issue #55 already tracks the ACI discrepancy; `07-literature-and-public-tools.md` EXT-02 demonstrates it.

**Observation**: The README recommends this class for distribution shift "(Gibbs & Candès 2021)", but a maintained, BSD-licensed implementation of the published update exists in MAPIE. MAPIE also ships exchangeability tests, which check the assumption temporalcv's README warns about.

**Reasoning**: An "adaptive" predictor that is scale-dependent and not the published method should not carry the citation. Exchangeability testing is a natural new gate: before trusting split-conformal coverage, test calibration scores with a conformal test martingale.

**Options**: A. Re-implement the α_t update with an oracle test against MAPIE on a fixed sequence. B. Point users to `MapieTimeSeriesRegressor(method="aci")` and keep temporalcv's split predictor plus coverage diagnostics. C. Add `gate_exchangeability` wrapping MAPIE's online martingale test (optional dependency).
**Recommendation**: A or B, plus C. C fits the gates framework and is the most distinctive integration on offer.

### EXT-09: Add adapters that take framework backtest output into temporalcv's tests

**Axis:** API design / Big-picture coherence
**File(s):** `src/temporalcv/compare/adapters/` (only `statsforecast_adapter.py:56` and `multi_series.py`)
**Severity:** fix-recommended
**Confidence:** medium
**Evidence:** Output shapes (run, `$S/E/nixtla_cv.py`):
```
statsforecast cross_validation columns: ['unique_id', 'ds', 'cutoff', 'y', 'Naive', 'SeasonalNaive']
sktime evaluate(return_data=True) columns: [..., 'cutoff', 'y_train', 'y_test', 'y_pred']
```
mlforecast and neuralforecast `cross_validation` use the same long format [S15][S16]. Darts `historical_forecasts(last_points_only=False)` returns one forecast series per origin [S8]. The existing `StatsforecastAdapter` runs on statsforecast 2.1.1 (`fit_predict` smoke test, run).

**Observation**: Most practitioners backtest inside a framework. temporalcv currently expects raw error arrays or its own fold loop, and its only framework adapter re-fits statsforecast models itself.

**Reasoning**: The value temporalcv adds after a backtest is DM/GW/CW, MC-SS and the gates. A `from_cv_frame(df, cutoff_col, target_col, model_cols, horizon_col=None)` adapter turns a Nixtla, sktime or Darts backtest into temporalcv inputs, grouped per horizon and per origin. That makes temporalcv a complement to those frameworks, not a rival. The sklearn side already works, so it only needs documentation: temporalcv splitters run inside `permutation_test_score` (EXT-10).

**Options**: A. One generic long-format adapter, plus thin `from_sktime_evaluate` and `from_darts_historical_forecasts` helpers, with optional-dependency tests. B. Document the pandas recipe only. C. Status quo.
**Recommendation**: A, with the generic adapter first. Do not build per-framework model wrappers; the frameworks already do that well.

### EXT-10: Splitters interoperate with sklearn 1.9.1; no 1.10.dev break seen

**Axis:** API design
**File(s):** `src/temporalcv/cv.py:603,984,1200,1366`; `src/temporalcv/cv_financial.py:260,465,633`
**Severity:** accepted-as-design
**Confidence:** high
**Evidence:** `$S/E/tc_interop.py` (dev313: sklearn 1.9.1, numpy 2.5.5):
```
sklearn 1.9.1 routing=True WalkForwardCV: cross_validate 4 folds, GridSearchCV ok
sklearn 1.9.1 routing=True CombinatorialPurgedCV: cross_validate 10 folds, GridSearchCV ok
... (all 8 splitter × routing combinations OK)
sklearn permutation_test_score with temporalcv splitter: score=0.988 p=0.010
```
The sklearn 1.9 changelog has no `BaseCrossValidator`/splitter changes [S2]. The 1.10.dev0 changelog (in development, December 2026) adds a single-value-group warning to `permutation_test_score` and stops forcing `y` into X's array namespace in CV utilities. Neither breaks a `BaseCrossValidator` subclass [S3].

**Observation**: Subclassing `BaseCrossValidator` is the right design. It is the property sktime and skforecast splitters lack (EXT-01), and it carries through metadata routing.

**Reasoning**: The design holds up against current sklearn and gives temporalcv its clearest point of difference.

**Options**: Keep it. Add a CI job against sklearn nightly to catch 1.10 changes early.
**Recommendation**: Keep it. Mention `permutation_test_score(cv=WalkForwardCV(...))` in the gates docs as the iid baseline that `gate_signal_verification(permutation="block")` extends.

### EXT-11: Python 3.10 is EOL and dropped upstream; `[changepoint]` has no 3.14 wheel

**Axis:** Security+safe defaults (supply chain) / Style+consistency
**File(s):** `pyproject.toml:7` (`requires-python = ">=3.10"`), `:27-29` (classifiers list 3.10-3.12 only), `:66` (`changepoint = ["ruptures>=1.1"]`)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** Python 3.10 reached end-of-life on 2026-10-01 [S46]. `requires_python` on PyPI: scikit-learn 1.9.1 `>=3.11`, numpy 2.5.5 `>=3.12`, pandas 3.1.2 `>=3.11`, sktime 1.3.0 `>=3.11`, darts 0.48.1 `>=3.11`. The arch 9.0 notes say "9.0 is the last release that supports Python 3.10 and NumPy 1.x" [S27]. ruptures 1.1.10 (2025-09-10) has `requires_python <3.14,>=3.9` and no cp314 wheel. On Python 3.14, pip resolves `ruptures>=1.1` to the **sdist** of 1.1.9 (2023-12-11), which needs a compiler:
```
$ pip install --dry-run "ruptures>=1.1"   (Python 3.14.4)
Would install numpy-2.5.5 ruptures-1.1.9 scipy-1.18.1
```
statsmodels 0.15 behavioural changes were checked and are safe here: `kpss(nlags=None)` now raises, but `stationarity.py:256` maps `None` to `"auto"` (run under pypi230: p=0.1). The `old_names` removal is covered by PR #54 (other auditors).

**Observation**: The declared floor and the classifiers no longer match the ecosystem. Users on 3.10 are frozen at older sklearn and numpy, while 3.13 and 3.14, which the audit venvs actually run, are not advertised.

**Reasoning**: Supporting an EOL interpreter costs CI time and pins test matrices to old dependency stacks. Missing classifiers make the package look unmaintained on newer Pythons.

**Options**: A. At the next minor release, raise to `>=3.11`, add 3.13/3.14 classifiers, and document that `[changepoint]` needs a compiler on 3.14 until ruptures ships wheels. B. Keep 3.10 with a sunset note. C. Status quo.
**Recommendation**: A. The CI auditor (07) should confirm the test matrix.

### EXT-12: Benchmark loaders duplicate datasetsforecast/fev; adopt fev's reporting instead

**Axis:** Big-picture coherence
**File(s):** `src/temporalcv/benchmarks/` (`fred.py`, `gluonts.py`, `m5.py`, `monash.py`, `base.py`); `pyproject.toml:57-60`
**Severity:** minor-observation
**Confidence:** medium
**Evidence:** fev 0.10.0 (2026-08-31) defines `Task`s with rolling windows and a `leaderboard()` reporting `skill_score` and `win_rate` [S42]. The fev-bench paper (v5, 2026-11-04) adds bootstrapped CIs over 100 tasks [S43]. GIFT-Eval labels submissions by `testdata_leakage` [S44]. datasetsforecast 1.1.0 (2026-10-27) already backs `temporalcv[monash]`.

**Observation**: temporalcv maintains its own loader layer on top of loaders that already exist. The benchmark question it should answer is a different one: how temporalcv's gates and tests behave on standard tasks.

**Reasoning**: Loaders are commodity, and maintaining them gains nothing. fev's reporting of win rate plus skill with bootstrap CIs is a better template for the repo's M4 claim; `07-literature-and-public-tools.md` EXT-05 makes the same point.

**Options**: A. Keep loaders thin and optional; publish a fev-task example that runs WalkForwardCV, DM and MC-SS. B. Deprecate loaders in favour of fev/datasetsforecast. C. Status quo.
**Recommendation**: A.

### EXT-13: Positioning: own four things, delegate the rest

**Axis:** Big-picture coherence
**File(s):** `README.md:52-60`, `src/temporalcv/__init__.py:1-13`, module inventory (`hac.py` 765 lines, `statistical_tests.py` 3,425, `conformal.py` 1,626, `cv_financial.py` 900, `stationarity.py` 489, `inference/` 827, `metrics/` 3,894)
**Severity:** fix-recommended
**Confidence:** medium
**Evidence:** EXT-02 through EXT-08, plus the landscape table. Leakage tooling: deepchecks has date-overlap and duplicate checks for tabular splits, but its last release was 2024-12-15 and it is AGPL-3.0 [S38]. evidently has no leakage metric [S39]. 2026 leakage tools are static code analysers or 0-star repos [S40]. Kapoor & Narayanan (2023) provide the taxonomy [S41]. GW in Python appears only in stale feval (2023) and young macroforecast (2★) [S32][S33]; statsmodels and arch lack it.

**Observation**: Unique and defensible today:
1. sklearn-native, horizon-parameterised temporal splitters, verified in `cross_validate`, `GridSearchCV` and `permutation_test_score`.
2. A packaged, time-series-aware leakage-suspicion workflow: block-permutation signal gate, suspicious-improvement and boundary gates, HALT/WARN/PASS. Its primitives exist elsewhere; the packaging does not.
3. Persistence-aware skill (MC-SS, move-conditional metrics).
4. GW and CW in a maintained package, wired to the folds. CW loses uniqueness when statsmodels next releases.

Duplicative of mature tools: SPA/RC (arch, and temporalcv's is wrong), HAC kernels and bandwidths (arch, statsmodels, R sandwich), block and stationary bootstraps (arch), unit-root wrappers (statsmodels/arch; `pp_test` mislabelled), ACI/EnbPI (MAPIE), purged CV and CPCV (skfolio, purgedcv), generic point and interval metrics (utilsforecast, darts, sktime), and dataset loaders.

**Reasoning**: Every duplicated module is surface area that has produced correctness bugs (EXT-02, -03, -05, -08; issues #55, #59) and competes with better-resourced projects. The unique parts are what users cannot get elsewhere.

**Options**: A. Stop maintaining list: delegate `spa_test`/`reality_check_test`, bootstraps, block length, HAC bandwidth and `pp_test` to arch (optional extra); delegate ACI to MAPIE or fix it; freeze generic metrics; document skfolio/purgedcv for label-span purging; deprecate in-house loaders. Keep and harden splitters, gates, persistence metrics, DM/GW/CW/PT with oracle tests. B. Keep everything and add oracle tests for each duplicated piece. C. Status quo.
**Recommendation**: A over two minor releases with deprecation warnings. Proposed README positioning statement:

> **temporalcv is an evaluation layer for time-series models, not a forecasting framework.** It gives scikit-learn users (1) drop-in cross-validators that take your forecast horizon instead of a hand-computed gap, and that work inside `cross_validate`, `GridSearchCV` and `permutation_test_score`; (2) pre-flight *gates* that flag results too good to be true — a HALT means "investigate", not "leakage"; (3) persistence-aware skill scores for sticky series; and (4) forecast-comparison tests (Diebold–Mariano, Giacomini–White, Clark–West, Pesaran–Timmermann) wired to those folds. Already backtesting in sktime, Darts, skforecast or Nixtla? Keep doing that and pass the out-of-sample errors to temporalcv. For multiple-model inference (SPA, MCS) and block bootstraps use `arch`; for adaptive conformal intervals use MAPIE or your framework's conformal wrapper.

---

## Sources (all accessed 2026-12-08)
- [S1] https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html (1.9.1)
- [S2] https://scikit-learn.org/stable/whats_new/v1.9.html
- [S3] https://scikit-learn.org/dev/whats_new/v1.10.html (1.10.dev0)
- [S4] https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.permutation_test_score.html
- [S5] https://www.sktime.net/en/stable/api_reference/split.html and https://www.sktime.net/docs/api-reference/split/ (site shows v1.2.0; API verified on installed 1.3.0)
- [S6] https://www.sktime.net/docs/api-reference/sktimesplitexpandingwindowexpandingwindowsplitter/
- [S7] https://www.sktime.net/en/stable/api_reference/auto_generated/sktime.forecasting.conformal.ConformalIntervals.html · https://www.sktime.net/en/stable/api_reference/auto_generated/sktime.forecasting.enbpi.EnbPIForecaster.html
- [S8] https://unit8co.github.io/darts/quickstart/00-quickstart.html (historical_forecasts / backtest)
- [S9] https://unit8co.github.io/darts/generated_api/darts.models.forecasting.sklearn_model.html (`output_chunk_shift`)
- [S10] https://unit8co.github.io/darts/generated_api/darts.models.forecasting.conformal_models.html
- [S11] https://skforecast.org/latest/api/model_selection · https://skforecast.org/latest/user_guides/backtesting
- [S12] https://skforecast.org/latest/user_guides/probabilistic-forecasting-conformal-prediction
- [S13] https://nixtlaverse.nixtla.io/statsforecast/docs/tutorials/crossvalidation.html
- [S14] https://nixtlaverse.nixtla.io/statsforecast/docs/tutorials/conformalprediction.html
- [S15] https://nixtlaverse.nixtla.io/mlforecast/docs/how-to-guides/cross_validation.html · https://nixtlaverse.nixtla.io/mlforecast/docs/how-to-guides/prediction_intervals.html
- [S16] https://nixtlaverse.nixtla.io/neuralforecast/docs/capabilities/cross_validation.html (HTTP 200 only; content not read)
- [S17] https://nixtlaverse.nixtla.io/utilsforecast/evaluation.html
- [S18] https://mapie.readthedocs.io/en/stable/api/regression/
- [S19] https://mapie.readthedocs.io/en/stable/api/exchangeability-testing/
- [S20] https://crepes.readthedocs.io/en/latest/
- [S21] https://deel-ai.github.io/puncc/regression.html (docs 0.9.1); PyPI requires_dist `numpy<2.0.0`
- [S22] PyPI JSON `https://pypi.org/pypi/<package>/json` for each package named (raw: `$S/E/pypi_meta.tsv`)
- [S23] https://skfolio.org/generated/skfolio.model_selection.CombinatorialPurgedCV.html
- [S24] https://eslazarev.github.io/purged-cross-validation/ · https://github.com/eslazarev/purged-cross-validation
- [S25] https://github.com/hudson-and-thames/mlfinlab (README)
- [S26] https://arch.readthedocs.io/en/latest/bootstrap/generated/arch.bootstrap.optimal_block_length.html · https://arch.readthedocs.io/en/latest/multiple-comparison/generated/arch.bootstrap.SPA.html · …/arch.bootstrap.MCS.html · …/arch.bootstrap.StepM.html
- [S27] https://github.com/bashtage/arch/releases/tag/v9.0.0 · https://bashtage.github.io/arch/changes.html
- [S28] https://www.statsmodels.org/stable/generated/statsmodels.tsa.stattools.diebold_mariano_test.html
- [S29] https://www.statsmodels.org/stable/generated/statsmodels.stats.diagnostic.pesaran_timmermann.html · https://www.statsmodels.org/stable/release/version0.15.0.html
- [S30] https://github.com/statsmodels/statsmodels/pull/10755 · https://www.statsmodels.org/dev/generated/statsmodels.tsa.stattools.diebold_mariano_test.html
- [S31] https://github.com/statsmodels/statsmodels/pull/10756 · https://www.statsmodels.org/dev/generated/statsmodels.tsa.stattools.clark_west_test.html
- [S32] https://github.com/ogrnz/feval
- [S33] https://macroforecast.readthedocs.io/en/stable/_sources/reference/tests.md.txt · https://github.com/NanyeonK/macroforecast
- [S34] https://pkg.robjhyndman.com/forecast/reference/dm.test.html · https://cran.r-project.org/package=forecast
- [S35] https://fabletools.tidyverts.org/reference/index.html · https://cran.r-project.org/package=fable
- [S36] https://cran.r-project.org/web/packages/sandwich/refman/sandwich.html
- [S37] https://cran.r-project.org/package=multDM · https://cran.r-project.org/package=MCS · https://cran.r-project.org/package=forecastdom · https://cran.r-project.org/package=conformalForecast · arXiv 2610.21648
- [S38] https://docs.deepchecks.com/stable/tabular/auto_checks/train_test_validation/index.html · …/plot_date_train_test_leakage_overlap.html
- [S39] https://docs.evidentlyai.com/metrics/all_metrics
- [S40] https://pypi.org/project/dataleaks/ · https://arxiv.org/abs/2503.14723 · https://arxiv.org/abs/2509.15971 · https://github.com/tpong-dev/leakray · https://github.com/TilakSharma07/leakaudit
- [S41] Kapoor & Narayanan, "Leakage and the reproducibility crisis in machine-learning-based science", Patterns (2023), doi:10.1016/j.patter.2023.100804 (Crossref)
- [S42] https://github.com/autogluon/fev
- [S43] https://arxiv.org/abs/2509.26468 (v1 2025-09-30, v5 2026-11-04)
- [S44] https://github.com/SalesforceAIResearch/gift-eval · arXiv 2410.10393
- [S45] https://forecastingdata.org/ · arXiv 2105.06643 · arXiv 2505.13291
- [S46] https://devguide.python.org/versions/

## Open questions
- Does the README's "DM test golden values R `forecast::dm.test()` ✓ Match" hold for `h>1`? `dm.test` defaults to `varestimator="acf"`, while temporalcv uses Bartlett weights. The two coincide only at h=1. Which reference setting produced the golden values?
- Should arch become an optional extra (`temporalcv[inference]`) or a hard dependency? arch 9.0 is the last release supporting Python 3.10 and NumPy 1.x, which interacts with EXT-11.
- Is financial ML (purged CV, CPCV) an intended audience? If not, EXT-07 option B with eventual deprecation is cheaper than reaching parity with purgedcv and skfolio.
- The same folder holds `07-literature-and-public-tools.md`, which also uses the `EXT-` prefix (EXT-01…05). The integrator should disambiguate IDs.

## What I didn't look at
- **Darts and Nixtla schedules** were not re-run for the fold-schedule row. I rely on `07-literature-and-public-tools.md`'s executed comparison and my own API introspection.
- **Conformal coverage** of the peers (sktime, Darts, skforecast, Nixtla, MAPIE) was not measured; only API presence was verified.
- **neuralforecast, crepes, puncc, online-cp, pyconformal, conformalopt** were checked via PyPI or docs pages only; I did not install or introspect them. puncc could not be co-installed with the other peers because of its `numpy<2.0.0` pin.
- **MAPIE with a temporalcv splitter as `cv`** was not tested.
- **R packages** were not executed; versions come from CRAN index pages and signatures from reference pages.
- **Leakage tools** (deepchecks, LeakageDetector, dataleaks, leakray) were not installed or run; capabilities come from docs and search results. The deepchecks maintenance status conflicts between third-party trackers; I used PyPI and the GitHub API.
- **pandas 3.x interoperability** of `temporalcv[pandas]` code paths was not checked.
- **Correctness of temporalcv's generic metrics** (Sharpe, Calmar, CRPS, Winkler, etc.) against utilsforecast or darts was not cross-checked.
- **The h=3 DM discrepancy** (4th significant figure vs statsmodels) was not traced.
- **The PT 1992 formula** came from the research-kb chunk with equations undecoded, plus the Hausman argument on p. 3 and statsmodels' implementation. I did not read the typeset equation directly.
- **AFML (López de Prado 2018) chapter numbering** for CPCV was not verified against the book; research-kb has no copy.
- **Low-floor environment:** `temporalcv` failed to import (ImportError) in the low310 venv; that belongs to other auditors and was not investigated here.
