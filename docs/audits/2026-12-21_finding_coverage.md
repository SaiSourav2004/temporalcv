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
| fixed in a release | 4 |
| scheduled | 9 |
| decided not to act | 0 |
| no coverage | 4 |
| **all** | **17** |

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
