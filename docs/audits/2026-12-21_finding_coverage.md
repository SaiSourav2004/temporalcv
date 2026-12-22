# Audit findings of 2026-12-08: where each one stands on 2026-12-21

This page answers [#119](https://github.com/brandon-behring/temporalcv/issues/119): does every finding of
the [2026-12-08 audits](2026-12-08/00_index.md) that asks for a fix have a release that fixed it, a place in
a coming release, or a recorded decision not to act? Two findings turned out to have none of the three, and
were found by accident during the 2.5.0 work (05 CVG-09, now #113, and 04 STAT-08, now #118). This page
checks the rest.

**What is listed.**
- Every finding of the audit files 03 to 09 whose severity is `blocker` or `fix-recommended`. Those files
  use four levels: `blocker`, `fix-recommended`, `minor-observation` and `accepted-as-design`. The last two
  are not listed, except a finding that the [synthesis](2026-12-08/16_cross_audit_synthesis.md) raised
  (16 §8).
- The findings that the synthesis adopted from the two other audits (16 §6) and that have no finding of
  their own in 03 to 09.

**What "state" means.** Each finding has exactly one:
- **fixed in a release:** the CHANGELOG or the code on `main` shows it. "2.5.0" is merged on `main`
  (`05f5083`) and not yet tagged on the day of this page; its release is PR #120.
- **scheduled:** a row of the roadmap's release tables ([14 §2](2026-12-08/14_roadmap.md#2-releases)) or
  an open issue holds it. The roadmap's names map to versions as the
  [program plan](../plans/active/2026-12-21_program_to_3.0.0.md) says: its 2.4.0 is now 2.6.0 and 2.7.0.
- **decided not to act:** a decision of 16 §5 or a paragraph of the synthesis says so.
- **no coverage:** none of the above. For these the "Where" column says whether the defect is still on
  `main`, and how that was checked. An issue is drafted for each in the pull request that added this page.

**A finding with several parts** has the state of its main defect. Where one part is fixed or scheduled and
another has no coverage, the "Where" column says which, and the summary lists the finding under "Parts
without coverage".

**What was checked, and how far.** A state of "fixed" rests on the CHANGELOG or on the code of `main`, not
on a new run of the audit's script, unless the row gives numbers. A "Still so on `main`" rests on the
command or the lines the row names, run or read on 2026-12-21 at `05f5083`. Where a row says "not
re-checked" or "not re-run", that part is unknown.

The 2026-12-08 directory is a frozen record and is not changed by this page.

## Counts

| State | Findings |
|---|---|
| fixed in a release | 64 |
| scheduled | 43 |
| decided not to act | 1 |
| no coverage | 28 |
| **all** | **136** |

## Summary

**28 of 136 findings have no coverage.** For 26 of them the part that was checked is still on `main`. The
other two: 09 CLAR-01 is a proposal for the structure of the docs, not a defect; and the claim about
double_ml_time_series was not found in the file checked.

| Kind | Findings without coverage |
|---|---|
| Returns a wrong number or a wrong decision | 03 CODE-08, CODE-16 · 04 STAT-21 · 05 CVG-04, CVG-07, CVG-10, CVG-14, CVG-26 |
| A hazard in the code that returns nothing wrong by itself | 03 CODE-11, CODE-17 · 16 G18 |
| The documentation claims more than the code does | 04 STAT-15 · 05 CVG-13 · 08 DOC-10, DOC-12, DOC-13, DOC-14 · 09 CLAR-03, CLAR-07 |
| A test or a CI step that cannot fail for the right reason | 06 TEST-03, TEST-05, TEST-06, TEST-07 · 07 CI-02, CI-03 |
| Records and structure | 07 CI-09 · 09 CLAR-01 · 16 double_ml_time_series |

**Parts without coverage.** These findings are fixed or scheduled in their main part, and one part of each
has no roadmap row and no issue:

| Finding | The part without coverage |
|---|---|
| 03 CODE-09 | The reprs that omit parameters, and the three return types of `predict_interval` |
| 03 CODE-19 | A snapshot test of the public signatures |
| 04 STAT-09 | No row and no issue names it. It is listed as scheduled because #81 replaces the two functions it is about; #81 cites 04 STAT-04 only |
| 05 CVG-11 | The default threshold of MC-SS, which is taken from the evaluation data |
| 07 CI-04 | Python 3.13 and later, and macOS, in the CI matrix |
| 07 CI-05 | A written support policy |
| 07 CI-08 | A `garch` extra and a `Changelog` URL in `pyproject.toml` |
| 08 DOC-05 | The README's "5% ± 2%" for the Type I error rate, where the test accepts 2% to 10% |
| 08 DOC-09 | `docs/guide/common_pitfalls.md:338` names `compare_to_naive`, which does not exist |

**Scheduled without an open issue.** These rest on a roadmap row alone:
- 04 STAT-07 (`dm_test` at h > 1), 04 STAT-13 and 16 G14 (`BellmanConformalPredictor`), 05 CVG-08
  (`gate_theoretical_bounds`), 16 G5 (`ResidualBootstrap`) and 16 G6 (`BootstrapUncertainty`). All are on
  the Known issues page.
- The 3-class `pt_test` (what remains of 04 STAT-02) and `gw_test` at h > 1 (what remains of 04 STAT-03;
  16 E3). The Known issues page links #79 and #80 for them, and both issues are closed.
- The refactoring of `guardrails.py`, and the scaler and the "MASE" of `examples/10` (16 X14).

### Wrong numbers and decisions that the Known issues page does not list

The [Known issues page](../known_issues.md) is read here as it stands in PR #120 (branch `release/2.5.0`).
It says that it lists the functions that return a wrong number or decision. These findings are of that
kind, are not fixed, and are not on it:

| Finding | Function | What it returns | State |
|---|---|---|---|
| 05 CVG-04 | `CrossFitCV(test_size=…)` | Test indices beyond the data (rows 90 to 119 of 100), and fewer folds than `get_n_splits()` says, without a warning | no coverage |
| 05 CVG-10 | `gate_residual_diagnostics` | HALT for zero-mean residuals that are autocorrelated: 33.5% of runs at ρ = 0.6 and 68.5% at ρ = 0.9, against 6.0% at ρ = 0 | no coverage |
| 05 CVG-14 | `create_regime_indicators` with changepoints | Flags built from a detection on the whole series, so a row's feature depends on later rows | no coverage |
| 05 CVG-26 | `gate_temporal_boundary` | PASS for a negative or zero `horizon`, and for a negative `extra_gap` that cancels the horizon | no coverage |
| 05 CVG-07 | `WalkForwardCV()` with its default `test_size=1` | Every R² score is NaN under scikit-learn's `cross_val_score` | no coverage |
| 04 STAT-21 | `moving_block_bootstrap` with its default block length | A 95% interval for the mean that covers 63.5% at φ = 0.9 (200 rows) | no coverage |
| 03 CODE-16 | The comparison runner's checkpoints | A stored result is reused by the dataset's name alone, so a run with other models or settings can return the earlier result | no coverage |
| 03 CODE-08 | `check_temporal_splitter` under `python -O` | A shuffled `KFold` passes, because the checks are `assert` statements | no coverage |
| 04 STAT-09 | `reality_check_test`, `spa_test` | `statistic` and `individual_statistics` are √n too large, and a non-positive variance becomes 1e-10 without a warning. The page's row for these functions names the recentring only | scheduled (by #81, which does not name it) |
| 16 X11, X12 | The comparison runner | It pools all series before the DM test, and uses a seasonal period of 12 for every frequency. The page's row for the M4 table names the forecast origins only, and the runner is public | scheduled (#99) |
| 04 STAT-19 | Tests that use a HAC variance with an automatic bandwidth | Rejection in 8% to 15% of runs at a nominal 5% for persistent series. The audit's numbers; not re-run here | scheduled (#56) |

**Since this check (2026-12-21, commit `24d6c8e` of PR #120).** The release's Known issues page now lists
all of them: nine new rows (the eight findings without coverage, and 04 STAT-19 under #56), and two more
defects each in the rows of `spa_test` (04 STAT-09) and of the M4 table (16 X11, X12). Each new row was
measured again on the 2.5.0 tree; where its numbers differ from this page's (04 STAT-21: 57.0% of 300 runs
there, 63.5% of 400 here), the runs differ. The rows of `gw_test` and `pt_test` no longer link #80 and #79.

Two more are of a nearby kind and are left to judgment: 03 CODE-17 (`select_lag_aic(max_lag=10**6)` on 60
rows searches up to lag 29 and says nothing) and 03 CODE-11 (`predict_interval` returns arrays that share
memory with the caller's input).

## 03 · Code quality, API design and safe defaults (`03_code_quality_and_api.md`)

| Finding | What it says | Severity | State | Where |
|---|---|---|---|---|
| CODE-01 | A misspelled `alternative`, `loss`, `basis` or `metric` is accepted silently | fix-recommended | fixed in 2.5.0 | #107 and #114 (issue #94): every option string is checked; CHANGELOG "Misspelled options raise" |
| CODE-02 | Gate aggregation fails open: an all-SKIP report is PASS; `status` is a `str`, not a `GateStatus` | blocker | fixed in 2.4.0 | CHANGELOG 2.4.0: a report with nothing judged is `"SKIP"`; `GateStatus` members equal their names |
| CODE-03 | The order `(predictions, actuals)` flips between sibling functions | fix-recommended | scheduled | 14 §2 3.0.0 "Keyword-only array arguments"; ADR 0003, #117 (2.6.0) |
| CODE-04 | One concept has many parameter names | fix-recommended | scheduled | 14 §2 3.0.0, same row ("one naming canon"); #117 (2.6.0) decides the keyword and seed names |
| CODE-05 | No shared input validator: empty input, NaN and 2-D input give values | fix-recommended; blocker by 16 §8 | fixed in 2.5.0 | #111, with #103 (issue #98): the metrics refuse input they cannot score. NaN in the gates: 2.4.0 |
| CODE-06 | `gates._clone_model` fits the caller's model when cloning fails | fix-recommended | fixed in 2.5.0 | #114: `gates._clone_model` and `gap_sensitivity_analysis` call `fresh_copy`, which copies or raises (checked on `main`) |
| CODE-07 | Two public HAC entry points with different scale, divisor and default bandwidth | fix-recommended | scheduled | `compute_hac_variance` warns from 2.5.0 (#115); removal in 14 §2 3.0.0 "One HAC implementation" |
| CODE-08 | The conformance suite is built on `assert`, so `python -O` passes a leaky splitter | fix-recommended | **no coverage** | Still so on `main`: under `python -O`, `check_temporal_splitter(KFold(3))` passes; without `-O` it raises |
| CODE-09 | Estimators cannot be cloned; reprs omit parameters; `predict_interval` has three return types | fix-recommended | scheduled | 14 §2 3.0.0 "One RNG convention … estimators that `clone`". The row covers cloning; the reprs and the return types have no row |
| CODE-10 | Documented features sit outside the stable surface of ADR 0002; parallel APIs | fix-recommended | scheduled | 14 §2 3.0.0 "Tiered exports"; ADR 0003, #117 (2.6.0) |
| CODE-11 | Frozen results are shallow: arrays stay writable and alias the caller's; 34 of 40 classes validate nothing | fix-recommended | **no coverage** | Still so on `main`: `predict_interval(p).point is p`, and `lower` is writable |
| CODE-12 | `statistical_tests.py` copies its validation, loss, variance and p-value code into each test | fix-recommended | scheduled | 14 §2 3.0.0 "Split `statistical_tests.py`" |
| CODE-14 | statsmodels 0.16 changes the return type of `adfuller` and `kpss` | fix-recommended | scheduled | 14 §2 2.4.0 row; #95 (2.6.0) |
| CODE-15 | `pp_test` is `adfuller(maxlag=0)`, named and documented as Phillips–Perron | fix-recommended | scheduled | 14 §2 2.4.0 "`pp_test` becomes a wrapper"; #93 (2.6.0); on the Known issues page |
| CODE-16 | Benchmark checkpoints are keyed by dataset name only, so a new run returns old models | fix-recommended | **no coverage** | Still so on `main`: `compare/runner.py:396` and `compare/results.py:307` build the key from the dataset name alone |
| CODE-17 | Silent clamps and suppressed warnings (`max_lag`, bandwidth, KPSS bounds, GARCH, failed bootstrap draws) | fix-recommended | **no coverage** | Still so on `main` for the three parts checked: `select_lag_aic(max_lag=10**6)` on 60 rows uses 29 without a warning; `long_run_covariance(bandwidth=10**6)` returns without one; `volatility_weighted.py:243` ignores every warning |
| CODE-19 | The API test snapshots names only; 33 of 44 wide signatures have no keyword-only marker | fix-recommended | scheduled | 14 §2 3.0.0 "Keyword-only array arguments"; #117 (2.6.0). A signature snapshot has no row |

## 04 · Methodology: the statistical core (`04_methodology_statistical_core.md`)

| Finding | What it says | Severity | State | Where |
|---|---|---|---|---|
| STAT-01 | Self-normalized DM and CW: the statistic lacks √n and the critical values are wrong | blocker | fixed in 2.5.0 | #107 (issue #78) |
| STAT-02 | `pt_test` adds V(P*) where the paper subtracts it | blocker | fixed in 2.5.0 | #107 (issue #79), for 2 classes. The 3-class variance is 14 §2 2.4.0 "`pt_test` with 3 classes", and on the Known issues page |
| STAT-03 | `gw_test` demeans the loss differential, so it has no power against an unconditional difference | blocker | fixed in 2.5.0 | #107 (issue #80), at h = 1. h > 1 is 14 §2 2.4.0 "`gw_test` gains `h`", and on the Known issues page |
| STAT-04 | `spa_test` recentres in the wrong direction; its p-value labels are swapped | blocker | scheduled | 14 §2 2.4.0 "SPA, Reality Check, StepM and MCS become wrappers over arch"; #81 (2.6.0); on the Known issues page |
| STAT-05 | `forecast_encompassing_test` at h > 1 is not scale-invariant | blocker | fixed in 2.5.0 | #107 (issue #82) |
| STAT-06 | `wild_cluster_bootstrap`: the interval is centred at 0 and the Webb weights have variance 7/6 | blocker | fixed in 2.5.0 | #108 (issue #83) |
| STAT-07 | DM at h > 1: Bartlett weights at bandwidth h−1 over-reject | fix-recommended | scheduled | 14 §2 2.4.0 "`dm_test` at h > 1 uses the rectangular window"; on the Known issues page; no issue |
| STAT-08 | `compare_horizons` runs DM on the same errors at every h | fix-recommended | scheduled | #118 (2.6.0), filed on 2026-12-21. It had no roadmap row and no issue before that day |
| STAT-09 | Reality Check and SPA report statistics inflated by √n, floor the standard error at 1e-10 silently, and the Reality Check is not White's | fix-recommended | scheduled | The arch wrappers of 14 §2 2.4.0 replace both functions (#81, 2.6.0). The row and the issue cite STAT-04 and do not name these defects, which are still on `main` (`statistical_tests.py:3445-3446`) |
| STAT-10 | #59: `floor(n^(1/3))` is one short at perfect cubes, at six sites | fix-recommended | fixed in 2.4.0 | CHANGELOG 2.4.0: the exact floor at the bandwidth, both block-length rules, and the block sizes of `reality_check_test` and `spa_test` (#59, #60, #61) |
| STAT-11 | PR #60 corrects two of the six sites | fix-recommended | fixed in 2.4.0 | The follow-up #61, same CHANGELOG entry |
| STAT-12 | #55: `AdaptiveConformalPredictor` adapts in the units of y; Bellman shares the defect | fix-recommended; blocker by 16 §8 | scheduled | 14 §2 2.4.0 "α-space ACI"; #55 (2.6.0); on the Known issues page |
| STAT-13 | `BellmanConformalPredictor` is not Bellman conformal inference | fix-recommended | scheduled | 14 §2 2.4.0 "`BellmanConformalPredictor` is written from the paper" (the row cites STAT-12); on the Known issues page; no issue |
| STAT-14 | Split conformal uses the (k+1)-th order statistic, and a finite interval when k > n | fix-recommended; blocker by 16 §8 | fixed in 2.5.0 | #108 (issues #76, #86). The two adaptive predictors still start from the old cutoff; the Known issues page of PR #120 says so |
| STAT-15 | The conformal documentation promises coverage under "stationary" data: 0.80 at φ = 0.98 for a 0.90 target | fix-recommended | **no coverage** | Still so on `main`: `docs/api/conformal.md:5` says to "expect coverage to be within ±5% of nominal", and its table gives "Stationary data" a "coverage guarantee" (`:31`) |
| STAT-16 | The QS kernel's sum stops at the bandwidth, so the covariance can fail to be PSD | fix-recommended | scheduled | 14 §2 2.4.0 row; #89 (2.6.0); on the Known issues page |
| STAT-17 | Two HAC implementations with different divisors, bandwidth rules and floors | fix-recommended | scheduled | `compute_hac_variance` warns from 2.5.0 (#115); removal in 14 §2 3.0.0 "One HAC implementation". Until then `dm_test` and `cw_test` keep the old estimator (CHANGELOG 2.5.0) |
| STAT-18 | #52: a constant series gives finite, arbitrary criteria and a lag | fix-recommended | fixed in 2.4.1 | CHANGELOG 2.4.1: lag selection refuses a series that is constant to numerical precision (#52). Lag 0: 2.5.0, #112 |
| STAT-19 | #56: no fixed-b or EWC; HAC t-tests with an automatic bandwidth reject 8–15% at a nominal 5% | fix-recommended | scheduled | 14 §2 2.4.0 "EWC and fixed-b as options"; #56 (2.6.0) |
| STAT-20 | `pp_test` is Dickey–Fuller with zero lags | fix-recommended; blocker by 16 §8 | scheduled | 14 §2 2.4.0 row; #93 (2.6.0); on the Known issues page |
| STAT-21 | The n^(1/3) block rule is tagged "[T1] optimal"; the moving-block interval covers 62% at φ = 0.9 | fix-recommended | **no coverage** | Still so on `main`: `inference/block_bootstrap_ci.py:10` reads "[T1] Optimal block length n^(1/3)", and `:108` "asymptotically optimal". Re-measured: the 95% interval of `moving_block_bootstrap` for the mean, 200 rows, default block length 5, 400 runs, covers 91.0% at φ = 0.5 and 63.5% at φ = 0.9 |
| STAT-23 | `cw_test(loss="absolute")` depends on the units of y | minor-observation; blocker by 16 §8 | fixed in 2.5.0 | #107 (issue #97): the option raises. The finding's other two parts (the two-sided default, the "CW = DM" sentence) stay minor and are not tracked here |

## 05 · Methodology: splitters, gates and metrics (`05_methodology_cv_gates_metrics.md`)

| Finding | What it says | Severity | State | Where |
|---|---|---|---|---|
| CVG-01 | `compute_crps` returns the mean of √(2·CRPS); the score is improper | blocker | fixed in 2.5.0 | #111, with #106 (issue #84) |
| CVG-02 | `run_gates_stratified(regimes="auto")` HALTs the oracle forecast | blocker | fixed in 2.5.0 | #114 (issue #85). What remains at low persistence is CVG-09 |
| CVG-03 | The signal gate tests whether the features are informative, and is presented as a leakage detector | blocker | fixed in 2.4.0 | CHANGELOG 2.4.0: the documentation no longer calls it a leakage detector. HALT stays (16 D6). 2.5.0 adds `predictive_signal_test`, which reports a finding (#115); the rename is 14 §2 3.0.0 and #117 |
| CVG-04 | `CrossFitCV(test_size=…)` yields indices beyond the data and drops folds silently | fix-recommended | **no coverage** | Still so on `main`: `CrossFitCV(n_splits=5, test_size=30)` on 100 rows yields a test fold of rows 90 to 119; with `extra_gap=25` it yields 3 folds where `get_n_splits()` says 4, without a warning |
| CVG-05 | `TimeSeriesCrossValidator(expanding=False)` does not slide | fix-recommended; blocker by 16 §8 | fixed in 2.5.0 | #109 (issue #62); a warning since 2.4.0 |
| CVG-06 | `WalkForwardCV` yields fewer folds than asked, and ignores `window_size` when expanding | fix-recommended | fixed in 2.5.0 | #109: both raise; a warning since 2.4.0 |
| CVG-07 | `test_size=1` defaults: NaN R² under scikit-learn; nested CV scores on 3 points | fix-recommended | **no coverage** | Still so on `main`: `cross_val_score(Ridge(), X, y, cv=WalkForwardCV())` returns five NaN. The nested-CV part was not re-run |
| CVG-08 | `gate_theoretical_bounds`: the "any predictor" bound is false, and the oracle HALTs | fix-recommended | scheduled | 14 §2 2.4.0 "gets a margin from the sampling distribution"; on the Known issues page; no issue. The docstring's claim was corrected in 2.5.0 (#116) |
| CVG-09 | The 20% improvement threshold HALTs the oracle on series with little persistence | fix-recommended | scheduled | #113 (2.6.0), filed on 2026-12-21. It had no roadmap row and no issue before that day |
| CVG-10 | `gate_residual_diagnostics` HALTs on an i.i.d. t-test of the mean, whatever the flags | fix-recommended | **no coverage** | Still so on `main`: zero-mean AR(1) residuals, 200 rows, 200 seeds, default flags: HALT in 6.0% at ρ = 0, 33.5% at ρ = 0.6 and 68.5% at ρ = 0.9 |
| CVG-11 | MC-SS rewards inflated forecasts; its default threshold comes from the evaluation data | fix-recommended | fixed in 2.5.0 | #116: the docstrings, the README and five pages say MC-SS is not a proper score (14 §2 2.3.2, the documentation row; 16 E8). The default threshold is unchanged; the README passes one from the training data |
| CVG-12 | The embargo overlaps the purge band; ceiling artefacts | fix-recommended | fixed in 2.5.0 | #109: the embargo follows the purge band and its size is exact |
| CVG-13 | `CombinatorialPurgedCV` yields splits and calls them "paths"; cites chapter 7.4, not 12.4 | fix-recommended | **no coverage** | Still so on `main`: `cv_financial.py:547` "The number of paths is C(n_splits, n_test_splits)", `:545` "Chapter 7.4". 16 §2 (E15) confirms the finding and places it nowhere |
| CVG-14 | The changepoint regime features use future rows, with no warning | fix-recommended | **no coverage** | Still so on `main`: for a level shift at row 60, `create_regime_indicators` flags rows 61 to 64 from a detection on the whole series; on rows 0 to 63 alone the detection returns row 56. `changepoint.py` has no warning about future data |
| CVG-15 | #58: `CrossFitCV` and `cross_fit_residualize` overclaim debiasing | fix-recommended | fixed in 2.4.1 | CHANGELOG 2.4.1 (#58) |
| CVG-16 | #57: a separate contract for buffered cross-fitting | fix-recommended | scheduled | 14 §2 2.4.0 row; #57 (2.6.0) |
| CVG-26 | `gate_temporal_boundary` PASSes a negative or zero `horizon` and a negative `extra_gap` | fix-recommended | **no coverage** | Still so on `main`: `horizon=-3` gives PASS ("Gap 0 >= required -3"); `horizon=5, extra_gap=-5` gives PASS for adjacent folds. The documented rule was corrected in 2.4.0 (DOC-11) |
| CVG-27 | The signal gate with `n_shuffles=19` can never HALT, and its warning says it can | fix-recommended | fixed in 2.4.0 | CHANGELOG 2.4.0: the gate warns when it can never HALT and names the smallest `n_shuffles` that can (20 at α = 0.05) |

## 06 · Tests (`06_tests.md`)

| Finding | What it says | Severity | State | Where |
|---|---|---|---|---|
| TEST-01 | The R "reference" CSV is not the output of its script; R's real output fails the test | blocker | scheduled | 14 §2 2.4.0 "The R reference is regenerated"; #87 (2.6.0) |
| TEST-02 | The conformal cutoff is one order statistic too high, and no test can see it | fix-recommended; blocker by 16 §8 | fixed in 2.5.0 | #108: `TestSplitConformalRank` in `tests/test_conformal.py` calibrates on residuals 1 to n, where the cutoff is its own rank |
| TEST-03 | The gap of `NestedWalkForwardCV` is never asserted; a mutant that ignores it passes every test | fix-recommended | **no coverage** | Still so on `main`: `test_gap_enforcement_both_levels` asserts only `nested_cv.best_params_ is not None` (`tests/test_cv.py:1048`). The mutant was not re-run |
| TEST-04 | The "known-answer" tests test their own helpers; the self-normalized and PT tests copy the library's internals | fix-recommended | fixed in 2.5.0 | #107, for the two cases named: `tests/known_answer/test_sn_critical_values.py` ties the constants to Lobato's Table 1, and `TestPTTestVarianceRegression` tests the paper's variance. The other helper-only tests were not checked one by one |
| TEST-05 | The golden fixture claims R provenance and holds hand-set ranges; a wrong sign hides | fix-recommended | **no coverage** | Still so on `main`: `tests/fixtures/golden_reference.json:3` says "Values computed in R". The finding asks to fold it into the R run of TEST-01; #87 names TEST-01 only |
| TEST-06 | The Monte Carlo tier: too few runs, bands too wide, i.i.d. designs | fix-recommended | **no coverage** | Still so on `main` for the DM tests: 500 runs, and bands of 0.90–0.98 and 0.02–0.10 (`tests/monte_carlo/test_dm_coverage.py:34,52,78`). The reference tests of 2.5.0 use their own designs and do not replace this tier |
| TEST-07 | 156 tests assert only that something exists; the lag test passed a broken AIC twice | fix-recommended | **no coverage** | Still so on `main` for the case named: `test_ar2_detection` asserts `optimal_lag >= 1` (`tests/test_lag_selection.py:158`). The count of 156 was not re-measured, and no mutation pass exists |
| TEST-10 | The declared dependency floors fail | fix-recommended | fixed in 2.4.1 | CHANGELOG 2.4.1: `numpy>=1.22`, `statsmodels>=0.14`, `hypothesis>=6.16`, and a CI job at the floors |

## 07 · CI, packaging and release (`07_ci_packaging_release.md`)

| Finding | What it says | Severity | State | Where |
|---|---|---|---|---|
| CI-01 | PyPI 2.3.0 with statsmodels 0.15 returns lag 1 silently; the fix was unreleased | blocker | fixed in 2.4.0 | Release 2.4.0 of 2026-12-17 shipped `main` with #54, #60 and #61 (CHANGELOG 2.4.0) |
| CI-02 | No canary for dependency drift: the nightly workflow was disabled, runs only two markers, and cannot see ERRORs | fix-recommended | **no coverage** | The workflow is active again (`gh workflow list`; program plan, stage 0). The rest is still so on `main`: it runs `-m monte_carlo` and `-m slow` only, pipes through `tee` without `pipefail`, and its check greps for `FAILED` alone (`nightly-tests.yml:33,37,51`) |
| CI-03 | Steps that cannot fail report green: Codecov, linkcheck, the notebook output check | fix-recommended | **no coverage** | Still so on `main`: `fail_ci_if_error: false` (`ci.yml:45`) and `linkcheck … \|\| true` (`:210`). The Codecov input became `files:` in 2.4.1; the notebook check was not re-read |
| CI-04 | Matrix gaps: no Python 3.13 to 3.15, no macOS, no job at the lowest dependencies | fix-recommended | fixed in 2.4.1 | In part: the job at the floors (14 §2 2.3.1, the floors row). The matrix is still 3.10 to 3.12 on Linux and Windows (`ci.yml:15-16`), and no row holds the rest |
| CI-05 | The support window: Python 3.10 is past its end of life; no stated policy | fix-recommended | scheduled | 14 §2 3.0.0 "Drop Python 3.10" (16 D4). The floors were corrected in 2.4.1. A written policy has no row |
| CI-07 | Dependabot #1 to #5 are superseded and block new action updates; #6 conflicts | fix-recommended | fixed in 2.4.1 | #1 to #5 were closed on 2026-12-08 (14 §3); the dev requirement allows mypy `<3.0` from 2.4.1 (CHANGELOG, #6) |
| CI-08 | Packaging: the sdist fails its own tests; stray READMEs; URLs and extras drift | fix-recommended | fixed in 2.4.1 | In part: the sdist's contents and the documentation URL (CHANGELOG 2.4.1). `pyproject.toml` still has no `garch` extra and no `Changelog` URL, and no row holds them |
| CI-09 | Release history: CHANGELOG versions that were never released, in the wrong order; stale notes | fix-recommended | **no coverage** | Still so on `main`: `CHANGELOG.md` lists `[1.1.0]` and `[1.2.0]` below `[1.0.1]`, and has no `[1.0.0]` |

## 08 · Documentation: accuracy (`08_docs_accuracy.md`)

| Finding | What it says | Severity | State | Where |
|---|---|---|---|---|
| DOC-01 | About 30 pages, examples and notebooks present the signal gate as a leakage detector | blocker | fixed in 2.4.0 | CHANGELOG 2.4.0: the documentation no longer calls `gate_signal_verification` a leakage detector |
| DOC-02 | README: the quick start halts every model with signal; the `mase` call crashes | blocker | fixed in 2.4.0 | CHANGELOG 2.4.0 (#68); the README's blocks are run by the test suite |
| DOC-03 | Quickstart: step 2 raises, and "persistence" is a forecast of zeros | blocker | fixed in 2.4.0 | CHANGELOG 2.4.0 (#68) |
| DOC-04 | Leakage tutorial: `n_shuffles=5` cannot HALT; honest lags are labelled leakage | blocker | fixed in 2.4.0 | CHANGELOG 2.4.0: the tutorial is run by the test suite, and the gate warns when it can never HALT |
| DOC-05 | The README's "Validation Evidence" and `validation_evidence.md` overstate what the tests show | blocker | scheduled | #87 (2.6.0) regenerates the R reference. The DM row and the golden-reference line were corrected in 2.4.0 and 2.4.1. Still on `main`: the README gives the Type I error rate as "5% ± 2%", and the test accepts 2% to 10% (TEST-06) |
| DOC-06 | 60 of 317 executable blocks fail on the API | fix-recommended | scheduled | The signature scan runs in CI from 2.5.0 and flags no block (#116). Running every block: 14 §2 2.4.0, the documentation row; #88 (2.6.0) |
| DOC-07 | The hand-written API reference has drifted: signatures, defaults, 7 of 22 dataclasses | fix-recommended | scheduled | The scan of 2.5.0 compares 87 signature stubs and 22 dataclass listings with the code (#116). A generated reference: #88 (2.6.0) |
| DOC-08 | `GateResult.status == "HALT"` is always false, so six documented branches never run | fix-recommended | fixed in 2.4.0 | CHANGELOG 2.4.0: `GateStatus` members equal their names |
| DOC-09 | Gate-coverage tables claim detections the gates cannot make; thresholds are wrong | fix-recommended | fixed in 2.4.0 | In part: the passages on gates that do not exist are gone, and `guardrails.md` no longer gives the wrong thresholds. Still on `main`: `docs/guide/common_pitfalls.md:338` sends the reader to `compare_to_naive`, which the package does not have |
| DOC-10 | Model cards: wrong `details` keys, removed parameters, a history older than the project | fix-recommended | **no coverage** | Still so on `main` for the histories: `docs/model_cards/walk_forward_cv.md:185-186` and `gate_signal_verification.md:251-253` date versions to 2024, a year before the first commit. The `gap=` calls are gone; the `details` keys were not re-checked |
| DOC-11 | The temporal-boundary rule is off by one in the docstring and the API page | fix-recommended | fixed in 2.4.0 | CHANGELOG 2.4.0: the documented rule is the one the code applies |
| DOC-12 | Release metadata is stale: CHANGELOG, SECURITY, STYLE, the README's BibTeX | fix-recommended | **no coverage** | Still so on `main` for three of the four: `SECURITY.md` supports "1.0.x"; `STYLE.md:14` says the package is 1.0.0; the README's BibTeX gives the year 2025. The CHANGELOG's Unreleased section is kept since 2.4.0 |
| DOC-13 | The docs name files, modules, commands and flags that do not exist | fix-recommended | **no coverage** | In part fixed: `SPECIFICATION.md` §8 (2.4.1) and its `AI_CONTEXT.md` reference (#116). Still on `main`: `scripts/run_benchmark.py` (`docs/testing_strategy.md:268`, `docs/benchmarks.md:226`) and `python -m temporalcv.benchmarks.run` (`docs/validation_evidence.md:243`) do not exist |
| DOC-14 | README: platform and extras claims, and "real-world" example labels, are untrue | fix-recommended | **no coverage** | Still so on `main`: `README.md:256` lists macOS, which CI never runs; 14 example headers say "Real-World Case Study". The extras claim was not re-checked |
| DOC-15 | The docs teach 45 import paths that ADR 0002 declares unstable | fix-recommended | scheduled | 14 §2 3.0.0 "Tiered exports"; ADR 0003, #117 (2.6.0), decides which module paths become supported |

## 09 · Documentation: clarity (`09_docs_clarity.md`)

| Finding | What it says | Severity | State | Where |
|---|---|---|---|---|
| CLAR-01 | Restructure the docs into the four Diátaxis quadrants; retire nine pages | fix-recommended | **no coverage** | No row of 14 §2 and no issue. The page set on `main` is the one the finding describes, apart from the pages 2.4.1 added (Known issues, Provenance) |
| CLAR-02 | Rename the gate's meaning in prose now; add a non-breaking split of signal and suspicion | fix-recommended | fixed in 2.5.0 | The prose: 2.4.0. The split: `predictive_signal_test` and `SignalTestResult` in 2.5.0 (#115). The rename itself: 14 §2 3.0.0 "The gate rename"; #117 |
| CLAR-03 | README rewrite: a runnable quick start, a sourced comparison, evidence tied to tests | fix-recommended | **no coverage** | In part done without a row: the quick start runs and is tested (2.4.0). The comparison table is unchanged on `main` (`README.md:133-139`; see 11 EXT-01 below), and the evidence table still overstates (DOC-05) |
| CLAR-04 | Quickstart rewrite: show the gate HALT on clean lags, then separate leakage | fix-recommended | fixed in 2.4.0 | CHANGELOG 2.4.0 (#68): the quickstart runs as printed and reads the signal gate by itself. It was not compared with the finding's outline line by line |
| CLAR-05 | A docs-testing harness: a static API lint now, execution with Sybil next | fix-recommended | scheduled | The lint is the CI job `doc-signatures` from 2.5.0 (#116). Execution: 14 §2 2.4.0, the documentation row; #88 (2.6.0) |
| CLAR-06 | Generate the API reference from docstrings | fix-recommended | scheduled | 14 §2 2.4.0 "an API index and a module index"; #88 (2.6.0) |
| CLAR-07 | Model cards, examples and glossary: label synthetic data, give real histories, add "signal" | fix-recommended | **no coverage** | Still so on `main`: the model cards' histories (DOC-10) and the example labels (DOC-14). The glossary was not re-read |

## 16 §6 · Findings adopted from the other two audits, without a finding of their own in 03 to 09

Ids are those of [16 §6](2026-12-08/16_cross_audit_synthesis.md#6-findings-adopted-from-the-other-two-audits);
its severity scale is Wrong, Raises, Docs, Polish. X1 (C04 STAT-23), X3 (C03 CODE-06) and S6 (C03 CODE-05)
are in the tables above. Rows that 16 §6 leaves without an id carry a short name here.

| Finding | What it says | Severity | State | Where |
|---|---|---|---|---|
| X2 | The comparison runner ranks direction accuracy as if lower were better | Wrong | fixed in 2.5.0 | #111 |
| X4 | Block influence never deletes the last `n mod h` rows | Wrong | fixed in 2.5.0 | #114 |
| X5 | A shared `FeatureBagging` object changes a bagger that is already fitted | Wrong | fixed in 2.5.0 | #108 |
| X6 | Tied probabilities give a PR-AUC that depends on the order of the rows | Wrong | fixed in 2.5.0 | #111. The area is still not average precision; the Known issues page of PR #120 says so |
| X7 | Regime indicators flag rows when no break exists; NaN is labelled DOWN | Wrong | fixed in 2.5.0 | #114. The use of future rows is a different finding, CVG-14, and is open |
| X8 | `simulate_ar(0.9999)` starts far from stationarity | Docs | fixed in 2.5.0 | #116: the docstrings state the size of the zero-start effect |
| X9 | The binned Murphy components need not add up to the Brier score | Docs | fixed in 2.5.0 | #116: labelled approximate, with a doctest |
| X10 | `CITATION.cff` fails the CFF 1.2.0 schema | Polish | fixed in 2.4.1 | CHANGELOG 2.4.1: `cffconvert --validate` passes |
| X11 | The comparison runner pools all series before DM and direction accuracy | Wrong | scheduled | 14 §2 2.4.0, the benchmark rerun; #99 (2.6.0). The Known issues row for the M4 table names the forecast origins only |
| X12 | The benchmark uses a seasonal period of 12 for every frequency | Wrong | scheduled | 14 §2 2.4.0, the benchmark rerun; #99 (2.6.0) |
| X13 | The FRED loader for several series transposes the time axis | Raises | fixed in 2.5.0 | #112 |
| X14 | `examples/10` fits its scaler before CV, uses a baseline 24 hours early, and calls a ratio of test MAEs "MASE" | Docs | scheduled | The baseline: 2.4.0 (CHANGELOG). The scaler and the ratio: 14 §2 2.4.0, the documentation row; both are still on `main` (`examples/10_end_to_end_pipeline.py:317-318,401`) |
| X15 | The docs have no API index and no module index | Docs | scheduled | 14 §2 2.4.0, the documentation row; #88 (2.6.0) |
| X16 | The README's "47.8%" does not say which MAE it divides by | Docs | fixed in 2.4.0 | Commit `3f804f3`: the README says the walk-forward MAE is 47.8% higher than the KFold MAE |
| S7 | The M4 table scores 94.7% of its series before the official forecast origin | Wrong | scheduled | Marked historical since 2.4.0 (README, `docs/benchmarks.md`); the rerun is 14 §2 2.4.0 and #99 (2.6.0); on the Known issues page |
| Release gates | Install the wheel in a clean environment and run double_ml_time_series's cases on the candidate | process | fixed in 2.4.1 | Run for 2.4.1 (PR #104) and listed for every release in the program plan |
| Old and new outputs | Release notes give the old and the new output of every numeric change | process | fixed in 2.5.0 | CHANGELOG 2.5.0: each numeric entry states both |
| G1 | The PELT `"bic"` penalty is not scaled by the variance | Wrong | fixed in 2.5.0 | #114, with `jump=1` |
| G2 | Regime thresholds invert for a negative mean | Wrong | fixed in 2.5.0 | #114 |
| G3 | `compute_hit_rate` counts a zero prediction as a hit | Wrong | fixed in 2.5.0 | #111 |
| G4 | `compute_max_drawdown` misses a loss in the first period | Wrong | fixed in 2.5.0 | #111 |
| G5 | `ResidualBootstrap` attenuates the autoregressive slope | Wrong | scheduled | 14 §2 2.4.0 "`ResidualBootstrap` keeps the AR slope"; on the Known issues page; no issue |
| G6 | `BootstrapUncertainty` under-covers | Wrong | scheduled | The draws: 2.5.0 (#108). The method: 14 §2 2.4.0 "a method that covers"; on the Known issues page of PR #120; no issue |
| G7 | `NestedCVResult.to_dict()` cannot be serialised to JSON | Raises | fixed in 2.4.1 | CHANGELOG 2.4.1 |
| G8 | NaN turns a HALT into PASS in five gate functions | Wrong | fixed in 2.4.0 | CHANGELOG 2.4.0: gates raise on NaN or infinite input |
| G9 | `check_against_ar1_bounds` WARNs on an exact oracle | Wrong | fixed in 2.5.0 | #114 |
| G10 | The bagger draws child seeds and never uses them | Wrong | fixed in 2.5.0 | #108 |
| G12 | `load_m3` passes a lowercase group name, so every subset raises | Raises | fixed in 2.5.0 | #112 |
| G13 | Doctests fail without statsforecast | Polish | fixed in 2.5.0 | #116 |
| G14 | `BellmanConformalPredictor` does not recover after a break | Wrong | scheduled | 14 §2 2.4.0 "written from the paper"; on the Known issues page; no issue |
| G16 | The code blocks of `api/lag_selection.md` and `api/stationarity.md` fail | Docs | fixed in 2.4.1 | CHANGELOG 2.4.1: both pages are rewritten and their blocks run |
| G17 | The README's diagram routes PASS to "Deploy" | Docs | fixed in 2.4.0 | Commit `3f804f3`: the README no longer has the word |
| G18 | `import temporalcv` loads statsmodels and pandas eagerly | Polish | **no coverage** | 16 §6 places it in 3.0.0; no row of 14 §2 and no issue hold it (the 3.0.0 row moves matplotlib to an extra and keeps statsmodels in the core). Still so on `main`: after `import temporalcv`, statsmodels, pandas and patsy are loaded |
| S1 | `compare_multiple_models` tests one-sided after choosing the winner | Wrong | fixed in 2.5.0 | #107 (issue #96) |
| E3 | `gw_test` at h > 1 rejects 87–100% under the null | Wrong | scheduled | 14 §2 2.4.0 "`gw_test` gains `h`"; on the Known issues page, where the row links #80, which is closed |
| S16 | The α-space ACI prototype | — | scheduled | 14 §2 2.4.0; #55 (2.6.0) |
| EWC and fixed-b | Prototypes for #56 | — | scheduled | 14 §2 2.4.0; #56 (2.6.0) |
| Buffered splitter | A specification for #57: `check_buffered_splitter`, `buffered_two_sided` | — | scheduled | 14 §2 2.4.0; #57 (2.6.0) |
| API structure | Tiered exports; matplotlib to a `[viz]` extra; split the large modules; retire `guardrails.py` | — | scheduled | 14 §2 3.0.0, three rows, and #117 (2.6.0) for the tiers. `guardrails.py`: 14 §2 2.4.0 "refactored onto the gates"; no issue |
| Private repo G | The Julia port shares the PT variance bug, the non-PSD HAC and a cube-root bug | — | decided not to act | 14 §8 defers the port; the program plan records the owner's choice of a superseded note there (2026-12-21) |
| double_ml_time_series | It duplicates `long_run_covariance` and carries comments from before the embargo fix | — | **no coverage** | Another repository. 16 §6 sends it to 14 §5, whose row for that repository does not mention it. Not found in the part checked: at its commit `66aef23`, `dml_ts/dml/inference.py` imports the HAC functions from temporalcv and defines no long-run covariance. The comments were not searched in full |
