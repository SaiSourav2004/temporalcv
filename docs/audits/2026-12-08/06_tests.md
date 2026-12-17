# Test suite: architecture, assertion strength, calibration, reference data — temporalcv audit 2026-12-08
> Scope: `tests/` (2,750 collected; 2,708 outside `tests/benchmarks`), `tests/conftest.py`, pytest/hypothesis config in `pyproject.toml`, `docs/testing_strategy.md`, the README "Validation Evidence" table · Commit: 55b87d9 · Auditor: Claude (subagent C2) · Method: read every reference/known-answer/Monte Carlo test; AST scan for weak-only assertions; mutation runs on scratch copies of `src/`; regenerated the R reference with R 4.5.2 + forecast 9.0.2; Monte Carlo pass-probability arithmetic; targeted runs on lowest-deps Python 3.10, 3.13, 3.14 and 3.15. Scripts and outputs are in `$S/C2/`.

## Summary
The suite is large, and it passes on 3.13, 3.14 and 3.15. Its external anchors, however, are hollow.
- **The R cross-check is not reproducible.** The committed `dm_reference.csv` is not what its own R script produces: every number differs, two signs flip, and the file's format cannot come from `write.csv`. When the CSV is regenerated with real R output, the cross-check test fails.
- **The other reference tests do not check the library.** Most "known-answer" tests never call temporalcv. The self-normalized and Pesaran–Timmermann ones copy the library's own constants and formula into the test. The "golden" fixture holds hand-typed ranges, not R values.
- **Mutation runs show real blind spots.** Nested walk-forward CV can ignore `horizon` and `extra_gap` in both loops while all 2,676 non-slow tests stay green. Split, adaptive and Bellman conformal return the wrong order statistic (coverage 0.981 where the exact target is 0.961), and no test can see it.
- **The Monte Carlo bands are too wide to detect a 9% size.** They pass a test with true size 9% 81% of the time. The DGPs are i.i.d. (plus MA(2) once). The README's "Synthetic AR(1)" and "5% ± 2%" do not describe these tests.
- **The declared dependency floor is broken.** On it, `import temporalcv` fails (statsmodels 0.13 with pandas 2). Even with pandas < 2, every conformal predictor raises `TypeError` on numpy 1.21.

## Findings index
| ID | Severity | Confidence | One-line summary |
|---|---|---|---|
| TEST-01 | blocker | high | R "reference" CSV is not reproducible from its script; real R output fails the test |
| TEST-02 | fix-recommended | high | Conformal quantile is one order statistic too high; no test can detect it |
| TEST-03 | fix-recommended | high | NestedWalkForwardCV gap is never asserted; gap-ignoring mutant passes every test |
| TEST-04 | fix-recommended | high | "Known-answer" tests mostly test their own helpers; SN/PT copy library internals |
| TEST-05 | fix-recommended | high | Golden fixture claims R provenance but holds hand-set ranges; a wrong sign hides |
| TEST-06 | fix-recommended | high | Monte Carlo: N too small, bands too wide, i.i.d. DGPs, README claims mismatch |
| TEST-07 | fix-recommended | high | Ranked weak-assertion sites: 156 weak-only tests; lag test passed a broken AIC twice |
| TEST-08 | minor-observation | high | "6-layer" map is partly fictional; adversarial/ empty; 2 of 5 anti-patterns |
| TEST-09 | minor-observation | high | Config hygiene: DeprecationWarning filter, unheeded statsmodels FutureWarning |
| TEST-10 | fix-recommended | high | Declared dependency floor fails; Python 3.14 and 3.15 pass the suite |

---

### TEST-01: R "reference" CSV is not reproducible from its script; real R output fails the test

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E13).** The recommended tolerance is too loose. On identical float64 inputs, `dm_test` at h = 1 equals R `forecast::dm.test` 9.0.2 to 7.1e-15 in the statistic (relative 6.3e-16), so `rtol≈1e-6` would let through an error 10⁴ times larger than round-off. Assert the statistic to 1e-10, as 04 STAT-27 says. The p-values need a different check: `dm_test` forms them as `1 − cdf`, so a true p-value of 1.7e-18 becomes 0, and `rtol=1e-10` fails 3 of 36 rows. Compare p-values with an absolute tolerance of 1e-15, or compute them with `stats.t.sf` (2.3.2). At h > 1 the reference follows the estimator E1 adopts (`evidence/tooling/e13_dm_vs_r.py`).

**Axis:** Domain methodology / Big-picture coherence
**File(s):**
- `tests/cross_validation/r_reference/dm_reference.csv:1-7`
- `tests/cross_validation/r_reference/generate_reference.R:23-138`
- `tests/cross_validation/test_dm_vs_r_forecast.py:52-93`, `:341-413`, `:428-467`
- `tests/known_answer/test_dm_paper_values.py:380-397`
- `README.md:192-197`
- `docs/validation_evidence.md:42`

**Severity:** blocker
**Confidence:** high
**Evidence:** I ran the committed script unchanged in a scratch directory (`R_LIBS_USER=$S/A/rlib Rscript generate_reference.R`; R 4.5.2, forecast 9.0.2).
```
script output (write.csv)                                   | committed dm_reference.csv
"iid_equal",100,1,"two.sided",1.48446738321061,0.1408...    | iid_equal,100,1,two.sided,0.23,0.82,42,"IID errors ..."
"model1_better",...,-6.80507190959294,7.817e-10             | model1_better,...,-4.21,0.0001,...
"h4_horizon",100,4,"two.sided",1.14292443789695,0.2558...   | h4_horizon,100,4,two.sided,-1.87,0.064,...
"mae_power1",...,-2.81220496341297,0.00593...               | mae_power1,...,-1.58,0.117,...
```
I then ran the repo's test file against the regenerated CSV (scratch copy `C2/rtest/`):
```
FAILED test_dm_vs_r_forecast.py::TestAgainstReferenceCSV::test_reference_cases_significance_alignment
AssertionError: Too many significance disagreements: [{'case': 'iid_equal', 'r_pvalue': 0.1408..., 'py_pvalue': 0.0246...},
 {'case': 'h4_horizon', 'r_pvalue': 0.2558..., 'py_pvalue': 0.0323...}]      1 failed, 13 passed
```

**Observation**:
1. **The CSV is not the script's output.**
   - `write.csv(row.names = FALSE)` quotes headers and strings, and the script emits 7 columns (`generate_reference.R:41-49`). The committed file is unquoted, has an 8th `description` column, and gives 2–3 significant digits.
   - All 12 numbers differ from the script's output, including the sign of `h4_horizon` (−1.87 vs +1.14). The file has a single commit (`dcf5840`, 2026-01-08).
2. **The two sides use different data.**
   - The Python side generates its data with `np.random.default_rng(seed)` (`test_dm_vs_r_forecast.py:58`); R uses `set.seed`. So the two sides never see the same errors, even though the docstring at `:56` says "These must match the R script's error generation exactly".
3. **The assertions are coarse.**
   - The tests check statistic sign, `p < 0.05`, and reject/fail-to-reject agreement at α = 0.10 with one disagreement allowed (`:367-413`).
   - `test_print_comparison_table` ends in `assert True` (`:467`).
4. **The project contradicts itself about whether the values exist.**
   - `test_dm_paper_values.py:389-397` holds two unconditional `@pytest.mark.skip(reason="R reference values not yet generated")` placeholders whose bodies are `pass`.
5. **The README advertises the result.**
   - `README.md:194` reads "DM test golden values | R `forecast::dm.test()` | ✓ Match".

**Reasoning**:
- The only external numeric anchor for the DM test is a hand-entered table.
- It passes because its values happen to produce at most one disagreement. With the real R output, which runs on different random data, the test fails.
- The test therefore measures nothing about agreement with R. The README's "✓ Match" rests on it.
- On *identical* data the agreement is good at h = 1 but not at h = 3 (TEST-05). That is exactly what this test could have caught.

**Options**:
- **A — Same-data exact comparison.** Python writes the error vectors to CSV, R reads them, and the full-precision statistic and p-value are committed. Assert `rtol≈1e-6` at h = 1. Assert h > 1 either exactly or with a documented estimator difference (forecast's `dm.test` variance estimator vs temporalcv's; for auditor A). Keep the R script runnable (and skipped) in CI, with a checksum of its output.
  - Pro: a real external anchor.
  - Con: one R run to set up.
- **B — Rename the file to a "directional sanity" test** and drop every R claim.
  - Pro: honest at once.
  - Con: no external check remains.
- **C — Status quo.** A misleading trust claim.

**Recommendation**: A. Do it together with TEST-05, which needs the same R run. Until then, remove "✓ Match" from the README (doc auditor's file) and delete the two placeholder skips.

---

### TEST-02: Conformal quantile is one order statistic too high; no test can detect it

> **Correction, 2026-12-08 (cross-audit pass, [16 §8](16_cross_audit_synthesis.md#8-one-severity-scale)).** Severity raised from fix-recommended to blocker, together with 04 STAT-14; see the note there.

**Axis:** Correctness / Domain methodology
**File(s):**
- `src/temporalcv/conformal.py:316-322` (Split), `:477-481` (Adaptive initialize), `:755` (Bellman)
- `tests/test_conformal.py:173-181`, `:551-580`, `:582-600`
- `tests/monte_carlo/test_conformal_coverage.py:104`, `:144`, `:197`, `:237`

**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
```
scores = 1..50, n=50:  alpha=0.05 -> k=ceil(51*.95)=49, quantile_=50.0  (coverage 50/51=0.9804, target 49/51=0.9608)
                       alpha=0.10 -> k=46, quantile_=47.0 ; alpha=0.20 -> k=41, quantile_=42.0
np.quantile(s, 49/50, method="higher") = 50.0 ; method="inverted_cdf" = 49.0
ACI initialize -> 50.0 ; Bellman -> 50.0
MC replay of test_coverage_95_homoscedastic (500 seeds): avg coverage 0.9808 (MC SE 0.0012) vs exact 0.9608
mutants labelled 95%: alpha=0.08 -> 0.9387 PASSES [0.90,0.99]; alpha=0.10 -> 0.9158 PASSES
```
(`C2/scripts/mc_power.py`, `C2/mc_power.txt`)

**Observation**:
- **The code does not do what its comment says.**
  - The comment at `conformal.py:316-318` promises the `ceil((n+1)(1-α))/n` quantile.
  - NumPy's `"higher"` method indexes at `(n-1)·q`. For `q = k/n` with `k < n`, the index falls in `(k-1, k)` and is rounded up, so the code returns the (k+1)-th order statistic.
  - The same pattern occurs at `:481` and `:755`.
- **The tests assert too little to notice.**
  - The unit test asserts only `quantile_ is not None` and `> 0` (`test_conformal.py:180-181`).
  - The finite-sample tests assert `≥ 0.85` and `< 0.995` (`:578`, `:597`).
  - The Monte Carlo bands are [0.90, 0.99] for nominal 95% and [0.85, 0.99] for nominal 90%.

**Reasoning**:
- The intervals are one order statistic wider than the method promises. That is conservative, not invalid, and the gap shrinks as n grows.
- The point for this file is that the test design cannot tell correct from over-conservative from mildly under-covering. Labelling α = 0.10 as a 95% interval still passes.
- A deterministic unit test on `scores = 1..n` would pin the order statistic exactly, at no cost.

**Options**:
- **A — Add an exact order-statistic unit test, fix the code, and tighten the Monte Carlo test.**
  - The unit test covers several (n, α) for all three predictors.
  - The fix uses `method="inverted_cdf"` or `np.sort(scores)[k-1]`.
  - The Monte Carlo test asserts the exact target `k/(n+1)` ± 4 MC SE, with N ≥ 2000.
- **B — Add only the unit test.**
- **C — Status quo.**

**Recommendation**: A. The code change itself belongs with auditor A (statistical core), so I flag it there. The test must land in the same PR, so the off-by-one cannot return.

---

### TEST-03: NestedWalkForwardCV gap is never asserted; gap-ignoring mutant passes every test

**Axis:** Correctness (leakage protection)
**File(s):**
- `tests/test_cv.py:1014-1048`
- `src/temporalcv/cv.py:2286-2293` (inner CV), `:2387-2394` (outer CV)

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** I replaced `horizon=self.horizon, extra_gap=self.extra_gap` with `horizon=1, extra_gap=0` in both loops on a scratch copy (`C2/mut_nested2/`) and ran the suite against it with `PYTHONPATH`:
```
pytest tests/ --ignore=tests/benchmarks -m "not slow and not monte_carlo"   ->  2676 passed, 5 skipped, 27 deselected
pytest tests/ -k "nested or Nested"                                        ->  36 passed
```

**Observation**:
- `test_gap_enforcement_both_levels` (docstring: "Gap >= horizon should be enforced in both loops") asserts only `nested_cv.best_params_ is not None` (`test_cv.py:1048`).
- `test_temporal_ordering_preserved` asserts only the length of `best_params_per_fold_` and that `cv_results_` is not None (`:1030-1031`).

**Reasoning**:
- Nested CV is where hyperparameter selection leaks, and preventing leakage is the library's purpose. A regression that drops the gap in either loop would ship green.

**Options**:
- **A — Record the actual splits and check each one with the library's own gate.** Spy on `WalkForwardCV.split`, or expose the indices in `cv_results_`, then require `gate_temporal_boundary(train_end, test_start, horizon, extra_gap).status == PASS` for every split.
- **B — Assert on the horizon and gap values passed to `WalkForwardCV`.** Weaker: this checks the configuration, not the geometry.
- **C — Status quo.**

**Recommendation**: A. It is about 15 lines.

---

### TEST-04: "Known-answer" tests mostly test their own helpers; SN/PT copy library internals

**Axis:** Domain methodology / Big-picture coherence
**File(s):**
- `tests/known_answer/test_sn_critical_values.py:44-94`, `:105-210`
- `tests/known_answer/test_pt_paper_values.py:34-78`
- `tests/known_answer/test_dm_paper_values.py:44-130`, `:225-310`
- `src/temporalcv/statistical_tests.py:517-521`, `:1717-1724`

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** An AST scan (`C2/scripts/calls_lib.py`) counted the test functions that reference any name imported from temporalcv:
```
test_dm_paper_values.py   4/14   (lib-free: Harvey-factor helper x8, scipy t-vs-normal x2, 2 skipped placeholders)
test_pt_paper_values.py   7/16
test_sn_critical_values.py 10/23
```
The self-normalized critical-value "match the paper" tests assert a dictionary defined in the test file against literals:
```python
# test_sn_critical_values.py:44-47, 61-67
SHAO_LOBATO_CRITICAL_VALUES = { ("two-sided", 0.01): 3.24, ("two-sided", 0.05): 2.22, ...
    def test_two_sided_alpha_01(self) -> None:
        expected = 3.24
        assert SHAO_LOBATO_CRITICAL_VALUES[("two-sided", 0.01)] == expected
```
The test's PT variance helper and the library use the same `/ n` term:
```
tests/known_answer/test_pt_paper_values.py:75   term3 = 4 * p_y * p_x * (1 - p_y) * (1 - p_x) / n
src/temporalcv/statistical_tests.py:1723        term3 = 4 * p_y_pos * p_x_pos * (1 - p_y_pos) * (1 - p_x_pos) / n_effective
```

**Observation**:
- The SN constants in the test equal the library's `_SN_CRITICAL_VALUES` (`statistical_tests.py:517-521`). No test checks them against simulation or against a cited table entry for the statistic the code actually computes.
- The PT tests check the test's own helper, which is a line-for-line copy of the library formula.
- Auditor A's scratch outputs say both are wrong in the library. I read these outputs but did not verify them; the call is A's.
  - `A/pt_check.out`: temporalcv's PT test has size 0.010 against 0.052 for the PT-1992 formula at n = 50–500.
  - `A/sim_sn.out`: the self-normalized DM test rejects 0.000 under the null at 5%.

**Reasoning**:
- This is the same pattern as the `gate_name` viz bug fixed in 2.2.1: the test fixture copies the implementation, so the test can only confirm the implementation agrees with itself.
- If A's results hold, both "known-answer" suites encode the very errors they were meant to catch.

**Options**:
- **A — Anchor each test to something outside the code.**
  - SN: a seeded simulation of the limiting distribution inside the test, or a published table value cited by page, compared with the library's constants.
  - PT: `pt_test` compared with an independent implementation on identical data (A used rugarch and statsmodels formulas).
  - Harvey: compare `dm_test`'s statistic ratio (already done in `TestDMTestHarveyIntegration`); delete the helper-only tests.
- **B — Rename the helper-only tests "formula sanity" and stop calling them known-answer.**
- **C — Status quo.**

**Recommendation**: A for SN and PT, in the same PRs that settle A's findings. B for the Harvey-helper and scipy-only tests.

---

### TEST-05: Golden fixture claims R provenance but holds hand-set ranges; a wrong sign hides

**Axis:** Big-picture coherence
**File(s):**
- `tests/fixtures/golden_reference.json:1-…`
- `tests/test_golden_reference.py:1-7`, `:39-150`

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** I ran the fixture's own inputs through both implementations (`C2/golden/`):
```
case_001 h=1: PY stat=+0.5892 p=0.5603 | R stat=+0.5892 p=0.5603 | fixture expects sign "negative", p in [0.05,1.0]
case_002 h=1: PY stat=-13.3841 p=6.1e-14 | R -13.3841 p=6.1e-14 | expects p in [0,0.05]
case_003 h=3: PY stat=-5.0420 p=2.26e-05 | R -4.5687 p=8.40e-05 | expects p in [0,0.1]
```

**Observation**:
- The fixture says "Values computed in R using dm.test from forecast package" (`golden_reference.json:3`), and the module docstring repeats this (`test_golden_reference.py:4-6`).
- The "expected" blocks contain only a sign and a p-value range. The sign is never asserted.
- Case 1's expected sign is wrong for both R and Python.
- At h = 3, temporalcv's statistic is about 10% larger in magnitude than R's on identical data, and both sit inside the range.
- The wild-bootstrap "estimate 1.86" is the mean of the fixture's inputs.

**Reasoning**:
- The fixture is neither an independent reference nor a regression snapshot. It cannot detect a change to DM numerics, such as the h−1 bandwidth (see TEST-06's mutation result).
- The h = 3 gap is a real discrepancy for auditor A to explain: forecast's variance estimator vs temporalcv's.

**Recommendation**: Regenerate the expected values with full-precision R on these inputs and assert `rtol`. Snapshot the seeded wild-bootstrap outputs and label them as snapshots. Fold this into TEST-01's R run.

---

### TEST-06: Monte Carlo: N too small, bands too wide, i.i.d. DGPs, README claims mismatch

**Axis:** Domain methodology
**File(s):**
- `tests/monte_carlo/test_dm_coverage.py:27-78`, `:179-213`
- `tests/monte_carlo/test_conformal_coverage.py:59-239`
- `tests/monte_carlo/test_wild_bootstrap_coverage.py:27-164`
- `README.md:195-196`
- `docs/validation_evidence.md:52-82`, `:223`

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** Exact binomial pass probabilities and realized rates on the tests' own seeds (`C2/scripts/mc_power.py`):
```
DM size band [0.02,0.10], N=500 (MC SE at 5% = 0.0097):
  true size 0.05 -> P(pass)=1.000 ; 0.08 -> 0.955 ; 0.09 -> 0.807 ; 0.10 -> 0.538 ; 0.12 -> 0.093
HAC h=3 band <=> size in [0.01,0.15], N=300: true 0.12 -> 0.951 ; 0.14 -> 0.724
Wild bootstrap 5-fold band [0.01,0.15], N=500: true 0.14 -> 0.763
Realized: DM size 0.048 ; DM h=3 MA(2) size 0.070 ; wild 5-fold size 0.010
Mutant |DM stat| x 1.15 -> size 0.080 -> PASSES the DM band
```
I also ran a mutation of `dm_test`'s bandwidth from `h−1` to `0` (`statistical_tests.py:882`, scratch `C2/mut_dm/`) over the full suite: `1 failed, 2699 passed`. The only test that caught it was `test_dm_type_i_with_autocorrelated_errors`.

**Observation**:
1. **The bands cannot see a doubled size.** A test with true size 9% passes the DM band 81% of the time. The h = 3 band accepts a size of 15%, three times nominal.
2. **Two tests are one test.**
   - `test_dm_null_fail_to_reject_rate` and `test_dm_type_i_error_control` use identical seeds and data.
   - Their bands ([0.90, 0.98] fail-to-reject vs [0.02, 0.10] reject) are complements, so they are the same assertion.
3. **The DGPs are mostly i.i.d.**
   - DM: two independent i.i.d. N(0,1) error series (`:40-41`), plus one MA(2) case at h = 3.
   - Conformal: i.i.d. linear regression; only `SplitConformalPredictor` is tested. ACI and Bellman have no Monte Carlo test.
   - Wild bootstrap: i.i.d. normal fold statistics.
   - Nothing simulates AR, heteroskedastic or heavy-tailed loss differentials. Nothing measures the false-positive rate of `gate_signal_verification`.
4. **The documentation does not match the code.**

   | Claim | Where | What the code does |
   |---|---|---|
   | DM Type I "5% ± 2%" | `README.md:195` | band 2–10% (`test_dm_coverage.py:78`) |
   | DM Type I "3–7%" | `validation_evidence.md:57` | band 2–10% |
   | h = 3 test uses "500" simulations | `validation_evidence.md:58` | N = 300 (`:186`) |
   | Conformal 95% band "93–99%" | `validation_evidence.md` | 0.90 (`test_conformal_coverage.py:104`) |
   | Conformal coverage "Synthetic AR(1)" | `README.md:196` | i.i.d. linear data |
   | Monte Carlo tests take "~10 min" | `validation_evidence.md:223` | the whole slow/MC tier ran in 18 s locally (`24 passed, 3 skipped`) |

5. **Positive:** the DM bandwidth mutation was caught, but only by the h = 3 Monte Carlo test. This class of test is worth keeping.

**Reasoning**:
- The bands were sized as if simulation were expensive. It is not.
- With N ≈ 2,000, the MC SE at 5% is 0.0049. A band of 5% ± 1.5% would then detect size 9% with probability about 1.
- Because seeds are fixed, each test is a single deterministic draw. A tight band therefore does not make the test flaky.

**Options**:
- **A — Rebuild the Monte Carlo tier.**
  - N ≥ 2,000.
  - Bands of nominal ± 3–4 MC SE, or an exact binomial test with a Bonferroni correction across the tier.
  - Add AR(1)-error and h > 1 DGPs.
  - Add an ACI test of the long-run-coverage bound. Gibbs & Candès (2021, arXiv:2106.00170) prove in Proposition 4.1, for the update αt+1 = αt + γ(α − errt) (their eq. 2), that |T⁻¹Σ errt − α| ≤ (max{α1, 1−α1} + γ)/(γT) with probability one, whatever the data. I checked this in the PDF.
  - Merge the duplicate DM tests.
  - Fix the README and `validation_evidence.md`.
  - Cost: about 2–3 minutes of CI.
- **B — Only increase N and tighten the bands.**
- **C — Status quo.**

**Recommendation**: A. Budget the tier explicitly, for example `-m monte_carlo` under 3 minutes.

---

### TEST-07: Ranked weak-assertion sites: 156 weak-only tests; lag test passed a broken AIC twice

**Axis:** Code quality
**File(s):** listed per item below.
**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
- **AST scan** (`C2/scripts/weak_asserts.py`, output in `C2/weak_asserts.txt`):
  - 2,180 test functions.
  - 156 whose every `assert` is weak: `is not None`, `isinstance`, `hasattr`, `len>0`, `isfinite`, or `0<=x<=1`.
  - 26 with no assertion at all. Several are legitimate "does not raise" contract checks.
- **The v2.3.0 tests against PyPI 2.3.0 with statsmodels 0.15** (`C2/oldtests/`):
  - `3 failed, 47 passed`.
  - `test_ar2_detection` passed while `select_lag_aic` returned lag 1 with every criterion `inf`.
  - The three failures were `test_bic_values_in_result` (all finite) and two tests that themselves passed the removed `old_names` keyword.

**Observation (ranked by consequence)**:
1. **Conformal quantile** (TEST-02).
2. **Nested-CV gap** (TEST-03).
3. **Lag selection AR(2).**
   - `test_ar2_detection` asserts only `optimal_lag >= 1` (`tests/test_lag_selection.py:148-154`). It stayed green under the statsmodels-0.15 total failure.
   - The comment at `:141-143` already admits that a `>= 1` assertion let #49 through.
   - PR #54 added exact-recovery tests (`:551-571`), but the weak range tests remain.
4. **ACI has no metamorphic test.**
   - `test_adaptive_conformal_achieves_coverage` accepts ≥ 0.60 for a 90% target (`tests/test_integration.py:185`).
   - Nothing checks invariance to rescaling y. My scale demo (`C2/scripts/aci_scale.py`) gives long-run coverage 0.899 / 0.838 / 0.586 at scales 0.01 / 1 / 100, with target 0.90.
   - A one-line scale-invariance property test would have caught #55 (open; the ACI learning rate is in units of y).
5. **Stationarity property tests.** `test_stationary_series_usually_detected` and `test_nonstationary_series_detected` assert only `result.conclusion is not None` (`tests/property/test_stationarity_invariants.py:183-201`).
6. **Loss-function plumbing.** `compare_multiple_models` is tested with `best_model is not None` only (`tests/test_statistical_tests.py:814-830`).
7. **HAC automatic bandwidth.** The docstring says it "should scale with sample size", but the test asserts only `isfinite` (`tests/cross_validation/test_hac_vs_statsmodels.py:153-165`). This is the bandwidth that issue #59 concerns.
8. **Tautologies.**
   - `status in (PASS, WARN, HALT, SKIP)` lists every `GateStatus` member (`tests/test_gates_residual.py:278`; enum at `gates.py:90-96`).
   - `assert True` (`test_dm_vs_r_forecast.py:467`).
   - The Webb-vs-Rademacher docstring promises "Webb wider", but the test asserts only that widths are > 0 (`tests/monte_carlo/test_wild_bootstrap_coverage.py:127-164`).
   - `test_different_seeds_different_results` asserts non-None (`tests/reproducibility/test_seed_determinism.py:64-80`).
   - Six "status in (PASS, WARN, HALT)" sites, e.g. `tests/test_cv.py:579` and `tests/validation/test_shuffled_target.py:286`.
9. **Viz tests still use parallel mock types.**
   - `MockGateStatus`, `MockGateResult` and `MockGateReport` live in `tests/viz/test_gate_display.py:22-47`. Their fields now match the real classes, but no viz unit test builds a real `GateResult`.
   - The real contract is enforced only by the docstring examples in `viz/gates.py:11-20,75-84`, run by the CI doctest step. This is the pattern behind the 2.2.1 `gate_name` bug.

**Reasoning**: Items 1–4 are cases where a real defect, or a mutant standing in for one, passed the suite. Items 5–9 are cheap to tighten.

**Options**:
- **A — Fix the top items and add a release-time mutation-testing pass** (mutmut or cosmic-ray) over `cv.py`, `conformal.py`, `statistical_tests.py` and `lag_selection.py`.
- **B — Fix only items 1–4.**
- **C — Status quo.**

**Recommendation**: A. The mutation pass is what found items 2 and 3 here.

---

### TEST-08: "6-layer" map is partly fictional; adversarial/ empty; 2 of 5 anti-patterns

**Axis:** Big-picture coherence
**File(s):**
- `docs/testing_strategy.md:44-53`, `:105-176`, `:220-238`, `:289-306`, `:496-504`
- `~/Claude/lever_of_archimedes/patterns/testing.md:13-55`
- `tests/adversarial/__init__.py`

**Severity:** minor-observation
**Confidence:** high
**Evidence:** Collection counts from `pytest --collect-only` per directory (dev313):

| Claimed layer (testing_strategy.md) | Where it really is | Tests |
|---|---|---|
| L1 Unit | `tests/test_*.py` (48 files) | 2,166 |
| L2 Integration | `tests/integration/` + `tests/test_integration.py` | 29 + root |
| L3 Anti-pattern | `tests/anti_patterns/` (2 files) | 19 |
| L4 Property | `tests/property/` (hypothesis) + `tests/validation/` | 80 + 50 |
| L5 Benchmarks | `benchmarks/` (not in CI); `tests/benchmarks/` (pytest-benchmark, `--ignore`d by `ci.yml:36`) | 42 |
| L6 E2E | `tests/integration/test_e2e_benchmark.py` (10 skip without extras) | 22 |
| (unlisted) | `known_answer/`, `monte_carlo/`, `cross_validation/`, `reproducibility/`, `viz/` | 69, 16, 31, 130, 118 |
| (unlisted) | `tests/adversarial/` — only `__init__.py` since `f8d63cb` (2025-12-23) | 0 |

**Observation**:
1. **L3 is partly missing.** The doc lists five anti-pattern categories and the files `test_threshold_leakage.py` and `test_feature_selection.py` (`:128-133`, `:230-233`). Neither file exists. Only lag/strong-signal and boundary violations are covered.
2. **L4 overclaims.** It promises "Statistical test p-values are uniform under H0" (`:144`). No test checks p-value uniformity; nothing calls `kstest` on p-values.
3. **The CI section is wrong.** It claims macOS, Python 3.9–3.12 and a minimum-versions matrix (`:294-297`). None of these exist (see 07 CI-04).
4. **The "Planned (v1.1+)" list is stale.** It includes hypothesis tests and notebook CI (`:498-504`), which are already done.
5. **The hub uses different layers.** The hub's six layers (type safety, input validation, unit, integration, E2E, property) are not the repo's six. The repo's "adapted from" note hides that two layers were swapped out; type safety lives in CI's mypy step.
6. **The reproducibility count is inflated.** Most of its 130 tests are seed-parametrized runs of deterministic code: `SplitConformalPredictor` and the CV splitters ignore the seed (`test_seed_determinism.py:219-300`).

**Recommendation**: Rewrite `testing_strategy.md` to the real map (the table above) and state the actual CI matrix. Either populate `tests/adversarial/` or delete it. Fold `reproducibility/` seed parametrization down to the randomized code paths.

---

### TEST-09: Config hygiene: DeprecationWarning filter, unheeded statsmodels FutureWarning

**Axis:** Code quality
**File(s):**
- `pyproject.toml:116-121`
- `tests/conftest.py:24-29`
- `src/temporalcv/cv_financial.py:317-328`
- `tests/test_cv_financial.py:143-158`
- `src/temporalcv/stationarity.py:38`

**Severity:** minor-observation
**Confidence:** high
**Evidence:**
```
scratch test calling PurgedKFold(shuffle=True) without pytest.warns, under the repo's pyproject:
  -> "1 passed"                       (deprecation invisible)
  same with -W default::DeprecationWarning -> "DeprecationWarning: PurgedKFold(shuffle=True) is deprecated ..."
full non-slow suite, -W error::DeprecationWarning:  3.13: 2676 passed ; 3.14: 2661 passed, 20 skipped
full non-slow suite, -W error::FutureWarning (3.13): 64 failed — all
  "FutureWarning: adfuller currently returns a plain tuple ... In release 0.16 or after July 2027, whichever is later,
   the default behavior will switch to always returning an ADFullerResult."
```

**Observation**:
1. **The DeprecationWarning filter hides nothing today, but will hide the next one.**
   - `filterwarnings = ["ignore::DeprecationWarning"]` currently hides nothing from temporalcv. The one package deprecation (#39) is asserted with `pytest.warns`, which overrides the filter.
   - The filter will silently swallow the next numpy, scipy or sklearn deprecation. On the floor environment it already hides `distutils` DeprecationWarnings.
2. **A statsmodels breaking change is announced and unhandled.**
   - Statsmodels 0.15 has announced that `adfuller`'s return type will change, and 64 tests emit the warning.
   - This is the same class of break as #54. Passing the new keyword would itself break older statsmodels (I did not check which versions accept it).
3. **The slow tier is cheap.** `slow` and `monte_carlo` are registered but never deselected. The tier costs about 18 s, so running it in every CI job is fine (accepted).
4. **Smaller configuration points.**
   - `addopts` forces `-v --cov` on every local run.
   - `testpaths` includes `tests/benchmarks`, which CI excludes.
   - The coverage floor exists only as a CI flag (`ci.yml:36`), not in `[tool.coverage.report]`.
5. **Hypothesis is unpinned.**
   - Per-test `max_examples` ranges from 30 to 150, with the default 200 ms deadline (one `deadline=None`).
   - There are no profiles, no `derandomize`, and no persisted example database in CI.
   - CI therefore explores new examples on every run. That is good for discovery, but a failure may not reproduce.

**Recommendation**:
- Change the filter to `error::DeprecationWarning:temporalcv.*` plus explicit third-party ignores.
- Add a CI step that runs with `-W error::FutureWarning` against the newest dependencies. It can be non-blocking at first.
- Open an issue for the `adfuller` result change before statsmodels 0.16.
- Add a hypothesis `ci` profile, with `print_blob=True` so failures are reproducible.

---

### TEST-10: Declared dependency floor fails; Python 3.14 and 3.15 pass the suite

> **Note, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E10).** Confirmed in eight Python 3.10 venvs that differ only in numpy. At 1.21.2 and 1.21.6, 32 of the 78 conformal tests fail with this `TypeError`; at 1.22.0 all 78 pass. Three additions: scipy 1.7.x declares `numpy<1.23`, so a floor job at numpy ≥ 1.23 also needs scipy ≥ 1.8; `hypothesis>=6.0` lacks `DrawFn` (3 errors); and `tests/benchmarks` needs pytest-benchmark, which is not declared for tests. `statsmodels>=0.14` itself was not tested (`evidence/tooling/e10_*`).

**Axis:** Correctness (install surface)
**File(s):**
- `pyproject.toml:34-40`
- `src/temporalcv/conformal.py:322`, `:481`, `:755`
- `src/temporalcv/lag_selection.py:37`

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** The subset was `tests/test_cv.py tests/test_cv_financial.py tests/test_gates.py tests/test_statistical_tests.py tests/test_hac.py tests/test_conformal.py tests/test_lag_selection.py`, run with `-q -p no:cacheprovider -o addopts=""`.

| Environment | Subset | Wider run |
|---|---|---|
| `low310` (numpy 1.21.2, scipy 1.7.2, sklearn 1.0.2, statsmodels 0.13.1, mpl 3.5.0, pandas 2.0.3) | 3 collection errors: `ImportError: cannot import name 'Int64Index' from 'pandas'` (statsmodels/compat/pandas.py:65, reached from `temporalcv/__init__.py:189` → `lag_selection.py:37`); `import temporalcv` fails | — |
| Same floor with pandas 1.5.3 (`C2/venv_low310_pd1`) | 28 failed, 577 passed: `TypeError: _quantile_dispatcher() got an unexpected keyword argument 'method'` | root tests: 33 failed / 2,115 passed / 13 skipped (32 × that TypeError; 1 × `test_constant_series_adf` "DID NOT RAISE") |
| `py314` (3.14.4, numpy 2.5.5, statsmodels 0.15.0, pandas 3.1.2) | 605 passed (5.9 s) | non-slow `tests/`: 2,661 passed, 20 skipped |
| 3.15.2 (scratch venv; all dependency wheels exist) | 605 passed | non-slow `tests/`: 2,661 passed, 20 skipped |

**Observation**:
- **numpy floor.** `np.quantile(..., method=)` exists only from numpy 1.22. On numpy 1.21 every conformal predictor raises `TypeError`, even though the declared floor is `numpy>=1.21`.
- **statsmodels floor.**
  - `statsmodels>=0.13` admits 0.13.x, which cannot import with pandas ≥ 2. Nothing caps pandas, which statsmodels pulls in transitively.
  - `statsmodels==0.13.0` has no cp310 wheel at all (PyPI file list).
- **New Python.** 3.14 and 3.15 are clean.

**Reasoning**: No CI job tests the floor (07 CI-04), so the floor numbers are aspirational. The 2.2.1 CHANGELOG even says "the package supports `numpy>=1.21`" (`CHANGELOG.md:43-44`) while shipping code that needs 1.22.

**Recommendation**:
- In 2.3.1, which is metadata only, raise the floors to `numpy>=1.22` and `statsmodels>=0.14` (0.14 is the first statsmodels release that works with pandas 2).
- Add a `--resolution lowest-direct` CI job (07 CI-04/CI-05) so the floors stay true.

---

## Open questions
1. **h = 3 numerics.** Does temporalcv's h = 3 DM statistic differ from R's (−5.04 vs −4.57 on the golden inputs) because of the variance estimator (Bartlett vs forecast's `acf`)? Or because of the n−j vs n divisor? This is for auditor A. The answer decides what tolerance a same-data R test should use.
2. **Authorship of the R CSV.** Was `dm_reference.csv` ever produced by R? The single commit `dcf5840` gives no trace. The owner may know whether it was hand-entered or LLM-written.
3. **Deprecation policy.** Should the DeprecationWarning filter become `error` for temporalcv-originated warnings only? That depends on whether the owner wants the suite to act as a downstream deprecation canary.

## What I didn't look at
- **Full suite.** I did not run the full suite on 3.13 with coverage; the main thread owns it. My 3.13 runs were non-slow subsets and mutants.
- **Statistics.** I did not independently verify A's PT and SN simulations. I cite their scratch outputs, and the claims are A's.
- **Platforms.** I did not run anything on macOS or Windows.
- **Pre-#54 CI logs.** The `930c86a` CI logs had expired (`HTTP 410`), so I could not see which tests turned main red. I relied on the PR #54 description and my own replay of the v2.3.0 tests.
- **Coverage scope.** I did not read every test in `tests/test_*.py`. The weak-assertion ranking comes from the AST scan plus targeted reading.
- **Detector limits.** The AST scan does not detect weak `pytest.approx` tolerances or `assert x > 0` on scalars. Some weak sites are therefore missed, and some flagged ones are legitimate.
- **Unrun tests.**
  - `tests/benchmarks/` (pytest-benchmark).
  - Notebooks and examples.
  - The `[compare]`, `[changepoint]` and benchmark-loader paths that skip without extras.
- **Mutation coverage.** I ran three mutants only (nested CV gap, DM bandwidth, plus the conformal bug), not a systematic mutation campaign.
