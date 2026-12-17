# Documentation accuracy — temporalcv audit 2026-12-08
> Scope: README, `docs/` (quickstart, guide, tutorials, API guides, troubleshooting, model cards, validation evidence, glossary, knowledge, ADRs, SPECIFICATION, CHANGELOG, SECURITY, STYLE, audits ledger), gate-semantics text in examples, notebooks and docstrings · Commit: 55b87d9 · Auditor: Claude (subagent D) · Method: every ```python block extracted and run in a fresh subprocess at three context tiers (`dev313`, Python 3.13, editable install); static signature binding of every temporalcv call in the docs; reading code and tests for each claim; an isolated Sphinx build of a scratch copy of the docs; PyPI, GitHub and live-site checks.

## Summary
The prose documentation is the weakest trust surface of the library, and it contradicts the code on the one thing the README sells first. `gate_signal_verification` returns only HALT or PASS. HALT means "the model beats a shuffled target", which every competent autoregressive model does. Yet at least 30 places in docs, examples and notebooks call that HALT "definitive leakage detection", promise a WARN band that cannot occur, or call PASS "safe to proceed". The README quick start and both quickstart workflows raise or assert on a HALT, so they stop every pipeline that has signal. The quickstart's "is your model better than persistence?" step compares against a zero forecast and reports a significant win (DM = −5.44). Against true persistence the same model is slightly worse (DM = +1.22, p = 0.23). The leakage tutorial configures the gate with `n_shuffles=5`, which makes HALT mathematically impossible; I verified that a blatantly leaky feature passes. Of 405 fenced Python blocks, 317 are meant to run. 92 of those (29 %) run with a standard preamble or with the page's own earlier blocks. 60 (19 %) fail on the temporalcv API: nonexistent functions, renamed parameters, wrong result fields, or missing imports. 5 run and contradict their own stated output. The README's "Validation Evidence" table overstates three of its four rows. No CI step runs markdown code, which is how all of this survived a release labelled "Documentation-hardening".

## Findings index
| ID | Severity | Confidence | One-line summary |
|----|----------|------------|------------------|
| DOC-01 | blocker | high | Gate semantics: ~30 doc/example/notebook sites contradict the HALT/PASS-only code |
| DOC-02 | blocker | high | README code: quick start halts every model with signal; MASE call crashes |
| DOC-03 | blocker | high | Quickstart: Step 2 raises, workflow asserts, "persistence" is a zero forecast |
| DOC-04 | blocker | high | Leakage tutorial: `n_shuffles=5` cannot HALT; legitimate lags labelled leakage |
| DOC-05 | blocker | high | README "Validation Evidence" and validation_evidence.md overstate what tests show |
| DOC-06 | fix-recommended | high | 60 of 317 executable blocks fail on the temporalcv API (table + list) |
| DOC-07 | fix-recommended | high | Hand-written API reference has drifted: signatures, defaults, 7/22 dataclasses |
| DOC-08 | fix-recommended | high | `GateResult.status == "HALT"` (Enum vs str) makes 6 documented branches dead code |
| DOC-09 | fix-recommended | high | Gate-coverage tables claim detections the gates cannot make; thresholds wrong |
| DOC-10 | fix-recommended | high | Model cards: wrong details keys, removed params, history predating the project |
| DOC-11 | fix-recommended | high | Temporal-boundary rule off by one in docstring/API page; tutorial formula reversed |
| DOC-12 | fix-recommended | high | Release metadata stale: CHANGELOG, SECURITY, STYLE, README BibTeX |
| DOC-13 | fix-recommended | high | Docs reference files, modules, CLIs and flags that do not exist |
| DOC-14 | fix-recommended | high | README platform/extras claims and "real-world" example labels are untrue |
| DOC-15 | fix-recommended | high | Docs teach 45 import paths that ADR 0002 declares unstable |
| DOC-16 | minor-observation | high | Sphinx `-W` is green only because 10 warnings are suppressed; three doc homes |
| DOC-17 | minor-observation | high | `docs/audits/README.md` "current" audit points outside the repo |
| DOC-18 | accepted-as-design | high | SPECIFICATION gate formulas and the README's HALT/PASS rows match the code |

---

## Part 1 — Code-block execution

**Method.** The extractor `$S/D/extract.py` pulls 405 ```python blocks from the files named in the scope. The runner `$S/D/run_blocks.py` uses `harness.py` to run each block in a fresh `dev313` subprocess with `MPLBACKEND=Agg`, one BLAS thread and a 60 s timeout (180 s for replay tiers). It runs up to three tiers:
- **P:** the standard preamble alone. The preamble imports np/pd/plt and defines AR(1) φ=0.9, `X` = lags 1–5 (400×5), `y`, and `model = Ridge(alpha=1.0)`.
- **C:** P plus every earlier block of the same page, replayed best-effort with output suppressed.
- **E:** an extended preamble adding common fragment names (`X_train`, `y_test`, `predictions`, `actuals`, `model_mae`, `baseline_mae`, `df`, …). It is used only to look behind context failures for API errors.

`static_check_full.py` additionally binds every call to an imported temporalcv callable against `inspect.signature`, and compares every `def`/`@dataclass` reference block with the real signature or fields. `final_classify.py` merges the results. I reviewed every non-RUNS block by hand. Re-run with `cd $S/D && ../venvs/dev313/bin/python run_blocks.py blocks.json res_all.json 20 && ../venvs/dev313/bin/python final_classify.py res_all.json blocks.json`. Total wall time was about 25 min, dominated by `metrics.md` replays.

Categories:
- **RUNS / RUNS-PAGE:** the block runs with the preamble, or with the page's own earlier blocks.
- **FAILS-API:** TypeError, AttributeError or ImportError on temporalcv, a nonexistent temporalcv name, or a signature error hidden behind missing context ("behind context").
- **FAILS-IMPORT:** a real temporalcv name that the page never imports.
- **FAILS-DEP:** an optional third-party package is missing (`fredapi`, `gluonts`, `datasetsforecast`, `talib`).
- **FAILS-CONTEXT:** undefined user data.
- **FAILS-RUNTIME:** a self-contained block that raises for a non-API reason.
- **WRONG-OUTPUT:** the block runs but contradicts its own printed or commented expectation.
- **SIGNATURE / TEMPLATE:** non-executable reference stubs, checked statically instead.

| File | Blocks | RUNS | RUNS-PAGE | WRONG-OUTPUT | FAILS-API | FAILS-IMPORT | FAILS-RUNTIME | FAILS-DEP | FAILS-CONTEXT | SIGNATURE | TEMPLATE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `README.md` | 4 | 2 |  |  | 1 |  |  |  | 1 |  |  |
| `docs/quickstart.md` | 7 | 3 | 2 | 2 |  |  |  |  |  |  |  |
| `docs/guide/algorithm_decision_tree.md` | 4 |  |  |  | 4 |  |  |  |  |  |  |
| `docs/guide/common_pitfalls.md` | 24 | 3 | 2 |  | 4 |  |  |  | 15 |  |  |
| `docs/guide/why_time_series_is_different.md` | 7 | 1 | 1 |  | 2 |  |  |  | 3 |  |  |
| `docs/tutorials/diagnostic_flowchart.md` | 12 | 3 | 1 |  | 1 |  |  |  | 7 |  |  |
| `docs/tutorials/examples_index.md` | 5 |  |  |  |  | 2 |  |  | 3 |  |  |
| `docs/tutorials/failure_cases.md` | 13 | 2 |  |  | 2 | 3 |  |  | 6 |  |  |
| `docs/tutorials/feature_engineering_safety.md` | 11 | 1 |  |  | 1 |  |  | 1 | 8 |  |  |
| `docs/tutorials/guardrails.md` | 4 |  |  |  | 3 |  |  |  | 1 |  |  |
| `docs/tutorials/high_persistence.md` | 13 | 3 | 3 |  | 1 | 1 |  |  | 5 |  |  |
| `docs/tutorials/lag_selection.md` | 9 | 7 |  |  | 1 |  |  |  | 1 |  |  |
| `docs/tutorials/leakage_detection.md` | 9 | 4 | 1 | 2 | 1 |  |  |  | 1 |  |  |
| `docs/tutorials/metric_selection.md` | 8 |  |  |  | 3 |  |  |  | 5 |  |  |
| `docs/tutorials/multi_horizon.md` | 9 | 1 |  |  | 2 |  | 1 |  | 5 |  |  |
| `docs/tutorials/uncertainty.md` | 10 | 2 | 5 |  |  |  |  |  | 3 |  |  |
| `docs/tutorials/walk_forward_cv.md` | 13 | 4 | 8 |  |  |  | 1 |  |  |  |  |
| `docs/api/bagging.md` | 11 | 1 |  |  |  |  |  |  | 1 | 9 |  |
| `docs/api/benchmarks.md` | 7 | 2 |  |  | 3 |  |  | 2 |  |  |  |
| `docs/api/changepoint.md` | 4 |  |  |  | 3 |  |  |  | 1 |  |  |
| `docs/api/compare.md` | 11 | 1 |  |  | 6 |  |  | 1 | 3 |  |  |
| `docs/api/conformal.md` | 16 |  |  |  |  |  |  |  | 6 | 10 |  |
| `docs/api/cv.md` | 13 | 1 | 2 |  |  | 2 |  |  | 3 | 5 |  |
| `docs/api/cv_financial.md` | 5 | 2 |  |  |  |  |  |  | 3 |  |  |
| `docs/api/diagnostics.md` | 2 |  |  |  |  |  |  |  | 2 |  |  |
| `docs/api/gates.md` | 9 |  |  |  |  |  |  |  | 4 | 5 |  |
| `docs/api/guardrails.md` | 2 | 1 |  |  |  |  |  |  | 1 |  |  |
| `docs/api/hac.md` | 4 |  |  |  |  |  |  |  | 4 |  |  |
| `docs/api/inference.md` | 5 |  |  |  | 4 |  |  |  | 1 |  |  |
| `docs/api/lag_selection.md` | 4 |  |  |  | 3 |  |  |  | 1 |  |  |
| `docs/api/metrics.md` | 63 | 2 |  |  |  |  |  |  | 24 | 37 |  |
| `docs/api/persistence.md` | 9 |  |  |  |  |  |  |  | 3 | 6 |  |
| `docs/api/regimes.md` | 8 |  |  |  |  |  |  |  | 3 | 5 |  |
| `docs/api/simulators.md` | 2 | 2 |  |  |  |  |  |  |  |  |  |
| `docs/api/stationarity.md` | 2 |  |  |  | 2 |  |  |  |  |  |  |
| `docs/api/statistical_tests.md` | 20 |  |  |  |  | 1 |  |  | 11 | 8 |  |
| `docs/api/validators.md` | 5 | 1 | 1 |  |  |  |  |  | 3 |  |  |
| `docs/api/viz.md` | 14 | 5 | 2 |  |  |  |  |  | 7 |  |  |
| `docs/troubleshooting.md` | 17 | 2 | 4 |  |  | 3 |  | 2 | 6 |  |  |
| `docs/model_cards/TEMPLATE.md` | 3 |  |  |  |  |  |  |  |  |  | 3 |
| `docs/model_cards/gate_signal_verification.md` | 4 | 1 |  | 1 | 1 |  |  |  | 1 |  |  |
| `docs/model_cards/walk_forward_cv.md` | 3 | 1 | 2 |  |  |  |  |  |  |  |  |
| **Total** | **405** | **58** | **34** | **5** | **48** | **12** | **2** | **6** | **152** | **85** | **3** |

Executable blocks: 405 − 85 − 3 = 317.
- Run: 92 (29 %).
- Fail on the API, including missing imports: 60 (19 %).
- Wrong output: 5.
- Need undefined user data: 152 (48 %).

The static binder checked 276 calls and found 27 signature errors and 15 unresolvable imports. Among the reference stubs, 9 function or method signatures and 7 of 22 dataclass field lists differ from the code (DOC-07). The tool flagged 22 stubs, but 6 were full tutorial functions mis-detected as stubs, and I checked the 9 method stubs it could not resolve by hand. Every FAILS-API, FAILS-IMPORT, FAILS-RUNTIME and WRONG-OUTPUT block is listed in DOC-03, DOC-04, DOC-06 and DOC-08.

---

### DOC-01: Gate semantics: ~30 doc/example/notebook sites contradict the HALT/PASS-only code

**Axis:** Big-picture coherence
**File(s):** see the consolidated table below (every site).
**Severity:** blocker
**Confidence:** high
**Evidence:** `src/temporalcv/gates.py:665-715` has exactly four `return GateResult(...)` statements, two per method, with `status=GateStatus.HALT` or `GateStatus.PASS`. Nothing in `gate_signal_verification` returns WARN or SKIP. HALT fires when `pvalue < alpha` (`:668`) or `improvement_ratio > threshold` (`:693`). The HALT recommendation text reads "legitimate temporal patterns (expected for AR models) OR data leakage" (`:677-679`). Run:

```
$ python verify_gate.py      # $S/D/verify_gate.py
statuses observed across 20 runs: ['HALT', 'PASS']
```

**Observation**: The code and its own docstring (`gates.py:10-12`, `:398-409`), `SPECIFICATION.md:42`, `src/temporalcv/__init__.py:29` and the README table rows for HALT and PASS say the same thing: HALT = "the model has signal, investigate the source", and PASS = "no signal (concerning)". Most other user-facing text says something else. Code truth for comparison: HALT = beats the shuffled target (signal); PASS = no detectable signal; WARN and SKIP are never returned.

| Location | What it says HALT / WARN / PASS mean | Verdict vs code |
|---|---|---|
| `src/temporalcv/gates.py:4` | "HALT/PASS/WARN/SKIP decisions" (module) | generic; misleading for this gate |
| `src/temporalcv/gates.py:93-95` | HALT "Critical failure"; PASS "Validation passed" (enum comments) | wrong for this gate |
| `src/temporalcv/gates.py:331` | "WARN: Marginal signal → proceed with caution" | unreachable |
| `src/temporalcv/gates.py:49` | doctest asserts `status.name in {"HALT","WARN","PASS"}` | WARN unreachable |
| `README.md:34` | "Validate your model for temporal leakage in 4 lines" | frames signal as leakage |
| `README.md:41,47` | "# HALT, WARN, or PASS"; WARN "Marginal signal" | WARN unreachable |
| `README.md:110-111` | `if report.status == "HALT": raise ValueError("Signal detected…")` | stops every model with signal |
| `README.md:137-141` | flowchart: only PASS → Walk-Forward CV → Deploy | only no-signal models deploy |
| `docs/index.rst:28-29` | raise on HALT | same as README |
| `docs/quickstart.md:46,66,70-71,243` | "Before training, check for leakage"; comment predicts PASS; raise and assert on HALT | page's own data HALTs (DOC-03) |
| `docs/api/gates.md:3,50-52` | "…decisions for leakage detection"; HALT "Critical failure"; PASS "Validation passed" | wrong for this gate |
| `docs/api/gates.md:30-32,107` | "WARNs often precede HALTs"; "**Definitive leakage detection.** … information that shouldn't exist" | contradicts `gates.py:404-409` |
| `docs/model_cards/gate_signal_verification.md:5,13,15,23` | "(HALT/PASS/WARN/SKIP)"; "definitive leakage detection test"; "indicates data leakage" | contradicts code |
| `docs/model_cards/gate_signal_verification.md:117-120,158` | HALT "STOP - Investigate leakage"; PASS "Proceed"; WARN; SKIP; "Ignoring HALT → Deploying leaky model" | WARN/SKIP unreachable; PASS ≠ proceed |
| `docs/tutorials/leakage_detection.md:26-28,55` | "definitive leakage detector"; "features contain temporal information that shouldn't exist" | contradicts code |
| `docs/tutorials/leakage_detection.md:61,66,235` | PASS "Safe to proceed"; "LEAKAGE DETECTED!"; "HALT (leakage detected!)" | wrong; see DOC-04 |
| `docs/tutorials/guardrails.md:48,50,55` | "The Definitive Leakage Detector"; "features leak target position" | contradicts code |
| `docs/tutorials/guardrails.md:76-78` | HALT p<0.05 "leakage detected"; WARN p 0.05–0.10; PASS p>0.10 | no WARN band; PASS is p ≥ α |
| `docs/tutorials/guardrails.md:204` | "If consistently < 0.01, it's likely real leakage" | strong legitimate signal also gives p = 1/(n+1) every run |
| `docs/tutorials/diagnostic_flowchart.md:46,60-63` | "definitive leakage detector"; HALT → "LEAKAGE DETECTED" | contradicts code |
| `docs/tutorials/diagnostic_flowchart.md:318,361` | checklist requires "Shuffled target test PASS"; `primary_issue = "Feature leakage detected"` | requires a no-signal model |
| `docs/tutorials/feature_engineering_safety.md:228,301` | "LEAKAGE DETECTED!"; "The definitive leakage test" | contradicts code |
| `docs/tutorials/failure_cases.md:70` | "LEAKAGE DETECTED: Features encode target position" | contradicts code |
| `docs/tutorials/examples_index.md:28,37,239` | "Interpreting HALT/WARN/PASS"; "the definitive leakage detector"; it "returns HALT" for a rolling-mean bug | contradicts code |
| `docs/tutorials/index.md:26,41` | "Definitive leakage detection" | contradicts code |
| `docs/guide/common_pitfalls.md:346-353,367-370` | coverage table (DOC-09); "Critical leakage" on HALT | contradicts code |
| `docs/guide/why_time_series_is_different.md:132` | "LEAKAGE DETECTED" | contradicts code |
| `docs/guide/algorithm_decision_tree.md:274,282` | "Data leakage detected"; else "Safe to proceed" | contradicts code |
| `docs/glossary.rst:115-116,122-123` | HALT "Typically indicates data leakage"; PASS "No evidence of problems found" | contradicts code |
| `docs/knowledge/notation.md:132-134` | HALT "Critical failure"; PASS "Validation passed / Proceed" | generic; wrong for this gate |
| `docs/troubleshooting.md:57-59` | "Signal detected — investigate…" | **consistent** |
| `docs/validation_evidence.md:131` vs `:208` | anti-pattern "Lag leakage → Gate HALT" vs "HALT is expected for valid models" | self-contradictory |
| `SPECIFICATION.md:42` | "HALT means investigate, not 'leakage confirmed'" | **consistent** |
| `SPECIFICATION.md:492-502` | CLI exit codes: HALT "Critical failure - stop pipeline" | no CLI exists (DOC-13) |
| `CHANGELOG.md:665` | 0.1.0: "definitive leakage detection" | historical; superseded without note |
| `CHANGELOG.md:279` | 1.0.1 "B1 … HALT now consistently means 'signal detected'" across 7 files incl. the model card | **false**: model card :13/:15/:117 unchanged |
| `examples/00_quickstart.py:71` | PASS "✅ PASS: Safe to continue" | wrong for this gate |
| `examples/01_leakage_detection.py:24-26` | "A properly constructed model should NOT significantly outperform … shuffled" | contradicts its own :15-19 (fixed in 930c86a) |
| `examples/01_leakage_detection.py:198,288,367-369` | "Clean features … should PASS"; "LEAKAGE DETECTED!"; HALT "critical failure" | run: clean features **HALT** p=0.0099 |
| `examples/16_failure_rolling_stats.py:18,24` | "gate_signal_verification() catches this bug" | the code uses `gate_suspicious_improvement` (:37, :196) |
| `notebooks/demo.ipynb:20,140,231,455-457` | "definitive detector"; "LEAKAGE DETECTED!"; HALT "critical failure" | contradicts code |
| `notebooks/05_shuffled_target_gate.ipynb:7,245,708,762` | "Definitive Leakage Detection"; raise "Leakage detected"; "Test is Definitive [T1]" | contradicts code |
| `notebooks/01_why_temporal_cv.ipynb:4990,4999,8243,8248-8250,8430,8493,8526` | "definitive test"; PASS "safe to proceed with deployment" | contradicts code |
| `notebooks/08_validation_workflow.ipynb:1736-1738,4754` | PASS "Safe to proceed"; "definitive leakage detection" | contradicts code |
| `notebooks/02_gap_enforcement.ipynb:2111`, `03_persistence_baseline.ipynb:703`, `04_autocorrelation_matters.ipynb:777`, `notebooks/README.md:21,33,75` | "Definitive leakage detection" | contradicts code |
| `docs/HUB_RELATIONSHIP.md:40`, `docs/plans/INDEX.md:51` | "Definitive leakage detection" | internal pages; contradicts code |

Notebook line numbers are lines of the `.ipynb` JSON.

**Reasoning**: A user who follows any of the tutorials, the model card, the glossary, the notebooks, or the README's own code (as opposed to its table) treats a HALT as a leakage verdict. Such a user will either discard good models or learn to ignore HALT. The README pattern `raise` on HALT makes the second outcome near-certain. The aggregated `run_gates` report then becomes HALT for every good pipeline that includes this gate, because HALT dominates (`gates.py:170-171`). The aggregate stops carrying information. The unreachable WARN and SKIP rows invite users to write handling code that never runs.

**Options**:
- A. Docs-only reconciliation. Use a single sentence everywhere, generated from one include. Delete WARN and SKIP from every description of this gate. Replace "safe to proceed" for PASS with "no signal: check feature relevance".
  - Pro: no API change.
  - Con: the README idiom "raise on HALT" remains a trap until the API changes (see CLAR-02).
- B. Option A plus an additive `details["signal_detected"]` boolean and an `interpretation` string.
  - Pro: lets users stop matching on status.
- C. Status quo.

**Recommendation**: A now, plus B in the next minor release. Generate the semantics text from one source; CLAR-02 gives the wording. The ~30 sites above are the checklist, and the notebooks need re-execution after editing. Caveat: `CHANGELOG.md:279` claims this was already done in 1.0.1. The re-fix should come with a test that greps the user-facing tree for "definitive" and "LEAKAGE DETECTED" (CLAR-05).

---

### DOC-02: README code: quick start halts every model with signal; MASE call crashes

**Axis:** Correctness
**File(s):** `README.md:34-48`, `README.md:101-112`, `README.md:118-123`, `README.md:137-141`
**Severity:** blocker
**Confidence:** high
**Evidence:**
- Block 1 (`README.md:36-42`) with the standard preamble (AR(1) φ=0.9, Ridge on lags 1–5) prints `HALT`.
- Block 3 (`:101-112`) fails at P/C tier with `NameError: name 'model_mae' is not defined`. `run_gates` is used without an import in that block. With `model_mae`/`baseline_mae` supplied (E tier) it raises `ValueError: Signal detected — investigate: … [HALT] signal_verification: Permutation test: p=0.0099`.
- Block 4 (`:118-123`), E tier: `ValueError: The truth value of an array with more than one element is ambiguous` at `README.md:121`, because `mase` is `compute_mase(predictions, actuals, naive_mae: float)`. See `src/temporalcv/metrics/__init__.py:112` and `metrics/core.py:330-334`; `inspect.signature(mase)` prints `(predictions, actuals, naive_mae: 'float')`.

**Observation**:
- (1) The quick start is introduced as "Validate your model for temporal leakage". Any model with real signal HALTs, and the "Validation Gates" block then raises.
- (2) `mase(actual, predicted, y_train)` passes an array where a scalar naive MAE is required, and passes actuals first. `mase` takes predictions first, while `mc_skill_score` (`metrics/__init__.py:115-119`) takes actuals first.
- (3) `mc_skill_score(actual, predicted)` with no threshold computes the move threshold from the evaluation actuals (`persistence.py:443-444`). The underlying function's own docstring calls that "NOT recommended for walk-forward" (`persistence.py:348-349`). The quickstart calls the same thing "critical!" to avoid (`docs/quickstart.md:189`). The README also feeds it levels, while the quickstart says "MC-SS works on CHANGES, not levels" (`docs/quickstart.md:193`).
- (4) The flowchart sends only PASS (no signal) to "Deploy".

**Reasoning**: The README is the first and often the only page read, and PyPI renders it (`pyproject.toml:5`). The two runnable-looking snippets that matter either stop a good pipeline or crash. The MC-SS one-liner silently uses the anti-pattern the rest of the docs warn against.

**Options**:
- A. Rewrite the README blocks as one self-contained, CI-tested quick start. Define data, show the expected HALT, and interpret it. Use `compute_mase(preds, actuals, naive_mae=compute_naive_error(y_train))` and `mc_skill_score(actual_changes, pred_changes, threshold=train_threshold)`. Remove the "raise on HALT" idiom and fix the flowchart (CLAR-03).
  - Pro: honest; testable.
  - Con: more lines than "4 lines".
- B. Minimal patch: fix the `mase` call and add `run_gates` to the import.
  - Con: leaves the semantic trap.

**Recommendation**: A. If time is short, B immediately, and A before the next release. Consider having `mc_skill_score` require `threshold` or warn when it is derived from the evaluation data. That is a code change, so B/C1 should weigh it.

---

### DOC-03: Quickstart: Step 2 raises, workflow asserts, "persistence" is a zero forecast

**Axis:** Correctness
**File(s):** `docs/quickstart.md:46-72`, `:121-147`, `:216-279`
**Severity:** blocker
**Confidence:** high
**Evidence**: Runner output on the page's own data (C tier):

```
docs/quickstart.md#2  stdout: [HALT] signal_verification: Permutation test: p=0.0099 < α=0.05 (model has signal)
                      ValueError: Signal detected — investigate (legitimate or leakage?)   (quickstart.md:71)
docs/quickstart.md#7  AssertionError: Signal detected — investigate (legitimate or leakage?)  (quickstart.md:243)
```

Persistence check (same seed, data and model as Steps 1 and 4):

```
vs zero forecast (doc's 'persistence'): DM=-5.44 p=0.0000 MAE model=0.0824 zero=0.1880
vs true persistence y[t-1]:            DM=1.22 p=0.2270 MAE persistence=0.0736
```

**Observation**:
- `:66` promises `GateResult(name='shuffled_target', status=PASS, ...)`. The real name is `signal_verification`, the `__str__` format is `[HALT] signal_verification: …`, and the status is HALT, as `gates.py:408-409` predicts for "AR with proper lagged features".
- `:127` and `:265` use `persistence_preds = np.zeros(...)  # Persistence predicts 0 change` on a **level** series. On levels, persistence is y[t−1].
- The "Complete Workflow" (`:216-279`) calls `create_lag_features` (`:240`) without defining it, so it is not "everything together". It asserts not-HALT (`:243`), which fails.

**Reasoning**: A new user following the official quickstart hits an exception at Step 2. If they comment it out, Step 4 tells them, at p < 0.0001, that their model beats persistence, when it is in fact slightly worse than true persistence. That is the exact error ("standard MAE lies", README:116) the library exists to prevent. The independent draft `docs/audits/2026-12-08/05-documentation-and-examples.md` (DOC-01 there) reached the same Step 2 result; I reproduced it separately.

**Options**:
- A. Rewrite per CLAR-04. Expect and interpret HALT; use true persistence (the lag-1 column) as the baseline; collect ≥30 out-of-sample errors before `dm_test`; make the complete workflow self-contained; test every block in CI.
- B. Minimal: replace the zeros with `X[150:, 0]`, delete the `raise`/`assert`, and fix the `:66` comment.

**Recommendation**: A. B is the same-day patch.

---

### DOC-04: Leakage tutorial: `n_shuffles=5` cannot HALT; legitimate lags labelled leakage

**Axis:** Correctness
**File(s):** `docs/tutorials/leakage_detection.md:11-20`, `:26-62`, `:147-167`, `:210-236`; contrast `docs/quickstart.md:30-33`, `docs/tutorials/walk_forward_cv.md:296-305`
**Severity:** blocker (the README header links this page as "Leakage Tutorial", `README.md:21`, `:184`)
**Confidence:** high
**Evidence**: `verify_gate.py`, with the feature equal to the target plus noise of sd 0.01 (blatant leakage):

```
tutorial settings on blatant leak: PASS p= 0.16666666666666666 min_p= 0.16666666666666666
  warnings: ['n_shuffles=5 provides limited statistical power for permutation test. Minimum achievable p']
```

**Observation**:
- `:36-43` calls the gate with `n_shuffles=5, threshold=0.05` and comments "Average over 5 shuffles" and "Max 5% improvement allowed". The default method is `"permutation"` (`gates.py:313`), so `threshold` is ignored (`:350-352`) and the minimum p is 1/6. The gate cannot HALT under any data.
- "How It Works" (`:50-53`) describes the effect-size mode with an iid shuffle. The default is block permutation (`gates.py:309`).
- `:224-226` labels `np.column_stack([np.roll(y, i) for i in range(1, 4)])[3:]` "WRONG … (LEAKAGE!)". After dropping the 3 wrap-around rows these are exactly lags 1–3, the same construction the quickstart (`quickstart.md:30-33`) uses as the correct one. `walk_forward_cv.md:296-297` says "Pure lag features … are backward-looking and safe." `:13` also calls full-series lags "Leaks future!".
- `:150-158` passes `gap=0`, but the parameter is `extra_gap` (`TypeError`), and then prints an undefined `gap`.
- `:166` states the boundary rule backwards (DOC-11). `:136` cites "empirical studies on financial time series" with no source.

**Reasoning**: The flagship leakage page teaches a configuration that cannot detect leakage. It calls the HALT that it can produce, on legitimate AR features, "leakage detected", and it contradicts two sibling pages on whether lag features are safe.

**Options**:
- A. Rewrite as a how-to: "Check whether your features carry signal, then whether that signal is plausible". Use the default `n_shuffles` (100). Show the clean-lag versus centered-moving-average contrast, where the signal gate HALTs on both and `gate_suspicious_improvement` versus true persistence separates them (+2 % PASS vs +41 % HALT; see the CLAR-04 prototype).
- B. Minimal: drop `n_shuffles=5, threshold=0.05`; relabel `:224-235` as "legitimate lags → HALT is expected"; fix `gap`.

**Recommendation**: A.

---

### DOC-05: README "Validation Evidence" and validation_evidence.md overstate what tests show

**Axis:** Big-picture coherence
**File(s):** `README.md:190-199`; `docs/validation_evidence.md:11-17`, `:23-42`, `:57`, `:72`, `:129-137`, `:161-181`, `:237`, `:254`
**Severity:** blocker (misleading claim on the main trust surface)
**Confidence:** high
**Evidence**:
- `tests/fixtures/golden_reference.json` "expected" blocks contain only `statistic_sign` and `pvalue_range` ([0.05, 1.0], [0.0, 0.05], [0.0, 0.1]). There are no R statistics or p-values. `tests/test_golden_reference.py:54,73,78,97` asserts the ranges, and `statistic < 0` for case 002.
- `tests/cross_validation/test_dm_vs_r_forecast.py:52-60` regenerates errors with `np.random.default_rng(seed)`. `r_reference/generate_reference.R:25,37-38` uses `set.seed`/`rnorm`. The two languages therefore test different data.
- `tests/monte_carlo/test_dm_coverage.py:78`: `assert 0.02 <= type_i_rate <= 0.10`.
- `tests/monte_carlo/test_conformal_coverage.py:71-74`: `y = 2 * X.ravel() + 1 + rng.randn(n)` (iid linear), with `assert 0.90 <= avg_coverage <= 0.99` at `:104`.
- `ls tests/anti_patterns` → `test_boundary_violations.py test_lag_leakage.py` only.
- `pytest --collect-only` → `2750 tests collected`.

**Observation**:

| Claim | Where | What the repo shows |
|---|---|---|
| "DM test golden values — R `forecast::dm.test()` — ✓ Match" | `README.md:194`; `validation_evidence.md:25` "Pre-computed values from R" | fixture stores signs and p-ranges only; cross-language test uses different RNG streams and checks sign/reject agreement |
| case_001 "p-value in [0.4, 0.6] range"; case_002 "Statistic < -2" | `validation_evidence.md:31-32` | fixture range [0.05, 1.0]; test asserts `< 0` |
| Wild-bootstrap golden cases from R | `validation_evidence.md:35-42` (under "R's `forecast`") | `forecast` has no wild bootstrap; fixture gives estimate 1.86, range only |
| "Type I error rate — 500 sims — 5% ± 2%" | `README.md:195`; `validation_evidence.md:57` "3-7%" | test accepts 2–10 % (comment says 3–8 %) |
| "Conformal coverage — Synthetic AR(1) — 95% nominal" | `README.md:196` | iid linear DGP; accepts 90–99 % (`validation_evidence.md:72` says 93–99 %) |
| "Benchmark — M4 (4,773 series) — ✓ Validated" | `README.md:197`; `validation_evidence.md:15,165-181` | `docs/benchmarks.md:3-5`: a model-comparison run of statsforecast models (AutoETS, AutoARIMA…) at 1.0.0-rc1, 2025-12-31; it validates nothing about temporalcv's correctness |
| 5 anti-pattern categories "Gate HALT … These tests prove the gates work" | `validation_evidence.md:129-137` | only lag leakage (with a custom `LeakyModel`) and boundary tests exist; threshold, feature-selection and regime-lookahead tests do not |
| `python -m temporalcv.benchmarks.run …` | `validation_evidence.md:237` | `No module named temporalcv.benchmarks.run` |
| "Tests: 1,943 passing … Coverage: 86% … 2026-04-29" | `validation_evidence.md:254` | 2,750 collected today (2,708 excluding `tests/benchmarks`) |

**Reasoning**: A reader auditing the library ("for users who need to audit statistical computations", `validation_evidence.md:3`) is told about R-matched golden values and five detected bug classes that the repo does not contain. The README condenses this into four ✓ rows, three of which overstate.

**Options**:
- A. Replace the README table with a generated table. Each row names the test file, the DGP, the number of simulations and the asserted bounds (CLAR-03). Downgrade the R row to "sign/significance agreement on comparable synthetic cases" until real paired R values exist. Move the M4 run to "Benchmarks", not "Validation".
- B. Status quo with footnotes.

**Recommendation**: A. A real R golden test is a test-design task for C2/A: run R on the same CSV of errors. Until it exists, the claim must be weakened.

---

### DOC-06: 60 of 317 executable blocks fail on the temporalcv API (table + list)

**Axis:** Correctness
**File(s):** listed below (file:line is where the error is raised)
**Severity:** fix-recommended
**Confidence:** high
**Evidence**: runner output plus `static_check_full.py` (see Part 1).

**Observation** — FAILS-API (48):
- **Functions that do not exist** (`ImportError`):
  - `docs/api/lag_selection.md:28,53,85` `select_lag_order`. Real: `select_lag_pacf/aic/bic`, `auto_select_lag`.
  - `docs/api/stationarity.md:31,52` `run_adf_test`, `run_kpss_test`, `joint_stationarity_test`. Real: `adf_test`, `kpss_test`, `pp_test`, `check_stationarity`. Every usage example on these two API pages fails.
  - `docs/guide/common_pitfalls.md:164` `gate_regime_leakage`.
  - `docs/guide/common_pitfalls.md:243` and `docs/guide/algorithm_decision_tree.md:134` `compute_persistence_metrics`; `:243` also `compare_to_naive`.
  - `algorithm_decision_tree.md:135,149` `directional_accuracy`, `pinball_loss`.
  - `docs/tutorials/feature_engineering_safety.md:240` `compute_acf`.
- **Wrong call shape** (`TypeError`):
  - `run_gates(X_train, y_train, X_test, y_test, …)`: `common_pitfalls.md:360`, `why_time_series_is_different.md:129`, `algorithm_decision_tree.md:265`. The real signature is `run_gates(gates)`.
  - `WalkForwardCV(min_train_periods=…)`: `algorithm_decision_tree.md:65`, `why_time_series_is_different.md:75`.
  - `PurgedKFold(embargo_days=…)`: `algorithm_decision_tree.md:82`.
  - `gate_temporal_boundary(gap=…)`: `leakage_detection.md:150`.
  - `gate_temporal_boundary(cv=…, X=…)` / `(cv, horizon=…)`: `guardrails.md:98,158`, `failure_cases.md:194`, `common_pitfalls.md:215`.
  - `gate_signal_verification(test_size=…)`: `guardrails.md:61`.
  - `gate_synthetic_ar1(ar_coef=…)`: `model_cards/gate_signal_verification.md:203`.
  - `compare_horizons(model=…)`: `multi_horizon.md:28`, `lag_selection.md:137`.
  - `dm_test(horizon=…)` / `dm_test(errors1=…)`: `metric_selection.md:241`, `multi_horizon.md:228`.
  - `cw_test` without predictions: `algorithm_decision_tree.md:200`, `failure_cases.md:143`, `metric_selection.md:265`.
  - `detect_changepoints(…, threshold=…)` / `min_size` passed twice: `api/changepoint.md:40,56,82`.
  - `load_m5(data_dir=…)`, `load_m3/load_m4(category=…)`: `api/benchmarks.md:82,91,94`.
  - `DatasetMetadata(…)` missing `n_series`, `total_observations`: `api/benchmarks.md:38`.
  - `compare_to_baseline(predictions=…)`: `api/compare.md:142`.
  - `wild_cluster_bootstrap(confidence_level=…)`: `api/inference.md:39`.
  - `block_bootstrap_ci(…)` is a module: `api/inference.md:90`.
  - `np.unique` on `MoveDirection` enums: `tutorials/high_persistence.md:59`.
  - `compute_mase(…, y_train_array)`: `README.md:121`, `tutorials/diagnostic_flowchart.md:378`.
  - `StatsforecastAdapter("naive")`, `("ses")`: `api/compare.md:109`. Valid names are `'Naive'`, `'AutoETS'`, ….
- **Wrong result fields** (`AttributeError`):
  - `ModelResult.mae`: `api/compare.md:78,99`.
  - `NaiveAdapter.fit` / `SeasonalNaiveAdapter.fit`: `api/compare.md:162,174`.
  - `WildBootstrapResult.statistic`: `api/inference.md:70,118`. Real field: `estimate`.
  - `MoveConditionalResult.mc_mae`: `metric_selection.md:315`.
  - Static grep finds more: `GateResult.pvalue` (`guardrails.md:69`), `.actual_gap/.required_gap` (`guardrails.md:104`), `.real_mae/.shuffled_mae` (`feature_engineering_safety.md:229-230`), `.reason` (`common_pitfalls.md:368,370`, `algorithm_decision_tree.md:271,274`, `why_time_series_is_different.md:132,135`). Real fields (`gates.py:100`): `name, status, message, metric_value, threshold, details, recommendation`.

FAILS-IMPORT (12): a real name that the page never imports.
- `WalkForwardCV`: `api/cv.md:132,176`, `examples_index.md:284`, `failure_cases.md:166,185`.
- `cw_test`: `api/statistical_tests.md:186`.
- `GateStatus`: `troubleshooting.md:58`.
- `CrossFitCV`: `troubleshooting.md:128`.
- `dm_test`: `troubleshooting.md:171`, `examples_index.md:267`, `failure_cases.md:126`.
- `classify_direction_regime`: `high_persistence.md:163`.

FAILS-RUNTIME (2):
- `multi_horizon.md:291` is self-contained: `WalkForwardCV(n_splits=5)` yields 5 errors per horizon, so `dm_test` raises "Need >= 30, got 5".
- `walk_forward_cv.md:304` calls the page's own `create_lag_features` (`:190-193`), which returns a tuple, so `cv.split(X)` sees 2 samples.

Behavioral claim that is false: `docs/troubleshooting.md:240-245` says `load_fred_rates()` "Falls back gracefully" to synthetic data. In fact `benchmarks/fred.py:47-56,124,130-138` raises `ImportError` without `fredapi`, and `DatasetNotFoundError` without a key. The synthetic fallback exists only inside the example scripts.

**Reasoning**: Every one of these blocks is a copy-paste trap. The errors cluster in pages that predate v1.0/v2.0 renames (`gap` → `extra_gap`, `select_lag_order`, `min_train_periods`) or that describe a planned API that never shipped (`run_gates(X_train, …)`, `gate_regime_leakage`, `gate_feature_correlation`). Because 48 % of blocks need undefined data, a reader cannot tell a fragment from a broken example.

**Options**:
- A. Make every block either self-contained or explicitly continued, and test it in CI (CLAR-05). Fix the 60 above first.
- B. Mark fragments as `text` and not `python`.
  - Pro: cheap.
  - Con: removes the only executable signal.

**Recommendation**: A. A static lint needs no data and could run in CI today. Re-running the classifier (`cov_static.py`) shows that the call binder alone (`static_check_full.py`) flags 34 of the 48 FAILS-API blocks. A check for undefined temporalcv names would add all 12 FAILS-IMPORT blocks, giving 46 of 60. The other 14 only fail at run time: attribute errors on result objects, `**kwargs` dispatch in `detect_changepoints`, `StatsforecastAdapter` model names, MASE argument types, and sorting `MoveDirection`.

---

### DOC-07: Hand-written API reference has drifted: signatures, defaults, 7/22 dataclasses

**Axis:** API design
**File(s):** `docs/api/*.md` (20 of 21 pages are hand-written; only `docs/api/viz.md:67-203` uses `autoclass`/`autofunction`); `docs/ASSESSMENT_CHECKLIST.md:112-118`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**: The static comparison of 85 `def`/`class` stubs with `inspect.signature` and `dataclasses.fields` (scripts in `$S/D/`) finds:

```
api/gates.md:265   gate_temporal_boundary   doc-only=['gap'] real-only=['extra_gap']
api/gates.md:186   gate_synthetic_ar1       real-only=['n_cv_splits']
api/persistence.md:98,154  compute_move_threshold / compute_move_conditional_metrics  real-only=['target_mode']
api/bagging.md:142,175,191 create_*_bagger      default random_state: doc=42 real=None
api/bagging.md:58-66 predict_interval          doc alpha=0.10, real alpha=0.05
api/cv.md:148      get_n_splits               missing keyword-only strict=True
dataclasses: ChangepointResult (doc 'details', real 'penalty'), ModelResult (doc mae/rmse/mape/direction_accuracy,
  real package/metrics/runtime_seconds/model_params), ComparisonResult, SplitInfo (4 date fields), NestedCVResult
  (inner_cv_results), GuardrailResult (skipped, recommendations), WildBootstrapResult (doc statistic/bootstrap_dist,
  real estimate/se/n_clusters/weight_type/bootstrap_distribution)   -> 7 of 22 differ
```

`docs/api/gates.md:147` documents `strict` as "use strict inequality for p-value comparison". The code (`gates.py:379-380,525-526`) uses `strict` to raise `n_shuffles` to ≥ 199. `docs/ASSESSMENT_CHECKLIST.md:112-118` records "5 new RST files in `docs/api_reference/` … Each file includes automodule directive". `ls docs/api_reference` → no such directory.

**Reasoning**: The defaults matter. A user relying on `predict_interval`'s documented `alpha=0.10` gets 95 % intervals, not 90 %. Users relying on `random_state=42` believe the baggers are reproducible by default; they are not. The NumPy-style docstrings are already accurate and doctested in CI (`.github/workflows/ci.yml:59-71`), but the docs do not render them.

**Options**:
- A. Generate the reference with `autosummary`/`autodoc` (already enabled in `docs/conf.py:23`). Keep the hand-written pages as short how-to/explanation pages that link to the generated entries (CLAR-06).
- B. Keep hand-written pages and add the static stub-vs-signature check to CI.
- C. Status quo.

**Recommendation**: A. Docstrings are the tested source of truth. B is a stopgap if A has to wait.

---

### DOC-08: `GateResult.status == "HALT"` (Enum vs str) makes 6 documented branches dead code

**Axis:** Correctness
**File(s):** `docs/model_cards/gate_signal_verification.md:188,199`; `docs/tutorials/guardrails.md:103`; `docs/tutorials/failure_cases.md:69,195`; `docs/tutorials/feature_engineering_safety.md:227`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**:

```
default on blatant leak: GateStatus.HALT | status == 'HALT' -> False | status.name == 'HALT' -> True
```

Runner: `model_cards/gate_signal_verification.md` block 3 prints `p-value: 0.0050` and never prints its HALT warning (WRONG-OUTPUT).

**Observation**: `GateStatus` is a plain `Enum` (`gates.py:90`), and `GateResult.status` is a `GateStatus`. `ValidationReport.status` is a `str` (`gates.py:161-174`), so the same comparison works on reports and silently fails on single results. Two of the six sites also use `n_shuffles=5` or nonexistent fields inside the dead branch (`feature_engineering_safety.md:222,229-230`), so those errors never surface.

**Reasoning**: This is the silent-failure pattern the project's own principles forbid. A user who copies the model card's "Rigorous Testing for Publication" block never sees the HALT.

**Options**:
- A. Docs: use `result.status is GateStatus.HALT` or `result.status.name == "HALT"`.
- B. Code: make `GateStatus` a `str` subclass (`class GateStatus(str, Enum)`), so both forms work.
  - Pro: removes the trap for every user.
  - Con: small behavior change (`==` against strings becomes True), and serialization should be checked. That belongs to C1/B.

**Recommendation**: A now. Raise B with the API auditor, because the inconsistency between report and result is the root cause.

---

### DOC-09: Gate-coverage tables claim detections the gates cannot make; thresholds wrong

**Axis:** Domain methodology
**File(s):** `docs/guide/common_pitfalls.md:344-353`; `docs/tutorials/examples_index.md:239`; `docs/tutorials/guardrails.md:134-139`; `docs/tutorials/guardrails.md:74-78`; `docs/tutorials/diagnostic_flowchart.md:306-308`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**:
- `gate_signal_verification` evaluates with its own internal `WalkForwardCV(n_splits=n_cv_splits, window_type="expanding", …)` (`gates.py:274-279`) and never sees the user's splitter.
- `gate_suspicious_improvement(threshold=0.20, warn_threshold=0.10)` gives HALT when improvement > 0.20 and WARN when > 0.10 (`gates.py:897-901,956,967`; `SPECIFICATION.md:13-27`).

**Observation**:
- `common_pitfalls.md:346-353` maps "#1 KFold on time series" to `gate_signal_verification` → HALT. The gate cannot see the user's KFold. "#3/#8 → `gate_feature_correlation` WARN" and "#4 → `gate_regime_leakage` HALT" name gates that do not exist, and "#6 → `compare_to_naive`" names a function that does not exist.
- `examples_index.md:239` says the signal gate "returns HALT" for a rolling-mean leak. It also HALTs without the leak.
- `guardrails.md:134-139` says 5–20 % improvement → PASS, 20–50 % → WARN, > 50 % → HALT. The code and SPECIFICATION say > 10 % → WARN, > 20 % → HALT.
- The guardrails p-value bands (`:76-78`) invent a WARN band, as noted in DOC-01.

**Reasoning**: These tables are where a reader decides which gate protects against which bug. Half the rows promise protection that does not exist.

**Options**:
- A. Replace them with a single generated "what each gate can and cannot detect" table (CLAR-02). Fix the thresholds from SPECIFICATION.
- B. Delete the rows.

**Recommendation**: A.

---

### DOC-10: Model cards: wrong details keys, removed params, history predating the project

**Axis:** Style+consistency
**File(s):** `docs/model_cards/gate_signal_verification.md:3,5,124-133,203,234-239`; `docs/model_cards/walk_forward_cv.md:3,15,48-58,74,184-186,194`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**:
- `git log --reverse` → first commit `0797831 2025-12-04`. Tags: `v1.0.0 2026-01-06` … `v2.3.0 2026-06-14`.
- `WalkForwardCV(gap=2)` → `TypeError: … unexpected keyword argument 'gap'`.
- `inspect.signature(WalkForwardCV.__init__)` → `(n_splits=5, horizon=None, window_type='expanding', window_size=None, extra_gap=0, test_size=1)`.
- The real details keys are listed at `gates.py:625-640`.

**Observation**:
- Signal-verification card:
  - Documents `details` keys `model_mae`, `shuffled_mae_mean`, `shuffled_mae_std` (`:125-132`). None exist; the real keys are `mae_real`, `mae_shuffled_avg`, `mae_shuffled_all`, `pvalue`, `min_pvalue`, ….
  - Uses `ar_coef` (`:203`).
  - Has "Version 1.0.0" (`:3`) for a 2.3.0 package.
  - Has a changelog dated "2024-10" to "2025-Q1" (`:234-239`), before the repository existed.
- WalkForwardCV card:
  - Documents a `gap` parameter (`:51`).
  - Says "`gap >= horizon` **enforced** … raises `ValueError`" (`:56,74`). The real design derives `gap = horizon + extra_gap`.
  - Says sklearn `TimeSeriesSplit` has "no gap support" (`:194`). The README's own footnote (`README.md:74`) notes `TimeSeriesSplit(gap=N)` exists "since v0.24".
  - Has the same pre-project version history (`:184-186`).
- `CHANGELOG.md:279` claims 1.0.1 reconciled this card's semantics.

**Reasoning**: Model cards are presented as the "transparent documentation of component behavior" (`docs/model_cards/README.md:9`). A fabricated version history and nonexistent fields undercut the whole framework, and the history erodes trust in the tier tags as well.

**Options**:
- A. Regenerate the parameter tables from signatures. Replace the version history with real tags, or with "see CHANGELOG". Fix the semantics.
- B. Retire the cards in favour of docstrings plus one explanation page.

**Recommendation**: A for `gate_signal_verification` (it deserves a card); B is reasonable for `walk_forward_cv`. See CLAR-07.

---

### DOC-11: Temporal-boundary rule off by one in docstring/API page; tutorial formula reversed

**Axis:** Correctness
**File(s):** `src/temporalcv/gates.py:1020`; `docs/api/gates.md:285`; `docs/tutorials/leakage_detection.md:163-167`; consistent: `SPECIFICATION.md:111,397`, `gates.py:1026-1038`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**:

```
WalkForwardCV(n_splits=2, horizon=2): train_end 45 -> test_start 48 (2 skipped)
gate_temporal_boundary(99, 101, horizon=2) -> HALT ; (99, 102, horizon=2) -> PASS
```

**Observation**: The code requires `test_start − train_end − 1 ≥ horizon + extra_gap`, that is `test_start > train_end + horizon + extra_gap`. SPECIFICATION states exactly that (`:111`, `:397`). The docstring (`gates.py:1020`) and the API page (`docs/api/gates.md:285`) state `test_start_idx >= train_end_idx + horizon + extra_gap`, which allows 101 above. The tutorial (`leakage_detection.md:166`) states `train_end_idx + gap >= test_start_idx - horizon + 1`, which is an upper bound on `test_start`: backwards.

**Reasoning**: Users writing their own splitters will implement the documented rule and get HALTs they cannot explain, or worse, write the tutorial's inequality.

**Recommendation**: Copy SPECIFICATION's strict inequality into the docstring and the API page, and delete the tutorial formula. A one-line docstring change; B/CODE may also want a doctest.

---

### DOC-12: Release metadata stale: CHANGELOG, SECURITY, STYLE, README BibTeX

**Axis:** Style+consistency
**File(s):** `CHANGELOG.md:8-10,59-61,273,294,335,368,697-707,711-722`; `SECURITY.md:5-8`; `STYLE.md:15`; `README.md:205-212`; `CITATION.cff:12-13`; `docs/conf.py:16`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**:
- `git log --oneline v2.3.0..HEAD` → 5 commits, including `9d9183b fix: drop statsmodels old_names=False, narrow silent except in lag selection`. `git diff --stat v2.3.0..HEAD -- CHANGELOG.md` → no change.
- PyPI releases: `1.0.0rc1, 1.0.0 (2026-01-08), 2.0.0 … 2.3.0`. There is no 1.0.1, 1.1.0 or 1.2.0. `gh release list` shows `v1.0.1 — trust-repair patch` on GitHub only.

**Observation**:
- CHANGELOG:
  - `[Unreleased]` says "No unreleased changes" (`:8-10`), but main carries a user-visible lag-selection fix for statsmodels 0.15.
  - 2.2.1's "Known issues" points to "the `[Unreleased]` entry above" (`:61`), which no longer exists; the fix shipped in 2.3.0.
  - `[1.1.0]` and `[1.2.0]` (`:294`, `:335`), both dated 2026-01-01, were never tagged or released, and sit below `[1.0.1]` (2026-04-29).
  - There is no `[1.0.0]` entry, although 1.0.0 was the PyPI release for five months.
  - The "Version History" table (`:697-707`) stops at 1.2.0.
  - "Migration Notes" (`:711-722`) still discuss "Future Breaking Changes (v1.0)" and "CLI exit codes".
- `SECURITY.md` supports "1.0.x" only, so the current 2.x line is formally unsupported.
- `STYLE.md:15`: "the package is `1.0.0` until the A5 release".
- The README BibTeX key and year are `temporalcv2025`/`2025` with no version, while `CITATION.cff` says `version: "2.3.0"`, `date-released: "2026-06-14"`.
- `conf.py:16` copyright "2025".

**Reasoning**: These are the pages a security reporter, packager or citing author reads. Every one of them is wrong about the current version.

**Recommendation**:
- Add the #54 fix under `[Unreleased]`.
- Fix the dangling reference.
- Collapse 1.1.0/1.2.0 into the 1.0.0-rc1 → 1.0.0 story, or label them "never released (internal milestones)".
- Add `[1.0.0]` and extend the Version History table.
- Set SECURITY to "2.3.x".
- Generate the README BibTeX from CITATION.cff (`cffconvert`) or drop it and point to GitHub's "Cite this repository".

---

### DOC-13: Docs reference files, modules, CLIs and flags that do not exist

**Axis:** Style+consistency
**File(s):**
- `SPECIFICATION.md:6,492-502,583-589`
- `docs/HUB_RELATIONSHIP.md:27-28,80,128-134`
- `docs/knowledge/leakage_audit_trail.md:293`
- `CHANGELOG.md:357,682`
- `docs/validation_evidence.md:237`
- `docs/testing_strategy.md:277-280,498-504`
- `docs/benchmarks.md:3-5,222-225`
- `docs/benchmarks/reproduce.md:33-191`
- `docs/benchmarks/methodology.md:100-109`
- `docs/audits/README.md:65`
- `docs/plans/INDEX.md:4,9-18`
- `docs/ASSESSMENT_CHECKLIST.md:5,112-118`

**Severity:** fix-recommended
**Confidence:** high
**Evidence**:

```
ls AI_CONTEXT.md CURRENT_WORK.md scripts docs/api_reference  -> No such file or directory (x4)
python -m temporalcv.benchmarks.run --help                   -> No module named temporalcv.benchmarks.run
pytest --run-slow ...                                        -> error: unrecognized arguments: --run-slow
grep -rn 'EXIT_OK\|EXIT_HALT' src; grep project.scripts pyproject.toml   -> (nothing)
```

**Observation**:
- `SPECIFICATION.md:6` ("AUTHORITATIVE") routes every change through "the Amendment Process in AI_CONTEXT.md", which is not in the repo. Its amendment history stops at 2025-12-31 (`:583-589`), although its header says "Version 2.3.0 | Last Updated 2026-06-14". §8 specifies CLI exit codes (`:492-502`), but there is no CLI and there are no constants.
- Benchmark docs say `python scripts/run_benchmark.py`; the script lives at `benchmarks/scripts/run_benchmark.py`.
- `docs/audits/README.md:65` uses `--run-slow`.
- `testing_strategy.md:498-504` lists "Planned (v1.1+)" items that already exist: Hypothesis property tests in `tests/property/`, and notebook CI in `ci.yml` job `notebooks`.
- `benchmarks.md` is pinned to 1.0.0-rc1.
- `plans/INDEX.md:4` reads "v0.4.0 Complete, v1.0 Release Candidate".

**Recommendation**:
- Remove the AI_CONTEXT references, or restore the amendment process into SPECIFICATION itself.
- Mark SPEC §8 "not implemented" or delete it.
- Fix the paths and flags.
- Stamp benchmark and testing pages with the version they describe.
- Move INDEX and ASSESSMENT_CHECKLIST out of the reader's path (CLAR-08).

---

### DOC-14: README platform/extras claims and "real-world" example labels are untrue

**Axis:** Style+consistency
**File(s):** `README.md:160,164-175,186`; `examples/README.rst:6-7,33`; 15 example headers (`examples/01-15_*.py`, "Real-World Case Study"); `examples/01_leakage_detection.py:24-26,198-199`; `examples/16_failure_rolling_stats.py:11-12,18,24`; `pyproject.toml:20-29,42-92`; `.github/workflows/ci.yml:15-20`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**:
- CI matrix: `os: [ubuntu-latest, windows-latest]`, Python 3.10–3.12 (`ci.yml:15-16`). The classifiers list 3.10–3.12 (`pyproject.toml:27-29`).
- Extras: `benchmarks = [fred, monash]`; `all = [pandas, benchmarks, gluonts, compare]` (`pyproject.toml:83-92`).
- Running example 01 without `FRED_API_KEY` prints `Shuffled Target Test Result: [HALT] … p=0.0099` for the *clean* features, then `LEAKAGE DETECTED!` from an ad-hoc 6.6-point comparison.
- `examples/20_failure_kfold.py` prints `KFold MAE is 47.8% better than WalkForwardCV`. The README's 47.8 % reproduces.

**Observation**:
- "Platforms: Linux, macOS, Windows" (`:175`): macOS is never tested. "Python 3.10+": 3.13 and 3.14 are not in CI or the classifiers.
- `[benchmarks]  # M4/M5`: M5 needs a manual Kaggle download (`benchmarks/m5.py:5,27-34`).
- `[all]  # Everything` omits `changepoint`, `docs` and `dev`. The README never lists the `compare`, `gluonts`, `monash`, `fred` or `docs` extras.
- "Examples Gallery — 21 real-world cases" (`:186`). `examples/README.rst:6` repeats "21 real-world case studies" and then says at `:33` "All examples use synthetic data". 15 scripts are headed "Real-World Case Study"; only 01 and 02 can optionally load real data (FRED/M3).
- Example 01's docstring (`:198`) expects PASS for clean features; they HALT.
- Example 16 says `gate_signal_verification()` catches the bug (`:18,24`) but uses `gate_suspicious_improvement` (`:37,196`). It also claims a trailing rolling mean "includes values from t+1, t+2" (`:11`), contradicting its own `:121` ("includes y[t] itself").

**Recommendation**:
- State the tested platforms and versions.
- List the extras as they are in `pyproject.toml`.
- Relabel the examples "Domain scenario (synthetic data)".
- Fix examples 01 and 16 (CLAR-07).

---

### DOC-15: Docs teach 45 import paths that ADR 0002 declares unstable

**Axis:** API design
**File(s):** `docs/adr/0002-public-contract-and-layout.md` (Decision 1), `docs/adr/0001-v2-seams-and-layout.md` (Decision 4); 73 `from temporalcv.<subpackage> import …` lines in README, docs and examples, e.g. `README.md:119`, `docs/guide/algorithm_decision_tree.md:135,149`, `docs/api/compare.md:68-171`, `docs/api/metrics.md:430,476`, `docs/api/benchmarks.md:34,54`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**: Script over the README, docs and `examples/*.py`: `subpackage import lines: 73 of which import names not in top-level __all__: 45`. `'mase' in temporalcv.__all__ → False`; `'mc_skill_score' → False`.

**Observation**: ADR 0002 says subpackage paths (`compare/`, `bagging/`, `metrics/`, `viz/`, `diagnostics/`, `inference/`, `validators/`, `benchmarks/`) "are unstable and unsupported" and that only top-level `__all__` carries the stability guarantee. The README's headline metric snippet imports `mase`/`mc_skill_score` from `temporalcv.metrics`, and neither is exported at top level. The ADR acknowledges "examples currently import some subpaths" as future work, but user docs are not examples.

**Reasoning**: Users copy import lines. The project has promised itself the right to break exactly the lines its docs teach.

**Options**:
- A. Export the names the docs teach (`mase`, `mc_skill_score`, the compare adapters, `compute_pr_auc`, …) at top level, and rewrite the doc imports.
- B. Amend the ADR to declare documented subpackage paths stable.

**Recommendation**: A for the core names. B is defensible for `compare`/`benchmarks`, which are optional-dependency areas. C1 owns the export decision.

---

### DOC-16: Sphinx `-W` is green only because 10 warnings are suppressed; three doc homes

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), W4).** RTD's settings point `stable` at v2.2.1, but no RTD build has succeeded since 2026-04-29, so both RTD URLs serve the 1.0.0 docs. See the note under 07 CI-08.

**Axis:** Style+consistency
**File(s):** `docs/conf.py:148-153`; `docs/index.rst` toctrees; `docs/tutorials/index.md:14-43`; `.readthedocs.yaml`; `.github/workflows/docs.yml:41-54`; `pyproject.toml:96`
**Severity:** minor-observation
**Confidence:** high
**Evidence**: Isolated build of a scratch copy (Sphinx 9.2.0, sphinx-gallery 0.22.1, myst-parser 5.2.0, `plot_gallery=0`):

```
sphinx-build -W --keep-going …                            -> build succeeded, 0 warnings
same, with -D suppress_warnings=myst.header (lifts toc.not_included, docutils, ref.python) -> 10 WARNING lines:
  8x toc.not_included: ASSESSMENT_CHECKLIST, HUB_RELATIONSHIP, adr/0001, adr/0002, knowledge/episodes/01-03,
                       knowledge/leakage_audit_trail
  1x docutils: auto_examples/16_failure_rolling_stats.rst:32 Block quote ends without a blank line
  1x (docutils) auto_examples/07_nested_cv_tuning.rst:22 Title underline too short
  0x ref.python
```

Live sites:

```
curl https://temporalcv.readthedocs.io/en/latest/tutorials/index.html -> link ../_downloads/…/05_shuffled_target_gate.ipynb -> 200 application/x-ipynb+json
same on https://brandon-behring.github.io/temporalcv/ -> 200
```

**Observation**:
- Suppression hides 8 orphan pages, including both ADRs, which are reachable only by URL, and two RST defects in generated example pages. `ref.python` currently suppresses nothing.
- Contrary to the seed note, the `../../notebooks/*.ipynb` links are **not broken**. MyST turns them into `_downloads/` links that serve the raw `.ipynb` (verified on RTD and on GitHub Pages). The reader gets a JSON download, not a rendered page.
- Docs are published at RTD and at GitHub Pages, and pyproject's `Documentation` URL is the GitHub README. RTD has two active versions (`readthedocs.org/api/v3/projects/temporalcv/versions/?active=true` → `latest`=main, `stable`=`77d3d6a` = tag v2.2.1). So `stable` lags the PyPI release 2.3.0, and every README link targets `/en/latest/` (unreleased main).

**Recommendation**:
- Drop `toc.not_included` and `docutils` from `suppress_warnings`, and put orphans in a hidden toctree or mark them `:orphan:`. Fix the two docstring RST issues; drop `ref.python`.
- Render notebooks (myst-nb or nbsphinx), or link to nbviewer/Colab.
- Pick one canonical home with versioned builds (CLAR-09).

---

### DOC-17: `docs/audits/README.md` "current" audit points outside the repo

**Axis:** Style+consistency
**File(s):** `docs/audits/README.md:12,31,65`; `gemini-audit-report.md` (repo root, tracked)
**Severity:** minor-observation
**Confidence:** high
**Evidence**: `ls ../gemini_audit_report.md` from the repo root (which `../../../gemini_audit_report.md` resolves to from `docs/audits/`) → `No such file or directory`. `git ls-files | grep -i audit` lists 11 tracked audit files. The README's tables list 5, plus the missing one.

**Observation**:
- The "Canonical Status" table marks a nonexistent file "Current … Release Candidate Ready". A different, tracked `gemini-audit-report.md` sits at the repo root (a 2026-01-09 README audit).
- Unlisted: `claude-audit-2026-04-29.md`, `codex-audit-2025-12-26.md`, `codex-audit.md`, `gemini-critique-declarative-dancing-quiche.md`, `readme_audit_2026-01-09.md`, and `docs/audits/gemini-audit-report.md`.
- `:31` cites `gates.py:304-313`; the text is now at `:325-331`.
- `:65` uses the nonexistent `--run-slow`.

**Recommendation**: See CLAR-08. Make the ledger an index of the tracked files with a single "latest" row, and move the stray root report into `docs/audits/`.

---

### DOC-18: SPECIFICATION gate formulas and the README's HALT/PASS rows match the code

**Axis:** Big-picture coherence
**File(s):** `SPECIFICATION.md:13-27,33-48,50-63,72-85,87-112`; `README.md:46,48`; `gates.py:517-526,622-623,668,693,834-871,956,967,1026-1038`
**Severity:** accepted-as-design
**Confidence:** high
**Evidence**: Read side by side.
- Suspicious-improvement 0.20/0.10 (`gates.py:900-901`).
- Permutation p = (1 + #{shuffled ≤ real})/(1 + n) (`:622-623`).
- Default `n_shuffles` 100/5 (`:517-521`); strict → max(n, 199) (`:526`).
- AR(1) gate HALT iff ratio < 1/tolerance (`:871`; SPEC `:80-84`).
- Temporal-boundary strict inequality (`:1026-1038`; SPEC `:111`).

**Observation**: SPECIFICATION §1 and the README's HALT and PASS table rows are the accurate sources. The defects elsewhere are drift *away* from them.

**Recommendation**: Treat SPECIFICATION §1 and the `gates.py` docstrings as the sources from which the user-facing semantics text is generated (CLAR-02). Fix SPECIFICATION's own stale parts (DOC-13).

---

## Coherence hunt: design-doc claim verification

I checked five load-bearing claims, picked because a user or a downstream consumer would act on them.

| # | Claim (source) | Checked against | Verdict |
|---|---|---|---|
| 1 | "DM test golden values ✓ Match R `forecast::dm.test()`" (`README.md:194`; `validation_evidence.md:25`) | `tests/fixtures/golden_reference.json` (signs/ranges only); `test_golden_reference.py:54,73,78,97`; `test_dm_vs_r_forecast.py:52-60` vs `generate_reference.R:25,37-38` | **Not supported.** No R value is compared numerically, and R and Python simulate different data. At most "sign/significance agreement on comparable synthetic cases" (DOC-05). |
| 2 | Gap rule `train_idx[-1] + (horizon + extra_gap) < test_idx[0]` (`SPECIFICATION.md:111,397`; README footnote "derives gap = horizon + extra_gap automatically", `README.md:74`) | `gates.py:1026-1038`; `WalkForwardCV(n_splits=2, horizon=2)` run → train_end 45, test_start 48 | **Supported by code.** Contradicted by the docstring `gates.py:1020`, by `docs/api/gates.md:285` (off by one) and by `leakage_detection.md:166` (reversed) (DOC-11). |
| 3 | "The stable surface is top-level `__all__`; subpackage paths are unstable" (ADR 0002 Decision 1–2; ADR 0001 Decision 4) | `tests/test_public_api.py:22,220-221` (frozen snapshot); `len(temporalcv.__all__) = 189` (ADR said 175 at adoption; the snapshot is canonical, so fine); doc imports | **Enforced in code, contradicted by docs.** 45 documented import lines use names reachable only through "unstable" paths, including the README's `temporalcv.metrics.mase` (DOC-15). ADR 0001's status block (2026-06-04) still lists the public-API test (#16) as "planned"; ADR 0002 says it is in place. |
| 4 | "Anti-pattern tests intentionally introduce leakage [in 5 categories] … These tests prove the gates work" (`validation_evidence.md:127-137`) | `tests/anti_patterns/` = `test_lag_leakage.py` (uses a custom `LeakyModel`, `:25-49`) + `test_boundary_violations.py`; `grep -rlni 'regime.*lookahead\|feature selection\|threshold.*leak' tests` → nothing | **Not supported** for 3 of 5 categories. The lag case also cannot distinguish leakage from legitimate signal, by the gate's own docstring. |
| 5 | "HALT means investigate, not 'leakage confirmed'; HALT is expected for legitimate AR models" (`gates.py:10-12,404-409`; `SPECIFICATION.md:42`; `validation_evidence.md:208`) | `gates.py:665-715`; `verify_gate.py`; `qs_proto.py` (clean lags → HALT p=0.010; lags + centered MA → HALT p=0.010) | **Supported by code** (only HALT/PASS; both clean and leaky features HALT). **Contradicted by ~30 user-facing sites** (DOC-01). CHANGELOG's claim that 1.0.1 reconciled this (`CHANGELOG.md:279`) is false for the model card, quickstart, tutorials and notebooks. |

Net: the design documents (SPECIFICATION §1, ADR 0002, gate docstrings) are mostly right. The defects are in the layer between them and the user: README tables, tutorials, model cards, evidence pages. Nothing checks that layer against the design documents.

## Open questions
1. Is the M4 statsforecast comparison meant as evidence of temporalcv correctness, or as a demo of `compare/`? The answer decides whether it belongs in "Validation Evidence" at all.
2. Were `[1.1.0]`/`[1.2.0]` ever intended as releases, or are they internal milestones written up retroactively (`CHANGELOG.md:331`)?
3. Should `GateStatus` become a `str` Enum (DOC-08 option B)? It changes `==` semantics and possibly `to_dict()` output.
4. The README Feature Comparison cells for sktime and darts (`README.md:66-72`) have no source or date. I did not verify them; that belongs to the external-tools auditor (EXT/LIT).

## What I didn't look at
- **Notebook execution:** I did not execute the 15 notebooks or the 21 example scripts in full. I ran only examples 01 and 20 (to check specific claims). The gate-semantics rows for notebooks come from grepping the `.ipynb` JSON, not from rendered output. The independent draft `05-documentation-and-examples.md` in this folder reports that all 21 scripts and 15 notebooks execute; I did not re-verify that.
- **FAILS-CONTEXT blocks:** I did not try to complete all 152. The E-tier preamble and the static binder looked behind them for API errors, but a block that needs, for example, a specific DataFrame schema could still hide an attribute error on a result object. `metrics.md` (24 context failures) is the largest such residue.
- **Block runs and data:** I ran blocks with `PYTHONWARNINGS=ignore`, so I recorded warnings only where I re-ran specifically (`n_shuffles` power warning). `fredapi`, `gluonts`, `datasetsforecast` and `talib` are not installed in `dev313`, so those 6 blocks were not exercised past import. Network-bound loaders were not run.
- **Not reviewed for accuracy:** `docs/knowledge/mathematical_foundations.md`, `assumptions.md` and the three episodes (statistical content is auditor A's).
- **Not run:** `docs/api/hac.md`/`statistical_tests.md` numeric claims; Sphinx `linkcheck`; the full gallery build (I used `plot_gallery=0`; the main thread runs the full build).
- **Unintended write:** while counting tests I ran `pytest --collect-only` from the repo root. The repo's `addopts` include `--cov`, so it overwrote the git-ignored `.coverage` file at the repo root (11:30). No tracked file changed. Later runs used `-o addopts=""`.
- **Not verified:** the remediation plan `docs/plans/active/remediation_2026-04-29.md` (owned by the main thread), beyond noting 25 unticked and 0 ticked boxes.
