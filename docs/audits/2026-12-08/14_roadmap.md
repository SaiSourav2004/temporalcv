# 14 · Roadmap

> **Commit audited:** `55b87d9`, with the PR actions of 2026-12-08 applied ([15](15_open_prs_review.md)). **Auditor:** Claude (main thread).
> **Revised 2026-12-08** after the cross-audit synthesis ([16](16_cross_audit_synthesis.md)). This version replaces the first one. It merges the findings of the Claude, Codex and Gemini audits, and orders them by the owner's answers in [16 §5](16_cross_audit_synthesis.md#5-owner-decisions).
> **GitHub writes so far:** the PR actions recorded in 15, and two issues filed on 2026-12-08: temporalcv [#62](https://github.com/brandon-behring/temporalcv/issues/62) and double_ml_time_series [#119](https://github.com/brandon-behring/double_ml_time_series/issues/119). Nothing else in this file has been filed.

## Summary

This is the merged roadmap after three audits of `55b87d9` (Claude, Codex and Gemini) and the synthesis that settled their disagreements ([16](16_cross_audit_synthesis.md)). It orders the work into four releases, without dates (D10):

- **2.3.1, now: 19 items.**
  - Release `main`, which repairs the lag selection that PyPI 2.3.0 gets wrong under statsmodels 0.15.
  - Make the gates fail closed, NaN included.
  - Warn wherever a splitter delivers less than it was asked for.
  - Correct the dependency floors.
  - Repair the README, the quickstart and Read the Docs, which has served the 1.0.0 docs since April.

  No number changes beyond lag selection.
- **2.3.2, about two weeks later: 33 small numeric fixes,** 26 of them silently wrong numbers or decisions. Each ships with a reference test and its old and new values in the CHANGELOG. They include:
  - the self-normalized DM and CW, the 2-class PT, GW at h = 1, encompassing at h > 1, the wild cluster bootstrap, CRPS and split conformal;
  - `compare_multiple_models`;
  - the sliding window and the splitters' size contracts;
  - lag 0;
  - eleven fixes that came from the Codex and Gemini audits (16 §6).
- **2.4.0: rewrites, delegation and the first replication suite.**
  - SPA, RC, MCS and PP become arch wrappers.
  - α-space ACI and a Bellman predictor written from the paper.
  - GW and DM at h > 1.
  - The 3-class PT.
  - The M4 benchmark rerun on official origins.
  - A documentation runner.
  - The first examples that reproduce published numbers (16 R1).
- **3.0.0: API coherence.** Keyword-only array arguments, one HAC, tiered exports, a `[viz]` extra, and the end of Python 3.10.

Six principles, from the owner's answers, govern the order (below). A blocker table (§1), PR dispositions (§3), ready-to-file issues (§4) and follow-ups in other repositories (§5) complete the plan. JOSS is optional (Citability).

## Principles

These come from the owner's answers (16 §5) and the severity rule (16 §8):

1. **temporalcv is research software** (Q1). A correct method with a reference test outranks polish and pruning.
2. **The replication rule** (Q4). A public statistical method keeps its place only if an example reproduces a published number, or the output of an independent implementation. The example is at once a test, a documentation page and the method's first consumer. The replication map is in 16 §4 (R1).
3. **Focus and delegate** (Q2). Where arch or statsmodels implements a method correctly, temporalcv wraps it and checks parity rather than maintaining its own copy. No new method enters without a consumer.
4. **Severity is what a defect does; placement is severity weighted by exposure** (16 §8). Whatever a known consumer calls ships first (16 S23).
5. **Numbers change only in releases that say so** (Q3):
   - 2.3.1 changes no numbers beyond lag selection.
   - 2.3.2 carries the small numeric fixes, each with its old and new values in the CHANGELOG.
   - 2.4.0 carries the rewrites.
6. **The roadmap gives an order, not dates** (D10).

## 1. Canonical blocker list (after deduplication)

There are 24 blocker rows across the audit files. They describe 16 distinct defects; LIT-02 (ACI) is downgraded below, under *Severity disagreements*. "Main ✓" means the main thread reproduced the defect independently of the auditor's probe (`$S/main/verify/blockers.py`, `blockers2.py`, the R rerun and the README run). "Refuter" is the Phase 3 verdict.

> **Revised 2026-12-08.** The scripts named here are now in [evidence/phase2_verify/](evidence/README.md) and [evidence/refuter/](evidence/README.md). The release column of this table is superseded by §2, and the "Severity disagreements" paragraph below is superseded by the single severity scale of [16 §8](16_cross_audit_synthesis.md#8-one-severity-scale). The table after this one lists the defects the cross-audit pass added.

| # | Defect | Canonical | Also reported as | Main ✓ evidence | Refuter |
|---|---|---|---|---|---|
| 1 | PyPI 2.3.0 + statsmodels 0.15: lag selection returns 1 silently | [01 BASE-01](01_baseline_evidence.md) | 07 CI-01, 10 ECO-02 | AIC/BIC criteria `{1: inf, 2: inf, 3: inf}` → lag 1; main → lag 2 | PARTLY: default `bic`/`aic` paths and `suggest_cv_gap` (gap falls back to `horizon`); `method="pacf"` unaffected |
| 2 | Self-normalized DM/CW: no √n; wrong critical values | [04 STAT-01](04_methodology_statistical_core.md) | 12 LIT-01 | size 0.000 at n=100 and 400; power 0.003 vs HAC-DM 0.67 | CONFIRMED: size 0/2000 at n=100/400/1600; power falls with n |
| 3 | `pt_test` adds V(P*) instead of subtracting | 04 STAT-02 | 11 EXT-02 | size 0.009 vs 0.043 for the PT-1992 formula (2,000 reps) | CONFIRMED: size 0.8–1.1% (balanced), 0.1–0.6% (unbalanced) |
| 4 | `gw_test` demeans d before forming h_t·d_t | 04 STAT-03 | 12 LIT-01 | rejection 0.027 against a pure unconditional gap where DM rejects 1.000 | CONFIRMED: rejects 1–2.5% vs 91–100% for GW-2006 and DM |
| 5 | `spa_test` recentres in the wrong direction; labels swapped | 04 STAT-04 | 11 EXT-03 | clearly better model: p = 0.488 (the "consistent" label gives 0.0) | CONFIRMED, **worse**: main p never rejects (0/300); "lower" over-rejects 11%; statistic √n too large |
| 6 | `forecast_encompassing_test` h>1 is not scale-invariant | 04 STAT-05 | — | h=3: p = 0 / 0.16 / 0.9999 at data scales 1 / 10 / 1000 | CONFIRMED, **worse**: t = 722,479 / 152.8 / 0.015 at scale 0.01 / 1 / 100 (statsmodels 14.50); 84% false rejection at scale 1 |
| 7 | `wild_cluster_bootstrap` CI is centred at 0; Webb variance is 7/6 | 04 STAT-06 | 12 LIT-01 | folds ≈ 10 give CI (−7.50, 6.93); weight variance 1.1667 | CONFIRMED for the CI and weights; the p-value is roughly valid (size 2.9%) |
| 8 | `compute_crps` returns mean √(2·CRPS) and is improper | [05 CVG-01](05_methodology_cv_gates_metrics.md) | 12 LIT-01 | 0.684 vs exact 0.2337; expected score minimised at σ≈0.7, not 1 | CONFIRMED: minimised at σ≈0.75 for a true σ=1 |
| 9 | `run_gates_stratified(regimes="auto")` HALTs the oracle forecast | 05 CVG-02 | — | 32 of 50 seeds, AR(1) φ=0.5 | CONFIRMED: HALT 58–100% (100% for φ≥0.9) |
| 10 | The signal gate is presented as a leakage detector | 05 CVG-03 | 08 DOC-01, 12 LIT-05, 09 CLAR-02, 02 (B1 residue: 33 hits in 22 files) | design: code and SPEC say "investigate"; ~30 user-facing sites say "leakage" | CONFIRMED: HALT 100% for a legitimate Ridge at φ≥0.5; the docstring and README table are honest, the tutorials are not |
| 11 | Gate aggregation fails open: all-SKIP ⇒ "PASS"; `status` is a `str`, not a `GateStatus` | [03 CODE-02](03_code_quality_and_api.md) | 08 DOC-08 | `run_gates(all SKIP).status == 'PASS'`; `… == GateStatus.HALT` is `False` for a HALT report | CONFIRMED, **worse**: an empty report is also PASS; ≥5 docs have checks that silently never or always fire |
| 12 | The R "reference" CSV is not the R script's output | [06 TEST-01](06_tests.md) | 08 DOC-05 (evidence page overstated) | regenerated with R 4.5.2 / forecast 9.0.2: all six statistics and p-values differ | CONFIRMED: also one sign flip, two changed decisions and a column the script never writes; impact on validation claims, not inference |
| 13 | README code: the quick start HALTs; the `mase` call crashes | [08 DOC-02](08_docs_accuracy.md) | — | `mase(actual, predicted, y_train)` raises `ValueError` (signature `(predictions, actuals, naive_mae)`) | CONFIRMED |
| 14 | Quickstart: Step 2 raises; "persistence" is a zero forecast | 08 DOC-03 | Codex 05-documentation-and-examples | auditor D's runner output and the Codex audit agree; not re-run by the main thread | CONFIRMED: Step 4 goes from p<1e-4 to p=0.23 against true persistence |
| 15 | `n_shuffles` too small for the gate ever to HALT (tutorial uses 5; 19 also cannot) | 08 DOC-04 | 05 CVG-27 | by construction: the smallest p-value is 1/(n_shuffles+1) ≥ α | CONFIRMED: 20/20 PASS on blatant leakage at 5 or 19 shuffles; `method="effect_size"` can HALT |
| 16 | README feature table: wrong sktime/Darts cells; omits statsmodels, arch, MAPIE | [11 EXT-01](11_external_landscape.md) | — | not re-run (auditor E ran the tools) | not submitted |

**Refuter adjustments.** The Phase 3 refuter (`evidence/refuter/verdicts.md`) did not refute any claim. It found #5, #6 and #11 worse than stated, narrowed #1 and #7, and rated #12 as a validation-claim defect rather than an inferential one. Ranks are unchanged.

**Severity disagreements** (superseded by [16 §8](16_cross_audit_synthesis.md#8-one-severity-scale), which raises both items below to blocker). I record the original reasoning rather than deleting it:
- **ACI scale dependence (#55).** 04 STAT-12 rates it fix-recommended. 12 LIT-02 rates it blocker. I kept fix-recommended, high priority, because the defect is slow convergence and a misattribution, not a guarantee that fails. The refuter agrees: coverage is 0.90 / 0.84 / 0.54 across y-scales under a variance shift, but 0.900 vs 0.909 on iid data. C2's demonstration gives coverage 0.586 for a 0.90 target at y-scale 100.
- **Split conformal order statistic.** 04 STAT-14 and 06 TEST-02 rate it fix-recommended. The parallel Codex audit leads its README with it. At moderate n it over-covers (conservative). When ⌈(n+1)(1−α)⌉ > n, that is n < 19 at α = 0.05, it under-covers silently (10/11 = 90.9% for a 95% target, main ✓; the refuter measured 0.909–0.938 for n = 10–18).

**Added by the cross-audit pass** (16 §1, §2, §6, §8, R1). These are silently wrong numbers or decisions not in the table above. The first eight are the severity raises of 16 §8:

| # | Defect | Source | Release |
|---|---|---|---|
| 17 | Split conformal uses the wrong rank, and a finite interval when the rank exceeds n | C04 STAT-14; 16 S9 | 2.3.2 |
| 18 | `AdaptiveConformalPredictor` adapts in the units of y | C04 STAT-12; 16 S16 | 2.4.0 |
| 19 | `BellmanConformalPredictor` covers 0.518 after a break, for a 0.90 target | C04 STAT-12; 16 E9a G14 | 2.4.0 |
| 20 | `cw_test(loss="absolute")` depends on the units of y | C04 STAT-23; 16 S5, X1 | 2.3.2 |
| 21 | Metrics broadcast a column vector against a flat target | C03 CODE-05; 16 S6 | 2.3.2 |
| 22 | `TimeSeriesCrossValidator(expanding=False)` never slides, and ignores `min_train_size` | C05 CVG-05; 16 S25; #62 | 2.3.1 (warn); 2.3.2 (fix) |
| 23 | `pp_test` is Dickey–Fuller with zero lags | C04 STAT-20; 16 S17 | 2.4.0 |
| 24 | NaN turns a HALT into PASS in five gate functions | G02 C-06; 16 E9a G8 | 2.3.1 |
| 25 | `compare_multiple_models` tests one-sided after choosing the winner: family-wise error 0.113 | 16 S1 | 2.3.2 |
| 26 | `WalkForwardCV` returns fewer folds than `n_splits`, or shorter expanding folds than `window_size`, without a warning | C05 CVG-06; 16 E15 | 2.3.1 (warn); 2.3.2 (raise) |
| 27 | `gw_test` rejects 87–100% under the null at h = 4 | G04 §2.2; 16 E3 | 2.3.2 (h = 1); 2.4.0 (h > 1) |
| 28 | The M4 table scores 94.7% of series before the official origin | X04 BENCH-01; 16 S7 | 2.3.1 (note); 2.4.0 (rerun) |
| 29 | The comparison runner ranks direction accuracy as if lower were better | X02 ENG-02; 16 X2 | 2.3.2 |
| 30 | The clone fallback makes gap sensitivity depend on the order of experiments | X02 ENG-04; 16 X3 | 2.3.2 |
| 31 | Block influence never deletes the last `n mod h` rows | X02 ENG-05; 16 X4 | 2.3.2 |
| 32 | A shared `FeatureBagging` object changes an already fitted bagger | X02 ENG-10; 16 X5 | 2.3.2 |
| 33 | Tied probabilities give an order-dependent PR-AUC | X02 ENG-11; 16 X6 | 2.3.2 |
| 34 | Regime indicators flag rows when no break exists, and invert for a negative mean | X02 ENG-12; G02; 16 X7, G2 | 2.3.2 |
| 35 | PELT's `"bic"` penalty ignores the variance, and every breakpoint lies on a multiple of 5 | G04 B-18; 16 G1; R1 row 36 | 2.3.2 |
| 36 | A zero prediction counts as a hit; max drawdown misses a first-period loss | 16 G3, G4 | 2.3.2 |
| 37 | `check_against_ar1_bounds` WARNs on an exact oracle 97% of the time | 16 G9 | 2.3.2 |
| 38 | The bagger draws child seeds and never uses them | 16 G10 | 2.3.2 |
| 39 | `BootstrapUncertainty` covers 92.45% for a 95% target | 16 G6 | 2.3.2 (draws); 2.4.0 (method) |
| 40 | `ResidualBootstrap` attenuates the AR slope | G04 B-20; 16 G5 | 2.4.0 |
| 41 | The benchmark pools series before DM, and uses a seasonal period of 12 for every frequency | X04 BENCH-02, -03; 16 X11, X12 | 2.4.0 |
| 42 | AIC and BIC never consider lag 0, so the CV gap on white noise is too large | G04 B-17; 16 E14 | 2.3.2 |

## 2. Releases

Every item has an acceptance line: the check that must pass before it counts as done.

### 2.3.1: now

No numeric change beyond lag selection.

| Item | Source | Acceptance |
|---|---|---|
| Merge PR #61; release `main` (#54, #60, #61) | C01 BASE-01; 15 | In a clean environment with statsmodels 0.15, the 2.3.1 wheel selects lag 2 for an AR(2) series (the BASE-01 reproduction) |
| #52: reject near-zero-variance input, then guard against non-finite criteria | 16 S4 | Every case in `evidence/resolve/r1_lag52_cw_shape.py` (zeros, ones, constant 5.0, 1e6, constant plus 1e-12 noise) raises `ValueError`; AR(1)–AR(3) selections are unchanged |
| Lag-selection docstrings: say that AIC and BIC try lags 1 to `max_lag` | C04 STAT-18; 16 E14 | The docstrings at `lag_selection.py:190` and `:282` describe the lags the code tries. No selected lag changes |
| Gates fail closed: an all-SKIP or empty report is not PASS; `GateStatus(str, Enum)`; NaN and inf inputs raise in every gate | C03 CODE-02; G02 C-06; 16 E9a | `run_gates([])` is not PASS. Every public `gate_*` raises `ValueError` on NaN and on inf. Both `status == "HALT"` and `status == GateStatus.HALT` hold for a HALT |
| `NestedCVResult.to_dict()` with an `np.int64` index | G02 C-04; 16 E9a | `json.dumps(result.to_dict())` succeeds |
| `expanding=False` warns that it does not slide in this version | 16 S25; #62 | A warning naming #62 is raised on construction; folds are unchanged |
| Splitters warn when they deliver less than requested: `TimeSeriesCrossValidator` folds shorter than `min_train_size`; `WalkForwardCV` with fewer folds than `n_splits`, or expanding folds shorter than `window_size` | 16 S25, E15; C05 CVG-06; #62 | Over the E15 grids (`evidence/splitters/e15_*.py`), every configuration that violates its size contract emits a warning, and no fold changes. Today none of the 828 + 293 `WalkForwardCV` violations warns. Examples: n = 100, `WalkForwardCV(n_splits=10, window_type="sliding", window_size=50, test_size=10)` gives 5 folds; `window_size=80`, expanding, gives a 50-row first fold |
| Minimal README and quickstart repair: the `mase` call, the `run_gates` import, "✓ Match R" replaced by what is true, a real persistence baseline, `n_shuffles ≥ 99` in the tutorial | C08 DOC-02…04 | Every README and quickstart code block runs under the 2.4.0 doc runner chosen in E12, or under a scripted equivalent now |
| `n_shuffles` validation: warn when `1/(n_shuffles + 1) ≥ α` | C05 CVG-27 | `gate_signal_verification(..., n_shuffles=19, alpha=0.05)` warns |
| Mark the M4 table historical | 16 S7; D7 | `docs/benchmarks.md` and the README carry a note that the table scores 94.7% of series before the official origin |
| Remove the mypy `python_version` pin; `vol="garch"` | 16 S10, S11 | `mypy --strict src/temporalcv` is clean with and without arch installed |
| `CITATION.cff` validates; fix the Romano and Yang citation errors, and TD-005's arXiv id in `.tracking/technical_debt.yaml:76` | X02; G07; 16 E9b X10, W5 | `cffconvert --validate` exits 0. Today it fails with one error, `references[1].conference: 'NeurIPS' is not of type 'object'` (`evidence/claims_codex/x10_citation_cff.out`) |
| sdist includes `/README.md` and `/CHANGELOG.md` | C01 BASE-02 | `python -m build --sdist` and a test run from the unpacked sdist pass |
| Read the Docs builds again: set `version` in `docs/conf.py` (or drop EPUB from `formats`); the owner relinks the RTD project to `brandon-behring/temporalcv` | C07 CI-08; C09 CLAR-09; 16 W4 | The RTD build of the 2.3.1 tag succeeds, and `/en/stable/_static/documentation_options.js` reports `2.3.1`. Today both RTD URLs serve 1.0.0 (`evidence/web/w4_rtd.out`) |
| Documentation that is wrong today: the code blocks of `api/lag_selection.md` and `api/stationarity.md`; the README diagram that routes PASS to "Deploy"; the README's "47.8%" says which MAE it divides by; `docs/tutorials/failure_cases.md:220-223` quotes current MAEs | 16 G16, G17, X16 | The six blocks run. No diagram or sentence presents a PASS as clearance to deploy. The two percentages and the tutorial's MAEs match a fresh run |
| Label `4(T/100)^(2/9)` as Newey and West's (1994) pilot lag, not "Andrews (1991)" or a bandwidth rule | C04 STAT-22; 16 P1, S14; D15 | No docstring or page attributes the rule to Andrews (1991) |
| Declared dependency floors: `numpy>=1.22`, `statsmodels>=0.14`; a `hypothesis` floor that has `DrawFn`; pytest-benchmark declared for tests; a CI job at the floors | C06 TEST-10; C07 CI-04; 16 E10, S21 | A CI job installs the declared floors on Python 3.10 (pandas pinned where statsmodels requires it) and passes the suite. Today numpy 1.21 fails 32 of 78 conformal tests (`evidence/tooling/e10_run_tests.out`) |
| A **Known issues** section naming every function that returns a wrong number | 16 §1, §2, §6 | The list names every 2.3.2 and 2.4.0 item marked as a wrong number below |
| **Release gates** | X08; C14 | A wheel built from the tag installs and passes the suite in a clean environment; the 77 double_ml_time_series golden and factory cases pass on the candidate wheel |

### 2.3.2: about two weeks after 2.3.1

Small numeric fixes. Each ships with a reference test and with its old and new values in the CHANGELOG. **Severity** is the scale of 16 §8: Wrong (a silently wrong number or decision), Raises, Docs, Polish.

| Item | Source | Severity | Acceptance |
|---|---|---|---|
| Self-normalized DM and CW: add the missing √n; two-sided critical values from Lobato's table, one-sided from the recorded simulation | C04 STAT-01; 16 S8, P7; D2 | Wrong | Critical values 5.321 / 6.738 / 9.988 (two-sided) and 3.876 / 5.331 / 8.572 (one-sided). Size at 5% within 2 s.e. of 0.05 on the `phase2_verify` design (today 0 at n = 100 and 400) |
| `pt_test`, 2 classes: subtract V(P*) | C04 STAT-02; C11 EXT-02; D3 | Wrong | Agrees with `statsmodels.stats.diagnostic.pesaran_timmermann` within its O(n⁻²) difference; size at 5% within 2 s.e. of 0.05 (today 0.009) |
| `gw_test` at h = 1: drop the demeaning | C04 STAT-03; 16 E3; D4 | Wrong | On E3's design, size at h = 1 within 2 s.e. of 5%, and a pure unconditional difference is rejected (today 1.0–1.4%) |
| `forecast_encompassing_test` at h > 1: MHLN | C04 STAT-05; 16 E4; D6 | Wrong | The statistic is unchanged when y is scaled by 0.01 and 100; size 4.4–7.4% two-sided on E4's grid |
| `wild_cluster_bootstrap`: Webb points ±√(3/2), ±1, ±√(1/2); a Student t interval over clusters; document that few, unequal, skewed clusters over-reject | C04 STAT-06; 16 E2; D7 | Wrong | Weight variance 1. On E2's DGP1, interval coverage 0.948–0.952 and size 0.044–0.053 at G = 5–12 |
| `compute_crps` returns the CRPS | C05 CVG-01; D8 | Wrong | Equals the Gaussian closed form (0.2337 for C05's case); the expected score is minimised at the true σ |
| `run_gates_stratified(regimes="auto")` does not HALT the oracle forecast | C05 CVG-02; D9 | Wrong | The oracle on AR(1), φ = 0.5, HALTs in fewer than 5% of 50 seeds (today 32 of 50) |
| Split conformal: rank ⌈(n+1)(1−α)⌉; an unbounded interval, with a warning, when the rank exceeds n | C04 STAT-14; C06 TEST-02; 16 S9, §8; D5, D11 | Wrong | With scores 1..n: rank 18 at n = 19, α = 0.1; 90 at n = 99, α = 0.1; 38 at n = 39, α = 0.05. At n = 10, α = 0.05 the interval is infinite and a warning is raised |
| `compare_multiple_models`: two-sided tests with Holm | 16 S1; D21 | Wrong | Family-wise error at most 0.05 + 2 s.e. with 2, 3 and 5 null models (`evidence/resolve/r7_compare_multiple.py`; today 0.113 with two) |
| `cw_test(loss="absolute")` raises | 16 S5, X1; D22 | Wrong | `ValueError`; squared-loss results unchanged |
| A shared input validator for the metrics: shape mismatches, 2-D input and empty input raise | C03 CODE-05; 16 S6; D23 | Wrong | `compute_mae([[0], [2]], [0, 2])` raises; every case of C03's edge probe raises or returns its documented value |
| Misspelled `alternative` and `loss` strings raise | C03 CODE-01; D19 | Wrong | `dm_test(..., alternative="two_sided")` raises `ValueError` naming the accepted values |
| `TimeSeriesCrossValidator(expanding=False)` slides | 16 S25; #62 | Wrong | Over the `r6b_sliding_grid` configurations the training length is fixed and the start moves. The double_ml_time_series golden cases pass |
| Splitters raise on size violations; the embargo is computed exactly and placed after the purge band | 16 E15; C05 CVG-06, CVG-12 | Wrong | Over the E15 grids every violation raises `ValueError`, naming the fold and the size. The embargo removes purge plus embargo rows. The pinned tests and digests are updated with old and new values |
| `PurgedWalkForward`'s automatic `test_size` accounts for `purge_gap` | 16 E15 | Polish | The 467 auto-sized configurations that raise today return valid folds |
| Lag 0 in AIC and BIC selection | 16 E14 | Wrong | BIC selects lag 0 on white noise in at least 90% of E14's runs; on AR(1)–AR(3) data the gap is unchanged in at least 99.9% |
| The comparison runner ranks direction accuracy higher-is-better | 16 X2 | Wrong | The 0.97-accuracy model wins Codex's case |
| Gap sensitivity clones the model or raises; it never fits the caller's object | 16 X3; C03 CODE-06; C05 CVG-23 | Wrong | `gap_range=[0, 2]` and `[2, 0]` give the same MAE per gap |
| Block influence covers the last `n mod h` rows | 16 X4 | Wrong | A spike in row 49 (n = 50, h = 4) flags only the block that contains it |
| `FeatureBagging` keeps no state shared between baggers | 16 X5 | Wrong | Fitting a second bagger leaves the first one's predictions unchanged |
| PR-AUC does not depend on the order of tied scores | 16 X6 | Wrong | Equals scikit-learn's `average_precision_score` on Codex's tied case (0.5) |
| Regime indicators: no row flagged without a break; NaN not labelled DOWN; thresholds that work for a negative mean | 16 X7, G2 | Wrong | A series with no changepoint flags no row; −10 and +10 get the same class |
| PELT: the `"bic"` penalty scaled by the variance; `jump` exposed, default 1 | 16 G1; R1 row 36 | Wrong | White noise gives the same changepoints at scales 0.01, 1 and 100; breakpoints equal ruptures' with `jump=1` |
| Trading metrics: a zero prediction is not a hit; max drawdown counts a first-period loss | 16 G3, G4 | Wrong | An all-zero predictor does not score 1.0; returns [−0.2, 0, 0] give a drawdown of 0.2 |
| `check_against_ar1_bounds` passes the exact oracle | 16 G9 | Wrong | WARN in fewer than 5% of E9a's oracle runs (today 97%) |
| The bagger uses the child seeds it draws | 16 G10 | Wrong | Two fits with the same `random_state` and a stochastic base model give identical predictions |
| `BootstrapUncertainty`: a larger default number of draws | 16 G6 | Wrong | On E9a's design, coverage recovers the 1.7 points that the default 100 draws cost (today 92.45%) |
| p-values from `sf`, not `1 − cdf`, in DM, CW and PT | 16 E13 | Polish | The three E13 rows that fail `rtol=1e-10` today (true p-values near 1e-18) match R to relative 1e-10 |
| The FRED multi-series loader keeps time on the last axis | 16 X13 | Raises | Two aligned series load; misaligned dates raise |
| `load_m3` passes the group name datasetsforecast expects | 16 G12 | Raises | Every M3 subset loads under datasetsforecast 1.1.0 |
| The documentation's code is scanned in CI (AST and `inspect.signature().bind`), and its 36 flagged blocks are fixed | 16 E12; D13 | Docs | The scan flags 0 blocks, and CI fails on a new flag |
| Docstrings and pages: the signal gate's "false positives on persistent series" (E6); "any predictor" in `gate_theoretical_bounds` (E7); MC-SS is not proper, is reported beside MAE, and the README passes a training threshold (E8); the zero start of `simulate_ar` (X8); the Murphy components are approximate (X9) | 16 E6, E7, E8, X8, X9 | Docs | Each sentence named is gone or corrected; the README's MC-SS call passes a threshold computed on training data |
| Doctests run without statsforecast | 16 G13 | Polish | `pytest --doctest-modules` passes without statsforecast installed |

### 2.4.0: rewrites, delegation and the first replication suite

| Item | Source | Severity | Acceptance |
|---|---|---|---|
| SPA, Reality Check, StepM and MCS become wrappers over arch, in an optional `[arch]` extra | C04 STAT-04; C11 EXT-03; 16 E5; Q2; D5, D16 | Wrong | Equal to arch 9.0 on E5's data. White's RC uses `RealityCheck(studentize=False)`. The block length and the MCS rule are chosen and documented. Hansen (2005) Table 2 is reproduced (R1) |
| `pp_test` becomes a wrapper over `arch.unitroot.PhillipsPerron` | C04 STAT-20; 16 S17; D18 | Wrong | Equal to arch on shared data |
| `AdaptiveConformalPredictor` implements α-space ACI: step 0.005, unbounded intervals allowed | C04 STAT-12; C12 LIT-02; 16 S16; Q5 | Wrong | Coverage over S16's design equal at the three unit scales; parity with MAPIE or `conformalForecast` (R1 row 19) |
| `BellmanConformalPredictor` is written from the paper | C04 STAT-12; 16 G14, P6; Q4 | Wrong | Reproduces BCI v1 Table 1 with the authors' data (R1 row 20). The BCI code has no licence: it is run as an oracle, not copied |
| `gw_test` gains `h`: instruments dated at the origin, rectangular HAC truncated at h−1 | 16 E3; D4 | Wrong | Size 2–5% at h = 4 for n = 100 to 2,000 on E3's design; the working paper's Table 1 as target (R1 row 3) |
| `dm_test` at h > 1 uses the rectangular window, as R does; a non-positive variance raises or warns | C04 STAT-07; 16 E1 | Wrong | Equal to R `dm.test(varestimator="acf")` on E1's five data sets to 1e-10 |
| The R reference is regenerated: R's own output committed beside the data | C06 TEST-01; 16 E13; D12 | Docs | The test asserts the statistic to 1e-10 at h = 1 and at h > 1 (after the DM repair), and p-values to an absolute 1e-15 |
| `pt_test` with 3 classes, from Pesaran and Timmermann (1992) §2 | C11 EXT-02; 16 P3; Q4; D3 | Wrong | Reproduces the published 5.44 once the scan's inputs are read (R1 row 5) |
| `gate_theoretical_bounds` gets a margin from the sampling distribution | C05 CVG-08; 16 E7 | Wrong | The Gaussian oracle HALTs in fewer than 5% of runs at n = 200 (today 13–15%) |
| `ResidualBootstrap` keeps the AR slope | 16 G5 | Wrong | Mean slope ratio within 0.05 of 1 on E9a's designs (today 0.611 and 0.325) |
| `BootstrapUncertainty`: a method that covers | 16 G6 | Wrong | Coverage within 1 point of 95% on E9a's design |
| The QS kernel sum is not truncated at the bandwidth | C04 STAT-16; D14 | Wrong | QS matches R `sandwich` (R1 row 12); the covariance is positive semi-definite |
| EWC and fixed-b as options for #56; no default changes | C04 STAT-19; C12 LIT-04; 16 §6; D8 | — | Size within 2 s.e. of nominal at ρ = 0.9, n = 500 on G04 §2.7's design; default outputs unchanged |
| statsmodels 0.16's return types for `adfuller` and `kpss` | C03 CODE-14; D20 | Raises | The suite passes against statsmodels' main branch |
| `guardrails.py` is refactored onto the gates | G03; Q4 | Polish | Every guardrail calls a gate; no duplicated threshold logic remains |
| The M4 benchmark is rerun on official origins, with per-frequency seasonal periods and per-series tests | 16 S7, X11, X12; D7, D24 | Wrong | The published table is regenerated; reordering the series leaves every p-value unchanged |
| Documentation: Sybil with the standard preamble runs every fence; an API index and a module index; `examples/10` fixed | 16 E12, X14, X15; D13 | Docs | Every Python fence runs or carries a skip marker of the one chosen tool. `/api/` exists. The example fits its scaler inside CV and reports the true MASE |
| The first replication suite | Q4; 16 R1 | — | Every "now" row and every passing parity check of R1 runs in CI as an example, then the ranked targets in order: HAC, DM at h > 1, SPA and RC, GW, CW, PT, encompassing, the self-normalized variant, conformal |
| #57: a separate buffered splitter contract (`check_buffered_splitter`, `buffered_two_sided`) | G03; C05 CVG-16; C12 LIT-08 | — | The contract is specified in the docs and checked by a property test over a grid |
| Deprecations for 3.0.0, with `FutureWarning` shims: the tiered exports, `compute_hac_variance`, and the non-breaking signal/suspicion split of the gates | G03; C03 CODE-07, CODE-10; C09 CLAR-02; D2 | — | Each deprecated name warns, and is removed no earlier than two minor releases later |

### Citability decision point, after 2.4.0

- **Baseline, with no gatekeeping:** a Zenodo DOI for each release, and a `CITATION.cff` that validates.
- **Optional: JOSS.** The roadmap makes the package ready for it: correct methods, a replication suite, and a state-of-the-field comparison (16 §4). Submitting is a separate choice. It needs a named public study that uses the package, and an AI usage disclosure (16 W3). Nothing else in this roadmap depends on it.

### 3.0.0: API coherence and a light diet

| Item | Source | Acceptance |
|---|---|---|
| Keyword-only array arguments everywhere, so that no positional order can be swapped silently (D3); one naming canon | C03 CODE-03/04/19; G03 | Every public function taking two arrays rejects positional arrays |
| One HAC implementation (the 1/n form, PSD, matching R) | C03 CODE-07; 16 S13 | `compute_hac_variance` is removed after its 2.4.0 deprecation; DM equals R at h = 1 |
| One RNG convention (`rng`/`random_state`; no `RandomState`); estimators that `clone` | C03 CODE-09/18 | `sklearn.base.clone` round-trips every estimator |
| matplotlib moves to a `[viz]` extra; statsmodels stays core | G03; owner decision | `import temporalcv` works without matplotlib; `temporalcv.viz` raises a clear `ImportError` naming the extra |
| Tiered exports, prepared by `FutureWarning` shims in 2.4.0 (D2) | G03; C03 CODE-10 | The docs import only from `__all__`; deprecated names warn for two minor releases first |
| The gate rename (#39), after the non-breaking signal/suspicion split in 2.4.x | C09 CLAR-02 | — |
| Drop Python 3.10 (D4) | C07 CI-05 | `requires-python >= 3.11`; CI matrix updated |
| Split `statistical_tests.py` along its copied validation, loss and variance code | C03 CODE-12 | No module over about 1,500 lines |
| Remove any public statistical method that still lacks a replication (principle 2) | Q4 | Every public method appears in the replication suite |

## 3. PR dispositions (state on 2026-12-08)

| PR | State | Disposition |
|---|---|---|
| #60 (PandaHUN777, fixes #59) | **Merged** `e0d6106` (owner-approved; CI 11/11 green) | Done; contributor thanked in the approving review |
| #61 (cube-root follow-up) | Open; local checks green (2,744 passed); **CI 11/11 green** | Review and merge before 2.3.1 |
| #1–#5 (dependabot actions bumps) | **Closed** as superseded (merge-tree no-ops) | Done |
| #6 (dependabot mypy `<3.0`) | Open and **conflicting**; `@dependabot recreate` was requested at 16:45 UTC and not acted on | Remove the `python_version` pin first (16 S10). Then open a maintainer PR that widens the bound and runs mypy 2.x in CI, and close #6 (16 S22) |

## 4. Issue drafts (ready to file; not filed)

Labels follow the hub's work-tracking rule (`tracked`, priority, type). Each body links its audit finding. File them with `gh issue create --repo brandon-behring/temporalcv --label tracked,<P>,<type> --title … --body …`. The **Release** column places each draft in §2.

| # | Title | Labels | Body (short) | Release |
|---|---|---|---|---|
| D1 | Release 2.3.1: PyPI 2.3.0 selects lag 1 under statsmodels 0.15 | P1, bug | BASE-01 evidence; checklist = §2 2.3.1 table | 2.3.1 |
| D2 | `dm_test(variance_method="self_normalized")` and CW: missing √n, wrong critical values | P1, bug | STAT-01; size 0 at n=100/400; values per 16 S8 | 2.3.2 |
| D3 | `pt_test` adds V(P*) instead of subtracting it | P1, bug | STAT-02; size 0.009 at nominal 0.05 | 2.3.2 (2-class); 2.4.0 (3-class) |
| D4 | `gw_test` demeans the loss differential: no power against unconditional differences | P1, bug | STAT-03; one-line fix | 2.3.2 (h = 1); 2.4.0 (h > 1) |
| D5 | `spa_test` p-value recentres in the wrong direction | P1, bug | STAT-04; arch parity test | 2.4.0 (arch wrapper) |
| D6 | `forecast_encompassing_test(h>1)` is not scale-invariant | P1, bug | STAT-05 | 2.3.2 |
| D7 | `wild_cluster_bootstrap`: CI centred at 0; Webb weights wrong | P1, bug | STAT-06 | 2.3.2 |
| D8 | `compute_crps` returns √(2·CRPS) | P1, bug | CVG-01; Gaussian closed form | 2.3.2 |
| D9 | `run_gates_stratified(regimes="auto")` HALTs the oracle forecast | P1, bug | CVG-02 | 2.3.2 |
| D10 | `ValidationReport.status`: all-SKIP reports PASS; `str` vs `GateStatus` | P1, bug | CODE-02, DOC-08 | 2.3.1 |
| D11 | Split/ACI/Bellman conformal: (k+1)-th order statistic; finite interval when k>n | P1, bug | STAT-14, TEST-02; unbounded interval with a warning when k > n (D5) | 2.3.2 (split); 2.4.0 (ACI, Bellman) |
| D12 | R reference CSV is not reproducible from `generate_reference.R` | P2, bug | TEST-01, DOC-05; tolerance per 16 E13 | 2.4.0 |
| D13 | Execute documentation code in CI and generate the API reference | P2, improvement | CLAR-05, CLAR-06, DOC-06, DOC-07; tool per 16 E12 | 2.4.0 |
| D14 | QS kernel truncated at the bandwidth: covariance may not be PSD | P2, bug | STAT-16; from ECO-06 item 1 | 2.4.0 |
| D15 | `4(T/100)^(2/9)` labelled a bandwidth / "Andrews rule" | P3, bug | STAT-22; wording per 16 P1 | 2.3.1 (label) |
| D16 | Model Confidence Set recommended in the decision tree but not implemented | P3, feature | ECO-06 item 3; LIT-09 | 2.4.0 (arch wrapper) |
| D17 | Weighted (nexCP) split conformal for drifting data | P3, feature | ECO-06 item 4; 12 | backlog |
| D18 | `pp_test` is Dickey–Fuller with zero lags | P2, bug | STAT-20, CODE-15, EXT-05; arch wrapper (16 S17) | 2.4.0 |
| D19 | Typo'd `alternative`/`loss` strings are silently accepted | P2, bug | CODE-01 | 2.3.2 |
| D20 | statsmodels 0.16 changes `adfuller`/`kpss` return types | P2, bug | CODE-14 | 2.4.0 |
| D21 | `compare_multiple_models`: one-sided tests after choosing the winner | P1, bug | 16 S1 | 2.3.2 |
| D22 | `cw_test(loss="absolute")` depends on the units of y | P1, bug | 16 S5 | 2.3.2 |
| D23 | Metrics silently broadcast a column vector against a flat target | P1, bug | 16 S6 | 2.3.2 |
| D24 | M4 benchmark scores most series before the official origin | P2, bug | 16 S7; X04 BENCH-01–04 | 2.3.1 (note); 2.4.0 (rerun) |

**Comments to add to open issues:**
- **#52**: 16 S4 shows that all constant-series outcomes are floating-point noise (−inf with lag 1, mixed with lag 3, finite with lag 3). Validate the input first.
- **#55**: the owner chose α-space ACI (16 Q5); the comparison table is 16 S16.
- **#56**: STAT-19, where automatic-bandwidth HAC t-tests size at 8–15% at nominal 5%; LIT-04; add EWC and fixed-b as options with no default change (D8).
- **#57**: CVG-16 and LIT-08 favour a separate buffered contract (Option 1).
- **#58**: CVG-15's proposed wording.
- **#62**: E15's results for the other splitters (16 §2).

## 5. Follow-ups in other repositories

| Repository | Action | Source |
|---|---|---|
| double_ml_time_series | [#119](https://github.com/brandon-behring/double_ml_time_series/issues/119): make the `"sliding"` branch raise or warn until temporalcv 2.3.2; add a sliding-property test; correct `chapters/chapter_05.tex:161`; then bump the temporalcv lock and rerun the golden cases. Bump the lock to 2.3.1 as soon as it is released. Commit `docs/audits/2026-11-*` so issues #56–#58 cite durable text | 16 S25; C10 ECO-02, ECO-06 |
| eval-toolkit | Port the embargo floor fix (#38) and the empty-train guard to its copied purged splitter (`splits.py:667`), or depend on temporalcv | 16 S19; C10 ECO-01 |
| private repo A | Rewrite the INTEGRATION_GUIDE: it documents APIs that do not exist | C10 ECO-03 |
| Private repo G (Julia) | `shuffled_target.jl:140,164,193,207` say "definitive leakage". Adopt the HALT = investigate wording. The port itself is deferred (§8) | C10 ECO-04 |
| causal_inference_mastery | Its HAC uses the `4(T/100)^(2/9)` rule labelled as a bandwidth (see STAT-22 and 16 P1). Align it, or document the difference | C10 ECO-05 |
| `~/Claude/lever_of_archimedes` | The `/consult` Gemini default `gemini_default: fast` resolves to "Gemini Flash (High)", which agy no longer offers. This session had to override it with `ASK_GEMINI_MODEL="Gemini 4 Neon (High)"` | [15](15_open_prs_review.md) |
| temporalcv itself | 65 `myga` provenance mentions in 21 tracked files cite evidence no reader can inspect. Replace each with a public source or an in-repo script | C10 ECO-07, C12 LIT-11 |
| Owner actions (D9) | Remove the second push URL (16 S18); untrack `.mcp.json` and `requirements.lock` | 16 S18; C07 CI-11 |

## 6. Ledger hygiene (from [02](02_prior_audit_reconciliation.md))

- Close `docs/plans/active/remediation_2026-04-29.md`: 15 of its 28 tasks are fixed, 6 partly and 7 open. Move the 13 still-live tasks into the issues above or into this roadmap.
- Rewrite `docs/audits/README.md`, which still names a January file outside the repo as the "current" audit (DOC-17), and links to a file that does not exist (16 S20). Point it at this folder.
- Anchor the `.gitignore` patterns: `codex-*.md` currently ignores `docs/audits/codex-comprehensive-audit-2026-04-29.md`.
- This folder holds two independent audits of the same commit: Claude's files (`NN_name.md`, underscore) and the parallel Codex audit (`NN-name.md`, hyphen, plus `README.md`). The Gemini audit is kept outside the repository. The owner decides whether to commit the Codex files beside Claude's, or move each audit into a subfolder (see [00_index](00_index.md)).

## 7. Backlog

Each item needs a reference case and a consumer before it is scheduled (principle 3):
- quantile-tracking conformal (the scaled tracker of Angelopoulos, Candès and Tibshirani 2023) (16 S16, Q5);
- MCS beyond the arch wrapper;
- the Deflated Sharpe Ratio and PBO;
- NexCP and AcMCP;
- HV-block CV;
- a full-group circular shift for the signal gate: shifts drawn from 1..n−1 are near the exact level (0.045–0.060), but its power was not measured (16 E6).

## 8. Deferred

- The Julia port (owner decision; far future).
