# Code quality, API design and safe defaults — temporalcv audit 2026-12-08
> Scope: `src/temporalcv/` (65 files, 30,980 lines): fleet axes 1 (style), 3 (code quality), 4 (API design), 6 (security and safe defaults) · Commit: 55b87d9 · Auditor: Claude (subagent C1) · Method: `inspect.signature` sweep over all 189 exports, bad-input probes (typos, NaN, empty, 2-D, swapped arguments), an AST length scan, `mypy --strict`, extra ruff rules, a `pip-audit`, pickle and sklearn-`clone` round-trips, and reading every flagged site. Everything ran with `$S/venvs/dev313/bin/python` (Python 3.13.17, numpy 2.5.5, sklearn 1.9.1, statsmodels 0.15.0). Scripts and outputs are in `$S/C1/`.

## Summary
The code is tidy on the surface. ruff and the formatter are clean, `mypy --strict` reports only 2 errors, every result object is frozen and has a versioned `to_dict`, and 281 of the 384 `ValueError`s quote the offending value. API coherence is where it falls short, together with the library's own rule "never fail silently". A typo in `alternative` (`"two_sided"`) silently turns the two-sided DM, CW and GW tests into one-sided tests (p = 0.98 instead of 0.03). `ValidationReport` reports **PASS when every gate was SKIPPED**. Its `status` is a `str`, while `GateResult.status` is an `Enum`, so `report.status == GateStatus.HALT` is never true (CODE-02, blocker). Sibling functions disagree on argument order: passing `run_gates_stratified` its arguments in `compute_stratified_metrics`' order turns per-regime verdicts from PASS/HALT/PASS into HALT/HALT/HALT. They also disagree on parameter names; `STYLE.md`'s own naming canon is mostly unused. Further silent failures: the gate's model-cloning helper falls back to *mutating the caller's model*, and the conformance suite is built on `assert`, so `python -O` turns it off. Two forward-compatibility hazards also need attention: statsmodels 0.16 will change the return type that `stationarity.py` unpacks, and `pp_test` is a zero-lag Dickey–Fuller test labelled Phillips–Perron. Benchmark checkpoints silently return a previous run's models. On security there is nothing serious: no network code of its own, no pickle/eval/yaml, no secrets, and `pip-audit` finds 0 vulnerabilities in 169 packages.

## Findings index
| ID | Severity | Confidence | One-line summary |
|---|---|---|---|
| CODE-01 | fix-recommended | high | A typo in `alternative`/`loss`/`basis`/`metric` is silently accepted; the DM/CW/GW tests become one-sided |
| CODE-02 | blocker | high | Gate aggregation fails open: all-SKIP ⇒ "PASS"; `report.status` (str) ≠ `GateStatus` (Enum) |
| CODE-03 | fix-recommended | high | (predictions, actuals) order flips between siblings; a swap changes gate verdicts |
| CODE-04 | fix-recommended | high | One concept, many parameter names; STYLE.md's naming canon is mostly unused |
| CODE-05 | fix-recommended | high | No shared input validator: empty ⇒ R²=1.0, NaN ⇒ hit rate 0.5, 2-D silently flattened |
| CODE-06 | fix-recommended | high | `gates._clone_model` silently reuses and mutates the caller's model when cloning fails |
| CODE-07 | fix-recommended | medium | Two public HAC entry points with different scale, divisor, default bandwidth and validation |
| CODE-08 | fix-recommended | high | The exported conformance suite is built on `assert`: `python -O` passes a leaky KFold |
| CODE-09 | fix-recommended | high | Estimators can't be `clone`d; reprs omit params; `predict_interval` has 3 return types |
| CODE-10 | fix-recommended | medium | Public-surface incoherence: documented features sit outside ADR 0002's stable surface; parallel APIs |
| CODE-11 | fix-recommended | medium | "Frozen" results are shallow and alias caller arrays; `__post_init__` on only 6 of 40 |
| CODE-12 | fix-recommended | high | `statistical_tests.py` copies its validation, loss, variance and p-value code into each test |
| CODE-13 | minor-observation | high | Long functions are mostly docstring; decompositions for the worst five and the four big modules |
| CODE-14 | fix-recommended | high | statsmodels 0.16 (or July 2027) changes the `adfuller`/`kpss` return type that `stationarity.py` unpacks |
| CODE-15 | fix-recommended | high | `pp_test` is exactly `adfuller(maxlag=0)` yet is named, tagged and documented as Phillips–Perron |
| CODE-16 | fix-recommended | high | Benchmark checkpoints are keyed by dataset name only, so a new run silently returns old models |
| CODE-17 | fix-recommended | medium | Silent clamps and suppressed warnings (max_lag, bandwidth, KPSS bounds, GARCH, failed bootstrap draws) |
| CODE-18 | minor-observation | high | RNG: `random_state` / `rng` / `seed`; legacy `RandomState`, seed fixed at 42 and re-seeded on every call |
| CODE-19 | fix-recommended | high | The API test snapshots names only; 33 of 44 wide signatures have no keyword-only marker |
| CODE-20 | minor-observation | high | Typing is close to `--strict`-clean; inventory of the 23 ignores; `python_version="3.10"` breaks bare `mypy` |
| CODE-21 | accepted-as-design | high | Security posture is sound: no network/pickle/eval/yaml, JSON-only persistence, 0 CVEs, no secrets |
| CODE-22 | minor-observation | high | Dead code and leftover duplicates (2 unused helpers, a no-op statement, 2 inline AR(1) loops, a stale B905 rationale) |

## Yardstick compliance

### `library-design-playbook.md` (scored per section)
| § | Rule | Verdict | Evidence |
|---|---|---|---|
| 1 | Light base + mixins + duck typing, no deep ABC tree, no runtime registry | compliant | Splitters subclass only sklearn `BaseCrossValidator`. The two ABCs (`BootstrapStrategy` `bagging/base.py:44`, `ForecastAdapter` `compare/base.py:314`) hold shared implementation. |
| 1 | Capabilities as tags (data) | partial | `temporal_tags()` exists only on the 4 `cv.py` splitters (`cv.py:959,1177,1344,1666`). It is missing from `PurgedKFold`, `CombinatorialPurgedCV`, `PurgedWalkForward`, bootstrap strategies and adapters: the purged family is exactly where a capability (`forward_only=False`) differs. |
| 1 | Executable conformance suite | partial | It exists and is exported (`conformance.py`). It rests on `assert`, so `-O` disables it (CODE-08), and it has no profile for bidirectional splitters: `check_temporal_splitter(PurgedKFold())` fails. |
| 2 | `@runtime_checkable` Protocols as a static aid only | compliant | `isinstance` against Protocols appears only at boundaries: `conformance.py:76,296,384`, `compare/adapters/multi_series.py:91,259`. |
| 2 | Inherit the ecosystem base for interop | partial | Splitters do. `TimeSeriesBagger`, `NestedWalkForwardCV` and the conformal predictors don't, so `sklearn.clone` fails (CODE-09). |
| 2 | Stateless strategy as a callable; stateful as a Protocol with a default | compliant | `statistic_fn` in `inference/block_bootstrap_ci.py:181`; the `VolatilityEstimator` Protocol `metrics/volatility_weighted.py:68`. |
| 3 | `frozen=True, slots=True` | compliant | 40 of 40 `SCHEMA_VERSION` classes are frozen and slotted (runtime scan). |
| 3 | `__post_init__` validation | non-compliant | 6 of 40 (CODE-11). |
| 3 | Explicit `to_dict()` + versioned schema | compliant | `_serialization.py:92-105` fails loud on unknown types. Caveat: NaN fields give non-strict JSON (CODE-11). |
| 3 | Status-aware (ok/skipped/error) | partial | `GateStatus.SKIP` exists, but aggregation counts SKIP as PASS, and guardrails set `passed=True` on skip (CODE-02). |
| 3 | Point estimate = degenerate distributional result | non-compliant | Acknowledged as intent only (`STYLE.md:37-38`). |
| 4 | `ArrayLike` public inputs | partial | 168 `ArrayLike` vs 5 `np.ndarray`-typed inputs (`compare_multiple_models` `statistical_tests.py:1882`, `compare_models_horizons` :2481, `reality_check_test` :3059, `spa_test` :3217, `run_gates_stratified.regimes` `gates.py:1670`). `compare_multiple_models` raises `TypeError` on lists. |
| 4 | Reserved `xp`/narwhals seam | partial | `as_array` (`_typing.py:25`) is called 5 times; `np.asarray` 235 times. `_typing.py:11-14` admits this. |
| 4 | Lazy splitter iterator; `get_n_splits` may be `None` | partial | `cv.py` splitters are generators. The purged splitters return a `list_iterator`, materializing every fold; `CombinatorialPurgedCV` materializes all C(n,k) folds. The Protocol permits `None`. |
| 5 | Frozen core Protocol + additive sub-Protocols | compliant | `CrossFitter(Splitter)` `protocols.py:63`. |
| 5 | Tiered deprecation; frozen tier gated by an API test | partial | The test snapshots names, not signatures. The one deprecation uses `DeprecationWarning`, which is hidden by default (CODE-19). |
| 5 | Stdlib exceptions with diagnostic messages; no custom hierarchy | compliant | 384 `ValueError` raises, 281 of them f-strings carrying the value. The only custom classes are `DatasetNotFoundError(FileNotFoundError)` `benchmarks/base.py:34` and `UndefinedMetricWarning` `metrics/event.py:52`. |
| 5 | No `assert` in `src/` | non-compliant | 49: 44 in `conformance.py`, 5 in `cv.py` (CODE-08). |
| 5 | `__all__` per module | partial | 7 modules lack it (CODE-10). |
| 5 | Canonical parameter names; domain suffixes | non-compliant / partial | CODE-04. 30 of 40 result classes end in `*Result`. |
| 5 | Flat layout until an ADR trigger | compliant | ADR 0002 documents the subpackages, but see CODE-10. |
| — | "Next-contributor rule" (Protocol for what you accept, ABC for what you share, ecosystem base for interop, conformance suite) | partial | The first two hold. Interop and conformance have the gaps above. |

### `STYLE.md` and the ADRs
- `STYLE.md:28-36` marks "frozen + slots + `__post_init__` + `to_dict()` + `SCHEMA_VERSION` ✅ across every result object". The `__post_init__` part is false: 6 of 40 (CODE-11).
- The naming canon at `STYLE.md:55` is `X, y, time_index, train_idx, test_idx, n_splits, gap, horizon, rng`. `time_index` appears 0 times. `gap` is used by 1 of 7 splitters. `rng` is used by 2 public functions, against 14 that use `random_state` (CODE-04, CODE-18).
- ADR 0002 §1 makes the top-level namespace the only stable surface. Yet 79 documented names exist only under subpackages, among them `viz` (21), `compare` (19) and `benchmarks` (18) (CODE-10).
- ADR 0002 §4 (`ArrayLike` inputs) has the 5 exceptions listed above.
- ADR 0002 §2: the API test guards names, not signatures (CODE-19).

---

### CODE-01: A typo in `alternative`/`loss`/`basis`/`metric` is silently accepted; DM/CW/GW go one-sided

**Axis:** API design
**File(s):** `statistical_tests.py:933-950` (dm_test), `:1218-1232` (gw_test), `:1507-1512` (cw_test), `:612,635-647` (`_sn_pvalue`), `:2789-2792` (forecast_encompassing_test), `:3146-3155` (reality_check_test), `:3298-3307` (spa_test); `regimes.py:146`; `persistence.py:226,402`; `diagnostics/influence.py:165-167`; `diagnostics/sensitivity.py:211-215`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `C1/literal_probe.py`, `C1/literal_probe2.py`, passing the bogus value `"two_sided"`:
```
dm_test.alternative     ACCEPTED pvalue=0.9845 (greater=0.9845, two-sided=0.0309)
cw_test.alternative     ACCEPTED pvalue=0.99999 (two-sided=1.6e-09)
gw_test / compare_horizons / forecast_encompassing_test .alternative   ACCEPTED
reality_check_test.loss / spa_test.loss / compute_dm_influence.loss    ACCEPTED (=> absolute)
classify_volatility_regime.basis ACCEPTED (=> 'levels'); compute_move_threshold.target_mode ACCEPTED (=> 'change')
gap_sensitivity_analysis(metric="MAE")  => computes MSE (np.allclose with metric="mse": True)
```
By contrast, 20 other enum parameters (`dm_test.loss`, `variance_method`, `window_type`, `aggregation`, `kernel`, `regression`, ...) reject the same value with a clear `ValueError`.

**Observation**: The dispatch code is `if x == "two-sided": … elif x == "less": … else:  # greater`. Any unrecognized string takes the final branch.
**Reasoning**: `dm_test` is the headline inference API. A single-character slip (`two_sided` and `two-sided` both appear in the wider ecosystem) returns a one-sided p-value with no warning: here 0.98 instead of 0.03, which flips the conclusion. `metric="MAE"` is an easy slip because `gate_suspicious_improvement` defaults `metric_name="MAE"`. The `Literal` annotations protect only users who run a type checker.
**Options**:
- A: Validate at entry with one shared helper, `_check_choice(name, value, allowed)`. That is ~10 call sites, non-breaking, and also fixes the forms with a typo-tolerant `else`.
- B: Switch to `StrEnum` parameters. This is heavier and still needs runtime validation on 3.10.
- C: Status quo.
**Recommendation**: A. Add one table-driven test that passes a bogus value to every `Literal` parameter in `__all__`: the `sigs.json` approach in `C1/` enumerates them. Doing the CODE-12 refactor first would move the three `alternative` dispatches into a single helper.

### CODE-02: Gate aggregation fails open: all-SKIP ⇒ "PASS"; `report.status` (str) ≠ `GateStatus`

**Axis:** API design / Security+safe defaults
**File(s):** `gates.py:90-96` (`GateStatus(Enum)`), `gates.py:160-174` (`ValidationReport.status -> str`), `gates.py:1605-1628` (`StratifiedValidationReport.status`), `gates.py:1530-1558` (`run_gates`); `guardrails.py:166-171,263,341,381,398,408,469` (skip ⇒ `passed=True`)
**Severity:** blocker
**Confidence:** high
**Evidence:** `C1` inline probe:
```
all-SKIP report status: 'PASS' str
empty report status: 'PASS'
report.status == GateStatus.HALT -> False ; gate.status == 'HALT' -> False
guardrail baseline=0: passed True bool True skipped ['suspicious_improvement: baseline_metric <= 0']
```

**Observation**: `ValidationReport.status` returns "HALT" if any HALT, "WARN" if any WARN, and otherwise "PASS", including when every gate SKIPped (n < 30 at `gates.py:1231-1236,1435`, baseline ≤ 0 at `:939-942`) and when the list is empty. `summary()` then prints `OVERALL STATUS: PASS`. Guardrails behave the same way: a skipped check returns `passed=True`, and `bool(result)` is `True`. `GateStatus` is a plain `Enum`, while the report's `status` is a `str`. Code that compares across the two never fires and raises no error.
**Reasoning**: The gates are the library's trust surface. A user with little data, or with a zero baseline, gets an unqualified PASS from a report in which nothing was checked. A CI guard written as `if report.status == GateStatus.HALT:` (the natural reading, since every `GateResult` exposes the enum) can never trigger. The README happens to use the string form (`README.md:110`), which works, but the type split is a trap.
**Options**:
- A: Make `GateStatus(str, Enum)` so that both comparisons work (StrEnum semantics on 3.10). Return `GateStatus` from `.status`. Add a `SKIP`/`INCONCLUSIVE` overall status when no gate produced PASS/WARN/HALT, and make guardrails report `passed=None` (or a separate `ran` flag) on skip. Breaking only for code that relied on "all-SKIP ⇒ PASS".
- B: Keep `str`, but return "SKIP" when every gate skipped and document the enum/str split loudly.
- C: Status quo.
**Recommendation**: A. The `(str, Enum)` mixin keeps `report.status == "HALT"` working, so the type change is source-compatible for README-style code. The SKIP aggregation is the release-blocking part.

### CODE-03: (predictions, actuals) order flips between siblings; a swap changes gate verdicts

**Axis:** API design
**File(s):** pred-first: `metrics/core.py:106-534` (12 functions), `metrics/asymmetric.py:55-443`, `metrics/volatility_weighted.py:319-547`, `persistence.py:326,543,642`, `regimes.py:471`, `conformal.py:1315`. Actuals-first: `metrics/quantile.py:58,142,266,367,439` (`compute_pinball_loss(actuals, quantile_preds, tau)` etc.), `statistical_tests.py:1541` (`pt_test(actual, predicted)`), `:2671` (`forecast_encompassing_test(actual, forecast_a, forecast_b)`), `gates.py:1670` (`run_gates_stratified(overall_gates, actuals, predictions)`), `metrics/__init__.py:115` (`mc_skill_score(actuals, predictions)`, which wraps the pred-first `compute_move_conditional_metrics`)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `C1/analyze_sigs.out` (order table), plus a swap probe on the same data:
```
compute_bias(preds, actuals) = -0.071 ; swapped = 0.071
compute_mape(preds, actuals) = 5.601  ; swapped = 5.728
run_gates_stratified per-regime: correct {HIGH: PASS, LOW: HALT, MED: PASS}
                     swapped (compute_stratified_metrics order) {HIGH: HALT, LOW: HALT, MED: HALT}
```

**Observation**: The 26 point and regime metrics are `(predictions, actuals)`. Quantile metrics, `pt_test`, the encompassing tests, `run_gates_stratified` and the README's `mc_skill_score` alias are actuals-first. The two regime functions sit side by side in the API, `compute_stratified_metrics(predictions, actuals, regimes)` and `run_gates_stratified(gates, actuals, predictions, regimes)`, yet take opposite orders.
**Reasoning**: Positional calls are the norm in notebooks. For symmetric losses a swap does no harm, which hides the problem during testing. For bias, MAPE and anything that builds a persistence baseline from "actuals" (`run_gates_stratified` at `gates.py:1786`), the result changes, including gate verdicts. Keyword names also differ (`actual` vs `actuals`, `predicted` vs `predictions`), so even keyword calls don't port across functions.
**Options**:
- A: Pick `(actuals, predictions)` (sklearn's `y_true, y_pred`) or `(predictions, actuals)` (the current majority), make everything after the arrays keyword-only, and deprecate the odd ones with a positional-order shim that warns.
- B: Leave the order alone and make all array arguments keyword-only in 3.0.
- C: Status quo plus documentation.
**Recommendation**: B for 3.0, since it removes the hazard whichever order wins. Meanwhile, rename the singular outliers (`actual`, `predicted`) to the plural canon now, with deprecation aliases.

### CODE-04: One concept, many parameter names; STYLE.md's naming canon is mostly unused

**Axis:** Style+consistency / API design
**File(s):** sites in the table (from `C1/analyze_sigs.out`, `inspect.signature` over all 189 exports)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:**

| Concept | Spellings in the public API (site) | Canon (`STYLE.md:55`) |
|---|---|---|
| forecast horizon | `h` ×15 (`dm_test` `statistical_tests.py:657`, `cw_test` :1258, `reality_check_test` :3059, `compute_dm_influence` `diagnostics/influence.py:83`, `theoretical_ar1_*_bound` `validators/theoretical.py:61,126`); `horizon` ×9 (`WalkForwardCV` `cv.py:603` default None, `NestedWalkForwardCV` :1999 default 1, `BellmanConformalPredictor` `conformal.py:567` default 5) | `horizon` |
| train/test separation | `gap` (`TimeSeriesCrossValidator` `cv.py:984`), `purge_length` (same class; `gap=2,purge_length=3` gives folds identical to `gap=5`), `extra_gap` ×6 (`WalkForwardCV`, `CrossFitCV`, `PurgedWalkForward`, `gate_temporal_boundary`, `walk_forward_evaluate`), `purge_gap` ×3 (`cv_financial.py:260,465,633`), `gap_blocks` (`BlockedTimeSeriesCV` `cv.py:1200`), `embargo_pct` | `gap` |
| window | `window_type: Literal` ×4 vs `expanding: bool` (`TimeSeriesCrossValidator`); `window_size` / `min_train_size` / `train_size` | — |
| folds | `n_splits` = number of folds everywhere except `CrossFitCV(n_splits=5)`, which yields 4 (`cv.py:1575`; documented at :1383 as "Number of temporal folds") | `n_splits` |
| RNG | `random_state` ×14, `rng` ×2 (`simulators.py:109,218`), `seed=42` (`benchmarks/base.py:336`) | `rng` |
| significance | `alpha` ×24, `significance` (`gate_residual_diagnostics` `gates.py:1143`), `bootstrap_alpha`; `alpha=0.5` is an asymmetry weight in `compute_asymmetric_mape` (`metrics/asymmetric.py:153`) | — |
| paired errors | `errors_1, errors_2` (`dm_test`, `gw_test`, `compare_horizons`) vs `errors1, errors2` (`compute_dm_influence`) | — |
| bootstrap block | `block_size` (`gate_signal_verification` `gates.py:310`, `reality_check_test`, `spa_test`); `block_length` (`MovingBlockBootstrap`, `ResidualBootstrap`, `create_*_bagger`, `bootstrap_block_length`); `expected_block_length` (`StationaryBootstrap`). `gate_signal_verification` takes both `block_size` and `bootstrap_block_length`. | — |
| replicates | `n_bootstrap` ×9, `n_boot` (`check_bootstrap_strategy` `conformance.py:260`), `n_shuffles` | — |
| lag order | `max_lag` ×6, `max_lags` (`adf_test` `stationarity.py:120`), `nlags` (`kpss_test` :198), `n_lags` (`gw_test`, `gate_synthetic_ar1`) | — |
| p-value field | `pvalue` (8 result classes) vs `p_value` (`WildBootstrapResult` `inference/wild_bootstrap.py:50`; `GateResult.details["tests"][…]["p_value"]` in `gate_residual_diagnostics`) | — |
| `tolerance` | a ratio, 1.5 (`gate_synthetic_ar1` `gates.py:718`, `check_against_ar1_bounds` `validators/theoretical.py:235`) vs a fraction, 0.1 (`gate_theoretical_bounds` `gates.py:1358`) | — |
| AR(1) bound arguments | `theoretical_ar1_mse_bound(phi, sigma_sq, h)` vs `theoretical_ar1_mae_bound(sigma, phi=0.0, h)`: order flipped, default only on one | — |
| improvement thresholds | `threshold`/`warn_threshold` (`gate_suspicious_improvement` `gates.py:897`) vs `improvement_threshold`/`warning_threshold` (`run_gates_stratified`, which forwards to it) | — |
| `aggregation` | `Literal` on `TimeSeriesBagger` vs `str` on `create_*_bagger` (3 `# type: ignore[arg-type]` at `bagging/__init__.py:114,164,214`) | — |
| `verbose` | `int` (`NestedWalkForwardCV`) vs `bool` (`walk_forward_evaluate`) | — |
| `check_*` prefix | 4 contracts: raises `AssertionError` (conformance ×4), returns `GuardrailResult` ×5, returns `GateResult` (`check_against_ar1_bounds`), returns `JointStationarityResult` (`check_stationarity`) | — |
| canon term `time_index` | used 0 times | `time_index` |

**Observation**: The table speaks for itself. `h` versus `horizon` partly follows a domain convention: DM-literature functions use `h`, CV uses `horizon`.
**Reasoning**: Keyword arguments don't transfer between siblings: `compute_dm_influence(errors_1=…)` is a `TypeError`. Users must learn the vocabulary of each module. The same word can also mean different things (`tolerance`, `alpha`, `n_splits`), and that kind of mismatch produces wrong results rather than errors.
**Options**:
- A: Write a canon table into STYLE.md with an explicit decision on `h` (and on `random_state` vs `rng`, see CODE-18). Rename via two-cycle deprecation aliases, and add a test that fails when a new export introduces a non-canonical spelling of a canon concept.
- B: Fix only the clear bugs (the meaning clashes `tolerance`/`n_splits`, and the identical-concept pairs `errors1`/`errors_1`, `p_value`/`pvalue`, `n_boot`) and document the rest.
- C: Status quo.
**Recommendation**: B now, A as the 3.0 programme. STYLE.md should either adopt what the code does or say "◷ planned" for the canon, so that it stops claiming a convention the code doesn't follow.

### CODE-05: No shared input validator: empty ⇒ R²=1.0, NaN ⇒ hit rate 0.5, 2-D silently flattened

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S6).** The severity is raised from fix-recommended to blocker: shape mismatches return silently wrong numbers. `compute_mae([[0], [2]], [0, 2])` returns 1.0 where the true value is 0; MSE gives 2.0 and RMSE 1.414 (`evidence/resolve/r1_lag52_cw_shape.py`; the Codex audit's ENG-13 found this). Input-shape validation moves to 2.3.2.

> **Correction, 2026-12-08 (cross-audit pass, [16 §8](16_cross_audit_synthesis.md#8-one-severity-scale), 16 E9a G8).** This finding did not examine the gates, where NaN does more harm. NaN turns a HALT into PASS in `gate_theoretical_bounds`, `gate_suspicious_improvement`, `gate_temporal_boundary`, `check_against_ar1_bounds` and `guardrails.check_suspicious_improvement`, and ±inf passes `gate_residual_diagnostics` (found by the Gemini audit, G02 C-06; `evidence/claims_gemini/`). The first roadmap left NaN handling to the shared validator in 2.4.0. It is raised to blocker and moved to 2.3.1: every gate raises on NaN and inf (14 §2).

**Axis:** Code quality / Security+safe defaults
**File(s):** `metrics/core.py:56-94` (`_validate_inputs`: length and NaN only), `:534-570` (R²), `:217-251` (sMAPE); `persistence.py:543`; `metrics/financial.py:373`; `metrics/asymmetric.py:55-443`; `statistical_tests.py:782-811` (dm_test: no ndim check); `stationarity.py:169,249,318` (`.ravel()` silently flattens 2-D); validators that do check: `hac.py:271-288`, `validators/numeric.py:47-80`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `C1/edge_probe.py` → `C1/edge_probe.out` (30 functions × 4 bad inputs). Excerpt:
```
empty: compute_r_squared -> 1.0 ; compute_smape -> 0.0 ; compute_direction_accuracy -> 0.0 ; compute_mae/mse/rmse/bias/mase -> NaN (+numpy RuntimeWarning)
NaN in predictions: compute_direction_accuracy -> 0.5 ; compute_hit_rate -> 0.5 ; compute_directional_loss -> 0.48 ;
                    linex/huber/asymmetric_mape/pinball/crps/sharpe -> NaN (no error)
2-D (n,2): 25 of 30 return a finite number, incl. dm_test (stat 1.58 vs -0.85 on column 0), pt_test (n=100 from 50 rows)
```
**Observation**: Each module has its own validation. `metrics/core` rejects NaN but accepts empty input; `metrics/asymmetric` rejects empty input but propagates NaN; almost nothing rejects 2-D input. There are 235 direct `np.asarray` calls and 5 calls to the reserved `as_array` seam.
**Reasoning**: An R² of 1.0 on an empty test set, or a 50% hit rate on NaN predictions, is a plausible-looking wrong number. This violates the project's first principle (`CLAUDE.md`: "NEVER fail silently"). The well-guarded functions (`hac._as_series`, `validators.numeric`) show the house style already exists; it just isn't shared.
**Options**:
- A: Promote one `_as_1d_finite(x, name, *, min_len=1, allow_nan=False)` into `_typing.py`, next to `as_array`, so the reserved seam becomes the real chokepoint, and call it from every public entry.
- B: Fix only the three wrong-value cases (empty R²/sMAPE/direction accuracy, NaN in direction-based metrics) and the 2-D acceptance in `dm_test`/`pt_test`.
- C: Status quo.
**Recommendation**: A. It is mechanical, and `edge_probe.py` converts directly into a parametrized regression test.

### CODE-06: `gates._clone_model` silently reuses and mutates the caller's model when cloning fails

**Axis:** Code quality
**File(s):** `gates.py:221-231` (fallback `return model`), the docstring claim at `gates.py:426-427`, callers `gates.py:283,594`; the differing twin `bagging/base.py:114-143` (fallback `deepcopy`, behind `except (ImportError, Exception)` at :137)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `C1` inline probe with a stateful model whose `fit` accumulates:
```
gates._clone_model returns same object: True
bagging._clone_model returns same object: False
gates._clone_model(TimeSeriesBagger) is same object: True
Online model n_seen after gate (state carried across all folds+shuffles): 1080
```
**Observation**: `sklearn.clone` raises `TypeError` for any model without `get_params`, which includes temporalcv's own `TimeSeriesBagger` (CODE-09). The gate helper then returns the original object. Every fold and every shuffle refits the user's instance, and the gate leaves it in whatever state the last fit produced. The bagging helper falls back to `deepcopy` instead.
**Reasoning**: The docstring promises that "Models are cloned for each shuffle to prevent state leakage from warm-start or incremental learning algorithms". For exactly those models, the promise is silently broken: state flows from the real-target fits into the shuffled-target fits and the reverse, and the caller's model is mutated as a side effect. Two private helpers with the same name and different semantics is a maintenance trap in itself.
**Options**:
- A: One shared `_clone_model`: try `sklearn.clone`, then `copy.deepcopy`, and raise `TypeError` naming the model if both fail. Never return the original.
- B: Keep the fallback but warn.
- C: Status quo.
**Recommendation**: A. It is a ~15-line change, and it removes a broad `except`.

### CODE-07: Two public HAC entry points with different scale, divisor, default bandwidth and validation

**Axis:** API design (statistical choice → auditor A)
**File(s):** `statistical_tests.py:445-500` (`compute_hac_variance`), the private duplicate kernel `statistical_tests.py:425-442` (`_bartlett_kernel`); `hac.py:201-215` (`bartlett_kernel`), `hac.py:390-471` (`long_run_covariance`), `hac.py:312-387` (`optimal_bandwidth`)
**Severity:** fix-recommended
**Confidence:** medium
**Evidence:** `C1/hac_compare.py`:
```
bw=3: compute_hac_variance=5.271646e-03 long_run_covariance/n=5.266626e-03 ratio=1.00095
default bandwidth at n=200: compute_hac_variance uses 4; optimal_bandwidth('newey_west') gives 5
compute_hac_variance on (200,2) input -> 0.00502 (silently pools both columns); all-NaN -> nan; n=1 -> nan + RuntimeWarning
long_run_covariance on the same bad inputs -> ValueError ("non-finite", "Need at least 2 observations")
```
**Observation**: Both are top-level exports. `compute_hac_variance` returns the variance of the *mean* (÷n) and uses `sum/(n−j)` autocovariances. `long_run_covariance` returns Ω (not ÷n) with `1/n` autocovariances. Their default bandwidth rules differ, and only the `hac` path validates input. The docstring at :473-479 explains why it deliberately doesn't delegate: to keep the DM statistics stable.
**Reasoning**: Two public functions that answer the same question on different scales, with different results, invite misuse. A user calling `compute_hac_variance` directly also gets none of the safety the `hac` module provides.
**Options**:
- A: Rename to private `_dm_hac_variance` and keep a deprecated public alias for two cycles. Point users to `hac.long_run_covariance(d)/n`, add `_as_series` validation, and replace `_bartlett_kernel` with `hac.bartlett_kernel`, which is numerically identical for `bandwidth ≥ 1`.
- B: Keep it public, but validate input and document the ÷n and (n−j) differences in a "See Also" table.
- C: Status quo.
**Recommendation**: A for the API. Whether DM should use (n−j) or n is auditor A's call.

### CODE-08: The exported conformance suite is built on `assert`: `python -O` passes a leaky KFold

**Axis:** Code quality / Security+safe defaults
**File(s):** `conformance.py:76-188` and onward (44 `assert`s); `cv.py:751,793,803,2226,2227` (5 type-narrowing `assert`s)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `C1/conformance_O.py`, with `sklearn.model_selection.KFold(3)` as the splitter:
```
-- normal:     check_temporal_splitter(KFold) raised AssertionError: KFold fold 0: lookahead — max(train)=59 >= min(test)=0.
-- python -O:  check_temporal_splitter(KFold) PASSED (no exception)
```
**Observation**: `STYLE.md:47-48` calls the conformance suite "the contract", and it is exported for consumers (`check_temporal_splitter` and three siblings). Under `-O` or `PYTHONOPTIMIZE` it becomes a no-op. The playbook (§5) says "no `assert` in `src/`".
**Reasoning**: Consumers such as `dml_ts` may call `check_temporal_splitter` as a runtime guard in a pipeline, not only in pytest. An optimized interpreter then certifies a look-ahead splitter. Counterpoint: sklearn's own `utils/estimator_checks.py` has 156 bare `assert`s (counted in the installed 1.9.1), but sklearn positions those checks as test-time tools.
**Options**:
- A: Replace each `assert cond, msg` with `if not cond: raise AssertionError(msg)`. This keeps the exception type that callers and tests expect, works under `-O`, and is mechanical; ruff `S101` lists all 49. Turn the `cv.py` narrowing asserts into explicit `ValueError`s or `typing.cast`.
- B: Document "test-time only; not valid under -O".
- C: Status quo.
**Recommendation**: A.

### CODE-09: Estimators can't be `clone`d; reprs omit params; `predict_interval` has 3 return types

**Axis:** API design
**File(s):** `bagging/base.py:146` (`TimeSeriesBagger`), `cv.py:1999` (`NestedWalkForwardCV`), `conformal.py:154,365,567,1057`; `cv.py:968-976` (`WalkForwardCV.__repr__` omits `horizon`); `cv.py:2598-2605` (`NestedWalkForwardCV.__repr__` uses non-constructor names)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `C1/pickle_probe.out` plus an inline interop probe:
```
TimeSeriesBagger clone FAILED: TypeError Cannot clone object ...
NestedWalkForwardCV clone FAILED; SplitConformalPredictor clone FAILED
cross_val_score(bagger) FAILED: TypeError ... should have a 'score' method
cross_val_score(Ridge, WalkForwardCV) -> [0.418 0.445 0.236]   # splitters interoperate fine
WalkForwardCV(n_splits=4, horizon=2, extra_gap=1) repr: WalkForwardCV(n_splits=4, window_type='expanding', window_size=None, extra_gap=1, test_size=1)
NestedWalkForwardCV repr keys not ctor names: ['search', 'n_outer', 'n_inner']; conformal predictors: default object repr
```
The predictor lifecycle and `predict_interval` return types:

| class | fit verb | `predict_interval` returns |
|---|---|---|
| `SplitConformalPredictor` | `calibrate` | `PredictionInterval` |
| `BootstrapUncertainty` | `fit` | `PredictionInterval` |
| `AdaptiveConformalPredictor` | `initialize` | `tuple[float, float]` |
| `BellmanConformalPredictor` | `initialize` | `tuple[float, float]` (plus `predict_intervals_batch` → `PredictionInterval`) |
| `TimeSeriesBagger` | `fit` | `tuple[ndarray, ndarray, ndarray]` (`alpha` is a method argument, not a constructor argument) |

**Observation**: The splitters inherit sklearn's base and interoperate. The estimator-like classes inherit `object`: there is no `get_params` and no `clone`. Reprs are hand-written and drift from the constructors. Pickling works for everything tested: 7 splitters, 5 stateful objects and 9 result types all round-trip, with folds and `to_dict` unchanged.
**Reasoning**: The playbook §2 says "inherit the ecosystem base purely for interop". Without it, `TimeSeriesBagger` can't go into `cross_val_score`, `GridSearchCV`, a `Pipeline` or `NestedWalkForwardCV(estimator=…)`, and the gates' clone fallback mutates it (CODE-06). A repr without `horizon` hides the one parameter that sets the leakage gap from logs and audit trails. One method name with three return contracts defeats generic code.
**Options**:
- A: Subclass `sklearn.base.BaseEstimator` (plus `RegressorMixin` for the bagger) so `get_params`, `clone` and repr come for free. Delete the hand-written reprs, or generate them from `inspect.signature`. Add a `SupportsPredictInterval` Protocol that returns `PredictionInterval`, and return a `PredictionInterval` from the online predictors' batch path.
- B: Only fix the reprs and document non-clonability.
- C: Status quo.
**Recommendation**: A. Inheriting `BaseEstimator` is additive. Unifying the return types is a 3.0 change; in the meantime, add a `PredictionInterval`-returning method beside each tuple-returning one.

### CODE-10: Public-surface incoherence: documented features sit outside ADR 0002's stable surface; parallel APIs

**Axis:** API design / Big-picture coherence
**File(s):** `__init__.py:335-551`; `viz/__init__.py`, `compare/__init__.py`, `benchmarks/__init__.py`, `metrics/__init__.py:111-160`, `inference/__init__.py`; overlapping pairs: `gates.py:897` vs `guardrails.py:124`, `gates.py:1143` vs `guardrails.py:433`, `gates.py:1530` vs `:1670`, `cv.py:603` vs `cv.py:984`; modules without `__all__`: `cv_financial.py`, `changepoint.py`, `stationarity.py`, `lag_selection.py`, `diagnostics/influence.py`, `diagnostics/sensitivity.py`, `bagging/strategies/residual_bootstrap.py`
**Severity:** fix-recommended
**Confidence:** medium
**Evidence:** `C1` inline `pkgutil` scan of subpackage `__all__` against the top-level `__all__`:
```
viz 21, compare 19, benchmarks 18, metrics 8 (incl. mase, mc_skill_score, compute_pr_auc, compute_direction_brier), inference 5, compare.adapters 6 names reachable only via subpackage paths
gate vs guardrail at 15% improvement: gate_suspicious_improvement -> WARN ; check_suspicious_improvement -> passed=True, 0 warnings
TimeSeriesCrossValidator(n_splits=4, gap=2, purge_length=3) folds == WalkForwardCV(n_splits=4, extra_gap=5, test_size=24, window_size=24) folds: True (all 4)
```
**Observation**:
1. ADR 0002 §1 declares subpackage paths "unstable and unsupported". Yet plotting, model comparison, benchmark loaders and the README's own `mase`/`mc_skill_score` exist only there, and `docs/api/viz.md:185-267` documents `temporalcv.viz.plot_*` via `autofunction`.
2. `guardrails.py` calls itself a "convenience layer over validation gates" (`guardrails.py:4`), but imports nothing from `gates`. It reimplements the logic with different defaults (`metric_name="metric"` vs `"MAE"`, no warn tier) and reaches a different verdict on identical input.
3. `run_gates` is a pure wrapper, `return ValidationReport(gates=gates)` at `gates.py:1558`, whereas `run_gates_stratified` *computes* new gates.
4. Two forward splitters produce identical folds in the expanding case under different vocabularies.
5. Display classes vs `plot_*` functions: the functions are 3-line wrappers over the Displays (e.g. `viz/tsplots.py:97-99`). That mirrors the sklearn pattern and is fine, though sklearn itself has since dropped its `plot_*` functions (`sklearn.metrics.plot_confusion_matrix` is absent in 1.9.1).

**Reasoning**: Users can't tell what is supported. The stability guarantee doesn't cover features the README advertises. Parallel implementations drift: they already disagree at 15% improvement.
**Options**:
- A: Either export the user-facing subpackage APIs at top level (or as named stable submodules, e.g. `temporalcv.viz`, listed in ADR 0002), or amend ADR 0002 to name which subpackages are stable. Make guardrails delegate to the gates. Rename `run_gates` → `ValidationReport.from_gates` with an alias. Document `TimeSeriesCrossValidator` as the dml_ts-compatible alias of `WalkForwardCV`, or deprecate one. Add `__all__` to the 7 modules.
- B: Amend ADR 0002 only.
- C: Status quo.
**Recommendation**: A, staged. The ADR amendment and the `__all__`s are cheap and come first.

### CODE-11: "Frozen" results are shallow and alias caller arrays; `__post_init__` on only 6 of 40

**Axis:** Code quality / API design
**File(s):** `conformal.py:72-152` (`PredictionInterval`, no `__post_init__`), `conformal.py:350-362` (stores the caller's array); `gates.py:99-139` (`details: dict`); validated classes: `cv.py:73` (`SplitInfo`), `cv.py:314` (`WalkForwardResults`), `hac.py:120` (`HACResult`), and `compare/base.py:34,138,211`; `STYLE.md:28-36`
**Severity:** fix-recommended
**Confidence:** medium
**Evidence:** inline probes:
```
pi.point is alias of user input: True ; after mutating user array, pi.point[0] = 1000000.0 ; pi.lower writeable: True
mutated details through frozen result: {'pvalue': 0.001}
results with __post_init__: 6 ['ModelResult','ComparisonResult','ComparisonReport','SplitInfo','WalkForwardResults','HACResult']; WITHOUT: 34
frozen classes with mutable-container fields: 26 (57 fields)
dm_test(ones, ones).to_dict() -> statistic NaN ; json.dumps(..., allow_nan=False) -> ValueError
```
**Observation**: `frozen=True` blocks attribute rebinding only. Arrays, lists and dicts inside results stay writable, and `predict_interval` stores the caller's `predictions` array itself. 34 of 40 result classes accept any field values without validation. `to_dict()` can emit `NaN`, which is not strict JSON.
**Reasoning**: Code that reuses a preallocated buffer in a rolling loop (`buf[:] = model.predict(...)`, then `predict_interval(buf)`) ends up with every stored `PredictionInterval` sharing the latest values: a silent corruption. STYLE.md's ✅ for `__post_init__` overclaims.
**Options**:
- A: In a shared `__post_init__` mixin, copy arrays, call `setflags(write=False)`, and wrap mappings in `types.MappingProxyType`, all through `object.__setattr__`. Also validate shapes and ranges (e.g. `lower <= upper`, `0 <= pvalue <= 1`). Map non-finite floats to `None` in `_jsonify`, or document `allow_nan`.
- B: Copy at the producer sites only.
- C: Status quo, with STYLE.md corrected.
**Recommendation**: A, and correct STYLE.md now.

### CODE-12: `statistical_tests.py` copies its validation, loss, variance and p-value code into each test

**Axis:** Code quality
**File(s):** `statistical_tests.py:782-962` (dm_test), `:1386-1533` (cw_test), `:1103-1232` (gw_test), `:2346-2478` (compare_horizons)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** Reading the four functions side by side:
- NaN checks per array, the length check, `n < 30`, `h < 1`: dm :785-811, cw :1391-1432, gw :1103-1130.
- The loss dispatch: dm :816-823, cw :1434-1441, gw :1145.
- The variance dispatch: dm :829-897, cw :1459-1468.
- The degenerate-variance early return: dm :840-858 and :900-920, cw :1471-1490.
- The Harvey factor: dm :927, cw :1499.
- The two-sided/less/greater p-value ladder: dm :933-950, cw :1506-1514, gw :1218-1232.

`harvey_correction=True` means "t(n−1) plus a factor at every h" in `dm_test` (:926-940), but "factor only when h > 1, normal reference" in `cw_test` (:1497-1514; `harvey_adjusted=harvey_correction and h > 1` at :1528).
**Observation**: Six blocks are copied, with small differences, across the tests. CODE-01's typo bug lives in each copy of the p-value ladder.
**Reasoning**: Every fix (such as #56 EWC/fixed-b, or the CODE-01 validation) has to be made 3-4 times. The same flag name with different semantics across sibling tests is an API defect; whether each choice is statistically right is auditor A's question.
**Options**:
- A: Extract the shared pieces into a `statistical_tests/_common.py`: `_validate_paired(*arrays, names, min_n=30)`, `_loss_differential(e1, e2, loss)`, `_long_run_variance(d, method, h)`, `_harvey_factor(n, h)`, `_pvalue(stat, alternative, dist, df=None)` (which validates `alternative` once) and `_degenerate(result_cls, **fields)`. After extraction, `dm_test` is ≈25 code lines and `cw_test` ≈30, with only the CW adjustment term (:1450-1456) left in `cw_test`.
- B: Extract only `_pvalue` and `_validate_paired`.
- C: Status quo.
**Recommendation**: A. Pin the current outputs with golden values before refactoring, since the module has R-reference tests to lean on.

### CODE-13: Long functions are mostly docstring; decompositions for the worst five and the four big modules

**Axis:** Code quality
**File(s):** `gates.py:302-716`, `statistical_tests.py:657-962`, `persistence.py:326-540`, `gates.py:1143-1350`, `statistical_tests.py:1258-1533`; modules `statistical_tests.py` (3425), `cv.py` (2624), `gates.py` (1861), `conformal.py` (1626)
**Severity:** minor-observation
**Confidence:** high
**Evidence:** `C1/fn_lengths.py` → `C1/fn_lengths.out`. 551 functions; 49 are over 100 lines. Of those 49, 22 have docstrings at least as long as the code and 25 have ≤60 code lines; together they hold 2,970 docstring lines and 3,235 code lines. Only **5 functions exceed 100 code lines** (excluding docstring, blanks and comments):

| function | total | doc | code | branches |
|---|---|---|---|---|
| `gate_signal_verification` `gates.py:302` | 414 | 166 | 169 | 28 |
| `dm_test` `statistical_tests.py:657` | 306 | 116 | 127 | 18 |
| `compute_move_conditional_metrics` `persistence.py:326` | 215 | 69 | 110 | 14 |
| `gate_residual_diagnostics` `gates.py:1143` | 208 | 67 | 106 | 16 |
| `cw_test` `statistical_tests.py:1258` | 276 | 115 | 104 | 21 |

Long mainly because of docstrings: `gw_test` (110 doc / 93 code), `moving_block_bootstrap` (91/60), `wild_cluster_bootstrap` (91/48), `compare_horizons` (82/35), `cross_fit_residualize` (73/26), `compute_directional_loss` (73/23).

**Observation and proposed decompositions:**
1. **`gate_signal_verification`**: a 16-parameter mode switch. Six parameters are silently ignored depending on mode: `threshold` unless `method="effect_size"`; `alpha` unless `"permutation"`; `block_size` unless `permutation="block"`; the three `bootstrap_*` unless `bootstrap_ci=True`. `metric_value` holds a p-value in one mode and an improvement ratio in the other, and the p-value is reachable only through the untyped `details["pvalue"]`. Split it into:
   - `_resolve_shuffle_plan` (:513-552)
   - a module-level, testable `_block_permute(arr, block, rng)` (closure at :554-581)
   - `_null_maes(...)` (:588-601)
   - `_attach_bootstrap_ci(details, ...)` (:642-662)
   - `_signal_decision(...)`, which builds one `GateResult` for both methods (:664-715, now four near-identical constructors)

   API: either two functions (`gate_signal_permutation` and `gate_signal_effect_size`) or keyword-only option groups, with the p-value as a typed field.
2. **`dm_test`** and 5. **`cw_test`**: see CODE-12.
3. **`compute_move_conditional_metrics`**:
   - reuse the shared validator (CODE-05)
   - one `_conditional_mae(errors, mask, label)` in place of three near-identical warn-on-empty blocks
   - an `_mc_skill(...)` helper
   - have `classify_moves` (`persistence.py:244`) return an int-code array, so the masks become vectorized instead of three list comprehensions over Enum values
4. **`gate_residual_diagnostics`**:
   - one helper per test (`_ljung_box`, `_jarque_bera`, `_mean_zero`), each returning a small record
   - `_residual_status(failing, halt_on_autocorr, halt_on_normality)`
   - surface the `max_lag` clamp at :1243 (CODE-17)

Module splits (non-breaking under ADR 0002 if the `__init__` files re-export):
- `statistical_tests/`, divided into `_common`, `dm`, `cw`, `gw`, `pt`, `encompassing`, `multi` (the compare_* functions and their results) and `bootstrap_tests` (RC/SPA)
- `cv.py` → move the result dataclasses into `cv_results.py` (~520 lines) and `NestedWalkForwardCV` (607 lines) into `cv_nested.py`
- `conformal.py` → `BellmanConformalPredictor` (488 lines) into its own module
- `gates.py` → the report and status types into `gates_report.py`

**Reasoning**: Docstring length is a feature here (examples, references). Only the five above carry real logic debt, and the mode switch in #1 is an API problem as much as a size problem.
**Recommendation**: Do #2/#5 through CODE-12. Split #1's API in 3.0 and its internals now. The module splits are optional and only worth doing alongside other changes.

### CODE-14: statsmodels 0.16 (or July 2027) changes the `adfuller`/`kpss` return type that `stationarity.py` unpacks

**Axis:** Code quality
**File(s):** `stationarity.py:177-182` (adf), `:260-265` (kpss), `:328-331` (pp); `pyproject.toml` dependency `statsmodels>=0.13,<1.0`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** statsmodels 0.15.0 in dev313, inline:
```
adfuller : ... In release 0.16 or after July 2027, whichever is later, the default behavior will switch to always returning an ADFullerResult. Set result_object=True to switch now, or result_object=False to keep the current behavior ...
kpss     : ... will switch to always returning a KPSSResult ...
kpss_test / adf_test / pp_test / check_stationarity each emit this FutureWarning on every call (attributed to stationarity.py:181, :263, :328)
```
**Observation**: The code tuple-unpacks the return values (`adf_stat, pvalue, lags_used, nobs, crit_values, _ = result`). The declared range admits 0.16.
**Reasoning**: This is the same failure class as PR #54: an upstream signature change hitting an unguarded call. Here it would raise at unpacking rather than return a wrong value, but it would break 4 exported functions, and every call already warns today.
**Options**:
- A: A small adapter that tries `result_object=True` and falls back to the tuple on `TypeError` (older statsmodels lacks the keyword), reading fields by name.
- B: Pass `result_object=False` behind a version check, then pin `<0.17`.
- C: Status quo.
**Recommendation**: A. Add a CI cell against statsmodels' pre-release (auditor C2's area).

### CODE-15: `pp_test` is exactly `adfuller(maxlag=0)` yet is named, tagged and documented as Phillips–Perron

**Axis:** API design (statistical consequence → auditor A)
**File(s):** `stationarity.py:282-343` (docstring :292 "uses Newey-West standard errors"; the comment at :322-327 admits the approximation; `adfuller(arr, maxlag=0, …)` at :328; `test_name="PP"` at :339)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** inline:
```
pp_test stat -0.7202578377752344  adfuller(maxlag=0) stat -0.7202578377752344  test_name PP
AR(1)+MA(1) errors, n=399: temporalcv pp_test stat -4.189 p 0.0007 | arch 9.0.0 PhillipsPerron tau -3.904 p 0.0020
```
**Observation**: The exported name, the result's `test_name`, the docstring and the [T1] reference (Phillips & Perron 1988) all promise a test whose serial-correlation correction the code does not apply.
**Reasoning**: The docstring and `test_name` misdescribe what the function computes. `check_stationarity` users may also assume they are getting a third, distinct test.
**Options**:
- A: Implement the Newey–West-corrected Z_τ, or delegate to `arch.unitroot.PhillipsPerron` behind an optional extra.
- B: Rename to `df_test`, keep a deprecated `pp_test` alias that warns, and fix the docstring.
- C: Status quo.
**Recommendation**: B now (honest labelling), A later if the test is wanted.

### CODE-16: Benchmark checkpoints are keyed by dataset name only, so a new run silently returns old models

**Axis:** Security+safe defaults / Code quality
**File(s):** `compare/runner.py:369-390` (checkpoint lookup), `compare/results.py:281-314` (`save_checkpoint`, name sanitising at :307), `:317-337` (`load_checkpoint`); broad excepts `compare/runner.py:133,404`, `compare/adapters/multi_series.py:150,196,299`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** inline run with `create_synthetic_dataset()` and a scratch `ckpt/`:
```
run1 models: ['Naive']
run2 (asked for SeasonalNaive) models: ['Naive']
```
`tests/` contains no reference to `checkpoint`, `save_checkpoint` or `load_checkpoint` (grep: 0 files).
**Observation**: The checkpoint key is `dataset_name.replace("/", "_").replace(" ", "_").lower()`. Adapters, metric, aggregation mode and package version are not part of the key, and a hit is logged only at INFO. The sanitizer doesn't handle `\` or `..` on Windows, and two names differing only in case collide. Separately, a failing adapter or dataset is dropped after a `logger.warning`, and per-series failures become NaN predictions. The resulting `ComparisonReport` doesn't record the failures.
**Reasoning**: Resuming a benchmark with a changed model list returns the previous models' results under the new run, with no error. That is silent result substitution in the comparison workflow.
**Options**:
- A: Key on a hash of (dataset name, adapter names and params, metric, aggregation, temporalcv version); store the key inside the JSON and verify it on load; record failed adapters and series in the report.
- B: Store the adapter list in the checkpoint and refuse to load on mismatch.
- C: Status quo.
**Recommendation**: A, and add the first checkpoint test.

### CODE-17: Silent clamps and suppressed warnings

**Axis:** Code quality / Security+safe defaults
**File(s):** `gates.py:1243-1245`; `lag_selection.py:89-90`; `hac.py:291-304`; `bagging/strategies/residual_bootstrap.py:205-208` (compare `block_bootstrap.py:115-123`, which does warn); `stationarity.py:260-263`; `metrics/volatility_weighted.py:228-235`; `inference/block_bootstrap_ci.py:343-361`; `regimes.py:140-143`
**Severity:** fix-recommended
**Confidence:** medium
**Evidence:** reading each site, plus inline probes with `warnings.simplefilter("error")`:
```
gate_residual_diagnostics(max_lag=30, n=40): no warning; Ljung-Box ran with max_lag 13 (only visible in details["tests"]["ljung_box"])
select_lag_aic(max_lag=30, n=40): no warning; lags tested 1..19
newey_west_se(r, bandwidth=500).bandwidth -> 39   (n=40), no warning
kpss_test(random walk) -> pvalue 0.01 (table bound) reported as exact; statsmodels' "outside of the range of p-values" warning is filtered
```
**Observation**:
- User-supplied `max_lag`, `bandwidth` and residual-bootstrap `block_length` are clamped without a warning (the moving-block bootstrap does warn).
- KPSS suppresses exactly the warning that says the p-value is a bound.
- GARCH fitting runs under a blanket `warnings.simplefilter("ignore")` plus `show_warning=False`, so non-convergence is invisible. The optional `arch` dependency is in no extra.
- `moving_block_bootstrap` turns any `statistic_fn` exception into NaN, and stays silent while under 50% of the draws fail.
- `classify_volatility_regime` returns all-"MED" labels for short series, without a warning.

**Reasoning**: Each is small, but together they contradict principle #1 of the project CLAUDE.md ("NEVER fail silently"), and each can change a reported number.
**Options**:
- A: Warn on each clamp, naming requested vs effective. Add a `pvalue_is_bound: bool` to `StationarityTestResult`. Narrow the GARCH filter to `ConvergenceWarning` and record convergence in the output. Warn on any failed bootstrap draw and report the count.
- B: Document only.
**Recommendation**: A.

### CODE-18: RNG: `random_state` / `rng` / `seed`; legacy `RandomState`, seed fixed at 42 and re-seeded on every call

**Axis:** Style+consistency / Code quality
**File(s):** `conformal.py:1095-1100` (`random_state: int = 42`), `conformal.py:1177` (`np.random.RandomState(self.random_state)` inside `predict_interval`); `simulators.py:117,225` (`rng`); `benchmarks/base.py:336` (`seed: int = 42`); `gates.py:540,651` (one seed for both the permutation and bootstrap streams)
**Severity:** minor-observation
**Confidence:** high
**Evidence:** grep across `src`: 35 `random_state`, 24 `rng`, 2 `seed` parameter declarations; 22 `default_rng(` calls and 1 `RandomState`. Inline probe: `BootstrapUncertainty().random_state == 42`; two `predict_interval` calls return identical intervals.
**Observation**: The public API mostly uses `random_state: int | None`, which can't accept a `Generator` by annotation, although `default_rng` accepts one at runtime. The simulators use `rng: Generator | int | None`, and the dataset generator `seed=42`. `BootstrapUncertainty` alone defaults to a fixed seed, uses the legacy generator, and re-seeds on every call, so every call reuses the same residual draws. `gate_signal_verification` feeds the same `random_state` to both its permutation RNG and the bootstrap CI.
**Recommendation**: Adopt one name; `random_state: int | np.random.Generator | None` matches sklearn and most current code, and STYLE.md's canon should then change. Make `BootstrapUncertainty` default to `None`, use `default_rng`, and create the generator once at `fit`. Derive child streams with `SeedSequence.spawn`, as `TimeSeriesBagger` already does (`bagging/base.py:263`).

### CODE-19: The API test snapshots names only; 33 of 44 wide signatures have no keyword-only marker

**Axis:** API design
**File(s):** `tests/test_public_api.py:217-247`; `cv_financial.py:317-327` (`DeprecationWarning`); `pyproject.toml:119-121` (`filterwarnings = ["ignore::DeprecationWarning"]`)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `C1` signature scan: 33 of 44 exported callables with ≥5 parameters have no keyword-only parameter, among them `dm_test`, `cw_test`, `gw_test`, `reality_check_test`, `spa_test`, `WalkForwardCV`, `TimeSeriesCrossValidator`, `walk_forward_evaluate` and the four `create_*_bagger`. The four tests in `test_public_api.py` check set equality, duplicates, importability and private leaks. None inspects signatures.
**Observation**: ADR 0002 §2 promises that "a public-contract change is therefore a reviewable diff". That holds for names, not for parameter renames, reorders or default changes. The only deprecation in the code base uses `DeprecationWarning`, which Python hides outside `__main__` and the test config ignores.
**Reasoning**: Planned work such as #56 (new HAC kernels and fixed-b options on `dm_test`) will add parameters. With everything positional, adding a parameter mid-signature silently re-binds callers' positional arguments. The snapshot wouldn't notice.
**Options**:
- A: Snapshot `str(inspect.signature(obj))` for every export (≈190 lines of fixture). Add `*` after the data arguments in 3.0. Use `FutureWarning` for user-facing deprecations, as sklearn does, and stop ignoring the package's own deprecations in pytest (`"error::DeprecationWarning:temporalcv"`).
- B: Signature snapshot only.
- C: Status quo.
**Recommendation**: A.

### CODE-20: Typing is close to `--strict`-clean; inventory of the 23 ignores; `python_version="3.10"` breaks bare `mypy`

**Axis:** Code quality
**File(s):** `pyproject.toml:123-150`; the 23 `# type: ignore` sites listed below
**Severity:** minor-observation
**Confidence:** high
**Evidence:**
```
mypy --strict --python-version 3.13 (repo config)   -> 1 error  [arg-type] metrics/volatility_weighted.py:228 vol="Garch" (only when `arch` is installed; runtime OK)
mypy, clean config (strict=True + ignore_missing_imports for 3rd-party) -> 2 errors: + [unused-ignore] compare/adapters/multi_series.py:185
mypy (repo config, no --python-version) -> "numpy/__init__.pyi:737: Type statement is only supported in Python 3.12 and greater [syntax]" (stops)
--disallow-any-explicit: 344 [explicit-any]; `Any` appears 149× in src (cv.py 44)
```
Ignore inventory (23):
- 7 `[misc]`: subclassing sklearn's untyped `BaseCrossValidator` (`cv.py:603,984,1200,1366`; `cv_financial.py:260,465,633`)
- 5 `[arg-type]` in `viz/_style.py`
- 3 `[arg-type]` from `create_*_bagger(aggregation: str)` (CODE-04)
- 2 `[misc]` from the bool-flag union return of `_compute_cv_mae` (`gates.py:585,829`), which wants `@overload` or two functions
- 2 `[redundant-cast]` in `cv.py:262,391`
- 1 each: `hac.py:294`, `residual_bootstrap.py:324`, `metrics/event.py:558`, and `multi_series.py:185` (unused)

**Observation**: The configuration is stricter than it looks: `strict = true` would cost one unused ignore. CI passes `--python-version ${{ matrix.python-version }}` (`ci.yml:48`), but a developer running plain `mypy` with numpy 2.5 gets a syntax error from the pinned `python_version = "3.10"`. The `numpy.*` entry in `ignore_missing_imports` is inert, because numpy ships types. `GateResult.details: dict[str, Any]` carries public outputs (the p-value) untyped.
**Recommendation**: Set `strict = true` and `warn_unused_ignores = true`. Drop `python_version` from the config, or document `--python-version`. Replace `_compute_cv_mae`'s flag with two functions. Give the key gate outputs typed fields.

### CODE-21: Security posture is sound: no network/pickle/eval/yaml, JSON-only persistence, 0 CVEs, no secrets

**Axis:** Security+safe defaults
**File(s):** `benchmarks/fred.py:129-141`, `benchmarks/monash.py:33-43,128,216`, `benchmarks/gluonts.py:46,70,153`, `benchmarks/m5.py:83-108`, `compare/results.py:196-241`, `_serialization.py`, `.mcp.json`
**Severity:** accepted-as-design
**Confidence:** high
**Evidence:**
- `grep -E "pickle|allow_pickle|eval\(|exec\(|yaml\.(load|unsafe)|urlopen|requests\.|urllib|subprocess|os\.system|shell=True|tarfile|zipfile|extractall|np\.load|joblib\.load"` over `src/` → only documentation URLs.
- `pip-audit` (dev313, JSON output) → "audited deps: 169 with vulns: 0", checked 2026-12-08.
- `.mcp.json` holds one filesystem-server entry with an absolute path and no key/token fields. A git-tracked secret-pattern grep → 1 hit, `docs/troubleshooting.md:235`, a placeholder (`api_key='your…'`).

**Observation**: temporalcv makes no network calls of its own. FRED goes through `fredapi`, with the key taken from the argument or `FRED_API_KEY` and never echoed (`fred.py:129-141`). M3/M4 go through `datasetsforecast` into `$XDG_CACHE_HOME/datasetsforecast` (`monash.py:33-43`). GluonTS uses its own cache. M5 is a manual Kaggle download read with `pd.read_csv`. Results persist as JSON only, through a serializer that raises on unknown types.
**Reasoning**: Integrity checking (checksums) is delegated to the three upstream loaders. I couldn't verify their behaviour because none is installed in any audit venv. Nothing in temporalcv itself deserializes untrusted code.
**Recommendation**: Keep it this way. Two points: say in `docs/` that download integrity is the upstream loaders' responsibility, and declare `arch` in an extra, since `compute_local_volatility(method="garch")` is exported.

### CODE-22: Dead code and leftover duplicates

**Axis:** Code quality / Style+consistency
**File(s):** `_serialization.py:34` (`array_to_list`), `viz/_style.py:401` (`add_subtle_grid`), `gates.py:825` (a bare `len(y)` statement), `gates.py:812-819` and `benchmarks/base.py:370-389` (inline AR(1) loops), `pyproject.toml:173`, `statistical_tests.py:425-442`
**Severity:** minor-observation
**Confidence:** high
**Evidence:** `C1/dead_code.py`:
- `array_to_list` and `add_subtle_grid` are referenced nowhere in src, tests, docs, examples or notebooks.
- Every top-level export is referenced in tests, but `mase` and `mc_skill_score` (`metrics/__init__.py:112,115`) and the `compare/results.py` checkpoint functions have 0 test references.
- `ruff --select B905` flags 15 `zip()` calls without `strict=`. The ignore rationale at `pyproject.toml:173` ("pre-3.10 compatibility") is stale given `requires-python = ">=3.10"`.

**Observation**: `generate_ar1_series` already delegates to `simulators.simulate_ar` (`validators/theoretical.py:426`). Two loops remain hand-rolled: `gate_synthetic_ar1`'s and `create_synthetic_dataset`'s. The latter starts from N(0, σ²), not the stationary distribution. `_bartlett_kernel` duplicates `hac.bartlett_kernel` (CODE-07).
**Recommendation**: Delete the two unused helpers and the no-op statement. Route both AR(1) loops through `simulate_ar`. Enable B905 and add `strict=True` where the lengths must match, since that is a "never fail silently" guard.

---

## Scope areas without a separate finding
- **Style (axis 1).** `ruff check src tests` passes; `ruff format --check` reports "65 files already formatted"; no TODO/FIXME, stray `print` or `breakpoint` in `src`. All 189 exports have docstrings, and a heuristic docstring-parameter scan finds 19 undocumented parameters, mostly on the HAC kernels and `simulate_ar`. Nothing beyond what CODE-04 and CODE-22 cover.
- **Error-message helpfulness.** 281 of 384 `ValueError` raises interpolate the offending value, and messages usually say what to do (e.g. `gates.py:495-511`). `RuntimeError` is used for "not fitted" (`cv.py:2511-2581`, `conformal.py:349,512,…`, `bagging/base.py:283`), where sklearn's `NotFittedError` would let `except NotFittedError` work. That's a minor point, so it gets no finding.
- **Exception hierarchy.** Stdlib exceptions only, which the playbook §5 asks for.
- **Pickling.** All 7 splitters, 5 stateful objects (including a fitted `TimeSeriesBagger` and a calibrated conformal predictor) and 9 result types round-trip through `pickle`, with identical folds and identical `to_dict()` (`C1/pickle_probe.out`).
- **The two mutable dataclasses** (`DatasetMetadata` `benchmarks/base.py:80`, `TimeSeriesDataset` :199) are documented exclusions (`STYLE.md:35-36`). Both validate in `__post_init__` (:134, :240), but stay mutable after validation. I accept them as designed.
- **Run_gates vs run_gates_stratified; Display vs plot functions; `compute_mase` vs `mase`.** These are covered in CODE-10. `mase is compute_mase` is `True`. The README's call `mase(actual, predicted, y_train)` raises `ValueError: The truth value of an array … is ambiguous`, because the third argument is a scalar `naive_mae`. That README error belongs to auditor D.

## Open questions
1. Is `h` (DM convention) versus `horizon` (CV convention) a deliberate domain split? If so, STYLE.md's canon should say so; if not, which one wins? The same question applies to `random_state` vs `rng`.
2. Should the conformance suite certify bidirectional (purged) splitters under a separate profile, with tags (`forward_only=False`)? Or are they deliberately outside the contract? This overlaps with #57 and auditor B.
3. Is `TimeSeriesCrossValidator` meant to stay a separately named public splitter (a dml_ts port) when it matches `WalkForwardCV` in the expanding case?
4. Are `viz`, `compare` and `benchmarks` intended to be supported APIs? ADR 0002 says no; the README and docs say yes.

## What I didn't look at
- I did not run the full test suite, coverage, Sphinx or CI (the constitution assigns those to the main thread). I ran only targeted snippets.
- I did not execute the three network loaders (`fredapi`, `datasetsforecast` and `gluonts` are not installed in any audit venv), so I couldn't check whether upstream downloads verify checksums. Windows path behaviour of checkpoint names was inferred from code, not run.
- I didn't read the `viz/` Display internals beyond the wrapper functions, and I didn't review `compare/docs.py`, `compare/adapters/statsforecast_adapter.py` or `metrics/event.py` in depth.
- I didn't check numpydoc conformance beyond the parameter-presence heuristic, did no performance profiling, and didn't review the thread-safety of `joblib.Parallel` in `multi_series.py`.
- I didn't verify statistical correctness of any test. Where an API finding touches it (CODE-07 divisor and bandwidth, CODE-12 Harvey semantics, CODE-15 PP vs DF, CODE-17 KPSS bounds), I deferred to auditor A.
- `mypy --strict` ran on Python 3.13 only, not 3.10. `pip-audit` covers the dev313 environment as resolved today, not the `low310` floor or the PyPI 2.3.0 environment.
- The audit folder already held four files with a different naming scheme (`02-code-and-release-quality.md`, `03-statistical-validity.md`, `05-documentation-and-examples.md`, `07-literature-and-public-tools.md`). I didn't read them, so nothing here is anchored on them.
