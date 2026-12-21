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

The 2026-12-08 directory is a frozen record and is not changed by this page.

## Counts

| State | Findings |
|---|---|
| fixed in a release | 39 |
| scheduled | 30 |
| decided not to act | 0 |
| no coverage | 26 |
| **all** | **95** |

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
| STAT-21 | The n^(1/3) block rule is tagged "[T1] optimal"; the moving-block interval covers 62% at φ = 0.9 | fix-recommended | **no coverage** | Still so on `main`: `inference/block_bootstrap_ci.py:10` reads "[T1] Optimal block length n^(1/3)", and `:108` "asymptotically optimal". The coverage was not re-measured |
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
| CI-02 | No canary for dependency drift: the nightly workflow was disabled, runs only two markers, and cannot see ERRORs | fix-recommended | **no coverage** | The workflow was re-enabled on 2026-12-21 (program plan, stage 0). The rest is still so on `main`: it runs `-m monte_carlo` and `-m slow` only, pipes through `tee` without `pipefail`, and its check greps for `FAILED` alone (`nightly-tests.yml:33,37,51`) |
| CI-03 | Steps that cannot fail report green: Codecov, linkcheck, the notebook output check | fix-recommended | **no coverage** | Still so on `main`: `fail_ci_if_error: false` (`ci.yml:45`) and `linkcheck … \|\| true` (`:210`). The Codecov input became `files:` in 2.4.1; the notebook check was not re-read |
| CI-04 | Matrix gaps: no Python 3.13 to 3.15, no macOS, no job at the lowest dependencies | fix-recommended | fixed in 2.4.1 | In part: the job at the floors (14 §2 2.3.1, the floors row). The matrix is still 3.10 to 3.12 on Linux and Windows (`ci.yml:15-16`), and no row holds the rest |
| CI-05 | The support window: Python 3.10 is past its end of life; no stated policy | fix-recommended | scheduled | 14 §2 3.0.0 "Drop Python 3.10" (16 D4). The floors were corrected in 2.4.1. A written policy has no row |
| CI-07 | Dependabot #1 to #5 are superseded and block new action updates; #6 conflicts | fix-recommended | fixed in 2.4.1 | #1 to #5 were closed on 2026-12-08 (14 §3); the mypy bound of #6 was widened in 2.4.1 (CHANGELOG) |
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
