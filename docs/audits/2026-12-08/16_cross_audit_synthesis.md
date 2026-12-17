# 16 · Cross-audit synthesis: three audits, one register

> **Commit audited:** `55b87d9`. **Written:** 2026-12-08, by Claude (main thread), after all three audits were complete.
> **Audits compared:**
> - **C** (Claude): this folder, `00_index.md` and the underscore files `NN_name.md`.
> - **X** (Codex): this folder, the hyphen files `NN-name.md` and `README.md`.
> - **G** (Gemini): kept outside the repository. Cited as G01–G10 (its ten files) and "G probes" (its scripts and CSV outputs).
>
> **Evidence:** every verdict points to a script in [evidence/](evidence/README.md), a page of a primary source, a URL with its access date, or an owner answer.

## Summary

Three independent audits of `55b87d9` agree on most defects and disagree on facts, remedies, severities and placements. This file settles each disagreement by the kind of evidence that can decide it: 25 by running code, 15 by experiment, 7 by primary sources, 5 by web facts, and the rest by the owner. The merged roadmap that follows from it is [14](14_roadmap.md).

- **Settled by running code (S1–S25).** Most items have a clear answer. In S4 all three audits describe floating-point noise. S25 confirms the owner's concern: `TimeSeriesCrossValidator(expanding=False)` has never slid, in either repository.
- **Settled by experiment (E1–E15), with fixed seeds and stated standard errors:**
  - DM at h > 1 needs R's rectangular window (E1).
  - GW at h > 1 needs `h`, origin-dated instruments and a rectangular HAC (E3).
  - Encompassing needs MHLN (E4).
  - SPA and RC are delegated to arch, which a prototype written from Hansen matches (E5).
  - The shuffled-target gate is conservative, not oversized (E6).
  - `gate_theoretical_bounds` HALTs even the Gaussian oracle at small n (E7).
  - MC-SS rewards inflated forecasts (E8).
  - numpy 1.21 breaks the conformal predictors (E10).
  - Two of the six splitters return fewer or shorter folds than requested, without a warning (S25, E15).
- **Settled by primary sources (P1–P7) and the web (W1–W5).** The most consequential new fact is W4: Read the Docs has served the 1.0.0 docs of a yanked release since 2026-04-29, because every later build failed. No audit noticed.
- **Settled by the owner (Q1–Q7).** temporalcv is research software. It delegates where arch or statsmodels is correct. Every public method must reproduce a published number or an independent implementation (the replication rule, Q4). 2.3.1 ships now; 2.3.2 carries the small numeric fixes. Ten defaults (D1–D10) were taken where the owner did not object.
- **Adopted from the other two audits:** 34 findings that Claude's audit did not make, or made only from reading the code, each re-run independently: 29 reproduced, 5 in part (§6).
- **Not adopted:** 35 claims of the Gemini audit and 5 of the Codex audit, each with the evidence against it (§7).
- **One severity scale** (§8). Severity is what a defect does; placement weighs it by exposure, that is, by whether a known consumer calls the function.
- **Corrections to Claude's audit:** 25 conclusions changed, 7 findings raised to blocker, 8 confirmed with new evidence. Each has a dated note under the finding (§10).
- **What nobody examined** is listed in §9: power at h > 1, float32 input, the published replication tables, and the floors on Python 3.11 and 3.12.

## How to read this file

A disagreement between the audits is one of four kinds. Each kind has its own remedy, and this file applies it:

1. **A fact the code or the data decides.** Run it (§1).
2. **A design choice with measurable consequences.** Run the experiment, then choose (§2).
3. **A fact a paper, a vendor page or the web decides.** Read the source and cite the page (§3, §4).
4. **A preference, or a fact only the owner holds.** Ask the owner (§5).

**IDs:**
- S: settled by running code or data.
- E: experiment.
- P: primary source.
- W: web fact.
- R1: the replication map.
- Q: a question put to the owner.
- D: a default taken where the owner did not object.

**Citations:** `C04:818` means line 818 of Claude's `04_…md`. `X03` is Codex's `03-…md`, and `G04` is Gemini's `04-…md`.

**Evidence paths:** paths such as `evidence/resolve/r3_sn_critical_values.py` are relative to this folder. Each script has an `.out` file beside it with the output quoted here. [evidence/README.md](evidence/README.md) gives the environment and the command that reruns each script.

## 1. Settled by running the code or the data

| # | Topic | Positions | Evidence | Verdict |
|---|---|---|---|---|
| S1 | `compare_multiple_models` | C04:818: "valid if conservative". G04 §2.6: family-wise error 9.8% | The code orders each pair by sample loss and then tests one-sided (`statistical_tests.py:1990-2003`). Family-wise error under the null: 0.113 ± 0.007 with two models, 0.075 with three, 0.072 with five (2,000 reps). Two-sided tests with Holm: 0.050, 0.036, 0.036 (`evidence/resolve/r7_compare_multiple.py`) | **G is right.** Fix: two-sided tests with Holm |
| S2 | What statsmodels ships | G06: 0.16 has shipped; statsmodels has no PT test. C11, X09: 0.15 has both DM and PT | PyPI's latest statsmodels is 0.15.0, and there is no 0.16 release. `diebold_mariano_test` is at `statsmodels/tsa/stattools/_stattools.py:2756`, `pesaran_timmermann` at `statsmodels/stats/diagnostic.py:368` (`evidence/resolve/r8_library_facts.py`) | **C and X are right.** Both functions become parity oracles |
| S3 | Sphinx warnings | G01: 22 `myst.xref_missing`; CI fails. C01: `-W` passes | A rebuild with warning suppression turned off (Sphinx 9.2.0, myst-parser 5.2.0) gives 0 `xref_missing`, 8 `toc.not_included` and 3 `docutils` warnings (`evidence/resolve/sphinx_nosuppress.log`) | **Not reproduced locally.** The Read the Docs side is W4 |
| S4 | Issue #52, constant series | C04 STAT-18: finite garbage, lag 5. X02 ENG-01: all −inf, lag 1. G04: −inf at lag 4 | `zeros(100)`: −inf at every lag, lag 1. `ones(100)` and `full(100, 5.0)`: a mix of finite and −inf, lag 3. Constant plus 1e-12 noise: finite, lag 3 (`evidence/resolve/r1_lag52_cw_shape.py`) | **All three describe floating-point noise.** Fix: reject near-zero variance first, then guard non-finite criteria |
| S5 | CW with absolute loss | The same fix in all three. Severity: C minor, X High, G P1 | With absolute loss the statistic is −11.84, −12.87 and −3.21 at scales 1, 100 and 0.01. With squared loss it is −8.667 at all three (`r1_lag52_cw_shape.py`) | **The statistic depends on the units of y.** Severity raised to blocker (§8). Codex's sign-reversal case is E9b X1 |
| S6 | Metric input shape | C03 CODE-05: fix-recommended. X02 ENG-13: High | `compute_mae([[0], [2]], [0, 2])` returns 1.0, where the true value is 0; MSE gives 2.0 (`r1_lag52_cw_shape.py`) | **A silently wrong number.** Severity raised to blocker |
| S7 | M4 forecast origins | X04 BENCH-01 only | 4,519 of 4,773 sampled series (94.7%) are scored before the official origin. All six prefix MAEs (704.53, 455.62, 537.45, 249.06, 109.57, 1,220.74) equal the archived Naive rows in `benchmarks/results/run_c700bfd9/results.md:27,43,61,73,88,108` (`evidence/resolve/r4_m4_origins.py`, run on the cached official M4 CSVs) | **Reproduced.** The published M4 table is not a competition-protocol result |
| S8 | Self-normalized critical values | C04: 5.32 / 6.74 / 9.99, one-sided 3.83 / 5.29 / 8.59. C12: 5.25 / 6.74 / 9.80. G04: 5.297 / 6.725 / 9.969, one-sided 3.853 / 5.329 / 8.638 | Simulation (n = 2,000, 400,000 draws): two-sided 5.316 / 6.728 / 9.997 at 10 / 5 / 1%, one-sided 3.876 / 5.331 / 8.572. Lobato's squared values 28.31 / 45.40 / 99.76 give 5.321 / 6.738 / 9.988 (`evidence/resolve/r3_sn_critical_values.py`; the table's page is P7) | **Use Lobato's table for two-sided values and the recorded simulation for one-sided values.** C12 is wrong; C04's and G's one-sided values are slightly off |
| S9 | Split conformal at n = 50 | X03: 98.04%. G04: 98.65% and 96.50% | Exact: the code picks rank 50 (50/51 = 98.04%), where the correct rank is 49 (49/51 = 96.08%) (`r3_sn_critical_values.py`, last line) | **No contradiction:** an exact value against simulated ones |
| S10 | mypy `python_version` | C01: delete it. G03: set "3.12". X02: CI passes the runner's version | `.github/workflows/ci.yml:48` passes `--python-version ${{ matrix.python-version }}`. numpy 2.5.5 declares `Requires-Python >=3.12`. So the `python_version = "3.10"` pin (`pyproject.toml:124`) breaks only bare local runs | **Delete the pin.** "3.12" would hide 3.10 and 3.11 incompatibilities |
| S11 | mypy strict state | C03: 2 errors. C00: clean. G01: passes | With arch 9.0 installed: 1 error, `metrics/volatility_weighted.py:228` (`vol="Garch"` is not in arch's `Literal`). The same mypy 1.20.2 against an environment without arch: clean (command in evidence/README) | **All true.** It depends on whether arch is installed. Fix the literal (`"garch"`) |
| S12 | Checkpoint path traversal | G02: traversal possible. C03 CODE-21: accepted-as-design | The runner replaces `/` and spaces only (`compare/runner.py:378`). `../../etc/x` becomes `.._.._etc_x`. A name with backslashes keeps them, and on Windows its parent is `..\..\windows` (`evidence/resolve/r8_library_facts.py`) | **No traversal on POSIX; a minor Windows item.** Replace every non-`[a-z0-9_-]` character |
| S13 | Two HAC implementations | All three want one. They differ on when | `compute_hac_variance` divides autocovariances by n−j; `hac.py` divides by n. The variances differ by 1.1% (n = 30, b = 1), 1.4% (n = 100, b = 8) and 0.1% (n = 500, b = 8) (`evidence/resolve/r5_hac_parity.py`) | **Unifying them changes DM statistics slightly**, so it belongs in a release that changes numbers. The 1/n form is positive semi-definite and matches R |
| S14 | The label of `4(T/100)^(2/9)` | C04 STAT-22: NW94's pilot lag. G07: NW94's rule | arch documents the rule with kernel-specific rates (`arch/covariance/kernel.py:808-811`). statsmodels uses it as the lag count, citing the xtscc paper (`statsmodels/stats/sandwich_covariance.py:73`) | **"Andrews (1991)" is wrong in any case.** The paper's own wording is P1 |
| S15 | `TimeSeriesCrossValidator(expanding=False)` | G02 C-01: blocker; deprecate the class in 3.0. C05 CVG-05: fix-recommended, in 2.4.0 | double_ml_time_series uses the class name 31 times in 9 files of code, tests and examples (66aef23). Its `cv_factory.py:62-63` exposes `expanding=False` as `"sliding"`, and `chapters/chapter_05.tex:161` documents it | **Fix it early; do not deprecate the class in 2.x.** Detail in S25 |
| S16 | ACI algorithm (#55) | C04 STAT-12: scaled quantile tracking. C12 LIT-02 and G04: α-space ACI | Table below (`evidence/resolve/r2_aci_variants.py`) | **Both candidates are unit-free**, so the choice is a trade-off. The owner chose α-space ACI (Q5) |
| S17 | `pp_test` | G09: rewrite PP in-house (about 20 lines). C04 STAT-20: delegate | G's own probe (`G probes/gates_cv_summary.csv`, 500 reps, IMA(1,1)): at θ = −0.5 the size is 61.2% for the current DF(0), 39.6% for a correct PP Z_t and 8.2% for ADF-AIC. At θ = −0.8 it is 99.8%, 98.0% and 25.4% | **Do not hand-write PP.** A correct PP test is itself badly oversized here. Disposition: an arch wrapper (Q2, Q4) |
| S18 | The second push URL | G01: remove it. C02: a deliberate mirror | The hub's dual-remote pattern marks the mirror as superseded and abandoned on 2026-06-13 | **G is right.** Removing it is an owner action (D9) |
| S19 | eval-toolkit | G05: inherited the embargo and empty-train bugs. X06: only reuses the test design | `eval_toolkit/splits.py:667`: `n_embargo = int(embargo_pct * n_samples)`, the floor that temporalcv #38 fixed. No empty-train guard was found | **G and C are right.** Port the fix (§6 of 14) |
| S20 | `gemini-audit-report.md` | G01: a duplicate; `git rm` it. C07: move it | The root file is a 2026-01-09 README audit; `docs/audits/gemini-audit-report.md` is the 2026-01-05 rc1 methodology audit. `docs/audits/README.md:12` links to `../../../gemini_audit_report.md`, which does not exist | **C is right:** two different documents and one broken link |
| S21 | numpy floor | G03: keep `>=1.21`. C06, X02: 1.21 breaks conformal | E10: at numpy 1.21.2 and 1.21.6, 32 of 78 conformal tests fail with `TypeError`; at 1.22.0 all 78 pass (`evidence/tooling/e10_run_tests.out`) | **C and X are right.** `numpy>=1.22` in 2.3.1 |
| S22 | PR #6 (mypy `<3.0`) | G01: close it. C07: recreate or replace it | `gh pr view 6`: OPEN and CONFLICTING (last update 2026-12-08 16:45 UTC) | **Remove the pin (S10), open a maintainer PR for mypy 2.x, then close #6** |
| S23 | Who uses what | None of the audits mapped it | double_ml_time_series imports `TimeSeriesCrossValidator`, `BlockedTimeSeriesCV`, `PurgedWalkForward`, `PurgedKFold`, `newey_west_se`, `optimal_bandwidth`, `finite_se`, `coverage_in_unit`, `ci_ordered` and `psd`. A private teaching lab imports `WalkForwardCV`, `PurgedWalkForward`, `estimate_purge_gap` and `gate_suspicious_improvement`. eval-toolkit copies code but imports nothing. The only other local files that import a statistical test or a conformal class are a cached clone of temporalcv's own source | **No local consumer calls any statistical test, conformal class, bagging, metric or benchmark code.** Exposure sets placement (§8) |
| S24 | JOSS rules in 2026 | G09's readiness rubric predates them | W3: between 2025-12-07 and 2026-06-24, JOSS's guidelines added an AI usage disclosure, a build-vs-contribute justification, a research impact statement, six months of public development, and evidence of research use (`evidence/web/w3_joss_policy.out`) | **G's rubric is out of date.** JOSS stays optional; a submission needs a public study that uses the package |
| S25 | "Sliding" CV in double_ml_time_series | Raised by the owner | Detail below | **Confirmed, and narrower than feared:** no estimator path or stored result in that repository uses it. Issues filed: temporalcv [#62](https://github.com/brandon-behring/temporalcv/issues/62), double_ml_time_series [#119](https://github.com/brandon-behring/double_ml_time_series/issues/119) |

**S25 detail** (`evidence/resolve/r6_sliding.py`, `r6b_sliding_grid.py`):
- **The defect.** `TimeSeriesCrossValidator(n_splits=5, expanding=False)` on 120 rows returns exactly the folds of `expanding=True`. Every training window starts at row 0 and grows: 20, 40, 60, 80 and 100 rows. This holds on `main` and on the PyPI 2.3.0 wheel.
- **The cause.** `cv.py:1117` sets `window_size = min_train_size + fold_idx * test_size`. `train_end` advances by `test_size` per fold, and so does the window, so the training start is the same in every fold.
- **Every configuration.** Over 1,858 valid configurations of `n`, `n_splits`, `gap`, `purge_length`, `test_size` and `min_train_size`, the training start never moved. Where `min_train_size` is set, the start is fixed at a later row but the window still grows: 190..199, 190..219, …, 190..279 at n = 300.
- **No escape.** No argument fixes the training length: `max_train_size`, `train_size` and `window_size` raise `TypeError`.
- **A second defect found with it.** `min_train_size` is not enforced on early folds. Asking for 30 training rows at n = 120 gives a 20-row first fold, in both modes, with no warning. E15 checks the other splitters for the same class of defect.
- **History.** The formula came from double_ml_time_series's own splitter (`cross_fitting.py:232-233` before its commit `382d884`), whose comment promised a "fixed training window size". It was ported faithfully into temporalcv (`2e6ff47`, issue #22). The parity tests in `tests/test_cv_splitters_ported.py` pin it, and `:312` asserts the growing lengths `[10, 30, 50, 70, 90]`. No version of either project ever slid.
- **Who is affected.** In double_ml_time_series (66aef23), only the `"sliding"` branch of `create_time_series_cv` reaches the defect (`dml_ts/dml/cv_factory.py:62-63`). Its one caller is a test that does not assert sliding (`test/dml/test_cv_factory.py:28`). The manuscript defines sliding CV with a fixed size (`chapters/chapter_05.tex:118`) and documents the flag as sliding (`:161`).
- **Not affected:**
  - `TemporalPLRDML` accepts only `time_series_split`, `blocked_cv` and `purged_cv`, and passes `expanding=True` (`temporal_plr_dml.py:81, 385-388`).
  - The production pipeline uses the default (`dml_ts/production/dml_pipeline.py:228`).
  - `RollingWindowDML` slices its own fixed windows.
- **Not checked:** analyses kept outside that repository.

**S16 detail.** 300 shared paths. The noise standard deviation jumps from 1 to 3 at t = 500, and the target coverage is 0.90. Each path is run at three unit scales with the same random numbers.

| Variant | Coverage, last 200 steps (scales ×0.01 / ×1 / ×100) | Steps to recover (scale ×1) | Steps with an unbounded interval |
|---|---|---:|---:|
| Current code (γ = 0.1 in y-units) | 0.900 / 0.892 / 0.467 | 147 (never at ×100) | 0 |
| Scaled quantile tracking (rate 0.1 × trailing max score) | 0.899 at all three | 64 | 0 |
| α-space ACI, γ = 0.005 (the paper's value) | 0.917 at all three | 80 | 0 |
| α-space ACI, γ = 0.05 | 0.901 at all three | 51 | 12,153 of 300,000 (4.1%) |

**Not real disagreements:**
- **Weak-test counts** (C06: 156; G02: 414). The two use different definitions.
- **DML test counts** (C10: 72; X06: 77). These are different suites.
- **Test totals.** Different Python versions and extras.
- **The permutation-null framing.** Both audits measure under-rejection; they differ only in the remedy (E6).
- **Network code.** C03 says the package makes no network calls of its own, and X02 and G02 say the loaders download. The downloads are delegated to upstream loaders, so this is a difference of scope.

## 2. Settled by experiment

Each experiment is a fixed-seed script in `evidence/`. Its verdict is the measured number. The Monte Carlo standard error (s.e.) is given with each size.

### E1: Diebold–Mariano variance at h > 1

- **Positions:**
  - C04 STAT-07: a rectangular (HLN) window with a fallback.
  - G03:122: Bartlett at bandwidth h−1, through `hac.py`.
  - X04:18: notes the difference from R and chooses neither.
- **Today's code:** `dm_test` weights autocovariances by 1 − j/h up to lag h−1 (Bartlett), averages each over n−j products, and applies the Harvey correction with t(n−1) critical values.
- **Method:** two-sided size at 5% for h ∈ {2, 4, 8} and n ∈ {50, 100, 200}, plus n = 1,000. The loss differential follows an MA(h−1) process in three shapes: flat, decaying, and a squared-error differential. 20,000 reps per cell, s.e. 0.0015 (`evidence/multistep/e1_dm_size.py`).
- **Result:**
  - The rectangular window with the Harvey correction is closest to 5% in 26 of 27 cells. Its mean absolute size error is 0.017, against 0.046 for the current code.
  - It is the only candidate that converges: 0.049–0.053 at n = 1,000.
  - Bartlett at h−1 (the current code, and G's routing, which changes only the divisor) gives 0.067–0.144 on the grid and still 0.072–0.108 at n = 1,000.
  - Wider Bartlett windows (2(h−1), or NW94's rule) give 0.058–0.078 at n = 1,000.
  - The rectangular variance is non-positive in at most 1.29% of reps, and never at n ≥ 200.
  - At h = 8 and n = 50, every method over-rejects (at least 0.083).
- **Parity** (`e1_parity.py`, `e1_parity.R`, five fixed datasets in `data/`):
  - R `forecast::dm.test` 9.0.2 uses the rectangular window by default (`varestimator = "acf"`). On a negative variance it warns and reruns at h = 1; it does not fall back to Bartlett, contrary to what C04 implied.
  - The current code differs from R's default by up to 0.135 in the statistic (12.7%) and 0.039 in the p-value (21.8%) at h > 1; at h = 1 the two agree exactly.
  - R's Bartlett option and statsmodels 0.15's `diebold_mariano_test` agree with each other to 1e-15. The current code differs from both by up to 5.7e-3.
- **Verdict: C is right.** Use the rectangular window with the Harvey correction and t(n−1), as R does. On a non-positive variance, raise or warn and report it; do not silently switch estimators. G's Bartlett at h−1 is the estimator the code already has, and it is oversized at every n.
- **Still open:** power was not compared.

### E2: wild cluster bootstrap with few clusters

- **Positions:**
  - C04 STAT-06: correct the Webb points; build the interval either by centring the draws (option a) or as a t interval over clusters (option b); keep the p-value.
  - X03:53-55: build a separate interval for a mean of independent clusters (the Student t).
  - G04:144-145: add the square roots to the Webb points, centre the residuals, and replace the p-value with a restricted wild-t (Cameron, Gelbach and Miller 2008).
- **Source:** Webb (2014), QED working paper 1315, eq. (4), p. 7: v = ±√(3/2), ±1, ±√(1/2), each with probability 1/6. The library uses ±1.5, ±1, ±0.5, whose variance is 7/6.
- **Method:** size and coverage at G ∈ {5, 8, 12, 20, 50} clusters, with 10,000 reps per cell and B = 999 (s.e. ≈ 0.002). DGP1 has equal clusters. DGP2 has unequal cluster sizes, a 44-fold range of variances, and skewed effects (`evidence/bootstrap_spa/e2_wild_cluster.py`).
- **Result:**
  - **The current p-value is conservative** where the default weights use the wrong Webb points (G < 13): size 0.009 / 0.025 / 0.031 at G = 5 / 8 / 12. With the corrected points the same statistic gives 0.044 / 0.048 / 0.053.
  - **The current interval always contains 0** (coverage of 0: 1.0000). Its coverage of a nonzero mean μ = σ_d falls to 0.000 at G ≥ 20.
  - **The Student t interval over clusters covers 0.948–0.952** at every G (DGP1). The centred percentile interval, which is both C's option (a) and G's proposal, under-covers: 0.820 / 0.885 / 0.902 at G = 5 / 8 / 12.
  - **G's restricted wild-t is no better.** With Rademacher weights at G = 5 it cannot reject at all (size 0.004): only 32 sign vectors exist, so the smallest p-value is 2/32. With Webb weights at G = 5 it over-rejects: 0.064 (DGP1) and 0.108 (DGP2).
  - Not raised by any audit: in DGP2 every procedure over-rejects at G = 8–20, the Student t included (0.082–0.086).
- **Verdict:**
  - Correct the Webb points, as C and G both say.
  - Replace the interval with the Student t over clusters, which is X's proposal and C's option (b).
  - Keep the p-value with the corrected points, as C says; G's replacement is not adopted.
  - Document that few, unequal, skewed clusters over-reject whatever the method. Placement: 2.3.2.
- **Still open:** folds from expanding windows are not independent clusters (the docstring's own caveat), and no design here models that dependence.

### E3: Giacomini–White at h > 1

- **Positions:**
  - G04 §2.2: `gw_test` has no `h` argument and rejects 65–100% at h = 4 under the null. Repair: date the instruments at the origin and use HAC with bandwidth h−1.
  - C04 STAT-03: the demeaning defect at h = 1 only.
- **Source:** the agent read the April 2003 working-paper version (§3.3, eq. 8 and Theorem 5). Instruments must be known at the forecast origin, and the HAC is truncated at τ−1 with weights that tend to 1. The published 2006 text is P2.
- **Method:** rejection at 5% under the null for h ∈ {1, 4} and n ∈ {100, 250, 500, 2,000}, with 10,000 reps per cell and s.e. 0.0022 (`evidence/multistep/e3_gw_size.py`). Compared: the current code, a paper-faithful prototype with a rectangular HAC, the same prototype with Bartlett weights (G's), no HAC, and lag-1 instruments.
- **Result:**
  - The current code rejects 87–100% at h = 4.
  - The paper-faithful prototype rejects 2.0–4.3% for n = 100–500 and 4.8–4.9% at n = 2,000.
  - Bartlett weights give 3.9–7.6% and climb to 7.7–8.6% at n = 2,000. A circulated copy of Giacomini's own code, which uses Bartlett, gives 7.9–9.7%.
  - Both parts of the repair are needed: without the HAC the size is 20–26%, and with lag-1 instruments it is 21–100%.
  - At h = 1, the demeaning cuts the size to 1.1–1.5% and the power against an unconditional difference to 1.0–1.4%. The prototype's power is 24.5–90.9%.
- **Verdict: G's diagnosis is right; C's fix is necessary but covers only h = 1.** Repair in two steps:
  - 2.3.2: drop the demeaning (h = 1).
  - 2.4.0: add `h`, date the instruments at the origin, and use a rectangular HAC truncated at h−1.
- **Still open:** power at h > 1. The third-party copies of Giacomini's code are not redistributed here.

### E4: forecast encompassing at h > 1

- **Positions:** C04:216 and G04:118 both offer two fixes. One is a Bartlett sandwich at h−1; the other is the MHLN test of Harvey, Leybourne and Newbold (1998).
- **Method:** size at 5% under the null for h ∈ {2, 4}, n ∈ {50, 100, 200}, Gaussian and t₅ errors. 10,000 reps per cell, s.e. 0.0022 (`evidence/multistep/e4_enc_size.py`).
- **Result:**
  - The current code rejects 59–80% two-sided, and its statistic depends on the units of y: −7,975 / −6.24 / −0.0007 at scales 0.01 / 1 / 100.
  - The Bartlett sandwich is unit-free, but rejects 8.6–20.5% two-sided (mean error 0.083).
  - MHLN rejects 4.4–7.4% two-sided and 4.6–6.5% one-sided (mean error 0.007). This matches Harvey's 1997 thesis, Table 3.4.
- **Verdict: use MHLN.** The sandwich fix both audits list first is oversized.
- **Still open:** power. The published HLN (1998) article was not read; the agent worked from Harvey's 1997 thesis.

### E5: SPA and Reality Check against arch 9.0

- **Positions:**
  - All three audits find the main SPA p-value near 0.5 (C04 STAT-04, X03 STAT-11, G04:110-113).
  - C11 EXT-03: delegate to `arch.bootstrap`.
  - G04:113 and G07:89: repair in-house, and use arch only as a parity oracle.
- **Method:** the current code, arch 9.0's `SPA`, `RealityCheck`, `StepM` and `MCS`, and a prototype of Hansen (2005) written from the paper (P5), run on shared loss data. B = 10,000, 20 seeds. A size and power study with 500 data sets per design (s.e. ≈ 0.01) (`evidence/bootstrap_spa/e5_*.py`, `spa_hansen.py`).
- **Result:**
  - **The current main p-value** is 0.4988 and 0.5238 on two data sets where a model is better. It rejected in 0 of 500 runs in every design, including one where arch's power is 0.684.
  - **The statistic is √n too large:** exactly √500 = 22.36 times Hansen's.
  - **`pvalue_consistent` is Hansen's upper p-value** (within 0.005). `pvalue_lower` matches none of Hansen's (1.0000 on two data sets; size 0.206 with one model). `reality_check_test` is not White's RC: 0.232 against White's 0.544.
  - **The prototype matches arch within Monte Carlo error everywhere** (largest gap −0.0014 ± 0.0007) when it uses arch's convention of re-studentizing each draw.
  - **A literal Hansen port**, which keeps the same standard error in every draw, rejects 0.088 ± 0.013 with 20 null models, against arch's 0.054 ± 0.010. That weakly favours arch's convention (about 2 s.e.). On one data set the upper p-value differs (0.084 against 0.269), while the consistent p-value Hansen recommends agrees (0.0033 against 0.0036).
- **Verdict: delegate, as C says** (Q2). arch gives what a correct implementation gives, and an in-house repair would have to copy arch's re-studentization to match it. The 2.4.0 wrapper must handle four things:
  - White's RC needs `RealityCheck(studentize=False)`.
  - arch does not floor the statistic at 0.
  - arch's default block length is √n, against temporalcv's n^(1/3); the wrapper must choose and document one.
  - MCS needs a choice between the R rule and the max rule. On one data set the R rule keeps only the better model, while the max rule keeps all 42.
- **Still open:** the size difference between the two conventions needs more replications and other n. Block-length selection was not compared.

### E6: the shuffled-target gate under the null

- **Positions:**
  - G04:152-163 (B-16): add a circular-shift permutation, which "restores calibration", and demote the signal gate to WARN.
  - C05 CVG-03 and CVG-27: the gate tests whether the features are informative, not leakage. It is conservative under persistence, and a circular shift of X "would be closer to exact" (C05:127).
  - X03 STAT-09 and X05 DOC-02: the null depends on the construction; reword HALT as "the observed score beat the shuffled scores".
- **Method:** n = 200, `Ridge`, y AR(1) with φ ∈ {0, 0.5, 0.9, 0.95}, 1,000 reps per cell (s.e. 0.004–0.009).
  - Three nulls (white-noise features, independent AR(1) features, and lags of y at φ = 0), legitimate lags, and two planted leaks: a noisy copy of y_t (correlation about 0.32) and a centred rolling mean that contains y_t and y_{t+1}.
  - Four schemes: iid and block (block is the library's default), G's circular shift of y (shifts 15..185, copied from G's probe), and the same shifts applied to the rows of X.
  - A parity check reproduces the library's p-values bit for bit for iid and block (`evidence/gates/e6_signal_gate_calibration.py`). E6b redraws G's shift from the whole cyclic group, 1..199 (`e6b_circular_min_shift.py`).
- **Result:**
  - **The library's schemes are valid but conservative.** No null cell exceeds the exact level, 0.0495, by more than 1.3 s.e. Under persistence the mean p-value is 0.70–0.92 and the HALT rate falls to 1.5%.
  - **G's circular shift is centred but oversized.** Its mean p-value stays at 0.50–0.54, but it HALTs 6.8–8.4% of the time in every null cell, white noise included. E6b traces the excess to the minimum shift of 15: with shifts drawn from 1..199 the rate is 0.045–0.060, within 1.3 s.e. of the exact level.
  - **A circular shift of X is exact for iid features** (0.047–0.059) but oversized when X and y are both persistent (0.074–0.077 at φ ≥ 0.9).
  - **No scheme separates leakage from signal.** Legitimate lags HALT 91.5–100% of the time at φ ≥ 0.5. At φ = 0.95 the default scheme HALTs the noisy-copy leak in 3.5% of runs, while the rolling-mean leak HALTs in at least 99%.
- **Verdict: C and X are right; G's remedy is not adopted.**
  - The gate is a conservative test of association. HALT stays (D6), with the wording of commit `930c86a`.
  - The docstring's warning that iid shuffling "may produce false positives on persistent series" (`gates.py:359-360`, `:423-424`) is wrong: the shuffles are conservative there. Placement: 2.3.2 (docs).
  - G's circular shift is oversized because of its minimum shift. A full-group shift goes to the backlog until its power is measured.
- **Still open:** n = 200, `Ridge` and Gaussian AR(1) only. The gate has no horizon argument. The power of the full-group shift was not measured.

### E7: the two theoretical-bounds gates

- **Positions:**
  - C05 CVG-08: `gate_theoretical_bounds` HALTs an oracle predictor 56–100% of the time; its "theoretical minimum MAE achievable by any predictor" is false. C05 CVG-25: `gate_synthetic_ar1` is sound as a narrow pipeline check.
  - G04:166 (B-20): `gate_synthetic_ar1` has no horizon. At φ = 0.95 the h-step MAE is 1.38, 1.86 and 2.40 times the one-step MAE, "a massive blind spot for h > 1 leakage".
  - X: no finding on either gate.
- **Method:**
  - (a) The oracle forecast, whose errors are the true innovations, on AR(1) data with normal, Laplace and t(3) innovations at n ∈ {200, 1,000, 4,000}, plus C's AR(2) and exogenous cases. 2,000 reps per cell (`evidence/gates/e7a_theoretical_bounds_oracle.py`).
  - (b) G's ratios in closed form and by simulation on 2,000,000 points. The library gate on an honest `Ridge` and on estimators that read 1, 2, 4 or 8 rows ahead. A horizon-aware prototype with the same tolerance (`e7b_synthetic_ar1_horizon.py`).
- **Result:**
  - (a) For the Gaussian AR(1) the gate assumes, the oracle HALTs 13–15% of the time at n = 200, about 1% at n = 1,000 and 0% at n = 4,000. With Laplace innovations it HALTs 47–67%, with t(3) 55–94%, with AR(2) (1.2, −0.5) 76.5%, and with an exogenous regressor 100%. The Ljung–Box flag, raised in every AR(2) run, never stops the HALT.
  - (b) G's ratios are the exact closed-form values at h = 2, 4 and 8 (1.3793, 1.8580, 2.3963), and simulation agrees within 2 s.e.
  - The library gate HALTs a one-row peek in 100% of runs and an honest model in 0%. A horizon-aware version with the same tolerance misses that one-row peek at every h ≥ 2. The current gate catches peeks of 2 and 4 rows, but not 8, which lies beyond its `n_lags=5`.
- **Verdict:**
  - **C's CVG-08 stands, with its qualifier.** The 56–100% range belongs to non-Gaussian, higher-order or exogenous data at n = 1,000. New: even the Gaussian oracle HALTs 13–15% at n = 200, because the 10% tolerance ignores the sampling error of σ̂ and of the test MAE.
  - **C's CVG-25 stands; G's arithmetic is right, but the blind spot is not shown.** The one-step bound is exact for the data the gate generates, and for short-reach leaks the current gate is the more sensitive design. A horizon parameter would add coverage only for leaks that reach beyond `n_lags`.
  - **Placement:** 2.3.2 (docs): drop "any predictor" and state the Gaussian AR(1) assumption. 2.4.0: a sampling-based margin.
- **Still open:** whether C's remedy (an empirical E|ε̂| and an AR(p) fit) brings the oracle HALT rate under 5%. No estimator was built whose leak shows only on h-step data.

### E8: the move-conditional skill score

- **Positions:**
  - C05 CVG-11: MC-SS rewards inflated forecasts (the forecaster's dilemma), and its default threshold comes from the evaluation actuals.
  - G04:178: `persistence.py` is "Verified Mathematically Sound". G08:28: the README's default threshold is "threshold leakage".
  - X03 STAT-10: the default threshold is a descriptive label. X07:123: freeze thresholds on training data.
- **Method:** seven change-series DGPs, including a variance break, with 20 reps of 100,000 points split in half. An OLS forecast fitted on the first half is scaled by c ∈ {1, 1.5, 2, 3}. MC-SS is computed with a training threshold and with `mc_skill_score`'s default (`evidence/gates/e8_mcss_inflation.py`; s.e. ≤ 0.0025).
- **Result:**
  - In all seven DGPs MC-SS is largest at c > 1, while MAE is smallest at c = 1.
  - At c = 2 the forecast is no better than persistence overall (skill −0.003 to +0.002), yet its MC-SS is 1.3–2.0 times that of the fitted forecast in six of seven DGPs.
  - In the three weak-signal DGPs, a c = 3 forecast that is worse than persistence gets 2.2–3.0 times the fitted forecast's MC-SS.
  - The default threshold is always the 70th percentile of the test actuals. On stationary data it moves MC-SS by at most 0.0007. Under the variance break it halves the share of points counted as moves (60.5% → 30.0%) and nearly doubles MC-SS at c = 3 (0.111 → 0.211).
- **Verdict:**
  - **C is right.** MC-SS is not a consistent scoring rule, so it can rank an inflated forecast above the MAE-optimal one. G's "sound" holds only for the scale invariance G tested.
  - **G is right about the README's threshold, but it is not leakage.** No model sees the threshold, so it cannot favour one model over another on the same test set. Its effect is that the move set depends on the window.
  - **Placement:** 2.3.2 (docs): say that MC-SS is not proper, report it beside MAE, and pass a training threshold in the README. MC-SS is project-original, with no published target (R1), so the replication rule applies to it before 3.0.0.
- **Still open:** short test windows (50–200 points), where the default threshold also adds sampling noise; proper threshold-weighted scores as replacements.

E9a and E9b, the re-runs of the claims only the other two audits made, are reported in §6.

### E10: the numpy floor

- **Positions:** G03:81 keeps `numpy>=1.21` in its v3.0 core. C06:465-480 and X02:14,84: numpy 1.21 breaks every conformal predictor, because `np.quantile(..., method=)` arrived in 1.22.
- **Method:** eight Python 3.10.22 venvs that differ only in numpy, from 1.21.2 to 1.24.4, with the other declared floors held. pandas is 1.5.3, because statsmodels 0.13 cannot import with pandas 2. Each venv ran a probe, the 78 conformal tests and the full suite from a `git archive 55b87d9` copy (`evidence/tooling/e10_*`).
- **Result:**
  - At numpy 1.21.2 and 1.21.6, 32 of the 78 conformal tests fail with the same `TypeError`, and 56 tests fail in the full suite.
  - At numpy 1.22.0 all 78 pass, and the full suite shows no numpy-dependent failure.
  - scipy 1.7.x declares `numpy<1.23`, so a floor job at numpy ≥ 1.23 also needs scipy ≥ 1.8.
  - The declared floors together do not install a working environment: with pandas 2, which nothing caps, statsmodels 0.13.1 cannot import and neither can temporalcv.
  - Side findings: `hypothesis>=6.0` lacks `DrawFn` (3 errors), and `tests/benchmarks` needs pytest-benchmark, which is not declared for tests.
- **Verdict: C and X are right** (S21). Placement 2.3.1: `numpy>=1.22`, and `statsmodels>=0.14` with it (C's point; 0.14 itself was not tested here). A CI job installs the floors and runs the suite.
- **Still open:** Python 3.11 and 3.12 at the floors; statsmodels 0.14.

### E11: the cost of `import temporalcv`

- **Positions:** G03:75-81: the import loads statsmodels and pandas eagerly, and a core of numpy, scipy and scikit-learn would import "~5× faster". C and X measured nothing.
- **Method:** `python -I -X importtime -c "import temporalcv"` in fresh processes, one warm-up and three timed runs. The proxy for G's core is `import numpy, scipy.stats, sklearn.base, sklearn.model_selection`, timed with pandas installed and in a venv without pandas or statsmodels (`evidence/tooling/e11_*`). Wall-clock times on a shared 128-core machine.
- **Result:**
  - The import takes a median 1,090 ms and loads 1,879 modules. statsmodels, pandas and patsy load; matplotlib and arch do not.
  - One chain accounts for 69% of the time: `residual_bootstrap.py:35` imports statsmodels' STL, which pulls in `scipy.signal` and `statsmodels.tools`. `lag_selection.py:37` and `stationarity.py` also import statsmodels at module level.
  - The proxy core takes 845 ms with pandas installed and 632 ms without it, so temporalcv takes 1.3 and 1.7 times as long. scikit-learn imports pandas whenever pandas is installed.
- **Verdict:** G is right about the packages and wrong about the factor. numpy, scipy and scikit-learn alone cost 58–78% of today's import, so a slimmer core could be at most 1.3–1.7 times faster. Import time affects no result; G18 stays in 3.0.0. A lazy STL import changes no API and could come earlier, but its saving was not measured, because the other two modules would still load statsmodels.
- **Still open:** Python 3.13 only; the saving of the lazy STL import alone.

### E12: which tool runs the documentation's code

- **Positions:**
  - C08 and C09: 405 Python blocks in 42 files, of which 60 fail on the temporalcv API. A static check now and Sybil later, with pytest-markdown-docs (PMD) as an alternative; neither tool was trialled.
  - X05:71: an AST and `inspect.signature().bind` scan of 446 fences finds 15 failed imports and 29 failed bindings.
  - G09:65: Sybil or PMD in CI, without a choice.
- **Method:** the README and the 59 pages Sphinx builds, 447 fences, from a `git archive 55b87d9` copy. Sybil 10.2.0 and PMD 0.9.2 each run bare and with C's standard preamble; X's scan is re-implemented; every fence is mapped to C's hand-reviewed class. A MyST page carrying both tools' markers is built under Sphinx `-W` (`evidence/tooling/e12_*`).
- **Result:**

| Tool | Blocks that pass | C's 60 API defects shown | False alarms on blocks C classed as not broken |
|---|---:|---:|---:|
| Sybil + preamble | 110 | 40 | 241 |
| PMD + preamble | 76 | 37 | 274 |
| AST + bind scan | 411 not flagged | 34 | 0 |

  - X's counts reproduce exactly. Sybil with the preamble and the scan together show 55 of the 60 defects.
  - The executing tools' false alarms are almost all fragments: 152 blocks that need user data, 85 signature stubs and 3 templates fail in every configuration.
  - PMD runs each fence in isolation, so 33 of the 34 blocks that depend on an earlier block on the same page fail. Its only remedy re-executes the earlier code.
  - Sybil's skip and setup markers are HTML comments and stay invisible under Sphinx `-W`. Sybil silently ignores a fence whose info string is not exactly `python`. Sybil needs Python ≥ 3.11.
- **Verdict:**
  - **Adopt X's scan now,** as C's first tier: zero false alarms, 34 defects shown without any doc edit. Placement 2.3.2, with the 36 flagged blocks fixed.
  - **Adopt Sybil with the preamble as the 2.4.0 runner,** after about 240 fragments and stubs are made self-contained or marked to skip. PMD is not adopted.
  - **Use one tool's markers only.** Each tool ignores or mis-runs the other's.
- **Still open:** five of the 60 defects need page rewrites before any tool shows them. The three wrong-output blocks need explicit assertions. pytest-codeblocks and mktestdocs were not trialled.

### E13: the tolerance of a same-data comparison with R

- **Positions:** C06:77-85: `rtol≈1e-6` at h = 1. C04:777: `|Δstat| < 1e-10` at h = 1, and agreement with whichever R estimator E1 adopts at h > 1. X and G: no position.
- **Method:** six data sets passed to R as raw float64 and echoed back as hex, so both sides see identical bits. R 4.5.2 with forecast 9.0.2 runs `dm.test` over h ∈ {1, 2, 4}, two losses, three alternatives and both variance estimators: 216 rows (`evidence/tooling/e13_dm_vs_r.py`).
- **Result:**
  - At h = 1 the statistics agree to 7.1e-15 (relative 6.3e-16).
  - The p-values do not always agree: `dm_test` forms them as `1 − cdf` (`statistical_tests.py:936,940`), so a true p-value of 1.7e-18 becomes 0. With an absolute tolerance of 1e-15 all 36 rows pass; with `rtol=1e-10`, 33 pass.
  - At h > 1 no statistic agrees with either R estimator at any of the tolerances: up to 17% against R's default and 0.31% against `varestimator="bartlett"`. The /(n−j) divisor explains all of the latter. A numpy copy of R's default matches R to 1e-15.
- **Verdict:**
  - **C04's 1e-10 is right** for statistics at h = 1. C06's 1e-6 passes but is 10⁴ times looser than needed.
  - **p-values need `stats.t.sf`**, or an absolute tolerance. Placement 2.3.2. The same `1 − cdf` form appears in DM's normal branch, CW and PT (`:944`, `:950`, `:1508`, `:1514`, `:1751`; found by grep, not tested). Severity: polish.
  - **At h > 1 the reference follows E1.** After E1's repair, the rectangular estimator with the /n divisor can match R's default to round-off. Placement 2.4.0, with the regenerated R reference (D12 of 14 §4).
- **Still open:** `harvey_correction=False` has no R counterpart.

### E14: lag 0 in the lag-selection criteria

- **Positions:**
  - G04:171 (B-17): AIC and BIC never consider lag 0, so they never recover AR(0). Add lag 0 to the code in 2.3.1.
  - C04 STAT-18: the docstrings promise p = 0, 1, …, max_lag but the code starts at 1. Correct the docstrings.
  - X: no position.
- **Method:** AR(0) to AR(3) data, n ∈ {100, 300}, 2,000 reps per cell, horizons 1 and 3. A prototype adds an intercept-only fit on the same sample; its information-criterion differences match a hand computation to 1.1e-13 (`evidence/gates/e14_lag_zero.py`).
- **Result:**
  - On white noise, BIC recovers lag 0 in 95–98% of runs with the prototype, against 0% today; AIC in 70–72%.
  - The change reaches `suggest_cv_gap` whenever today's code picks a lag above the horizon on white noise. With the default BIC the gap changes in 1.8–4.4% of series at h = 1 and 0.05% at h = 3. With AIC it changes in 10–11% at h = 1 and 3–4% at h = 3, where today's gaps are up to 16–22 rows too large.
  - On AR(1)–AR(3) data the gap is unchanged in at least 99.95% of runs. Lag 0 wins in 1.3% of weak AR(1) series at n = 100.
  - G's `np.ones(100)` pair, lag 4 with gap 3, is possible: `select_lag_bic(max_lag=5)` gives 4, while `suggest_cv_gap` uses the default `max_lag` and gets 3.
- **Verdict:**
  - **The docstrings are false** (`lag_selection.py:190`, `:282`). The code comment's reason, an "inconsistent IC calculation" at lag 0, does not hold with statsmodels 0.15's `hold_back`.
  - **Both remedies are adopted, in two steps.** 2.3.1 corrects the docstrings, which changes no number. 2.3.2 adds lag 0, because it changes `select_lag_*` on white noise and `suggest_cv_gap` in the cases above; the CHANGELOG gives old and new values.
- **Still open:** the test suite was not run with the prototype. Lag 0 was not checked at the lowest declared versions, where statsmodels 0.13.1 cannot import.

### E15: do the splitters deliver the sizes they promise?

The owner asked for this check after S25 showed that `TimeSeriesCrossValidator` ignores `min_train_size`.

- **Positions:**
  - C05 CVG-06: `WalkForwardCV` silently yields fewer folds than requested, and ignores the expanding `window_size` minimum. C05 CVG-20: `BlockedTimeSeriesCV` never tests its trailing rows.
  - G02 C-07.1: `WalkForwardCV` yields fewer folds, without giving the arguments. G04:178 calls the purged splitters "verified mathematically sound".
  - X03:124: gaps and test sizes are exact in 48 configurations.
- **Method:** for each splitter, every fold over a grid of sample sizes and constructor arguments is compared with the fold its docstring describes. Splitting is deterministic, so the counts are exact and carry no standard error.
  - The grids: `WalkForwardCV` 13,230 configurations; `PurgedWalkForward` 30,240; `BlockedTimeSeriesCV` 4,800; `PurgedKFold` 4,480; `CombinatorialPurgedCV` 5,280.
  - scikit-learn's `TimeSeriesSplit` is run beside `WalkForwardCV` on 4,536 configurations.
  - `e15_pins.py` patches each correction into the installed package in memory and runs the test suite, to find the tests that pin the current behaviour. The repository is not edited.
  - All files are in `evidence/splitters/`.
- **Result:**

| Splitter | Contract | Result | Example |
|---|---|---|---|
| `TimeSeriesCrossValidator` | `expanding=False` slides; training length ≥ `min_train_size` | Both broken, silently (#62) | The start never moves in 1,858 configurations; `min_train_size=30` at n = 120 gives training lengths [20, 40, 60, 80, 100] |
| `WalkForwardCV` | `n_splits` folds | **Broken, silently**: fewer folds in 828 of 5,390 valid configurations. `get_n_splits()` still returns `n_splits`; `get_n_splits(X)` is correct. scikit-learn raises in 658 of these | n = 100, `n_splits=10`, sliding window 50, `test_size=10` → 5 folds |
| `WalkForwardCV` | expanding training length ≥ `window_size` | **Broken, silently**: 293 of 2,080 configurations | `window_size=80`, `test_size=10`, n = 100 → training lengths [50, 60, 70, 80, 90] |
| `PurgedWalkForward` | fold count, fixed training size, test size, gap = purge + extra gap | **Holds**: 0 violations in 9,630 valid configurations | The automatic `test_size` ignores `purge_gap`, so 467 of 1,879 auto-sized configurations raise where an explicit size would fit. It raises, so nothing is silent |
| `BlockedTimeSeriesCV` | blocks, gaps and fold count | **Holds**: 0 violations in 2,278 configurations | The newest `n mod block_size` rows (up to 19) are never used for testing or training in 886 configurations. The docstring does not mention it |
| `PurgedKFold` | fold count, coverage, purge, embargo | Fold count, coverage and purge hold. **The embargo is one row too large** in 146 of 2,418 configurations, because ceil(0.07 × 100) = 8 in floating point | Over all (embargo_pct, n) pairs from 0.01–0.99 × 1–1,000, 141 of 99,000 are affected. The error removes rows; it does not leak |
| `CombinatorialPurgedCV` | as `PurgedKFold` | The same embargo rounding, in 151 of 3,235 configurations. The docs call the C(N, k) splits "paths"; AFML's path count for the same N and k is smaller (C05 CVG-13) | — |

The embargo also overlaps the purge band instead of following it, in both `PurgedKFold` and `CombinatorialPurgedCV`. In 397 of 1,095 configurations it removes no extra row (P4). No configuration in any grid emitted a warning.

- **Tests that pin the current behaviour:**
  - The floating-point embargo is pinned by `tests/test_financial_cv_invariants.py:406` and `:437`, whose check at `:382` repeats the library's formula.
  - The overlapping embargo is pinned by four golden digests in `tests/test_purged_base_class_parity.py:42-60`.
  - For `WalkForwardCV`, no test checks the fold count. `tests/test_cv.py:362-374` targets the expanding minimum but cannot fail.
  - No test touches `BlockedTimeSeriesCV`'s unused rows.
- **Verdict:**
  - The owner's concern is justified for two splitters. `TimeSeriesCrossValidator` and `WalkForwardCV` both return smaller folds, or fewer folds, than requested, without a warning.
  - `PurgedWalkForward` and `BlockedTimeSeriesCV` keep their stated contracts. The purged k-fold splitters keep theirs except for the embargo.
  - C05 CVG-06, CVG-12, CVG-13 and CVG-20 are confirmed on larger grids. G's `WalkForwardCV` example reproduces for some arguments. G04:178's "sound" is not adopted. X's 48 configurations never reach the failing cases.
- **Placement:**
  - 2.3.1: every silent size violation warns, and the folds stay unchanged.
  - 2.3.2: the violations raise `ValueError`, naming the fold and the size requested. The embargo is computed exactly and placed after the purge band, with the pinned tests and digests updated.
- **Still open:** the AFML comparison of the embargo placement rests on the author's paper (P4) and the transcribed snippets, not on the book.

## 3. Settled by primary sources

Each item names the version of the source that was read and the page. The full quotations are in `evidence/sources/RESULTS.md`. The papers themselves are not redistributed.

| # | Source read | What it says | Verdict |
|---|---|---|---|
| P1 | Newey and West (1994), *RES* 61(4), scan of pp. 631–653 | p. 634, eq. (2.2): n = [4(T/100)^(2/9)] is the lag used to estimate ŝ⁽⁰⁾ and ŝ⁽¹⁾. The final lag is m = [γ̂T^(1/3)]. Table II (p. 641) lists the 2/9 rule as the pilot, and lists Schwert's 4(T/100)^(1/4) as a fixed-bandwidth rule | **C is right** (S14): the 2/9 rule is NW94's pilot lag, not a bandwidth. G is right that it comes from NW94; "Andrews (1991)" is wrong. arch uses it as the pilot (`kernel.py:811`); statsmodels uses it as the lag count (`sandwich_covariance.py:73`) |
| P2 | Giacomini and White, April 2003 working paper (the published 2006 text was not reachable) | The test functions h_t are known at the forecast origin, e.g. (1, ΔL_t)′. The HAC uses τ−1 lags, with weights that tend to 1. The statistic n·Z̄′Ω̃⁻¹Z̄ is compared with χ²_q | **G's repair matches the paper**, except that a fixed Bartlett window at h−1 has weights that do not tend to 1. A rectangular window does, and E3 measures the difference |
| P3 | Pesaran and Timmermann (1992), *JBES*, §2, pp. 462–463; Pesaran and Timmermann (2009), *JASA*, pp. 325, 327–328 | 1992 §2 is the m×m test: √n·V̂^(−1/2)·S_n → N(0, 1), with a multinomial delta-method variance. 2009 is a different test: canonical-correlation trace and max tests of independence, χ²_{(m−1)²}, robust to Markov dependence | **C's choice of the 1992 §2 test is the right source** for the 3-class repair (Q4). G04:123 attributes the delta-method variance to the 2009 paper; G07:76 describes 2009 correctly. G's "Eq. 8" for the 2-class variance is Eq. 6 |
| P4 | López de Prado's own paper on the embargo (the book chapter returned HTTP 403) | The embargo is applied "by setting Y_j = f[[t_j0, t_j1 + h]] before purging", and Exhibit 6 draws the embargo band after the purge band. The two are additive | **C05 CVG-12 and G05:35 are right; G04:178's "sound" is wrong.** `PurgedKFold` removes max(purge_gap, embargo) rows after the test fold, not their sum: 5 rows instead of 7 or 9 at n = 200 (`evidence/sources/p4_embargo.out`). In `PurgedWalkForward` the embargo removes nothing, because no training row follows a test fold. That parameter is inert rather than leaky; document it or reject it |
| P5 | Hansen (2005), *JBES*, pp. 368, 370–372; White (2000), *Econometrica*, p. 1102 | μ̂ˡ = min(d̄, 0), μ̂ᵘ = 0, and μ̂ᶜ uses the −√(2 log log n) threshold. The bootstrap subtracts g_l = max(0, x), g_c and g_u = x. The statistic is studentized and floored at 0. White's RC statistic is not studentized | **C and G describe the same algorithm.** C04:192 writes the subtracted g-values where it means μ̂; the two agree exactly in 20,000 random cases. With shared draws, p_l ≤ p_c ≤ p_u held in 300 of 300 runs (`p5_recentring.out`). The arch parity check is E5 |
| P6 | arXiv 2402.05203, v1–v3 abstract pages and PDFs; the authors' GitHub repository | v1 and v2 (7 and 9 February 2024) are by Yang, Candès and Lei. v3 (14 October 2026) adds Yu Ming Huang. No version carries a journal reference. The reference code has no licence. A faithful port needs α, the horizon T, λ_max, λ₁, c, a window of 100, an interval-length loss, and the dynamic program re-solved at each step (v3 Algorithm 1, p. 7) | **X is right about the added author.** G's "ICLR 2025" venue is not confirmed. With no licence the reference code can be read and compared against, not copied; the 2.4.0 port is written from the paper |
| P7 | Lobato (2001), *JASA*: paywalled. A secondary source places the values in Table 1 | The critical values of the squared statistic are 28.31 / 45.40 / 99.76 at 10% / 5% / 1%. A simulation with 10⁶ draws at 5,000 steps gives 28.298 ± 0.064 / 45.435 ± 0.114 / 100.050 ± 0.402. At 1,000 steps the discretisation bias is 2–3 s.e. (`p7_lobato_sim.out`) | **C04's square roots, 5.32 / 6.74 / 9.99, are right; C12's 5.25 / 9.80 are not** (S8). The table page is still unverified |

## 4. Web facts and the replication map

### Web facts

Each fact was read from a public API or page on 2026-12-08 by a read-only script, and reread the same evening (`evidence/web/RESULTS.md`).

| # | Question | Finding | Consequence |
|---|---|---|---|
| W1 | What does the public record show about use? (Q7) | No public repository outside the owner's imports temporalcv or declares it. 15 repositories mention it: 12 cite or link its docs, and one vendors the owner's eval-toolkit, whose splitter is adapted from temporalcv. Of the owner's 29 public repositories, only double_ml_time_series declares it. Since 2026-07-01, about 2.2 non-mirror downloads a day; 56% of all non-mirror downloads fell on the four release days in June | Q7 rests on the owner's knowledge; private use leaves no public trace. The public evidence of research use that JOSS asks for does not exist yet (W3) |
| W2 | Do the packages, versions and DOIs the audits cite exist? | All 17 PyPI versions and both CRAN versions exist. MAPIE, `conformalforecast`, skfolio, arch, tsecon, ConformalPrediction.jl and conformal-tights have the APIs described. aeon 1.6.0 has none of the splitters and conformal classes G06:29 lists (they are sktime's). 10.21105/joss.02704 is MLJ, not ConformalPrediction.jl. None of MAPIE, arch, skforecast, sktime, aeon or statsforecast has a JOSS paper | X's comparables hold. Two of G's are not adopted (§7) |
| W3 | What does JOSS require in 2026? (S24) | JOSS's guidelines gained five requirements between 2025-12-07 and 2026-06-24: an AI usage disclosure; a build-vs-contribute justification; a research impact statement; six months of public development, not concentrated into a few days; and evidence of research use, "at minimum by the developers themselves". 36 of the 89 single-author JOSS papers of 2026 carry an AI disclosure | G09's rubric is out of date. JOSS stays optional; a submission needs a public study that uses the package (Q6), and the June 2026 burst of 97 commits and six releases in three days would draw scrutiny |
| W4 | What do the documentation hosts serve? | Read the Docs serves the 1.0.0 docs, a yanked release, at both `/en/stable/` and `/en/latest/`. All 11 RTD builds since `fail_on_warning: true` was set (`8d65be3`, 2026-04-29) failed, ten of them in EPUB because `docs/conf.py` sets no `version`. The RTD project is linked to a repository that returns 404 to an anonymous request, and no RTD build has started since `930c86a`. GitHub Pages serves 2.3.0 from `e0d6106`, built with `-W` and 0 warnings | A defect no audit reported (§9). 2.3.1 sets `version` and rebuilds; relinking the RTD project is an owner action. G's 22 `xref_missing` appear in no build (S3) |
| W5 | Do the recent papers the audits cite exist? | All nine exist with the authors and dates given. arXiv 2510.04318, cited in `.tracking/technical_debt.yaml:76` for a self-normalized DM test, is a conformal-prediction paper (G07:16 is right). Meyer et al. name two leakage sources, not G07:49's three | One overstatement not adopted (§7). TD-005's citation is fixed in 2.3.1 |

### R1: the replication map

The replication rule (Q4) needs a published number, or an independent implementation, for every public method. R1 maps each of 44 method groups to one (`evidence/replication/RESULTS.md`):

| Status | Rows |
|---|---:|
| A published or analytic target, which the current code already matches where it was run | 8 |
| A target exists, but an audit found a defect to repair first | 16 |
| Parity with an independent implementation: passes | 8 |
| Parity: not run yet | 3 |
| Parity: fails | 4 |
| No target found | 4 |
| Mixed (parity for one option, none for another) | 1 |

- **All three audits stopped at same-input parity.** A published table exists for every forecast-comparison test except `compare_multiple_models`: HLN (1997) and Coroneo–Iacone for DM, Lobato for the self-normalized variant, Giacomini–White, Clark–West, Pesaran–Timmermann (1992), Harvey's thesis for encompassing, and Hansen (2005) Table 2 for SPA and RC.
- **Two independent checks pass.** arch reproduces Hansen's Table 2 in all 36 cells within 1.6 s.e., so the 2.4.0 arch wrapper inherits a published replication. `compute_interval_score` reproduces Gneiting and Raftery's Table 2.
- **Verified for the first time here:** KPSS against KPSS (1992) Table 2 on all 14 Nelson–Plosser series; sMAPE and MASE against the official M4 Naive2 scores; the moving-block and stationary bootstrap variances against their exact formulas.
- **One new defect:** `detect_changepoints_pelt` keeps ruptures' default `jump=5`, so every breakpoint lies on a multiple of 5. A second limitation is known in part: MASE has no seasonal period, so it scales by the lag-1 naive error on seasonal data unless the caller passes a scale.
- **The ranked targets** for the 2.4.0 replication suite are in `evidence/replication/RESULTS.md`, ordered by exposure (S23), then severity, then cost. The rows that already match and the passing parity checks come first, committed as examples; HAC, which double_ml_time_series imports, comes next. The four rows with no target, and the methods with none, need a target or a consumer before 3.0.0, or they leave the public API.
- **Not run:** the HLN, GW, Clark–West and thesis tables, against either the current or the repaired code. PT (1992) needs its scan read: the OCR'd inputs give 5.50, not the published 5.44.

## 5. Owner decisions

The owner answered these questions on 2026-12-08, during the planning of this pass.

| # | Question | Answer | Consequence |
|---|---|---|---|
| Q1 | What is temporalcv for over the next three months? | Research software | Correct methods with reference tests rank first; portfolio polish and pruning rank lower |
| Q2 | Delegate or keep in-house; add new methods? | A focused library that delegates | SPA, Reality Check, MCS and PP become wrappers over arch (an optional extra). No new method without a consumer. Gemini's six proposed new methods go to the backlog |
| Q3 | May a patch release change numbers? | Yes: 2.3.1 now, 2.3.2 soon after | 2.3.1 changes no numbers beyond lag selection. 2.3.2 carries the small numeric fixes, each with old and new values. 2.4.0 carries the rewrites |
| Q4 | What happens to wrong features that nothing uses? | Replicate them from the literature: all five candidates | Self-normalized DM, `pp_test` (as an arch wrapper), the 3-class PT, `guardrails.py` (refactored onto the gates) and a real `BellmanConformalPredictor` are each repaired and must reproduce a published number |
| Q5 | Which algorithm does `AdaptiveConformalPredictor` implement? | α-space ACI (Gibbs and Candès 2021) | Default step 0.005; unbounded intervals allowed; the replication target is the cited paper. Quantile tracking goes to the backlog |
| Q6 | Is there citable research use? | The double_ml_time_series study, and other research of the owner's | JOSS becomes an optional decision point, not a committed step. The other research is not named here |
| Q7 | Are there outside users? | Yes | Deprecations follow D2. W1 measures what the public record shows |

**The replication rule (from Q4).** A public statistical method keeps its place only if an example reproduces a published number, or the output of an independent implementation. The example is at once a test, a documentation page and the method's first consumer. The rule applies to the whole library, not only to the five candidates. R1 maps a target to every method.

**Defaults taken** (the owner did not object):

| # | Choice | Default |
|---|---|---|
| D1 | Yank PyPI 2.3.0 after 2.3.1 ships? | No. None of the audits proposes it |
| D2 | Deprecation length | Two minor releases with `FutureWarning` |
| D3 | Metric argument order in 3.0 | Keyword-only arrays, so that no positional order can be swapped silently |
| D4 | When Python 3.10 support ends | 3.0.0 (C07 and C14 disagree; 3.0.0 is the later) |
| D5 | Split conformal when the required rank exceeds n | Return an unbounded interval, with a warning |
| D6 | Status of the shuffled-target gate | Keep HALT, with the wording of commit `930c86a` ("a signal to investigate, not a leakage diagnosis"). G's change to WARN is not adopted |
| D7 | The M4 benchmark table | Mark it historical in 2.3.1; rerun it on the official origins in 2.4.0 |
| D8 | #56 defaults | Add EWC and fixed-b as options; change no default in 2.x |
| D9 | The second push URL, `.mcp.json`, `requirements.lock` | Listed as owner actions. This pass changes no git configuration |
| D10 | Dates | The roadmap gives an order, not calendar dates |

## 6. Findings adopted from the other two audits

Each finding below was made by only one of the other two audits, or by both of them but not by Claude's. Each was re-run for this file with a seeded script that is independent of the original probe (E9a, E9b): 34 claims in all, 29 reproduced and 5 partly reproduced, none failed. The **Severity** column uses the scale of §8:
- **Wrong**: a silently wrong number or decision.
- **Raises**: a wrong result that raises or warns.
- **Docs**: misleading documentation.
- **Polish**: everything else.

**Release** is the placement in [14 §2](14_roadmap.md#2-releases).

### From the Codex audit (E9b, `evidence/claims_codex/`)

| ID | Finding | What the re-run measured | Severity | Release |
|---|---|---|---|---|
| X1 | `cw_test(loss="absolute")` depends on the units of y (X03 STAT-05; also S5) | Codex's case exactly: statistic +60.05 at scale 1, −18.48 at ×100. Under the null the 5% size is 0.75% / 12.4% / 100% at scales 0.01 / 1 / 100; squared loss stays at 3.15% | Wrong | 2.3.2: reject `loss="absolute"` |
| X2 | Direction accuracy is ranked as if lower were better (X02 ENG-02) | A model with accuracy 0.97 loses to one with 0.00; `compare_to_baseline` reports −46.15% and `model_is_better=False` for the better model | Wrong | 2.3.2 |
| X3 | The clone fallback makes gap sensitivity depend on the order of experiments (X02 ENG-04; C03 CODE-06 and C05 CVG-23 from reading the code) | `gap_range=[0, 2]` gives MAE {0: 2, 2: 5}; `[2, 0]` gives {2: 2, 0: 5}. The gate fits the caller's own object 33 times | Wrong | 2.3.2 |
| X4 | Block influence never deletes the last `n mod h` rows (X02 ENG-05) | Rows 48–49 never enter a block at n = 50, h = 4. A spike in row 49 flags all 12 blocks, none of which contains it | Wrong | 2.3.2 |
| X5 | A shared `FeatureBagging` object changes an already fitted bagger (X02 ENG-10) | Predictions move by up to 15.19 (Codex's case) and 16.98 (independent case); 0 with separate objects | Wrong | 2.3.2 |
| X6 | Tied probabilities give an order-dependent PR-AUC (X02 ENG-11) | 0.875 vs 0.292 for the same pairs in two orders (scikit-learn's average precision: 0.5 for both); 0.474–0.608 over 500 orders | Wrong | 2.3.2 |
| X7 | Regime indicators flag rows when no break exists; NaN is labelled DOWN (X02 ENG-12) | A series with no detected changepoint flags rows 1–4 | Wrong | 2.3.2 |
| X8 | `simulate_ar(0.9999)` starts far from stationarity (X02 ENG-14) | First-point variance 98.7 against 5,000 at stationarity. The zero start is documented, the size of the effect is not | Docs | 2.3.2 (document) |
| X9 | The binned Murphy components need not add up to the Brier score (X03 STAT-08) | 0.4141 vs 0.4525 in Codex's case; −0.0002 for continuous forecasts | Docs | 2.3.2 (label as approximate) |
| X10 | `CITATION.cff` fails the CFF 1.2.0 schema | One error from each of two validators, at `references[1].conference` | Polish | 2.3.1 |
| X11 | The comparison runner pools all series before DM and direction accuracy (X04 BENCH-02) | The p-value moves from 0.852 to 0.855 when only the row order of the series changes (0.775–0.867 over 1,000 orders). No decision at 5% reversed | Wrong | 2.4.0 (benchmark rerun) |
| X12 | The benchmark uses a seasonal period of 12 for every frequency (X04 BENCH-03) | Hourly seasonal-naive MAE 1,452.53 at period 12; 353.86 at the correct 24 | Wrong | 2.4.0 (benchmark rerun) |
| X13 | The FRED multi-series loader transposes the time axis (X04 BENCH-04; G02 independently) | Two aligned series raise "leaves only −14 test observations"; misaligned dates are paired without a warning | Raises | 2.3.2 |
| X14 | `examples/10` fits the scaler before CV, uses a baseline 24 hours early, and calls a test-MAE ratio "MASE" (X09) | All three confirmed. The early baseline's MAE is 9.39 against 8.67 for the correct one; "MASE" 0.713 against a true 0.738. The scaler leak changes the CV MAE only in the fourth decimal | Docs | 2.4.0 (docs track) |
| X15 | The docs have no API index and no module index; the README links to `/api/` (X05 DOC-06) | Neither page exists in the source or the build. Read the Docs returns 404 for `/en/latest/api/` | Docs | 2.4.0 (docs track) |
| X16 | The README's "47.8%" divides by the KFold MAE | (0.8653 − 0.5854) / 0.5854 = 47.8%; dividing by 0.8653 gives 32.3%. Both are arithmetic; the README should say which. Not in any audit: `docs/tutorials/failure_cases.md:220-223` quotes stale MAEs (0.52 / 0.77) | Docs | 2.3.1 (README wording) |
| S6 | Metrics broadcast a column vector against a flat target (X03 STAT-06) | §1 S6 | Wrong | 2.3.2 |
| S7 | The M4 table scores 94.7% of series before the official origin (X04 BENCH-01) | §1 S7 | Wrong | 2.3.1 (note); 2.4.0 (rerun) |
| — | Release gates: install the wheel in a clean environment, and run the 77 double_ml_time_series cases on the candidate (X06, X08) | Adopted as a process step | — | 2.3.1 onward |
| — | Old and new outputs in the release notes for every numeric change (X08) | Adopted as principle 5 of 14 | — | 2.3.2 onward |

### From the Gemini audit (E9a, `evidence/claims_gemini/`)

| ID | Finding | What the re-run measured | Severity | Release |
|---|---|---|---|---|
| G1 | The PELT `"bic"` penalty is not scaled by the variance (G04 B-18) | White noise at scale 100: 38.3 false changepoints out of a possible 39; a 3σ shift at scale 0.01: 0 detections | Wrong | 2.3.2 |
| G2 | Regime thresholds invert for a negative mean (G02) | −10 is classified LOW where +10 is MEDIUM. The multipliers are 0.5 / 1.5, not G's 0.85 / 1.15 | Wrong | 2.3.2 |
| G3 | `compute_hit_rate` counts a zero prediction as a hit | An all-zero predictor scores 1.000. The docstring calls this "conservative"; it inflates the rate | Wrong | 2.3.2 |
| G4 | `compute_max_drawdown` misses a loss in the first period | Returns [−0.2, 0, 0] give 0.0, not 0.2 | Wrong | 2.3.2 |
| G5 | `ResidualBootstrap` attenuates the AR slope (G04 B-20) | Mean slope ratio 0.611 with lagged y; 0.325 with i.i.d. exogenous X. G's "exogenous X only" scope does not hold | Wrong | 2.4.0 |
| G6 | `BootstrapUncertainty` under-covers | 92.45% ± 0.08% for a 95% target; about 1.7 of the 2.55 points come from the default 100 draws | Wrong | 2.3.2 (draws); 2.4.0 (method) |
| G7 | `NestedCVResult.to_dict()` cannot be serialised to JSON (G02 C-04) | `json.dumps` raises `TypeError` on `best_idx` | Raises | 2.3.1 |
| G8 | NaN turns a HALT into PASS (G02 C-06) | In `gate_theoretical_bounds`, `gate_suspicious_improvement`, `gate_temporal_boundary` (not named by G), `check_against_ar1_bounds` and `guardrails.check_suspicious_improvement`. ±inf passes `gate_residual_diagnostics`. `gate_signal_verification` rejects NaN | Wrong | 2.3.1 |
| G9 | `check_against_ar1_bounds` WARNs on an exact oracle | WARN in 97.0% ± 0.4% of oracle runs | Wrong | 2.3.2 |
| G10 | The bagger draws child seeds and never uses them | Dead code; results change only for a stochastic base model with `random_state=None`, which breaks the promised reproducibility | Wrong | 2.3.2 |
| G12 | `load_m3` passes a lowercase group name | Every M3 subset raises "Unknown group" under datasetsforecast 1.1.0 | Raises | 2.3.2 |
| G13 | Doctests fail without statsforecast | 5 failed, 195 passed. CI installs it first and passes | Polish | 2.3.2 |
| G14 | `BellmanConformalPredictor` does not recover after a break | Late coverage 0.518 ± 0.004 for a 0.90 target; 0 of 200 paths recover | Wrong | 2.4.0 (real implementation, Q4) |
| G16 | Code blocks in `api/lag_selection.md` and `api/stationarity.md` fail (also C08) | 5 of 6 blocks raise `ImportError`; the sixth raises `NameError` | Docs | 2.3.1 |
| G17 | The README's Mermaid diagram routes PASS to "Deploy" | Confirmed. The gate gives a leak-free AR(1) model HALT and pure noise PASS, five seeds each | Docs | 2.3.1 |
| G18 | `import temporalcv` loads statsmodels and pandas eagerly (partly) | statsmodels, pandas, patsy and dateutil load; the first loader is `bagging/strategies/residual_bootstrap.py:35`, not the lines G cites | Polish | 3.0.0 (with E11) |
| S1 | `compare_multiple_models` tests one-sided after choosing the winner (G04 §2.6) | §1 S1 | Wrong | 2.3.2 |
| E3 | `gw_test` at h > 1 (G04 §2.2) | §2 E3 | Wrong | 2.3.2 (h = 1); 2.4.0 (h > 1) |
| S16 | The α-space ACI prototype (G04 §1.2) | §1 S16; chosen by the owner (Q5) | — | 2.4.0 |
| — | EWC and fixed-b prototypes for #56 (G04 §2.7) | Size at ρ = 0.9, n = 500 falls from 33% to 10% and 9% (G's CSV; not re-run) | — | 2.4.0 (options, D8) |
| — | A specification for #57: `check_buffered_splitter`, `buffered_two_sided` (G03) | Adopted as the starting point of the #57 design | — | 2.4.0 |
| — | Tiered exports; matplotlib to a `[viz]` extra; split the large modules; retire `guardrails.py` (G03) | matplotlib is imported only under `viz/` (verified) | — | 3.0.0; `guardrails.py` in 2.4.0 (Q4) |
| — | Private repo G shares the PT variance bug (`pt.jl:297`), the non-PSD HAC and a cube-root bug (G05 D-02, D-03) | `pt.jl:297` verified | — | Other repositories (14 §5) |
| — | double_ml_time_series duplicates `long_run_covariance` and carries comments from before the embargo fix (G05 D-04) | Not re-run | — | Other repositories (14 §5) |

G's other experimental claims are settled in §2: the circular-shift permutation (E6), `gate_synthetic_ar1` at h > 1 (E7), the MC-SS threshold (E8) and lag 0 (E14).

## 7. Claims not adopted

Each row is a claim of the Codex or Gemini audit that this pass tested and did not adopt, or adopted only in part. The **Settled in** column points to the evidence. Claims of Claude's audit that did not survive are listed in §10. G05 D-05 and D-06 concern material outside this repository and are out of scope here.

### From the Gemini audit

| Claim | Source | Settled in | What was found instead |
|---|---|---|---|
| A circular shift of y "restores calibration" in the signal gate | G04:152-163 (B-16) | E6 | HALTs 6.8–8.4% under every null, because the minimum shift is 15. Drawn from the whole cyclic group, the shift is near the exact level; it goes to the backlog until its power is measured |
| Demote the signal gate from HALT to WARN | G04 B-16 | E6; D6 | The gate is conservative, not oversized. HALT stays, with the wording of `930c86a` |
| Rewrite `pp_test` in-house as a true Phillips–Perron test (about 20 lines) | G09 | S17 | G's own probe shows a correct PP test at 39.6% and 98.0% size on IMA(1,1) data. Delegate to arch (Q2) |
| Repair SPA in-house, with arch as a parity oracle only | G04:113; G07:89 | E5; Q2 | A correct in-house version would have to copy arch's re-studentization. Delegate |
| Replace the wild cluster bootstrap p-value with a restricted wild-t | G04:144-145 | E2 | Cannot reject at G = 5 with Rademacher weights (size 0.004); over-rejects with Webb weights (0.064, 0.108). The current p-value with corrected Webb points is kept |
| Centre the wild-bootstrap draws to build the interval | G04:144-145 | E2 | The centred percentile interval covers 0.820–0.902 at G ≤ 12. The Student t over clusters is adopted |
| DM at h > 1 through `hac.py` with Bartlett weights at bandwidth h−1 | G03:122 | E1 | That is today's estimator with another divisor, oversized at every n (0.072–0.108 at n = 1,000). The rectangular window, as in R, is adopted |
| GW at h > 1 with Bartlett weights at h−1 | G04 §2.2 | E3; P2 | The diagnosis is adopted. Bartlett weights reach 7.7–8.6% at n = 2,000; the rectangular window the paper implies is adopted |
| Fix encompassing at h > 1 with a Bartlett sandwich | G04:118 (also C04:216) | E4 | Rejects 8.6–20.5%. MHLN is adopted |
| The 3-class PT variance comes from Pesaran–Timmermann (2009) | G04:123 | P3 | The delta-method variance is the 1992 paper's §2. The 2009 paper is a different test. G's "Eq. 8" is Eq. 6 |
| `PurgedKFold` and the purged splitters are "verified mathematically sound" | G04:178 | P4; E15 | The embargo overlaps the purge band instead of following it, and is one row too large in 146 of 2,418 configurations |
| `persistence.py` is "verified mathematically sound" | G04:178 | E8 | MC-SS ranks an inflated forecast above the MAE-optimal one in all seven designs |
| The README's default MC-SS threshold is "threshold leakage" | G08:28 | E8 | The threshold depends on the test window, but no model sees it. The README is changed to pass a training threshold; the word "leakage" is not adopted |
| `gate_synthetic_ar1` has "a massive blind spot for h > 1 leakage" | G04:166 (B-20) | E7 | The ratios are right. A horizon-aware gate misses the one-row peek that the current gate catches, so no blind spot is shown |
| Add lag 0 to the lag-selection code in 2.3.1 | G04:171 (B-17) | E14 | Adopted, but in 2.3.2: lag 0 changes `suggest_cv_gap` on white noise, and 2.3.1 changes no number beyond lag selection's repair |
| `np.ones(100)` reaches −inf at lag 4 | G04 | S4 | A mix of finite and −inf values, with lag 3. The pair "lag 4, gap 3" is possible (E14) |
| Keep `numpy>=1.21` in the core | G03:81 | S21; E10 | 32 of 78 conformal tests fail at numpy 1.21 |
| A numpy/scipy/scikit-learn core would import "~5× faster" | G03:75-81 | E11 | At most 1.3–1.7 times faster |
| Set mypy's `python_version` to "3.12" | G03 | S10 | It would hide 3.10 and 3.11 incompatibilities. Delete the pin |
| 22 `myst.xref_missing` warnings; the strict docs build fails | G01; G08:18, :103 | S3; W4 | 0 locally and 0 in the GitHub Pages workflow. The Read the Docs builds do fail, but on an empty EPUB `version`; their logs show 0–3 `xref_missing` |
| statsmodels 0.16 has shipped; statsmodels has no PT test | G06 | S2; W2 | 0.15.0 is the latest release, and it ships `pesaran_timmermann` |
| Checkpoint names allow path traversal | G02 | S12 | Not on POSIX. A minor Windows item |
| Deprecate or delete `TimeSeriesCrossValidator` | G02 C-01; G03:54 | S15; S25 | double_ml_time_series uses the class 31 times. Fix the defect; do not deprecate in 2.x |
| The `4(T/100)^(2/9)` rule is "NW94's rule" for the bandwidth | G07 L-04 | S14; P1 | It is NW94's pilot lag. The attribution to NW94 is right; "rule for the bandwidth" is not |
| Use scikit-learn's argument order in 3.0 | G03:132-133 | D3 | Keyword-only arrays, so that no order can be swapped |
| New methods for 2.4 and 3.0: `mcs_test`; PID, weighted and AcMCP conformal; the Deflated Sharpe Ratio and PBO; HV-block CV; a further list for 3.0 | G06:95; G07:90; G09:61, :75 | Q2 | Backlog (14 §7): no new method enters without a consumer. MCS comes as an arch wrapper in 2.4.0; EWC and fixed-b (#56) are adopted as options (D8) |
| Extract `benchmarks/` and `compare/` into companion packages; prune the trading metrics | G03:56-63 | Q2 | Not scheduled. 3.0.0 takes the tiered exports and the `[viz]` extra (§6) |
| Upstream double_ml_time_series's Driscoll–Kraay estimator | G05 D-04 | Q2 | No consumer in temporalcv |
| Archive private repo G | G05 D-02/D-03 | Owner | Deferred by the owner (14 §8). The PT variance bug at `pt.jl:297` is recorded (§6) |
| `aeon` 1.6.0 offers `SlidingWindowSplitter`, `ForecastingGridSearchCV`, `ConformalIntervals` and others | G06:29 | W2 | aeon 1.6.0's forecasting module exports three classes, and no path in its tree matches a splitter or conformal name. The names listed are sktime's |
| ConformalPrediction.jl has a JOSS paper, DOI 10.21105/joss.02704 | G06:64; G09:82 | W2 | That DOI is MLJ (Blaom et al. 2020). No JOSS paper for ConformalPrediction.jl was found |
| JOSS readiness rubric | G09 | W3 | The rubric omits four 2026 requirements: evidence of research use, six months of public development spread over that time, an AI usage disclosure, and a "build vs. contribute" justification |
| Meyer et al. (2025) describe three kinds of leakage, including "temporal hindsight bias" | G07:49 | W5 | The paper names two: direct and indirect information leakage. "Hindsight" does not occur in its text |
| Bellman conformal is "ICLR 2025" | G07:64 | P6 | No version of arXiv 2402.05203 carries a venue |
| Changepoint thresholds use multipliers 0.85 / 1.15 | G02 | E9a G2 | The finding holds with 0.5 / 1.5 |

Smaller citation slips, none of which changes a finding: `statistical_tests.py:424` for the Andrews label (it is at `:488`); `residual_bootstrap` said to use `AutoReg` (it imports `STL`); "34% → 11% / 10%" in G07 against 33.0% → 10.2% / 9.4% in G's own CSV.

### From the Codex audit

| Claim | Source | Settled in | What was found instead |
|---|---|---|---|
| "The first maintenance release should address incorrect numerical results" | X `README.md:3` | Q3 | 2.3.1 changes no number beyond lag selection; the numeric fixes are 2.3.2. X08:3 itself proposes this order |
| The README call is "fixed or materially improved"; the gate wording is "partially resolved" | X01 | 14 §1 rows 10, 13, 14 | The README quick start HALTs and its `mase` call raises; about 30 user-facing sites still say "leakage". Both stay blockers |
| Lead with "Backtesting and statistical evaluation for time-series ML" | X09 | Q1; Q2 | Not adopted as stated. temporalcv is research software that delegates; the wording is left to the 2.4.0 documentation work |
| Gaps and test sizes are exact in 48 configurations | X03:124 | E15 | True for those 48. The failing configurations of `WalkForwardCV` and `TimeSeriesCrossValidator` lie outside them |
| A constant series gives lag 1, with all criteria −inf | X02 ENG-01 | S4 | True for `zeros(100)` only |

Smaller citation slips: `gates.py:218` is a section banner (`_clone_model` is at `:223`); `viz/gates.py:177` points at the colour map rather than `:186` and `:214`; `simulators.py:183` falls inside `simulate_arma`. X01 calls PR #60 open, while X09 cites its merge commit.

## 8. One severity scale

The three audits use different scales:
- **C:** blocker, fix-recommended, minor-observation, accepted-as-design.
- **X:** High, Medium, Low, by the risk of a wrong scientific conclusion.
- **G:** P0–P2, plus blocker/fix-recommended labels in G02 and letter grades in its README. G's labels are not consistent with each other: C-06 is fix-recommended at G02:103 but P0 at G09:32.

Eight severity disagreements came from mixing two questions. The merged roadmap separates them:
- **Severity is what the defect does.** The top level is a silently wrong number or decision in a released, documented function. Below it: a wrong result that raises or warns; misleading documentation; and polish.
- **Placement is severity weighted by exposure.** A defect in something a known consumer calls (S23) ships first. A defect of the same severity in an unused function waits for the release that repairs it properly and replicates it (Q4).

Under this rule the following move up to the top severity:

| Defect | C before | X | G | Now |
|---|---|---|---|---|
| Split conformal rank (C04 STAT-14) | fix-recommended | High | P1 | blocker; placed in 2.3.2 |
| ACI in y-units (C04 STAT-12) | fix-recommended | High | P0 | blocker; placed in 2.4.0 (a rewrite) |
| CW with absolute loss (C04 STAT-23) | minor | High | P1 | blocker; placed in 2.3.2 (reject the option) |
| Input shape (C03 CODE-05) | fix-recommended | High | — | blocker; placed in 2.3.2 |
| `expanding=False` (C05 CVG-05) | fix-recommended | — | blocker | blocker; a warning in 2.3.1, the fix in 2.3.2 |
| `pp_test` is DF(0) (C04 STAT-20) | fix-recommended | — | P0 | blocker; placed in 2.4.0 (arch wrapper; no consumer) |
| Bellman coverage (C04 STAT-12) | fix-recommended | High | P0 | blocker; placed in 2.4.0 (real implementation; no consumer) |
| NaN passes the gates (G02 C-06) | 2.4.0 validator | — | P0 / fix-recommended | blocker; placed in 2.3.1 (fail-closed gates) |

## 9. What none of the three audits examined

### Found only by this pass

No audit reported these. Each is placed in [14 §2](14_roadmap.md#2-releases):
- **Read the Docs serves the 1.0.0 docs** at both URLs, because every build since 2026-04-29 has failed, and its project is linked to a repository that returns 404 (W4). Every README link to the docs leads there. 2.3.1.
- **`detect_changepoints_pelt` places every breakpoint on a multiple of 5**, ruptures' default `jump` (R1 row 36). 2.3.2.
- **`dm_test`, `cw_test` and `pt_test` form p-values as `1 − cdf`,** so a p-value below about 1e-16 becomes 0 (E13). 2.3.2, polish.
- **Few, unequal, skewed clusters over-reject** in the wild cluster bootstrap whatever the method, the Student t included: 0.082–0.086 at G = 8–20 (E2). 2.3.2, docs.
- **The Gaussian oracle fails `gate_theoretical_bounds`** 13–15% of the time at n = 200 (E7). 2.4.0, with the sampling margin.
- **`PurgedWalkForward`'s automatic `test_size` ignores `purge_gap`,** so 467 of 1,879 auto-sized configurations raise where an explicit size would fit (E15). It raises, so nothing is silent. 2.3.2, polish.
- **Test-only dependency floors:** `hypothesis>=6.0` lacks `DrawFn`, and `tests/benchmarks` needs pytest-benchmark, which is not declared for tests (E10). 2.3.1, with the floors.
- **`docs/tutorials/failure_cases.md:220-223` quotes stale MAEs** (0.52 / 0.77) (E9b X16). 2.3.1.
- **Who calls what** (S23): no local consumer calls a statistical test, conformal class, bagger, metric or benchmark. That map sets the placements of §8.
- **An outside repository vendors the owner's eval-toolkit,** whose purged splitter is adapted from temporalcv (W1). Whether that copy carries the embargo floor of S19 was not checked.

### Not examined by anyone, this pass included

- **Power.** The repaired tests at h > 1 (E1, E3, E4) were sized but not compared for power. Neither was the full-group circular shift (E6).
- **Floors on other interpreters.** The declared floors on Python 3.11 and 3.12, and `statsmodels>=0.14` itself (E10).
- **Input dtypes.** No audit and no experiment passed float32 input; none of the three audits mentions it.
- **Platforms.** Every experiment of this pass ran on Linux x86-64. CI covers Windows for Python 3.11 and 3.12 only (`.github/workflows/ci.yml:15-19`).
- **The published tables.** R1 names a table for every forecast-comparison test, but the HLN (1997), GW, Clark–West and Harvey-thesis tables were not run against the current or the repaired code. The PT (1992) scan and Nelson–Plosser (1982) Table 5 were not read.
- **Primary texts.** The published GW (2006), HLN (1998) and Clark–West (2007) articles; AFML (HTTP 403); the page of Lobato (2001) that holds the critical values (P7).
- **The code after the audited commit.** Every script ran at `55b87d9`. PR #60, merged as `e0d6106` on 2026-12-08, changes the automatic bandwidth and block length at perfect-cube sample sizes (both C04 and X03 found the bug). Any replication row that depends on them must be rerun at the release commit.
- **Exposure outside the repositories read.** Analyses kept outside double_ml_time_series (S25), the owner's other research (Q6) and the outside users (Q7) are not named, so their exposure to any defect here is unknown.
- **Read the Docs settings.** Automation rules, redirects and the webhook need admin access (C09:415). Only the public API was read (W4).

## 10. Corrections to the Claude audit

Every item below has a dated note, "Correction, 2026-12-08" or "Note, 2026-12-08", under the finding it concerns. The note links back to this section. The finding's original text is left as it was written.

### Conclusions or recommendations that changed

| Finding | Correction | Settled in |
|---|---|---|
| C02, row H1 (repository identity) | The second push URL is not a deliberate mirror: the hub records the mirror as abandoned on 2026-06-13 | S18 |
| C02, row M11 (`fail_on_warning`) | "FIXED" hid a regression. The setting stopped every later Read the Docs build, and RTD still serves the 1.0.0 docs | W4 |
| C03 CODE-05 | The gates were not examined, and NaN does more harm there: it turns HALT into PASS in five functions | E9a G8 |
| C04 STAT-01 | The one-sided critical values (3.83 / 5.29 / 8.59) are slightly off. Use Lobato's table for two-sided tests and the recorded simulation for one-sided ones | S8; P7 |
| C04 STAT-03 | The demeaning fix covers only h = 1. `gw_test` also needs `h`, instruments dated at the origin, and a rectangular HAC | E3 |
| C04 STAT-04 | The values listed are the amounts the bootstrap subtracts, not Hansen's μ̂. Delegate to arch | P5; E5; Q2 |
| C04 STAT-05 | The first remedy, a Bartlett sandwich at h−1, rejects 8.6–20.5% under the null. Use MHLN | E4 |
| C04 STAT-06 | Of the two interval options, only the Student t over clusters covers. The centred percentile interval under-covers | E2 |
| C04 STAT-07 | R does not fall back to Bartlett on a negative variance: it warns and reruns at h = 1 | E1 |
| C04 STAT-12 | The recommended scaled quantile tracking is not adopted. The owner chose α-space ACI | S16; Q5 |
| C04 STAT-18 | "Finite garbage, lag 5" is one of several floating-point outcomes. The docstrings that promise p = 0 are false, and lag 0 is added in 2.3.2 | S4; E14 |
| C04 STAT-27 | The 1e-10 tolerance holds for the statistic, not for p-values formed as `1 − cdf` | E13 |
| C04, guarantee audit (`compare_multiple_models`) | "Valid if conservative" is wrong: the family-wise error is 0.113 with two models | S1 |
| C05 CVG-03 | A circular shift of X is not exact when X and y are both persistent. The new outcome vocabulary is not adopted for 2.x; HALT stays | E6; D6 |
| C05 CVG-05 | Two facts were missed: `min_train_size` is not enforced, and double_ml_time_series exposes the mode as "sliding". Placement moved forward to 2.3.1 and 2.3.2 | S25; E15 |
| C05 CVG-08 | Even the Gaussian oracle HALTs 13–15% of the time at n = 200 | E7 |
| C06 TEST-01 | `rtol≈1e-6` is 10⁴ times looser than needed, and p-values need an absolute tolerance | E13 |
| C07 CI-05 | Python 3.10 is dropped in 3.0.0, not 2.4.0 | D4 |
| C07 CI-08 | Read the Docs does not serve `main`: both RTD URLs serve the 1.0.0 docs | W4 |
| C08 DOC-16 | RTD's `stable` points at 2.2.1 in its settings but serves 1.0.0 | W4 |
| C09 CLAR-09 | The same. RTD cannot be the canonical home until it is relinked to the repository and its build passes | W4 |
| C11 EXT-02 | The 3-class PT is repaired and replicated, not kept as an exploratory extension | Q4; P3 |
| C12 LIT-01 | The critical values 5.25 and 9.80 are wrong; only 6.74 was right | S8; P7 |
| C12 LIT-02 | The proposed default, a scaled tracker, is superseded by α-space ACI | S16; Q5 |
| C12 LIT-04 | EWC is added as an option, not made the default | D8 |

### Severity raised to blocker (§8)

Each has a note giving the reason and the placement:
- C03 CODE-05: input shape (S6), and NaN in the gates (E9a G8).
- C04 STAT-12: ACI, and the Bellman predictor that the same finding covers.
- C04 STAT-14 and C06 TEST-02: the split-conformal rank (S9, D5).
- C04 STAT-20: `pp_test` (S17).
- C04 STAT-23: CW with absolute loss (S5).
- C05 CVG-05: `expanding=False` (S25).

### Confirmed, with evidence added

The conclusion stands; the note adds the new measurement:
- C04 STAT-22 (P1).
- C05 CVG-06 (E15).
- C05 CVG-11 (E8).
- C05 CVG-12 (P4).
- C05 CVG-25 (E7).
- C06 TEST-10 (E10).
- C11 EXT-03 (E5).
- C11 EXT-05 (S17).

### Slips of this pass

This pass kept a working inventory of each other audit's claims, in scratch files that are not part of this folder. Two of its remarks were wrong:
- **It called G's "lag 4, gap 3" pair impossible.** E14 shows that the pair is possible: `select_lag_bic(max_lag=5)` gives 4, while `suggest_cv_gap` uses the default `max_lag` and gets 3. Recorded in `evidence/gates/RESULTS.md`.
- **It suspected that Nixtla's `conformalforecast` was a confusion with the R package `conformalForecast`.** Both exist; the Python package was uploaded on 2026-10-14, as G said (W2).

## Evidence

[evidence/README.md](evidence/README.md) lists every script, its output file, the environment and the command to rerun it.
