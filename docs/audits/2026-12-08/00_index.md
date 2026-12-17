# temporalcv audit, 2026-12-08: Claude audit index

> **Commit audited:** `55b87d9` (GitHub `main`, 2026-09-22; PyPI 2.3.0 of 2026-06-14 for release checks).
> **Auditor:** Claude (Opus 5.5): a main thread plus seven parallel auditor subagents and one independent refuter.
> **Two audits share this folder.** Claude's files are `00_index.md` and `NN_name.md` (underscore). The files named `NN-name.md` (hyphen) and `README.md` belong to a separate audit that Codex ran in parallel from the same prompt. Neither audit used the other as input. §6 compares their conclusions after the fact.
>
> **Revised 2026-12-08, after the cross-audit synthesis.** A third audit, by Gemini, is kept outside the repository. [16](16_cross_audit_synthesis.md) settles the disagreements among the three by code, experiment, primary source, web fact or owner decision. [14](14_roadmap.md) is replaced by the merged roadmap. Where a finding here was corrected, a dated note sits under it, and [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit) lists every note. The scripts behind both passes are in [evidence/](evidence/README.md). Before publication, the names of private repositories that were not already public are replaced by labels (private repo A to G) in 10, 14, 16 and the Codex file 06; the findings are unchanged. The Summary, Scorecard and Top 10 below are kept as first written; 14's Summary supersedes the Top 10.

## Summary

The code passes its own checks:
- 2,700 tests pass, line and branch coverage is 88%, and ruff and mypy are clean;
- all 21 gallery examples run;
- the Sphinx `-W` build passes.

Its core leakage machinery is sound:
- walk-forward gaps are exact;
- `dm_test` at h=1 equals R's `forecast::dm.test`;
- `hac.py` equals statsmodels to about 1e-15.

What fails are the claims that nothing mechanical checks:
- **Release:** PyPI 2.3.0 selects lag 1 for every series under the current statsmodels, with no warning.
- **Inference procedures:** six compute something other than the paper they cite: self-normalized DM, PT, GW, SPA, encompassing at h>1 and the wild bootstrap. CRPS returns √(2·CRPS), and the stratified gates HALT the true model.
- **Tests:** the R "reference" values that the README calls a match are not the output of the repository's own R script.
- **Docs:** the README's metric example crashes, and the quickstart raises at Step 2.

The fix is in three steps:
1. Release 2.3.1 this week.
2. Make 2.4.0 a correctness release with an oracle test for every `[T1]` method.
3. Add one mechanical check per claim layer, so that this class of finding stops recurring. These are listed in [13 § Synthesis](13_coherence_gap_hunts.md#synthesis-one-mechanical-check-per-claim-layer).

The April 2026 audit missed these defects. It verified tooling and read citations as text. This audit ran the methods against their sources numerically.

## Scorecard, set beside April 2026

The two audits used different methods. April checked tooling, coverage and citation text. This audit simulated size and power, compared against R, arch and statsmodels, and executed the docs. Lower scores therefore mostly reflect a deeper probe, not code that got worse. The one regression since April came from outside: statsmodels 0.15.

| Axis | April 2026 | Dec 2026 | Why |
|---|---|---|---|
| Code quality | 8.5 | **7.0** | Tooling is clean (ruff, mypy, 88% coverage, no CVEs). But gate aggregation fails open (CODE-02), typos are accepted silently (CODE-01), there is no shared input validation (CODE-05), the clone fallback reuses the caller's model (CODE-06) and argument order flips between siblings (CODE-03) |
| Methodology rigor | 8.0 | **4.5** | DM at h=1, HAC and walk-forward geometry are exact. Six inference procedures, CRPS, split conformal, Bellman "BCI" and the stratified gates are not what they claim (04, 05) |
| Test architecture | 9.0 | **5.5** | 2,700 tests, yet none caught the above. The R reference is not reproducible (TEST-01), 156 tests assert only existence (TEST-07), known-answer tests copy internals (TEST-04) and the Monte Carlo bands are too wide (TEST-06) |
| Documentation trust | 5.5 | **4.0** | The design docs are right. The user layer is not: 60 of 317 executable blocks fail (DOC-06), the README and quickstart break (DOC-02/03) and ~30 sites still say "leakage detected" (DOC-01) |
| Release readiness | 6.5 | **3.0** | The installed package is broken under current statsmodels, and the fix has been unreleased for 77 days (BASE-01). The declared dependency floors do not install (TEST-10). Publishing is not gated on CI (CI-06) |

## Top 10 actions

| # | Action | Findings | When |
|---|---|---|---|
| 1 | Release 2.3.1 from `main` with #61 merged | [01 BASE-01](01_baseline_evidence.md), [15](15_open_prs_review.md) | this week |
| 2 | Add a "Known issues" section naming the functions behind defects 2–9 of [14 §1](14_roadmap.md#1-canonical-blocker-list-after-deduplication) until 2.4.0 | 14 §2 | with 2.3.1 |
| 3 | Fix the README `mase` call, the quickstart Step 2 and baseline, the tutorial `n_shuffles`, and the "✓ Match R" claim | [08](08_docs_accuracy.md) DOC-02…05 | with 2.3.1 |
| 4 | Make gate aggregation fail closed (all-SKIP ≠ PASS) and use `GateStatus(str, Enum)` | [03 CODE-02](03_code_quality_and_api.md) | with 2.3.1 |
| 5 | Fix SN-DM/CW, PT, GW, SPA, encompassing and the wild bootstrap, each with an oracle test (R, arch, statsmodels, closed form) | [04](04_methodology_statistical_core.md) STAT-01…06 | 2.4.0 |
| 6 | Fix CRPS, the stratified gates and the conformal order statistic (three sites), and make the ACI step scale-free (#55) | [05](05_methodology_cv_gates_metrics.md) CVG-01/02, 04 STAT-12/14 | 2.4.0 |
| 7 | Regenerate the R reference in a release job, and replace the 15 most consequential weak-only tests | [06](06_tests.md) TEST-01/07 | 2.4.0 |
| 8 | Run the docs' code in CI (Sybil) and generate the API reference from docstrings | [09](09_docs_clarity.md) CLAR-05/06 | 2.4.0 |
| 9 | Add a dependency-drift canary, the 3.13/3.14/macOS/lowest-deps matrix, and gate publishing on CI | [07](07_ci_packaging_release.md) CI-02/04/06 | 2.4.0 |
| 10 | Decide the positioning: own the four things only temporalcv does, and delegate SPA/RC/bootstraps/PP to arch | [11 EXT-13](11_external_landscape.md) | 3.0.0 |

## Files

| File | Content | Findings (blocker / fix / minor / design) |
|---|---|---|
| [01_baseline_evidence.md](01_baseline_evidence.md) | Fresh runs with commands: suite, coverage, mypy, ruff, doctests, examples, Sphinx, linkcheck, pip-audit, build; the PyPI 2.3.0 lag repro; GitHub state | 1 / 2 / 4 / 0 |
| [02_prior_audit_reconciliation.md](02_prior_audit_reconciliation.md) | The April plan's 28 tasks (15 fixed, 6 partial, 7 open); 41 older "open" items; ledger repair | REC-01 |
| [03_code_quality_and_api.md](03_code_quality_and_api.md) | Correctness, API coherence, typing, long functions, security (auditor C1) | 1 / 16 / 4 / 1 |
| [04_methodology_statistical_core.md](04_methodology_statistical_core.md) | DM/HLN/GW/CW/PT/RC/SPA, HAC, bootstraps, conformal, lag selection, stationarity; issues #52/#55/#56/#59 and PR #60 (auditor A) | 6 / 15 / 4 / 2 |
| [05_methodology_cv_gates_metrics.md](05_methodology_cv_gates_metrics.md) | Splitters, purge/embargo, CPCV, gates as tests, metrics; #57/#58; the #38 embargo trace (auditor B) | 3 / 15 / 7 / 2 |
| [06_tests.md](06_tests.md) | R reference, known-answer, Monte Carlo, weak assertions, the 6-layer map, dependency floors (auditor C2) | 1 / 7 / 2 / 0 |
| [07_ci_packaging_release.md](07_ci_packaging_release.md) | CI matrix, drift canary, publish path, support window, packaging, release history, migrations (auditor C2) | 1 / 7 / 3 / 0 |
| [08_docs_accuracy.md](08_docs_accuracy.md) | Every doc's code run: gate semantics, README, quickstart, tutorials, API pages, model cards (auditor D) | 5 / 10 / 2 / 1 |
| [09_docs_clarity.md](09_docs_clarity.md) | Diátaxis restructure, README and quickstart outlines, signal-vs-leakage wording, docs-testing harness (auditor D) | 0 / 7 / 2 / 0 |
| [10_local_ecosystem.md](10_local_ecosystem.md) | Consumers and pins on this machine, duplicated code, unfiled findings, myga provenance (main) | 0 / 5 / 2 / 0 |
| [11_external_landscape.md](11_external_landscape.md) | sklearn, sktime, Darts, skforecast, Nixtla, MAPIE, arch, statsmodels and others, with versions verified; what to borrow or delegate (auditor E) | 3 / 7 / 1 / 2 |
| [12_literature_update.md](12_literature_update.md) | 2018–2026 literature mapped to modules, with DOIs/arXiv ids; citation errors (auditor F) | 3 / 8 / 1 / 1 |
| [13_coherence_gap_hunts.md](13_coherence_gap_hunts.md) | The five hunts and their synthesis: one mechanical check per claim layer (main) | — |
| [14_roadmap.md](14_roadmap.md) | The merged roadmap, revised after 16: 42 blocker defects (the audit's 16, plus 26 found or raised by the cross-audit pass), releases 2.3.1, 2.3.2, 2.4.0 and 3.0.0 with an acceptance line per item, 24 issue drafts, PR dispositions, follow-ups in other repos (main) | — |
| [15_open_prs_review.md](15_open_prs_review.md) | Review of PR #60 (with Codex and Gemini second opinions), dependabot dispositions, and the log of owner-approved GitHub actions (main) | — |
| [16_cross_audit_synthesis.md](16_cross_audit_synthesis.md) | The three audits compared: 25 code facts (S), 15 experiments (E), 7 primary sources (P), 5 web facts (W), the replication map (R1), the owner's answers (Q1–Q7) and defaults (D1–D10); findings adopted and not adopted; one severity scale; corrections to this audit (main, cross-audit pass) | — |
| [evidence/](evidence/README.md) | Every script and output behind 14 and 16, with the environment and the command to rerun each | — |

The totals are 164 rated findings across 01 and 03–12: 24 blocker rows, 99 fix-recommended, 32 minor and 9 accepted-as-design. REC-01 in 02 is unrated. After merging duplicates, 16 distinct blocker defects remain ([14 §1](14_roadmap.md#1-canonical-blocker-list-after-deduplication)).

**Counts after the cross-audit pass.** [16 §8](16_cross_audit_synthesis.md#8-one-severity-scale) raises seven findings to blocker: 03 CODE-05; 04 STAT-12, STAT-14, STAT-20 and STAT-23; 05 CVG-05; 06 TEST-02. The totals become 31 blocker rows, 93 fix-recommended, 31 minor and 9 accepted-as-design. The table above keeps the counts as the findings were written. [14 §1](14_roadmap.md#1-canonical-blocker-list-after-deduplication) now lists 42 blocker defects.

## How to read

- **IDs are qualified by file.** The Codex audit also uses `STAT-NN` (in `03-statistical-validity.md`), so cite Claude findings as "04 STAT-01", not "STAT-01".
- **Severity** uses the fleet vocabulary:
  - **blocker**: wrong answers by default, or a release-stopping gap;
  - **fix-recommended**;
  - **minor-observation**;
  - **accepted-as-design**: checked and sound.
- **Confidence** is high, medium or low. Each finding has Axis, File:line, Evidence, Observation, Reasoning, Options and Recommendation.
- **Evidence paths** starting with `$S/` point to the audit pass's session scratch, which may be cleared. The commands to rebuild each result are next to it in the finding. The scripts that back 14 and 16 are copied into [evidence/](evidence/README.md).
- **Start with** this file, then [14](14_roadmap.md) for what to do, then the owning file for any finding you want to check.

## Method

1. **Phase 0: environments.**
   - Fast-forwarded `main` to `55b87d9`.
   - Built four environments with `uv` in the scratch directory: Python 3.13 dev, PyPI 2.3.0, lowest-direct dependencies on 3.10, and Python 3.14. The repo's own `.venv` symlink is dangling.
   - Wrote a shared constitution: template, severities, ID prefixes, read-only rules, and the "What I didn't look at" requirement.
2. **Phase 1: seven auditors in parallel.**
   - A: statistical core. B: CV, gates and metrics. C1: code and API. C2: tests, CI and packaging. D: docs accuracy and clarity. E: external landscape. F: literature.
   - Each agent ran its own probes and owned one coherence hunt.
   - The main thread wrote 01, 02, 10 and 15.
   - Mid-audit, at the owner's request, the main thread also reviewed PR #60 with Codex and Gemini and carried out the approved GitHub actions ([15](15_open_prs_review.md)).
3. **Phase 2: integration.** The main thread reproduced every code- and docs-level blocker independently of the auditors' scripts:
   - `$S/main/verify/blockers.py` and `blockers2.py`;
   - the R reference rerun;
   - the README `mase` call.

   All of them reproduced (see [14 §1](14_roadmap.md#1-canonical-blocker-list-after-deduplication)). It also deduplicated 24 blocker rows into 16 defects and wrote 13, 14 and this index. While integrating, it corrected its own BASE-03: the root cause is `python_version = "3.10"`, not the hook alone.
4. **Phase 3: independent refutation.** A fresh agent that had not read the audit tried to refute 17 claims from primary sources and its own experiments. It refuted none and found three worse than stated. See §5.

## 5. Phase 3: refuter verdicts

A fresh agent that had not read the audit tried to refute 17 claims: defects 1–15 of [14 §1](14_roadmap.md#1-canonical-blocker-list-after-deduplication), plus the conformal order statistic and the ACI step. It used primary sources and its own experiments, with arch 9.0, statsmodels 0.15 and R `forecast` as oracles. Full evidence, the strongest counter-argument per claim and its scripts are in `$S/refuter/verdicts.md`.

**Result: none refuted.** 14 claims were confirmed as stated and 3 partly. Three were worse than the audit said.

| Claim | Verdict | What changed |
|---|---|---|
| PyPI 2.3.0 lag 1 (BASE-01) | PARTLY | Scope narrowed: the default `bic`/`aic` paths fail and `suggest_cv_gap` falls back to the bare horizon; `method="pacf"` is unaffected. Still a blocker |
| SN-DM/CW, PT, GW | CONFIRMED | SN-DM size 0/2000 up to n=1600; PT size 0.1–1.1%; GW rejects 1–2.5% vs 91–100% |
| SPA | CONFIRMED, **worse** | The main p-value cannot fall below ~0.5 when the best model wins; "lower" over-rejects (11%); the statistic is √n too large |
| Encompassing h>1 | CONFIRMED, **worse** | Rejects a true null 84% of the time at unit scale and 0% at scale 100; statsmodels' t is 14.50 at every scale |
| Wild bootstrap | CONFIRMED (CI, weights) | The p-value is roughly valid (size 2.9%); only the interval and the weights are wrong |
| CRPS; stratified gates; signal-gate semantics | CONFIRMED | CRPS minimised at σ≈0.75 for a true σ=1; stratified oracle HALT 58–100% |
| Gate aggregation | CONFIRMED, **worse** | Empty reports are PASS too; at least five docs contain checks that never or always fire |
| R reference CSV | CONFIRMED | Also a sign flip, two changed decisions and a column the script never writes. Its impact is on validation claims, not inference |
| README, quickstart, `n_shuffles` | CONFIRMED | With 5 or 19 shuffles, 20/20 PASS on blatant leakage. Step 4 goes from p < 1e-4 to p = 0.23 against true persistence |
| Split conformal | CONFIRMED | Conservative while k < n; coverage 0.909–0.938 for n = 10–18 at α = 0.05. Supports the fix-recommended rating |
| ACI step in y-units | PARTLY | Scale dependence holds under a variance shift (0.90 / 0.84 / 0.54) but is negligible on iid data. Supports fix-recommended over LIT-02's blocker |

**Revised 2026-12-08.** The single severity scale of 16 §8 raises both the split conformal and the ACI findings to blocker, because each returns a silently wrong interval; the refuter's support for fix-recommended is superseded.

Three primary sources were not accessible to the refuter: Pesaran–Timmermann (1992), Lobato (2001) Table 1 and Harvey–Leybourne–Newbold (1998). For those it used same-author or code sources and its own simulations, and says so per claim.

## 6. Cross-check with the parallel Codex audit

Codex ran the same prompt independently in two to three sessions (11:05–11:58 on 2026-12-08). Its files are `01-…` to `09-…` and `README.md`. This comparison was made after Claude's findings were written. Agreement between two independent audits raises confidence. A finding only one of them reports marks the other's blind spot.

| Defect | Claude | Codex |
|---|---|---|
| PyPI 2.3.0 lag 1 under statsmodels 0.15 | 01 BASE-01 | README, `02-…` |
| Self-normalized DM never rejects | 04 STAT-01 (size 0.000) | README ("rejected zero times in 2,000 … experiments") |
| SPA has no power for a dominant model | 04 STAT-04 | `03-…` (arch 9.0 comparison at n = 50/200/1,000) |
| Wild-bootstrap CI centred at 0 | 04 STAT-06 (CI −7.50 to 6.93 around 10) | README (−4.07 to 4.08 around 10) |
| Split conformal order statistic; 10/11 = 90.91% at n=10 | 04 STAT-14, 06 TEST-02 | README, `03-…` |
| R reference CSV ≠ fresh R output (all six cases) | 06 TEST-01 | README, `04-…` |
| Cube root one short at perfect cubes | 04 STAT-10 (six sites) | `03-…` STAT-07 |
| Quickstart halts on legitimate signal; zero "persistence" | 08 DOC-03 | README, `05-…` |
| `dm_test` h=1 matches R; HAC matches statsmodels | 04 STAT-26/27 | `03-…` "checks that passed" |
| PT, GW, encompassing, CRPS, stratified-gate oracle HALT, all-SKIP ⇒ PASS | 04 STAT-02/03/05, 05 CVG-01/02, 03 CODE-02 | not reported |
| M4 benchmark: 4,519 of 4,773 series evaluated before the official origin | not covered | README, `04-…` |
| Brier decomposition: binned components beside an unbinned score | not verified (B's "didn't look at") | `03-…` STAT-08 |
| Direction-accuracy ranking selects the consistently wrong forecaster | not reported | README, `02-…` |
| Input-shape mismatch (column vs flat) changes coverage and MAE | 03 CODE-05 (2-D silently flattened) | `02-…` ENG-13 |

The Codex-only rows are real gaps in this audit's coverage: benchmarks, `metrics/event.py`, and ranking by direction accuracy. They should go into the 2.4.0 list as the Codex audit specifies them. I have not re-verified them. **Revised 2026-12-08:** the cross-audit pass has re-run all of them with independent scripts and placed them in 14 §2 ([16 §6](16_cross_audit_synthesis.md#6-findings-adopted-from-the-other-two-audits), E9b).

## What I didn't look at

- **Benchmarks and the comparison runner** (`benchmarks/`, `compare/`): not audited for protocol correctness. They have the lowest coverage (BASE-07), and the Codex audit found the M4 origin problem there.
- **Event metrics** (`metrics/event.py`): the Brier decomposition, calibration helpers and most of `metrics/financial.py` beyond Sharpe were not verified (05's "What I didn't look at").
- **Notebooks**: not executed by Claude. Codex reports that all 15 ran.
- **Platforms**: Windows and macOS were not run locally. CI covers Windows; nothing covers macOS.
- **Some literature claims** rest on abstracts or public transcriptions, not full texts: AFML's purge/embargo snippets, Künsch (1989), and some 2024–2026 preprints. 12 and 05 mark each case.
- **Two blockers were not re-run by the main thread**: the README feature-table cells (EXT-01; auditor E ran the tools) and the quickstart runner output (DOC-03; auditor D and Codex agree).
- **Unmeasured users**: I did not survey real users or download statistics, so "users get X by default" means the default install path, not observed usage. The cross-audit pass measured what the public record shows ([16 W1](16_cross_audit_synthesis.md#4-web-facts-and-the-replication-map)).
