# E9b: Codex-only defect claims, re-run at 55b87d9

All scripts are in `evidence/claims_codex/`. Each was run from that folder as
`$PY -I <script>.py > <script>.out 2>&1` with `PY=$PY`
(Python 3.13.17, editable install of the repo at `55b87d9`; `git status` shows only the untracked
`docs/audits/2026-12-08/`, so `src/` is the commit). There are two exceptions. X10 runs in a
staging venv (`cffvenv/bin/python -I x10_citation_cff.py`). X14 and X16 run with `MPLBACKEND=Agg`
because they execute the repo's examples. Numbers below are quoted from the `.out` files.

Where Codex gave an inline reproduction, "Part A" of the script runs it as written and "Part B"
(and "Part C") is the independent check.

| ID | Claim (Codex) | Verdict | Script |
|---|---|---|---|
| X1 | STAT-05: `cw_test(loss="absolute")` reverses sign at ×100 | **Reproduced** (exact; plus size 0.75% / 12.4% / 100% at scales 0.01 / 1 / 100 under H0) | `x01_cw_absolute_scale.py` |
| X2 | ENG-02: `_best_model_by_metric` minimizes direction accuracy | **Reproduced** | `x02_rank_direction.py` |
| X3 | ENG-04: gap sensitivity gives MAE 2 or 5 by experiment order | **Reproduced** (also 33 fits / 2,640 rows in the gate) | `x03_gap_order.py` |
| X4 | ENG-05: block influence drops the last `n mod h` rows | **Reproduced** | `x04_block_influence.py` |
| X5 | ENG-10: shared `FeatureBagging` alters a fitted bagger (15.19) | **Reproduced** (15.1852 exact) | `x05_feature_bagging.py` |
| X6 | ENG-11: tied probabilities give PR-AUC 0.875 vs 0.2917 | **Reproduced** | `x06_pr_auc_ties.py` |
| X7 | ENG-12: no-break indicators flag rows 1–2; NaN → DOWN | **Reproduced** | `x07_regime_indicators.py` |
| X8 | ENG-14: `simulate_ar(0.9999)` first-point variance 98.7 vs 5,000 | **Reproduced** (98.686 exact, ddof=0) | `x08_simulate_ar.py` |
| X9 | STAT-08: Brier 0.4141 vs binned components 0.4525 | **Reproduced** (gap is small for continuous forecasts) | `x09_brier_murphy.py` |
| X10 | CITATION.cff fails CFF 1.2.0 at `references[1].conference` | **Reproduced** (two validators, one error each) | `x10_citation_cff.py` |
| X11 | BENCH-02: pooled DM/direction accuracy depend on series order | **Reproduced** (0.85184 / 0.85471 exact) | `x11_pooled_dm.py` |
| X12 | BENCH-03: `season_length=12` for every frequency; hourly 1,452.53 vs 353.86 | **Reproduced** (code at `:409`; both MAEs exact) | `x12_season_length.py` |
| X13 | BENCH-04: FRED multi-series loader transposes the time axis | **Reproduced** (mock, no network) | `x13_fred_mock.py` |
| X14 | examples/10: scaler before CV; `shift(168)` 24 h early; "MASE" is a test-MAE ratio | **Reproduced**, all three (the scaler leak's effect is negligible here) | `x14_example10.py` |
| X15 | DOC-06: no `api/index`, no `py-modindex`; README links `/api/` | **Reproduced** (source, local build, and live: RTD `/en/latest/api/` → 404) | `x15_docs_nav.py`, `x15b_live_urls.py` |
| X16 | 47.8% divides by the KFold MAE; 32.3% is the other denominator | **Reproduced** (arithmetic and source); "fairer" is a wording judgment | `x16_kfold_pct.py` |

Line-pointer drift (all within 4 lines):
- X12: the call is at `run_benchmark.py:409`; `:406-408` are comments.
- X13: `fred.py:158` (not `:157`); `base.py:250` and `:289` (not `:252`).
- X4: the block loop runs to `influence.py:224`.
- X7: the `changepoint.py` lines are `:571-581`.

---

## X1 (STAT-05): Clark–West with absolute loss depends on the units of y

**Question.** Does `cw_test(loss="absolute")` change sign when y and the forecasts are rescaled?

**Positions.**
- X: `03-statistical-validity.md:81-83`, High. It reports adjusted mean +0.2261 → −3678.7755 and statistic +60.05 → −18.48 at ×100.
- C: `04_methodology_statistical_core.md:692-705` (STAT-23). This was minor at first. The cross-audit correction at the top of that section raises it to blocker, with statistics −11.84 / −12.87 / −3.21 at scales 1 / 100 / 0.01. That earlier check found no sign reversal.
- G: no finding located.

The code subtracts a squared adjustment from an absolute differential (`statistical_tests.py:1436-1455`).

**Method.** `x01_cw_absolute_scale.py`:
- Part A: Codex's exact case.
- Part B: an independent nested DGP (n=200, seed 20261208) with a scale sweep.
- Part C: size under H0 (true b=0, recursive OLS, R=100, P=200, one-sided `alternative="less"`, 2,000 reps, seed 7).

**Result.**
- Part A:
  - scale 1: `mean_adj=+0.2261 stat=+60.05`;
  - scale 100: `mean_adj=-3678.7755 stat=-18.48`.
  - Squared loss is degenerate in this case: d ≡ 0, zero variance, warning, p=1.
- Part B: the absolute-loss statistic moves with scale while the squared statistic stays fixed.

  | Scale | Absolute-loss stat | p | Squared stat |
  |---:|---:|---:|---:|
  | 0.01 | −1.348 | 0.178 | −3.379 |
  | 0.1 | −1.699 | 0.0894 | −3.379 |
  | 1 | −4.572 | 4.83e-06 | −3.379 |
  | 10 | −9.202 | ≈0 | −3.379 |
  | 100 | −9.644 | ≈0 | −3.379 |
  | 1000 | −9.672 | ≈0 | −3.379 |

  So the 5% decision changes between scale 0.1 and 1. The sign stays negative here because the unrestricted model really is better.
- Part C, rejection rates at 5% (2,000 reps):
  - squared loss: 0.0315 ± 0.0039 at scales 0.01, 1 and 100;
  - absolute loss: 0.0075 ± 0.0019 (scale 0.01), 0.1240 ± 0.0074 (scale 1), 1.0000 ± 0.0000 (scale 100).

**Verdict.** **Reproduced.** Codex's numbers reproduce exactly. A sign reversal needs the unrestricted model to have the larger mean absolute loss at small scale, which is the H0 situation. Under H0 the absolute-loss test's size runs from 0.75% to 100% depending only on units.

**Still open.** Whether any absolute-loss CW variant has a derivation. Codex and C both say none is in Clark–West (2007). I did not check the paper here.

## X2 (ENG-02): direction accuracy is ranked as if lower were better

**Question.** Does `run_comparison(primary_metric="direction_accuracy")` pick the worst model?

**Positions.**
- X: `02-code-and-release-quality.md:29`, with an inline probe at `:36-62`.
- C: no finding located. The only `best_model` mention is `06_tests.md:348`, about a weak test.
- G: no finding located.

`compare/base.py:113-134` keeps the minimum. `get_ranking` sorts ascending (`:173-195`). `compare_to_baseline` sets `model_is_better = model_metric < baseline_metric` (`runner.py:495`).

**Method.** `x02_rank_direction.py`:
- Part A: Codex's probe.
- Part B: a seeded random walk (n=120, 60 held out). "good" is actual + N(0, 0.05²); "bad" mirrors every move.

**Result.**
- Part A: `up: direction_accuracy=1.0`, `down: 0.0`, `best_model=down`.
- Part B:
  - DA: `good` 0.9661, `bad` 0.0000;
  - `best_model=bad`, `get_ranking()=[('bad', 0.0), ('good', 0.966…)]`, and the DM tests are anchored on `bad`;
  - `compare_to_baseline` with baseline `noisy` (DA 0.6610): `improvement_pct=-46.15`, `model_is_better=False`;
  - with baseline `bad`: `improvement_pct=inf`, `model_is_better=False`;
  - control with `primary_metric='mae'`: `best_model=good`.

**Verdict.** **Reproduced**: ranking, the DM anchor, the improvement sign and the better-model flag are all inverted for direction accuracy.

**Still open.** Nothing for this claim.

## X3 (ENG-04): the clone fallback makes gap sensitivity order-dependent

**Question.** With a model `sklearn.clone` cannot copy, does a gap's MAE depend on its position in `gap_range`?

**Positions.**
- X: `02-code-and-release-quality.md:31`.
- C: `05_methodology_cv_gates_metrics.md:627-640` (CVG-23) and `03_code_quality_and_api.md:199` (CODE-06) describe the same fallback from code reading ("no stateful-model probe run").
- G: no finding located.

The fallback is at `diagnostics/sensitivity.py:194-200` and `gates.py:221-232`.

**Method.** `x03_gap_order.py`:
- `CountingModel` has fit/predict but no `get_params`; it predicts its own fit count. Data: y=0, n=100, `n_splits=3`.
- Control: the same model with `get_params`/`set_params`.
- Part C: `gate_signal_verification` on 160 rows with `n_shuffles=10`.

**Result.**
- Non-cloneable model:
  - `gap_range=[0, 2]` gives `{0: 2.0, 2: 5.0}`;
  - `gap_range=[2, 0]` gives `{2: 2.0, 0: 5.0}`;
  - the caller's object has `n_fits=6` afterwards.
- Cloneable control: `{0: 1.0, 2: 1.0}` in both orders, caller `n_fits=0`.
- Gate: the caller's object reached `n_fits=33, rows_seen=2640`.

**Verdict.** **Reproduced**, including Codex's 33 fits and 2,640 rows.

**Still open.** The same fallback in `walk_forward_evaluate` and `NestedWalkForwardCV` (C CVG-23) was not probed here.

## X4 (ENG-05): block influence never deletes the tail rows

**Question.** Do the final `n mod h` rows enter any leave-block-out deletion?

**Positions.**
- X: `02-code-and-release-quality.md:32`.
- C: no finding located; `influence` appears in C only for naming (`03_code_quality_and_api.md:155,169`).
- G: `influence.py` is listed as "not probed empirically" (`04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:202`).

The code is `n_blocks = n // block_size` with a `range(n_blocks)` loop (`diagnostics/influence.py:197-224`).

**Method.** `x04_block_influence.py`:
- Part A: Codex's case.
- Part B: n=50, h=4, N(0,1) errors (seed 20261208), and a +30 spike at row 10 or row 49.

**Result.**
- Part A:
  - observation rows flagged: `[10]`;
  - `block_indices=[(0, 3), (3, 6), (6, 9)]`;
  - `block_influence=[-1130.6675 ×3]`;
  - `n_high_influence_blocks=0`.
- Part B, rows never in a block: `[48, 49]`.
  - Spike at row 10: the only flagged block is `(8, 12)`.
  - Spike at row 49: all 12 blocks are flagged, and none of them contains the spike.

**Verdict.** **Reproduced.** Part B adds that a spike in the tail makes every other block look influential. The block statistic is (full mean − leave-out mean)·√n, which shifts by the same amount for every block, and the flag is |value| > 2·std.

**Still open.** Nothing for this claim.

## X5 (ENG-10): a shared `FeatureBagging` object changes a fitted bagger

**Question.** Does fitting a second `TimeSeriesBagger` with the same strategy object change the first one's predictions?

**Positions.**
- X: `02-code-and-release-quality.md:74`.
- C: lists `feature_bagging.py` as "Not reviewed" (`04_methodology_statistical_core.md:871`).
- G: no finding located.

The code resets and fills `self.feature_indices_` during `generate_samples` (`bagging/strategies/feature_bagging.py:116,121`); `predict` reads `self.strategy.transform_for_predict` (`bagging/base.py:306`).

**Method.** `x05_feature_bagging.py`:
- Part A: Codex's case.
- Part B: independent data (200×6, seed 20261208, 5 estimators, seeds 11/12).
- Control: separate strategy objects.

**Result.**

| Case | Shared object: max change | Separate objects: max change |
|---|---:|---:|
| Part A (Codex) | 15.1852 | 0.0000 |
| Part B (independent) | 16.9837 | 0.0000 |

**Verdict.** **Reproduced** (exact).

**Still open.** Nothing for this claim.

## X6 (ENG-11): tied probabilities give order-dependent PR-AUC

**Question.** Does `compute_pr_auc` change when identical (probability, label) pairs are reordered?

**Positions.**
- X: `02-code-and-release-quality.md:75`.
- C: `05_methodology_cv_gates_metrics.md:592` (CVG-22) covers the interpolation only.
- G: `04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:37,174` (B-19) says the function "ignores ties", without an order-dependence number.

The function sorts with `np.argsort(-pred_probs)` and integrates per row (`metrics/event.py:535-560`).

**Method.** `x06_pr_auc_ties.py`:
- Part A: Codex's case, with `sklearn.metrics.average_precision_score` as a tie-aware reference.
- Part B: n=40, probabilities rounded to 0.1, 500 joint permutations (seed 20261208).

**Result.**
- Part A:
  - labels `[1,1,0,0]`: `pr_auc=0.875000`, P@50%R `1.000000`;
  - labels `[0,0,1,1]`: `pr_auc=0.291667`, P@50%R `0.333333`;
  - sklearn AP is `0.500000` for both.
- Part B: 9 distinct probability values. PR-AUC ranged from 0.4741 to 0.6080, with 289 distinct values across 500 orders. The sklearn AP is 0.5979.

**Verdict.** **Reproduced.**

**Still open.** Nothing for this claim.

## X7 (ENG-12): regime indicators with no break; NaN labelled DOWN

**Question.** Does `create_regime_indicators` flag early rows when there is no changepoint? Is NaN classified as DOWN?

**Positions.**
- X: `02-code-and-release-quality.md:76`.
- C: `05_methodology_cv_gates_metrics.md:397-410` (CVG-14) is a different bug: look-ahead in rows after a real break.
- G: no finding located.

The code sets `periods_since[i] = i` when there is no changepoint (`changepoint.py:571-581`), and the `abs(nan) <= t` comparison falls through to `else: DOWN` (`regimes.py:243-249`).

**Method.** `x07_regime_indicators.py`:
- Part A: Codex's case.
- Part B: a seeded N(0,1) series (n=60) passed through `detect_changepoints_variance` with the default `recent_window=4`.
- Part C: `classify_direction_regime([nan, 0.1, -0.1, 0.0], 0.05)`.

**Result.**
- Part A: `is_regime_change=[0, 1, 1, 0, 0, 0, 0, 0, 0, 0]`.
- Part B: changepoints detected `[]`; rows flagged `[1, 2, 3, 4]`.
- Part C: `['DOWN', 'UP', 'DOWN', 'FLAT']`.

**Verdict.** **Reproduced**, both parts.

**Still open.** Nothing for this claim.

## X8 (ENG-14): `simulate_ar(0.9999)` is far from stationarity at the first retained point

**Question.** Is the first retained point's variance about 98.7, against 5,000.25 at stationarity?

**Positions.**
- X: `02-code-and-release-quality.md:78`.
- C: no finding located.
- G: no finding located.

The code starts from zeros with `burn_in = max(100, 10·(p+q))` (`simulators.py:52,189-190`). The module docstring discloses zero initialization and "approximately stationary … lengthen `burn_in` to tighten" (`simulators.py:19-21`).

**Method.** `x08_simulate_ar.py`:
- Part A: Codex's call.
- Part B: seed 20261208 with 20,000 paths, and φ=0.9 as a control.
- The finite-run formula is (1−φ^(2(B+1)))/(1−φ²).

**Result.**

| Case | Empirical variance | ddof=0 | Formula | Stationary |
|---|---:|---:|---:|---:|
| Part A: φ=0.9999, seed 42 | 98.696 ± 1.396 | 98.686 | 99.997 | 5000.25 |
| Part B: φ=0.9999, seed 20261208 | 101.028 ± 1.010 | — | 99.997 | 5000.25 |
| Control: φ=0.9 | 5.296 ± 0.053 | — | — | 5.26 |

**Verdict.** **Reproduced.** Codex's 98.686 is the ddof=0 variance. The behaviour follows the documented zero-init design, but with the default burn-in the near-unit-root output is about 2% of the stationary variance, and the docs do not quantify this.

**Still open.** Whether this is a defect or a documentation gap is a severity call.

## X9 (STAT-08): binned Murphy components do not add up to the raw Brier score

**Question.** Does `compute_direction_brier([.01, .09], [0, 1])` give a raw score of 0.4141 while rel − res + unc = 0.4525?

**Positions.**
- X: `03-statistical-validity.md:118`.
- C: `05_methodology_cv_gates_metrics.md:795` notes that the decomposition was "not verified numerically", and that the identity is exact only when the forecasts within a bin are equal.
- G: no finding located.

The private helper's docstring states `BS = Reliability - Resolution + Uncertainty` (`metrics/event.py:222-224`). It uses 10 fixed bins (`:245-249`).

**Method.** `x09_brier_murphy.py`:
- Part A: Codex's case.
- Part B: n=500 forecasts from Beta(2,2) with calibrated outcomes (seed 20261208).
- Both parts compare against a decomposition with one group per distinct forecast value.

**Result.**

| Case | Brier | Rel | Res | Unc | Rel − Res + Unc | Gap | Exact-level sum |
|---|---:|---:|---:|---:|---:|---:|---:|
| Part A (Codex) | 0.4141 | 0.2025 | 0.0000 | 0.2500 | 0.4525 | +0.0384 | 0.4141 |
| Part B (independent) | 0.1992 | — | — | — | 0.1990 | −0.0002 | 0.1992 |

**Verdict.** **Reproduced.** For continuous, well-spread forecasts the gap is small (−0.0002). It is large only when distinct forecasts share a bin, as in Codex's case.

**Still open.** The fix is a label, or grouping by exact level. The size of the gap on realistic data is small.

## X10: CITATION.cff fails the CFF 1.2.0 schema

**Question.** Does `CITATION.cff` validate against CFF 1.2.0?

**Positions.**
- X: `02-code-and-release-quality.md:82`.
- C: `02_prior_audit_reconciliation.md:45` marks CITATION.cff "FIXED" for ORCID and date only, without schema validation.
- G: no finding located.

**Method.** `x10_citation_cff.py`, run as `cffvenv/bin/python -I x10_citation_cff.py`. The venv was created with `uv venv` and has cffconvert 2.0.0 and jsonschema 3.2.0. The script runs:
- `cffconvert --validate`;
- jsonschema Draft7 against `downloads/cff_schema_1.2.0.json`, fetched from the citation-file-format repository at tag 1.2.0. Its sha256 is `0b8d2214…`, and its parsed JSON equals cffconvert's bundled schema.

The CITATION.cff sha256 is `fbdd6637…`.

**Result.**
- cffconvert: exit code 1, `On instance['references'][1]['conference']: 'NeurIPS'`.
- jsonschema: one error, `path=references.1.conference message='NeurIPS' is not of type 'object'`.

**Verdict.** **Reproduced.** Exactly one schema error, at the place Codex names.

**Still open.** Nothing for this claim.

## X11 (BENCH-02): pooled DM and direction accuracy cross series boundaries

**Question.** Do the DM p-value and direction accuracy change when only the order of the series changes?

**Positions.**
- X: `04-tests-and-benchmarks.md:57-61`.
- C: no finding located on order dependence; CODE-05 is about flattening input shapes.
- G: no finding located.

The runner flattens before `dm_test` (`compare/runner.py:253-274`) and takes `np.diff` over the flattened arrays (`compare/base.py:560-564`).

**Method.** `x11_pooled_dm.py`:
- Part A: Codex's case, plus 1,000 random row orders (seed 0).
- Part B: the public `run_comparison` on 30 random-walk series (60 points, h=12, seed 20261208), in original and permuted row order. Per-series direction accuracy is the order-free reference.

**Result.**
- Part A:
  - p in row order `0.85184`; in sorted order `0.85471`;
  - across 1,000 random orders, p ranges from 0.77530 to 0.86694.
- Part B:

  | Measure | Original order | Permuted order | Per-series reference |
  |---|---:|---:|---:|
  | Pooled direction accuracy, `last` model | 0.0808 | 0.0724 | 0.0000 |
  | DM statistic | −6.47 | −6.70 | — |

  The DM p-value is ≈0 in both orders.

**Verdict.** **Reproduced.** For a flat forecast, the nonzero pooled direction accuracy comes entirely from the boundary pairs between series.

**Still open.** No decision reversal at 5% was shown; Codex says the same.

## X12 (BENCH-03): one seasonal period (12) for every frequency

**Question.** Is `season_length=12` applied to all frequencies? Does the hourly seasonal-naive MAE change from 1,452.53 to 353.86 with the correct period?

**Positions.**
- X: `04-tests-and-benchmarks.md:65-67`.
- C: no finding located.
- G: no finding located.

**Method.** `x12_season_length.py` prints the runner lines and computes the MAEs from the cached official CSVs.

The CSV hashes:
- `Hourly-train.csv`: `ea59b778…`;
- `Hourly-test.csv`: `71a57fcc…`;
- `M4-info.csv`: `26a75cc9…`.

All 414 hourly series are used. Codex's per-frequency sampling caps at 1,000, so the sample is the same.

**Result.**
- `409:     adapters = build_adapters(args.models, season_length=12)` is called once, outside any per-dataset loop. The comment at `:408` reads "using monthly seasonality as default".
- M4-info hourly: `Frequency values=[24]`, `Horizon values=[48]`.
- Pooled MAE over 414×48:

  | Season | MAE |
  |---:|---:|
  | 1 (last value) | 1218.06 |
  | 12 | 1452.53 |
  | 24 | 353.86 |

**Verdict.** **Reproduced**: the code fact, and both MAEs exactly.

**Still open.** I could not check Codex's quarterly pair (1,074.73 / 726.73) because the quarterly CSVs are not in the cache.

## X13 (BENCH-04): the FRED multi-series loader transposes the time axis

**Question.** Does `load_fred_rates([...])` build a (time, series) matrix that `TimeSeriesDataset` reads as (series, time)?

**Positions.**
- X: `04-tests-and-benchmarks.md:71-73`.
- G, independently: `02-CODE-QUALITY-AND-COHERENCE-AUDIT.md:127` (`fred.py:158` "column_stack produces (n_obs, n_series)").
- C: no finding located. C did not run network loaders (`03_code_quality_and_api.md:592`).

**Method.** `x13_fred_mock.py`. A fake `fredapi` module returns date-indexed series; there is no network. A recorder stands in for `TimeSeriesDataset` to capture the matrix.

**Result.**
- Two aligned series with n=20: `ValueError: train_end_idx (16) leaves only -14 test observations`.
- n=200: `train_end_idx (160) leaves only -158`.
- Single-series control: `values.shape=(20,) train=(16,) test=(4,)`.
- Captured matrix: `shape=(20, 2)`, with `n_obs = values.shape[-1] = 2`.
- With B's dates shifted by 2 days, the first row is `[100.0, 200.0]`: A on 2024-01-01 paired with B on 2024-01-03, with no warning.

**Verdict.** **Reproduced.** The dates are also discarded before stacking.

**Still open.** Live FRED was not run.

## X14 (examples/10): three flaws in the end-to-end pipeline

**Question.**
- Is the scaler fitted before CV?
- Is the `shift(168)` baseline 24 h early for a `shift(-24)` target?
- Is "MASE" a ratio of test MAEs?

**Positions.**
- X: `09-presentation-and-positioning.md:24`.
- C: no finding located.
- G: no finding located.

The code: `examples/10_end_to_end_pipeline.py:320-322` (scaler on all of `X_train`), `:336-354` (CV on `X_train_scaled`), `:197` (`shift(168)`), `:204` (`shift(-24)`), `:403` (`mase = mae / naive_mae`, both on the test set).

**Method.** `x14_example10.py` runs the example unchanged via `runpy`; its stdout is in `x14_example10_stdout.txt`. The script then inspects the example's own objects.

**Result.**
- The example prints `Temporal Boundary: HALT - Gap 0 < required 24 for h=24` and then `Note: Model shows predictive signal`.
- (a) Scaler before CV:
  - `scaler.n_samples_seen_=16608` equals `len(X_train)`, and every CV validation block (15768..16607) lies inside it;
  - Ridge CV MAE is 7.0013 with the global scaler and 7.0012 with a per-fold scaler.
- (b) Baseline timing: verified for every row that target = load(issue + 24 h) and baseline = load(issue − 168 h), so the baseline is 192 h before the target. Test MAE:
  - `shift(168)` baseline: 9.3923;
  - correct same-hour-last-week (`shift(144)`): 8.6742.
- (c) "MASE":

  | Model | Example's ratio | MASE (m=24) | MASE (m=168) |
  |---|---:|---:|---:|
  | Ridge | 0.713 | 0.738 | 0.747 |
  | GradientBoosting | 0.680 | 0.704 | 0.712 |

  MASE here uses the in-sample naive scale.

**Verdict.** **Reproduced**, all three as code facts:
- The scaler leak is real but changes the CV MAE only in the fourth decimal here.
- The early baseline is about 8% worse than the correct one (9.39 vs 8.67), which flatters the models.
- The "MASE" column is a relative test MAE.

**Still open.** Nothing for this claim.

## X15 (DOC-06): no `api/index`, no `py-modindex`, README links `/api/`

**Question.** Do the README's API link and the homepage's module-index link resolve?

**Positions.**
- X: `05-documentation-and-examples.md:84`.
- C: no finding located.
- G: no finding located.

**Method.**
- `x15_docs_nav.py`: docs source and the local HTML build. The build is at `$S/main/html/`, built 2026-12-08 with Sphinx 9.2.0; the log ends `exit=0`.
- `x15b_live_urls.py`: HTTP status of the hosted pages on 2026-12-08, about 18:54 UTC.

**Result.**
- Docs source:
  - `docs/api/` has 21 files and no index source;
  - `docs/index.rst` toctree lists `api/gates`…`api/viz` (21 entries);
  - `docs/index.rst:131: * :ref:\`modindex\``;
  - module-declaring directives: 0. Only `viz.md` uses `currentmodule`, which declares no module.
  - `README.md:185` links `…/en/latest/api/`.
- Local build: 21 `api/*.html`; `api/index.html` False; `py-modindex.html` False; `index.html` links `py-modindex.html` once.
- Live: Read the Docs `/en/latest/api/`, `/api/index.html` and `/py-modindex.html` all return 404, while `/api/gates.html` returns 200. GitHub Pages returns the same (404, 404, 200).

**Verdict.** **Reproduced.** The live check settles the Read the Docs side, which Codex could not reach (HTTP 403).

**Still open.** Nothing for this claim.

## X16: the README's "47.8%" uses the KFold MAE as denominator

**Question.** Where does 47.8% come from, and what are both ratios?

**Positions.**
- X: `05-documentation-and-examples.md:80` (DOC-04) and `09-presentation-and-positioning.md:113`. It says 47.8% divides by 0.5854 and suggests "32.3% below the walk-forward estimate".
- C: `08_docs_accuracy.md:623` says "The README's 47.8% reproduces".
- G: no finding located.

**Method.** `x16_kfold_pct.py` prints the source lines and runs `examples/20_failure_kfold.py` unchanged via `runpy`. It recomputes both ratios from the example's scores and from independent fit/predict loops.

**Result.**
- Source:
  - `README.md:160` says "47.8% fake improvement";
  - `examples/20_failure_kfold.py:245`: `degradation = (WF − KF) / KF * 100`;
  - `:248` prints "KFold MAE is 47.8% better than WalkForwardCV";
  - `:404` computes the same ratio for the plot.
- Example run: KFold MAE 0.5854, walk-forward 0.8653.
  - (WF − KF)/KF = 47.8%;
  - (WF − KF)/WF = 32.3%.
- Independent loops give the same numbers.
- `docs/tutorials/failure_cases.md:220-223` quotes stale MAEs (0.52 / 0.77). Those give 48.1% / 32.5%, yet the page states 47.8%.

**Verdict.** **Reproduced.** Both are arithmetic facts, so C ("reproduces") and X ("misleading denominator") are both right. "KFold MAE is 47.8% better" uses KFold as the base. The accurate pair of statements is "walk-forward MAE is 47.8% higher" or "KFold MAE is 32.3% lower". Which one is "fairer" is a wording choice, not a computation.

**Still open.** The tutorial's stale MAEs (0.52 / 0.77 vs the current 0.5854 / 0.8653) are a separate doc drift that no audit lists.
