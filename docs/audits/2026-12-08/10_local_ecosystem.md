# Local ecosystem: what else on this computer touches temporalcv — temporalcv audit 2026-12-08

> Scope: the 18 sibling directories under `~/Claude/` that depend on temporalcv, duplicate it, or feed it findings ·
> Commit: 55b87d9 · Auditor: Claude (main thread), working from a planning-pass explorer map · Method: every row marked ✓
> was re-checked by the main thread with grep or git on 2026-12-08; the other rows come from the explorer.

> **Note, 2026-12-08 (cross-audit pass).** Before publication, the names of private repositories that were not already public are replaced by labels, private repo A to G. The findings are unchanged; the owner keeps the key outside the repository.

## Summary

temporalcv is the "source of truth" for temporal validation across the fleet. Its single real code
consumer is dml_ts, which is locked to **2.2.0**, one release behind PyPI and two behind `main`. Five other repos
pin it, list it as an extra, or document it, and two of them document APIs that do not exist.

Three places hold copies or ports that have drifted from temporalcv, so fixes made here have not reached them:
- eval-toolkit's purged splitter still truncates the embargo, the bug #38 fixed here.
- Private repo G still teaches "definitive leakage detection".
- causal_inference_mastery keeps its own HAC estimator and splitters.

The open issues #55–#59 came from reviews in *other* repos (dml_ts, lever), and about five more findings from those reviews were never filed. temporalcv's own `[T2]` evidence cites internal "myga-forecasting" projects 65 times (in 21 tracked files); those projects no longer exist except as an archive in lever.

## Findings index

| ID | Severity | Confidence | One-line summary |
|---|---|---|---|
| ECO-01 | fix-recommended | high | eval-toolkit's copied purged splitter missed the #38 and #36 fixes |
| ECO-02 | fix-recommended | high | The main consumer dml_ts is locked to 2.2.0; a fresh install resolves 2.3.0, which is broken with statsmodels 0.15 |
| ECO-03 | fix-recommended | high | Private repo A documents temporalcv APIs that do not exist |
| ECO-04 | minor-observation | high | Private repo G ports the old "definitive leakage detection" semantics |
| ECO-05 | minor-observation | high | causal_inference_mastery duplicates HAC and splitters, with a different bandwidth rule |
| ECO-06 | fix-recommended | medium | About five upstream findings from consumer reviews were never filed as issues |
| ECO-07 | fix-recommended | high | 65 `myga` citations point at evidence no reader can inspect |

## Consumer and dependency map

| Repo | Relationship | Pin / lock | APIs used | Status ✓ |
|---|---|---|---|---|
| `double_ml_time_series` (dml_ts) | Main code consumer; ported splitters, HAC and the cross-fit helper *into* temporalcv (#7, #8, #9, #22) | `temporalcv>=2.0.0,<3` (`pyproject.toml:36`); `uv.lock:2465-2466` locks **2.2.0** | `TimeSeriesCrossValidator` (21 uses), `newey_west_se` (16), `finite_se`, `BlockedTimeSeriesCV`, `PurgedWalkForward`, `coverage_in_unit`, `optimal_bandwidth`, `ci_ordered`, `PurgedKFold` (tests and docs only; no `shuffle=True`), `newey_west_covariance`, `check_temporal_splitter`, `psd` | ✓ pin and lock. Last commit 2026-11-23; 161 uncommitted paths |
| private repo C | Indirect, through dml_ts at a git revision | `temporalcv==2.2.0` (`pyproject.toml:50`) | none directly | ✓ |
| private repo D | Optional extra resolved from **the local checkout** `~/Claude/temporalcv` (`pyproject.toml:4-5,30`) | follows local `main` | `WalkForwardCV`, `PurgedWalkForward`, `estimate_purge_gap`, `gate_suspicious_improvement` (all valid on 2.3.0) | ✓. Its venv follows whatever branch is checked out here |
| private repo E | Optional extra `temporal = ["temporalcv"]` (`pyproject.toml:26`) | unpinned | none | ✓ |
| private repo A | Extra `temporalcv>=1.0` (`pyproject.toml:31`) | unpinned | Documents APIs that don't exist (ECO-03) | ✓ |
| private repo B | No dependency; used temporalcv as an engineering benchmark (`docs/analysis/temporalcv_gap_analysis.md`) | — | — | from explorer |
| `lever_of_archimedes` | Hub. `patterns/library-design-playbook.md` names temporalcv as its target; `evidence/aci_scale_check.py` (the #55 reproduction) imports it | — | `AdaptiveConformalPredictor` | from explorer |

## Ports, copies and duplicates

| Location | What | Drift from temporalcv | ✓ |
|---|---|---|---|
| `eval-toolkit/src/eval_toolkit/splits.py:655,667` | `PurgedKFoldSplitter`, adapted from `cv_financial` (eval-toolkit v0.28.0, 2026-05-15) | `n_embargo = int(embargo_pct * n_samples)`: truncation, the bug fixed by temporalcv #38 (now `math.ceil`). No guard against an empty train set (#36). Last commit 2026-06-13, the same day #38 merged | ✓ |
| private repo G, `src/gates/shuffled_target.jl:140,164,193,207` | Julia port of the gates, DM, PT, HAC and CV | "Shuffled target test: definitive leakage detection" (`:140`); "`HALT` … (leakage detected)" (`:164`); `[T2] … (myga-forecasting-v2 validation)` (`:193`); `@warn "Leakage detected…"` (`:207`). Uses the old name `gate_shuffled_target`. Last commit 2026-03-09 | ✓ |
| `causal_inference_mastery/src/causal_inference/dynamic/hac_inference.py:50,76,249` | Its own Newey–West and splitters (`dynamic/cross_fitting.py`) | Bandwidth `floor(4·(T/100)^{2/9})`, the rule `statistical_tests.compute_hac_variance` uses and `hac.py` does not. Never references temporalcv | ✓ |
| `temporalcv` itself | `statistical_tests.compute_hac_variance` vs `hac.py` | Two HAC estimators with different automatic bandwidths, in one package (see [04](04_methodology_statistical_core.md)) | ✓ |

## Findings

### ECO-01: eval-toolkit's copied purged splitter missed the #38 and #36 fixes

**Axis:** Big-picture coherence
**File(s):** `~/Claude/eval-toolkit/src/eval_toolkit/splits.py:655,667`; temporalcv `src/temporalcv/cv_financial.py:25-30` (its "See Also" points readers to the eval-toolkit copy)
**Severity:** fix-recommended · **Confidence:** high
**Evidence:** `667:    n_embargo = int(embargo_pct * n_samples)`; the docstring at `:655` says "`floor(embargo_pct * n_samples)`". temporalcv CHANGELOG 2.2.0: "`math.ceil` so a small nonzero `embargo_pct` can never truncate to zero rows".

**Observation:** #17 closed as "keep separate", and the copy has not been synced since 2026-06-13.
**Reasoning:** eval-toolkit is published on PyPI (v1.12.0). For example, `embargo_pct=0.009, n=100` silently gives no embargo there. temporalcv's own docstring directs readers to the copy without warning them that it lags.
**Options:**
- **A — port the fixes.** Port #38 (ceil, one-sided per run) and #36 (empty-train guard) into eval-toolkit, with a parity test that imports temporalcv when it is available.
- **B — delegate.** Make eval-toolkit depend on temporalcv for purged splitting. This reverses the #17 decision.
- **C — status quo.**

**Recommendation:** A. File it as an issue on eval-toolkit. Also add a one-line caveat to temporalcv's "See Also" note until the copy is synced.

### ECO-02: dml_ts is locked to 2.2.0; a fresh install resolves 2.3.0, which is broken with statsmodels 0.15

**Axis:** Big-picture coherence
**File(s):** `~/Claude/double_ml_time_series/pyproject.toml:36`, `uv.lock:2465-2466`
**Severity:** fix-recommended · **Confidence:** high
**Evidence:** In a fresh venv, `temporalcv==2.3.0` + statsmodels 0.15.0 makes `select_lag_aic`/`select_lag_bic` return lag 1 with every criterion `inf` and no warning ([01](01_baseline_evidence.md) §3).

**Observation:** dml_ts's own backlog (`2026-11-24_backlog_landing.md:483`, from the explorer) notes that a fresh install gets 2.3.0, a version it never tested against its lock. dml_ts does not call the lag-selection functions, so its own results are unaffected. Its range `>=2.0.0,<3` does, however, admit the broken combination for anyone who installs it without the lock.
**Recommendation:** Release 2.3.1 (see [14](14_roadmap.md)). Then bump dml_ts's lock and rerun its 72 "sibling" tests (`results/audit_2026-11-21_evaluation_methods/temporalcv-sibling-tests.log`) as golden parity, as was done for the #38 embargo change.

### ECO-03: private repo A documents temporalcv APIs that do not exist

**Axis:** Big-picture coherence
**File(s):** `<private repo A>/docs/INTEGRATION_GUIDE.md:29,31,46,48,59,63`
**Severity:** fix-recommended (for that repo) · **Confidence:** high
**Evidence:**
- `WalkForwardCV(train_size=52, gap=2, ...)`: no such arguments; the real ones are `window_size`, `horizon` and `extra_gap`.
- `from temporalcv.diagnostics import shuffled_target_test`: no such function; the real one is `gates.gate_signal_verification`.
- `RegimeAwareCV`: does not exist.

**Recommendation:** Rewrite the guide against 2.3.x or delete it. Its `knowledge/FUTURE_DIRECTIONS.md:158` marks temporalcv as "READY to integrate", which these snippets contradict.

### ECO-04: Private repo G ports the old "definitive leakage detection" semantics

**Axis:** Big-picture coherence · **Severity:** minor-observation (the port is dormant) · **Confidence:** high
**File(s):** private repo G, `src/gates/shuffled_target.jl:140,164,193,207`
**Observation:** The port predates temporalcv 1.0.1's reframing of HALT as "signal detected; investigate". `library-design-playbook.md` plans a "TemporalCV.jl" port.
**Recommendation:** Before the Julia work resumes, add a header note to the Julia repo's README saying the gate semantics are superseded (link to the gate model card once [08](08_docs_accuracy.md) is fixed), or archive the repo.

### ECO-05: causal_inference_mastery duplicates HAC and splitters with a different bandwidth rule

**Axis:** Big-picture coherence · **Severity:** minor-observation · **Confidence:** high
**File(s):** `~/Claude/causal_inference_mastery/src/causal_inference/dynamic/hac_inference.py:50,76,249`; `dynamic/cross_fitting.py`
**Observation:** This is a teaching repo, so duplication is defensible. The bandwidth rule matches temporalcv's DM-internal HAC (`4(T/100)^{2/9}`), which [04](04_methodology_statistical_core.md) examines for labelling.
**Recommendation:** Accept as design for a learning repo. If temporalcv settles the bandwidth question (#56, and the labelling issue in 04), add one comment in that repo pointing at the decision.

### ECO-06: about five upstream findings from consumer reviews were never filed

**Axis:** Wildcard (process) · **Severity:** fix-recommended · **Confidence:** medium (sources read by the explorer; items 1, 2 and 4 cross-checked by auditors A and B)
**Where #55–#59 came from:**
- #55 came from `lever_of_archimedes/docs/plans/active/2026-11-knowledge-that-changes/` (record 10, idea 1; `evidence/aci_scale_check.py`).
- #56–#58 came from `double_ml_time_series/docs/audits/2026-11-22_mathematical_review/README.md:430-432`. That tree is **untracked** in dml_ts git, so the issues cite text that exists only on this disk.
- #59 came from a dml_ts worktree (`.worktrees/double_ml_time_series-test-drift-archived-replay/.../2026-11-24_backlog_landing.md:1290`).

**Unfiled items:**
1. The quadratic-spectral kernel is truncated at the bandwidth, so the estimate may not be PSD (`dml_ts …/2026-11-22_mathematical_review/README.md:386`). See [04](04_methodology_statistical_core.md).
2. `4(T/100)^(2/9)` is described as a bandwidth, but in NW (1994) it counts the autocovariances in the plug-in step (dml_ts worktree `2026-12-03_fold_geometry_protocol.md:425-440`). See 04.
3. The Model Confidence Set is recommended in `docs/guide/algorithm_decision_tree.md:173-175` but not implemented (`<private repo E>/docs/maintenance/guide_review_2026-10-22/other_repositories.md:227`).
4. Weighted (nexCP) split conformal is an enhancement idea (lever record 10, idea 4). See [12](12_literature_update.md).
5. ECO-01 itself.

**Recommendation:**
- File items 1–5 as issues (drafts in [14](14_roadmap.md)).
- Commit dml_ts's `docs/audits/2026-11-*` so the public issues cite durable text.

### ECO-07: 65 `myga` citations point at evidence no reader can inspect

**Axis:** Domain methodology / Big-picture coherence · **Severity:** fix-recommended · **Confidence:** high
**File(s):** `git grep -i myga` gives 65 mentions in 21 tracked files. In `src/` they are `[T2]` tags at, for example, `gates.py:22,71`, `persistence.py:17,53,202`, `regimes.py:16,50` and `guardrails.py:17,377`. The rest are in `SPECIFICATION.md:19,129`, docs and notebooks.
**Evidence:** No `myga-forecasting-v*` directory exists under `~/Claude/`. Archives exist at `lever_of_archimedes/Archive/myga_portable_20251220` and `reference_myga_original_minimal_20251220`.

**Observation:** `[T2]` means "empirically validated in prior work". Here the prior work is private, and it is no longer on disk except as an archive.
**Reasoning:** Thresholds that users act on are justified only by an internal project they cannot see: the move threshold at the 70th percentile, the 20% suspicious-improvement HALT, the regime cut-offs. The planning-pass estimate of about 160 mentions was wrong; the true count is 65.
**Options:**
- **A — public evidence.** Replace each myga `[T2]` with a reproducible public experiment (a script under `benchmarks/` with its output), or re-tag it `[T3]` (heuristic).
- **B — keep and explain.** Keep the tags, but add a single "Provenance" page that says what myga was, where the archive is, and that it is not public.
- **C — status quo.**

**Recommendation:** B now (cheap and honest), then A for the three thresholds that drive HALT decisions. This was task CITMTX/L4 in the April plan, still open ([02](02_prior_audit_reconciliation.md)).

## Knowledge base coverage (research-kb)

research-kb (MCP) holds:
- NW 1987, Andrews 1991, DM 1995, HLN 1997, PT 1992/2009, Tashman 2000, Bergmeir 2012;
- Gibbs–Candès 2021, Conformal PID 2023, Barber et al. 2023, CQR 2019, Chernozhukov et al. 2018.

It lacks:
- Lazarus et al. 2018, Kiefer–Vogelsang, NW 1994;
- López de Prado 2018, Hansen's SPA test, White's Reality Check, Giacomini–White, Clark–West;
- Künsch 1989, Politis–Romano 1994.

These are the primary sources behind half of temporalcv's `[T1]` tags, and behind #56. Ingesting them would let future audits verify citations offline. (The domain list was checked with `research_kb_list_domains` on 2026-12-08: `time_series` 72 sources, `econometrics` 45, `forecasting` 5. The holdings come from the explorer's read of the 2026-11-25 source backup.)

## Open questions
- Should the vol_edgefocus labs keep resolving temporalcv from this working tree? A feature branch checked out here changes what those labs import.
- Is private repo G alive or archived? The playbook's Julia plan says one thing; nine months of silence say another.

## What I didn't look at
- I spot-checked only the claims marked ✓. The analysis in private repo B, the mentions in private repo F and the counts of mentions in other personal writing come from the explorer and were not re-read.
- I did not run dml_ts's test suite against `main`.
- I did not read `.backups/` or most of `.worktrees/` (about 9,000 hits in mutation-testing scratch copies).
