# Prior-audit reconciliation — temporalcv audit 2026-12-08

> Scope: the April 2026 consolidated audit (`docs/audits/claude-audit-2026-04-29.md`), its 28-task plan
> (`docs/plans/active/remediation_2026-04-29.md`), and the 41 items in older audit records that lever's W12
> count marks "open" · Commit: 55b87d9 · Auditor: Claude (main thread) · Method: a planning-pass map of every
> task, then a direct check by the main thread of every status marked ✓ (grep or reading at 55b87d9)

## Summary

The April 2026 plan was mostly carried out, but the record was never updated.
- **Status:** 15 of its 28 tasks are fixed, 6 partly fixed and 7 open, yet the file still shows 0 ticked boxes and still sits in `docs/plans/active/`.
- **Broken counter:** its progress command can never count anything. It greps `^### \[x\]`, but the task headings are `#### [ ]` (`remediation_2026-04-29.md:11` vs `:77`).
- **Biggest miss:** B1, the gate-semantics blocker. It was fixed on the main pages, but 33 occurrences of "definitive leakage" or "leakage detected" survive in 22 files, mostly tutorials and notebooks. The cause is that its verification command (`rg -n "Leakage detected" README.md docs/ SPECIFICATION.md src/temporalcv/gates.py`) is case-sensitive and covers only four paths.
- **Older records:** they contain 41 findings whose status was never recorded. About a third were resolved by the April consolidation or later work, a third remain plausible, and the rest are untriaged assumptions or process notes.
- **Recommendation:** close the April plan, add one living status ledger, and rewrite `docs/audits/README.md`, which still names a January file outside the repo as the "current" audit.

## 1. The 28 tasks of the April 2026 plan

Status key: **FIXED** · **PARTIAL** (done on the main page, residue elsewhere) · **OPEN**. ✓ = re-verified by the
main thread at 55b87d9; the rest come from the planning pass, and the owning audit file re-checks them where relevant.

| Task | Status | Evidence at 55b87d9 | Owner file |
|---|---|---|---|
| B1 gate semantics | **PARTIAL** ✓ | README, gates.py, quickstart and SPEC were fixed (CHANGELOG `[1.0.1]`). `rg -i 'definitive leakage\|leakage detected'` (excluding audits, plans and the CHANGELOG) still finds 33 hits in 22 files: notebooks (01–05, 08, demo, README), tutorials (leakage_detection, index, guardrails, feature_engineering_safety, diagnostic_flowchart, failure_cases, examples_index), `model_cards/gate_signal_verification.md`, two guides, `examples/01_leakage_detection.py`, `tests/validation/__init__.py`. The CHANGELOG claims the model card was reconciled; it still says "definitive leakage detection test". | [08](08_docs_accuracy.md) |
| B2 README `run_gates` | FIXED ✓ | `README.md:40,109`. The same invalid call shape survives in three guides (see 08) | 08 |
| H1 repo identity | FIXED ✓ (resolved the other way) | `pyproject.toml` URLs, `CITATION.cff` and README all name `brandon-behring`. `origin` pushes to both `brandon-behring` and `brandonmbehring-dev` (`git remote -v`), a deliberate mirror (hub `patterns/git-dual-remote.md`). **Correction, 2026-12-08 ([16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S18):** the mirror is not deliberate any longer. The hub pattern itself records it as abandoned on 2026-06-13, so the second push URL is stale (the Gemini audit found this). Removing it is an owner action. The plan's own verification commands now check for the opposite answer. | 07 |
| H2 sklearn comparison | FIXED ✓ | `README.md:68,74` footnote on `TimeSeriesSplit(gap=)`. The model card `walk_forward_cv.md:15` keeps an "unlike sklearn" claim | 08, 11 |
| H3 dependency table | FIXED | `README.md:173` matches `pyproject.toml` | 07 |
| H4 Lobato DOI | FIXED ✓ | `docs/api/statistical_tests.md:736` → `10.1198/016214501753208726`. Linkcheck reports 403, which is the publisher blocking bots, not a dead link (`01_baseline_evidence.md`) | 01 |
| H6 frozen dataclasses | FIXED ✓ | 41 `@dataclass(frozen=True)`. Two mutable ones remain with no stated rationale: `benchmarks/base.py:80` (DatasetMetadata), `:199` (TimeSeriesDataset) | 03 |
| M1 `gap` → `extra_gap` | **PARTIAL** ✓ | `docs/api/gates.md:265-285` documents `gate_temporal_boundary(..., gap: int = 0)` and the requirement `test_start_idx >= train_end_idx + horizon + gap`; `docs/tutorials/leakage_detection.md:154` `gap=0`; model card `walk_forward_cv.md` | 08 |
| M2 validation_evidence footer | **PARTIAL** (stale again) | Footer still "1,943 passing" (2026-04-29); the suite now has **2,700 passed / 8 skipped** (`01_baseline_evidence.md`) | 06, 08 |
| M3 coverage badge | FIXED | Dynamic Codecov badge, `README.md:14` | — |
| M4 quickstart leaky lag | FIXED (but see 08) | `docs/quickstart.md:30-40` were rewritten; `:66` and `:243` now contradict `gates.py:408` on the expected status | 08 |
| M5 `common_pitfalls` gate signature | FIXED (residue) | Fixed at the two cited sites; the same file still calls nonexistent gates (see 08) | 08 |
| M6 conformal exchangeability caveat | FIXED in README | Not carried into `docs/index.rst:12` ("coverage guarantees"), `examples/05:6` or `notebooks/README.md` | 08 |
| M7.a decompose hot-spot functions | **OPEN** | 49 functions over 100 lines; `gate_signal_verification` alone is 414 | 03 |
| M7.b split god-modules | **OPEN** | The modules grew: statistical_tests.py 3,425 lines (was 3,223), cv.py 2,624 (was 1,943) | 03 |
| M8 `.gitignore` + `None/` dir | FIXED | `.gitignore:27` `.venv*`; `benchmarks/monash.py` `_default_cache_dir()` | 07 |
| M9 examples in CI | FIXED | `ci.yml` examples job (3.10, 3.12), green on 2026-09-22 | 07 |
| M10 pre-commit mypy | **OPEN** ✓ | `.pre-commit-config.yaml:22` still has `language: system` | 07 |
| M11 RTD fail_on_warning | FIXED | `.readthedocs.yaml:20` `fail_on_warning: true`. However, `docs/conf.py` suppresses whole warning classes (see 08). Local build: 0 warnings. **Correction, 2026-12-08 ([16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), W4):** on Read the Docs the setting also governs the EPUB build, which fails because `docs/conf.py` sets no `version`. No RTD build has succeeded since this change (`8d65be3`), and RTD still serves the 1.0.0 docs. | 08 |
| M12 `coverage_gap` sign | FIXED in code ✓ | `conformal.py:1258` `coverage_gap = coverage - target_coverage`. No CHANGELOG entry, although it changes a returned value's sign (a contract change) | 07 (migration hunt) |
| M13 version and CHANGELOG | **PARTIAL** | Versions agree (2.3.0), but the CHANGELOG still has sections for 1.1.0 and 1.2.0, versions that were never tagged (`git tag` lists no `v1.1.0` or `v1.2.0`) | 07, 08 |
| L1 CITATION.cff | FIXED | No placeholder ORCID; `date-released` matches 2.3.0 | — |
| L2 classifiers | FIXED (absorbed by M13) | Classifiers list 3.10–3.12, but CI does not test 3.13 or 3.14 (see 07) | 07 |
| L3 Lahiri / López–Lewis venues | **OPEN** ✓ | `bagging/strategies/block_bootstrap.py:24` "Lahiri (1999) …" has no venue or DOI; `cv_financial.py:25-26` "Lopez de Prado & Lewis (2019)" has no venue | 12 |
| L4 internal myga refs (absorbed by CITMTX) | **OPEN** | About 160 `[T2]` citations of the "myga-forecasting-v1…v4" projects, none of which exists on disk (see 10, 12) | 10, 12 |
| L5 optional-extra CI | **PARTIAL** | Only `[compare]` is installed in CI; fred/gluonts/monash/m5 sit at 11–41% coverage (`01_baseline_evidence.md`) | 06, 07 |
| DOCTEST harness for README/markdown | **PARTIAL** ✓ | Docstring doctests are gated (`ci.yml`, 200 passed). No markdown harness: `tests/test_documentation.py` does not exist, which is why the broken README `mase(...)` call and the guide snippets survive | 09 |
| CITMTX citation matrix | **OPEN** ✓ | `docs/methodology/citation_matrix.md` does not exist | 12 |
| NOX | **OPEN** ✓ | No `noxfile.py` | 07 |
| B1.b split the gate into signal and leakage-suspicion gates | **OPEN** (optional) | No `gate_has_signal` / `gate_leakage_suspicion`; discussed in 05 and 09 | 05, 09 |

**Tally:** 15 FIXED, 6 PARTIAL, 7 OPEN. The April scorecard projected an overall 8.5 "after Phase 1" and 9.0
"after Phase 2". `README.md` (this folder) gives the scorecard as it stands now.

## 2. The 41 "open" items in older audit records

`lever_of_archimedes/docs/plans/active/2026-11-knowledge-that-changes/evidence/w12_public_items.jsonl`
holds 197 temporalcv items:
- 41 open
- 32 confirmed
- 80 not errors
- 42 duplicates
- 2 refuted

There "open" means the *record* never says whether the finding was fixed, accepted or refuted. It does not mean the bug still exists. The April audit (§10) reconciled many of them in prose but did not annotate the old files. Current classification:

| Old record:line | Item | Status at 55b87d9 | Basis |
|---|---|---|---|
| codex-audit.md:19 | gate_synthetic_ar1 false HALT, no input checks | Re-check | Routed to [05](05_methodology_cv_gates_metrics.md) |
| codex-audit.md:27 | SplitConformal quantile can under-cover | **Superseded by a new finding.** The quantile errs the *other* way: it takes order statistic k+1 instead of k (main-thread probe: n=19, α=0.1 gives `quantile_ = 19`, textbook 18). So it over-covers. | `conformal.py:319-322`; routed to [04](04_methodology_statistical_core.md) |
| codex-audit.md:36-40 | seed policy; run_gates docstring examples; move threshold from full actuals; pt_test n checked before zero filter; NaN/p=1.0 without warning | Partly resolved: the run_gates docstring examples now pass as doctests. The other four are re-checked in 04 and 05 | doctest gate |
| codex-audit.md:45-49 | Assumptions: time order, no NaNs, stationarity, well-behaved errors, targets as changes | Accepted-as-design if documented. `docs/knowledge/assumptions.md` exists; whether it covers all five is checked in 08 | — |
| codex-audit.md:55-59 | Plan-audit notes (Ljung–Box is from statsmodels; AR(1) bounds on real data; wild cluster bootstrap; DM influence; naive K-fold cross-fit) | Implemented since (`inference/wild_bootstrap.py`, `diagnostics/influence.py`, `CrossFitCV`) | code exists |
| codex-audit.md:105,118 | documentation/API mismatches; public narrative drift | **Still true** (see 08) | 08 |
| codex-audit-2025-12-23.md:30,34 | conformal minimum sample size drift; baseline definitions inconsistent | Re-check | 04, 05 |
| codex-audit-2025-12-26.md:70 | comparison flattens multi-series, single split | Re-check | 03 |
| codex-audit-2025-12-26.md:109 | release metadata inconsistent | **Still true**, in a new form (v1.0.1 on GitHub, never on PyPI; phantom 1.1.0/1.2.0) | 07 |
| codex-audit-2025-12-26.md:207,212 | assumptions: features built inside each split; financial CV label spans | Design questions | 05 |
| codex-audit-2026-01-05.md:48 | notebooks broken by API drift | Resolved for execution: the CI notebooks job is green (run 35762812452). Their *wording* is stale (B1 residue) | 08 |
| codex-audit-2026-01-05.md:72 | gate_signal_verification docs conflict with code | **Still true** (B1 residue; the WARN status is documented but never returned) | 08 |
| codex-audit-2026-01-05.md:110,144,171 | testing-strategy/benchmark docs drift; CLAUDE.md contract drift; stale verification claims | **Still true** for testing_strategy/benchmarks/validation_evidence. `CLAUDE.md` is now gitignored and untracked | 06, 08 |
| gemini-critique…:17,20 | 8.6/10 rating contradicted; gate defaults cannot reach significance | The rating is moot. Defaults routed to 05 | 05 |
| gemini-audit-report.md:28 | 3-class PT test variance [T3] | Re-check | 04 |
| codex-…-sonnet:738,772 | MC calibration and golden reference documented but not built | **Resolved**: `tests/monte_carlo/` (3 modules) and `tests/test_golden_reference.py` exist. Their adequacy is assessed in 06 | 06 |
| codex-…-sonnet:1130,1206 | negative extra_gap validation removed; gate_temporal_boundary horizon=None unchecked | **Plausibly still true.** The body of `gate_temporal_boundary` contains no `raise` (main-thread grep) | 05 |
| codex-…-critique:97,110,123,139 | gate_synthetic_ar1 reuses the model across folds; BootstrapUncertainty seeding and i.i.d. bootstrap; gate API docs missing parameters; PT assumes independence | BootstrapUncertainty is **still** an i.i.d. residual bootstrap on legacy `np.random.RandomState` (`conformal.py:1177`). The rest are re-checked in 04 and 05 | 04, 05 |

## 3. Ledger hygiene

### REC-01: close the April plan and give the audit trail one living ledger

**Axis:** Big-picture coherence
**File(s):**
- `docs/plans/active/remediation_2026-04-29.md:11,77-623`
- `docs/plans/INDEX.md:1-59`
- `docs/audits/README.md:10-16,63-66`
- `.gitignore:80-81`

**Severity:** fix-recommended · **Confidence:** high
**Evidence:**
- 0 of 28 boxes ticked, against 15 tasks actually fixed.
- The counter greps the wrong heading level.
- `docs/audits/README.md:12` names `../../../gemini_audit_report.md`, a path outside the repo, as the "Current" audit, while `.gitignore:81` (`gemini_*.md`) would ignore such a file anyway.
- `git check-ignore -v docs/audits/codex-comprehensive-audit-2026-04-29.md` gives `.gitignore:80:codex-*.md`. A 428-line audit sits on disk but is silently untracked.
- `docs/plans/INDEX.md:4` says "v0.4.0 Complete, v1.0 Release Candidate".

**Observation:** The project produces a lot of audit material (12 reports before this one) but never records a finding's outcome. Readers, and lever's W12 count, cannot tell whether a finding was fixed.
**Reasoning:** For a library whose selling point is rigor, the audit trail is part of its trust surface. A reader opening `docs/audits/` today is sent to a nonexistent file and a January verdict of "Release Candidate Ready". Unrecorded outcomes also make every new audit re-derive old ones, as this one had to.
**Options:**
- **A — one ledger.** Add `docs/audits/LEDGER.md`: one row per finding ID, with status, the version that fixed it, and the commit. Rewrite `docs/audits/README.md` around it. Move the April plan to `docs/plans/implemented/` with the status table from §1 above. Fix `.gitignore` so audit files under `docs/audits/` are never ignored (anchor the patterns at the root: `/codex-*.md`, `/gemini_*.md`, `/AUDIT_*.md`).
  - *Pros:* one place to look; cheap.
  - *Cons:* someone has to maintain it.
- **B — GitHub issues as the ledger.** File every still-open item as an issue labelled `audit`, and link each issue from the reports.
  - *Pros:* the owner's fleet already uses issues for tracking; outcomes get closed automatically.
  - *Cons:* about 25 issues to file; the history of older findings stays in prose.
- **C — status quo.**
  - *Cons:* each audit re-derives the last.

**Recommendation:** A for history plus B for anything still open. The roadmap ([14](14_roadmap.md)) lists the issue drafts.

## Open questions
- Was skipping PyPI for v1.0.1 deliberate? 1.0.0 and 1.0.0rc1 are yanked on PyPI, so from 2026-01-08 to 2026-06-12 PyPI had no installable non-yanked release.
- Is `docs/audits/codex-comprehensive-audit-2026-04-29.md` meant to be published? It is ignored only by accident of the `.gitignore` pattern.

## What I didn't look at
- I did not re-verify the 8 FIXED rows without a ✓ beyond the planning pass; their owner files re-check the relevant surfaces.
- I did not open the 80 "not_error" and 42 "duplicate" W12 rows; I took lever's classification as given.
- The "Re-check" rows are delegated to files 03–06. If those files are silent on an item, it remains untriaged.
