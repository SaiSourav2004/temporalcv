# 13 · Coherence-gap hunts

> Commit audited: `55b87d9`. Auditor: Claude (main thread). This file assembles them; the hunts themselves were run by auditors A, B, C2 and D.
> Each hunt follows one decision, change or claim across the layers where it should appear (code, tests, docstrings, rendered docs, CHANGELOG, SPEC) and records each place where those layers disagree.
> The full evidence stays in the owning file; this file gives the findings and what they add up to.

## Summary

The five hunts end in the same place.
- **Where a claim is checked by a machine, the library is right.** Examples are the public-API snapshot, the split-geometry invariants, `dm_test` at h=1 against R on identical data, and `hac.py` against statsmodels.
- **Where a claim is checked only by prose, or by a test that re-derives the library's own formula, it is often wrong.** Examples are formulas copied from papers, R "reference" values, migration notes, rendered API pages, tutorials and provenance tags.

The defects are rarely in the design documents. SPECIFICATION §1, ADR 0002 and the gate docstrings are mostly correct (08 hunt). They sit in the layers between the design and the user, which nothing checks against the design.

| Hunt | Owner | Result in one line |
|---|---|---|
| 1. Undocumented load-bearing decisions | A, [04](04_methodology_statistical_core.md#coherence-hunt-undocumented-load-bearing-decisions) | 19 choices that move results have no recorded rationale; 8 of them are wrong, not merely undocumented |
| 2. End-to-end trace of the #38 embargo | B, [05](05_methodology_cv_gates_metrics.md#coherence-hunt-end-to-end-trace-of-the-38-embargo) | The code fixed a real leak, but the default `PurgedKFold(n_splits=5)` changed without a migration note, the rendered docs never received the new semantics, and "canonical De Prado" is not accurate |
| 3. Weak-assertion scan | C2, [06 TEST-07](06_tests.md) | 156 of 2,180 test functions assert only existence or type; the AR(2) lag test stayed green while lag selection returned 1 for everything |
| 4. Design-doc claim verification | D, [08](08_docs_accuracy.md#coherence-hunt-design-doc-claim-verification) | Of 5 claims a user would act on: 1 supported, 2 enforced in code but contradicted in docs, 2 not supported |
| 5. Breaking-change migration coverage | C2, [07 CI-10](07_ci_packaging_release.md) | Only 2.2.0 has a `### Migration` section; the 2.0.0 frozen-results change and the Python 3.9 drop have none |

## Hunt 1: undocumented load-bearing decisions

Auditor A listed 19 decisions whose rationale cannot be rebuilt from SPEC, docstrings or `mathematical_foundations.md`. Eight of them are not just undocumented but wrong. Each of those has its own finding:

| Decision | Where | Finding |
|---|---|---|
| DM variance uses Bartlett weights at fixed bandwidth h−1; the cited motivation is the rectangular window | `statistical_tests.py:882,500-504` | STAT-07 (size 8–9% at n=512) |
| Self-normalized critical values "simulation-derived", with no seed, script or replication count | `statistical_tests.py:514-525` | STAT-01 (size 0) |
| Autocovariance divisor 1/(n−j) where SPEC and the foundations doc say 1/n | `statistical_tests.py:498` | STAT-17 (breaks the Newey–West PSD guarantee) |
| Four rounding conventions for one n^(1/3) rule (floor, int, round, float) | STAT-10 list | STAT-10/STAT-21; partly fixed by #60 and #61 |
| SE floor of 1e-10 when the RC/SPA variance is ≤ 0 | `statistical_tests.py:3172,3197,3326` | STAT-09 (silent infinite statistics) |
| ACI step γ=0.1 in units of y, attributed to the paper | `conformal.py:521-526` | STAT-12 / #55 |
| Bellman: grid, horizon, regularisation, 50/50 blend with ACI, 100-largest-residual refresh | `conformal.py:651-746,801,918-931` | STAT-13 (not BCI) |
| Split conformal `method="higher"` with the cap at q=1 | `conformal.py:287,319-322` | STAT-14 |

The other eleven are defensible choices that need one sentence each in the docstring:
- the HLN flag that also switches to t(n−1);
- the CW Harvey factor only when h>1;
- the bandwidth floor of 1 vs 0;
- RC/SPA studentizing with the automatic bandwidth;
- Webb below 13 folds;
- `calibration_fraction=0.3`;
- the GW minimums and its one-sided p/2;
- the inconsistent minimum n (30 vs 20 vs 50);
- the lag-selection max-lag rule and the exclusion of AR(0);
- the ±0.99 clip in `hac.py`.

**What this adds:** a `[T2]`/`[T3]` tag was meant to make each choice traceable, but a tag without a script, seed or source is no more checkable than having no tag. The self-normalized critical values show this most clearly: they carry `[T2] simulation-derived`, and no one could have re-run that simulation.

## Hunt 2: the #38 embargo, from code to user

Auditor B traced commit `0eefea3` (release 2.2.0) and found nine seams. In pipeline order:

1. **Code vs its claim.**
   - `_apply_purge_and_embargo` starts the embargo at `test_end+1` and unions it with the purge band (`cv_financial.py:227-246`). AFML Snippet 7.3 adds the embargo after the purge.
   - The docstring (`:203`) and CHANGELOG (`:69`) call the result "canonical De Prado". See CVG-12.
2. **Tests encode the overlapping semantics.** Every embargo unit test uses `purge_gap=0`, and the property invariant checks the overlapping band (`tests/property/test_financial_cv_invariants.py:437-449`).
3. **Migration notes omit the default configuration.**
   - `PurgedKFold(n_splits=5)` (embargo 0.01, unshuffled) changed its training sizes from `[790,780,780,780,790]` to `[790,790,790,790,800]`.
   - The parity file regenerated exactly this digest (`tests/test_purged_base_class_parity.py:40-41`), so the change was known. CHANGELOG 2.2.0 "Migration" (`:114-119`) does not list it.
4. **A side effect of `ceil` is unmentioned.** `0.07·100 = 7.000000000000001`, which rounds up to 8 embargoed rows (`cv_financial.py:236`).
5. **Rendered docs never received the corrected docstrings.**
   - `docs/api/cv_financial.md` is hand-written with no autodoc.
   - Its examples call `split(X, y, times=...)`, a TypeError. They also set `embargo_pct` on `PurgedWalkForward`, where #38 made it a documented no-op.
6. **A guide and an example use parameters that do not exist**: `embargo_days`, `pct_embargo` (`docs/guide/algorithm_decision_tree.md:82-86`).
7. **Docstring citations are off.** "Chapter 7.3" is "Why K-Fold CV Fails"; CPCV is §12.4, not §7.4.
8. **SPEC has no purge, embargo or CPCV section**, and its amendment log stops at 2025-12-31.
9. **The conformance suite correctly documents the `PurgedWalkForward` embargo no-op** (`tests/test_conformance_all.py:63-66`). This is the one coherent seam.

**What this adds:** this is the best-engineered change in the period, with a parity digest, property tests and a CHANGELOG entry. It still reached users with a wrong claim, an incomplete migration note and stale rendered docs. Engineering care was not what was missing. What was missing is a link between the parity digest and the CHANGELOG, and between the docstrings and the rendered pages.

## Hunt 3: weak assertions

From auditor C2's AST scan (`06 TEST-07`):
- 2,180 test functions.
- 156 assert only `is not None`, `isinstance`, `hasattr`, `len>0`, `isfinite` or `0≤x≤1`.
- 26 assert nothing. Several of those are legitimate "does not raise" checks.

The consequences, ranked:

1. **The conformal quantile is one order statistic too high, and no test can detect it.**
   - Coverage bands like `[0.90, 0.99]` for a 95% target accept both the bug (0.98) and mislabelled mutants (0.94, 0.92) (TEST-02).
   - Main-thread check: scores 1..50 at α=0.05 give `quantile_=50.0`; the 49th order statistic is correct. With 10 scores the result is `10.0`, where the interval should be infinite, so coverage is 10/11 = 90.9%. This matches the parallel Codex audit's figure.
2. **No test asserts the `NestedWalkForwardCV` gap.** A gap-ignoring mutant passes every test (TEST-03).
3. **`test_ar2_detection` asserts `optimal_lag >= 1`.** It stayed green under statsmodels 0.15, when every criterion was `inf` and the lag was 1 (BASE-01). Its own comment admits the same assertion let #49 through.
4. **ACI has no scale-invariance test.** Coverage across y-scales 0.01 / 1 / 100 is 0.899 / 0.838 / 0.586 for a 0.90 target (#55).
5. **Stationarity property tests assert `conclusion is not None`.**

The known-answer layer has the same weakness in another form (TEST-04). The self-normalized and PT "known-answer" tests copy the library's own internals, so they confirm that the code agrees with itself (STAT-01, STAT-02).

## Hunt 4: design-doc claims a user would act on

Auditor D checked five:

| Claim | Source | Verdict |
|---|---|---|
| "DM test golden values ✓ Match R `forecast::dm.test()`" | `README.md:194`; `validation_evidence.md:25` | **Not supported.** No R value is compared numerically. The committed CSV is not the script's output: the main thread regenerated it, and all six statistics and p-values differ (TEST-01) |
| Gap rule `train_end + (horizon + extra_gap) < test_start` | `SPECIFICATION.md:111,397` | **Supported by code**; contradicted by the docstring `gates.py:1020`, by `docs/api/gates.md:285` (off by one) and by `leakage_detection.md:166` (reversed) (DOC-11) |
| "The stable surface is top-level `__all__`" | ADR 0002 | **Enforced in code, contradicted by docs.** 45 documented import lines use "unstable" paths, including the README's `temporalcv.metrics.mase` (DOC-15) |
| "Anti-pattern tests prove the gates work" in 5 categories | `validation_evidence.md:127-137` | **Not supported for 3 of 5 categories.** The lag case cannot distinguish leakage from legitimate signal, by the gate's own docstring |
| "HALT means investigate, not leakage confirmed" | `gates.py:10-12,404-409`; SPEC | **Supported by code; contradicted by ~30 user-facing sites** (DOC-01). The CHANGELOG's claim that 1.0.1 reconciled this (`CHANGELOG.md:279`) is false for the model card, quickstart, tutorials and notebooks |

## Hunt 5: breaking-change migration coverage

From auditor C2 (`07 CI-10`):
- Only 2.2.0 has a `### Migration` section.
- The one `DeprecationWarning` in `src/` is the #39 shuffle deprecation, and it is tested.
- `STYLE.md:50` promises a two-cycle user deprecation window, but no other change used one.

Missing entries:
- **2.0.0 frozen and identity-equality results**: no `dataclasses.replace` recipe.
- **2.0.0 Python 3.9 drop**: not listed at all.
- **2.1.0 `to_dict()` schema v2**: no note.
- **2.2.0 default `PurgedKFold` geometry**: see hunt 2.

Next to these, `pyproject.toml:119-121` ignores `DeprecationWarning` in the test run. A deprecation the package emits would therefore be invisible in its own CI (TEST-09).

## Synthesis: one mechanical check per claim layer

| Claim layer | What checks it today | What the audit found | Mechanical check that would have caught it |
|---|---|---|---|
| Formulas from papers (`[T1]`) | Known-answer tests that re-derive the library's own formula | Six procedures in `statistical_tests.py` / `inference/` compute something else (STAT-01…06); CRPS (CVG-01); conformal (STAT-14) | Oracle tests against an independent implementation for each `[T1]` method: statsmodels (DM, HAC), arch 9.0 (SPA, RC, bootstraps, PP), R `forecast`, MAPIE, closed forms (Gaussian CRPS). Add size/power Monte Carlo with tight bands (TEST-06) |
| External parity ("matches R") | A CSV with no provenance check | CSV not reproducible (TEST-01) | Regenerate the CSV in CI or a release job, and store the R and package versions in it |
| Markdown code (README, quickstart, guides) | Nothing executes it | 60 of 317 executable blocks fail (DOC-06); README `mase` crashes; quickstart raises | Run docs code in CI (Sybil for MyST; CLAR-05) |
| Rendered API reference | Hand-written pages | Drifted signatures and defaults (DOC-07); embargo page (hunt 2) | Generate from docstrings (CLAR-06) |
| CHANGELOG migration notes | Author memory | Default `PurgedKFold` change unreported | A release check: if the parity digest file changes, CHANGELOG must contain a Migration entry naming the class |
| Provenance tags (`[T2]` via myga) | None | 65 mentions in 21 files cite non-public evidence (ECO-07, LIT-11) | A tag lint: every `[T2]` cites a public source or an in-repo script with seed |
| Gate semantics | Docstrings | ~30 sites contradict them (DOC-01); 33 residue hits in 22 files (02) | A `rg` forbidden-phrase check in CI over `docs/`, `examples/` and `notebooks/` |

The table is the shortest route from this audit's 24 blocker rows (16 distinct defects once merged; see [14](14_roadmap.md)) to a library that stays right. Each row costs about a day to set up, and each removes a whole class of findings rather than one instance.

## What I didn't look at

- I re-ran only the checks behind the eight load-bearing decisions that are wrong, plus the conformal and gate checks. That is the batch in `$S/main/verify/blockers.py` and `blockers2.py`. I did not re-derive the eleven "defensible" decisions.
- I did not rerun auditor B's pre-#38 comparison (the training-size digests), auditor C2's AST scan or auditor D's markdown runner. Their counts are quoted.
- No hunt covered `compare/` or `benchmarks/` (the comparison runner and dataset loaders), which also have the lowest coverage (BASE-07).
