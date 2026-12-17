# Documentation clarity — temporalcv audit 2026-12-08
> Scope: information architecture of README, `docs/`, examples gallery, notebooks, model cards, knowledge pages, planning and audit ledgers; gate naming and status language; README and quickstart structure; a docs-testing harness · Commit: 55b87d9 · Auditor: Claude (subagent D) · Method: inventory of every docs page, mapped onto Diátaxis (definitions checked at diataxis.fr/compass on 2026-12-08); proposals built on the execution evidence in `08_docs_accuracy.md`; one prototype script for the quickstart; current PyPI metadata for the docs-testing tools, fetched 2026-12-08.

## Summary
The documentation has a lot of content and no spine. One concept, the shuffled-target signal test, is explained in 47 files. The rolling-mean leakage example is re-told in 14 files (docs, examples, notebooks), and each copy has drifted differently. That is why `08_docs_accuracy.md` found about 30 contradictory gate descriptions and 60 API-broken snippets.

The fix is structural, not editorial:
- One Diátaxis-shaped tree, with a single explanation page for the gate.
- A reference generated from the docstrings, which are already doctested.
- A README and quickstart that run end to end and say what a HALT means.
- A CI harness that executes every Markdown block.

The gate's name and status labels are the deepest clarity problem. `gate_signal_verification` returns HALT exactly when the model works, and `run_gates` treats HALT as "stop". I recommend fixing the language now. I recommend an additive, non-breaking API path toward a separate "has-signal" check and "leakage-suspicion" checks; the one known consumer (`dml_ts`) does not call the gate API.

## Findings index
| ID | Severity | Confidence | One-line summary |
|----|----------|------------|------------------|
| CLAR-01 | fix-recommended | high | Restructure into Diátaxis: 4 quadrants, one page per concept, retire 9 pages |
| CLAR-02 | fix-recommended | high | Rename the gate's meaning in prose now; add a non-breaking signal/suspicion split |
| CLAR-03 | fix-recommended | high | README rewrite outline: runnable quick start, sourced comparison, test-tied evidence |
| CLAR-04 | fix-recommended | high | Quickstart rewrite: show the gate HALT on clean lags, then separate leakage |
| CLAR-05 | fix-recommended | high | Docs-testing harness: static API lint now, Sybil (MyST) execution next |
| CLAR-06 | fix-recommended | high | Generate the API reference from docstrings; keep hand-written pages as how-to |
| CLAR-07 | fix-recommended | medium | Model cards, examples and glossary: label synthetic data, real histories, add "signal" |
| CLAR-08 | minor-observation | high | Planning and audit ledgers: one index per folder, lifecycle visible, out of reader path |
| CLAR-09 | minor-observation | high | One canonical docs home with a `stable` that tracks PyPI |

---

### CLAR-01: Restructure into Diátaxis: 4 quadrants, one page per concept, retire 9 pages

**Axis:** Big-picture coherence
**File(s):** `docs/index.rst:46-124` (toctrees); `docs/tutorials/index.md:1-135`; all of `docs/guide/`, `docs/tutorials/`, `docs/api/`, `docs/knowledge/`, `docs/model_cards/`; `examples/` (21); `notebooks/` (15)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
- Diátaxis compass (diataxis.fr/compass, fetched 2026-12-08):
  - "informs action" + "acquisition of skill" → tutorial
  - "informs action" + "application of skill" → how-to guide
  - "informs cognition" + "application of skill" → reference
  - "informs cognition" + "acquisition of skill" → explanation
- Duplication, measured:
  - `grep -rc 'gate_signal_verification\|shuffled.target'` → **47** files (docs, examples, notebooks).
  - The rolling-mean-without-shift demo appears in **14** files: `common_pitfalls`, `why_time_series_is_different`, `feature_engineering_safety`, `examples_index`, `failure_cases`, `leakage_audit_trail`, `episode_01`, examples 10/11/12/14/16, notebooks 05/06.

**Observation**: The current tree mixes quadrants on almost every page.
- "Tutorials" (`docs/tutorials/`) holds how-to guides (walk_forward_cv, uncertainty), explanation (guardrails' philosophy, metric_selection) and an index that duplicates the gallery (examples_index).
- "Guide" holds explanation plus broken how-to code (common_pitfalls, algorithm_decision_tree).
- "API Guides" are hand-written reference with tutorials embedded.
- Notebooks form a third, parallel curriculum ("14-hour curriculum", `docs/tutorials/index.md:44`), and its pages link out as raw `.ipynb` downloads.

Gaps: there is no single explanation of what the signal test's null hypothesis is and why good models HALT. There is no user-facing stability/versioning page (ADR 0002 content exists only as an orphan ADR), no 1.x → 2.x migration page (migration notes live only in CHANGELOG sections, e.g. `CHANGELOG.md:112`, `:378-382`, `:711`), and no "use temporalcv splitters inside sklearn `cross_val_score`/`GridSearchCV`" how-to; that material is scattered across `api/cv.md` and examples.

**Options / target structure** (current page → target):

| Current | Quadrant now | Target | Action |
|---|---|---|---|
| `docs/quickstart.md` | tutorial (broken) | **Tutorial: "Your first leakage-aware evaluation"** | rewrite (CLAR-04) |
| notebooks 00, 00b, 01, 02, 05, 08, 10 | tutorial | **Tutorials 1–4** (rendered with myst-nb; one learning path) | merge into 4 rendered tutorials; retire the rest to "further reading" |
| notebooks 03, 04, 06, 07, 09, 11, 12, `demo.ipynb` | tutorial/explanation | how-to or explanation pages below | merge content; keep `demo.ipynb` as the Colab badge target only |
| `tutorials/walk_forward_cv.md` | how-to + explanation | **How-to: configure walk-forward CV for an h-step forecast** | keep, trim explanation |
| `tutorials/leakage_detection.md`, `tutorials/guardrails.md`, `tutorials/diagnostic_flowchart.md` | mixed | **How-to: check a pipeline with gates** + **Explanation: what each gate can and cannot detect** | merge 3 → 2 |
| `tutorials/feature_engineering_safety.md`, `tutorials/failure_cases.md`, `guide/common_pitfalls.md` §1–8 | mixed | **How-to: build features without lookahead** (one canonical rolling/threshold/groupby example each) | merge 3 → 1 |
| `tutorials/high_persistence.md`, `tutorials/metric_selection.md` | mixed | **How-to: evaluate a sticky series (MASE, MC-SS)** + glossary entries | merge 2 → 1 |
| `tutorials/uncertainty.md`, `multi_horizon.md`, `lag_selection.md` | how-to | how-to (keep) | fix code (DOC-06) |
| `troubleshooting.md` | how-to (FAQ) | how-to (keep) | fix code |
| `tutorials/examples_index.md` | index | — | **retire** (sphinx-gallery generates `auto_examples/index`) |
| `tutorials/index.md` | index | — | **retire** in favour of a "Learn" landing in `index.rst` |
| examples 00–05 | tutorial-ish | gallery "Core concepts" | keep |
| examples 06–15 | "Real-World Case Study" on synthetic data | gallery "Domain scenarios (synthetic data)" | relabel (CLAR-07) |
| examples 16–20 | failure demos | gallery "Failure cases" | keep; fix example 16 |
| `guide/why_time_series_is_different.md` | explanation | **Explanation: why time series break i.i.d. CV** | keep, fix code |
| `guide/algorithm_decision_tree.md` | explanation/how-to | **Explanation: choosing a splitter and a test** | keep, fix code |
| `knowledge/mathematical_foundations.md`, `assumptions.md` | explanation | Explanation (keep) | — |
| `knowledge/episodes/01-03`, `knowledge/leakage_audit_trail.md` (orphans) | design history | **Project → design notes**, or retire into ADRs | include under hidden toctree or retire |
| `api/*.md` (21, hand-written) | reference + tutorial | **Reference: generated** (`autosummary`) + 1-paragraph module intros | CLAR-06 |
| `glossary.rst`, `knowledge/notation.md` | reference | Reference (keep; add terms, CLAR-07) | — |
| `SPECIFICATION.md` (repo root, not in docs) | reference | **Reference: frozen defaults and formulas** (include via MyST `{include}`) | publish |
| `model_cards/*` | reference | Reference (keep `gate_signal_verification`; retire `walk_forward_cv` into docstring) | CLAR-07 |
| `validation_evidence.md` | reference | **Reference: validation evidence (generated from tests)** | regenerate (CLAR-03) |
| `benchmarks.md`, `benchmarks/methodology.md`, `benchmarks/reproduce.md` | report + how-to | **Explanation: benchmark report (dated, versioned)** + how-to reproduce | keep, stamp version |
| `testing_strategy.md` | contributor | **Contributing → testing** (out of user nav) | move |
| `adr/0001`, `adr/0002` (orphans) | explanation | **Project → design decisions**; derive a user page "Stability and versioning" | include |
| `ASSESSMENT_CHECKLIST.md`, `HUB_RELATIONSHIP.md` (orphans) | internal | — | **retire** from `docs/` (move to `docs/plans/archive/`) |

Net effect:
- Retire or merge 9 user-facing pages: examples_index, tutorials/index, failure_cases, guardrails, diagnostic_flowchart, metric_selection, feature_engineering_safety (merged into common_pitfalls' successor), ASSESSMENT_CHECKLIST, HUB_RELATIONSHIP.
- Add 3 pages: the gate explanation, stability/versioning, migration 1.x → 2.x.
- Generate about 20 reference pages.

**Reasoning**: Every duplicate is a copy that drifts. The 30 contradictory gate descriptions in DOC-01 are 30 copies of one idea. One canonical page per concept, with the others linking to it, is the only structure that stays correct without a heroic audit each release.

**Recommendation**:
1. Do the merges in the order README → quickstart → gate explanation → features how-to → generated reference. That order follows reader traffic.
2. Keep URLs stable with `sphinx-reredirects` (or RTD redirects) for retired pages.
3. Caveat: notebooks hold the richest narrative. Converting them to rendered myst-nb pages is the largest single effort, and it adds kernel execution to the docs build.

---

### CLAR-02: Rename the gate's meaning in prose now; add a non-breaking signal/suspicion split

**Axis:** API design
**File(s):** `src/temporalcv/gates.py:90-96` (GateStatus), `:302-715` (`gate_signal_verification`), `:161-174` (`ValidationReport.status`), `:897-980` (`gate_suspicious_improvement`); every site in DOC-01
**Severity:** fix-recommended
**Confidence:** high
**Evidence**: Prototype `$S/D/qs_proto.py`: AR(1) φ=0.95, n=600, `LinearRegression`, WalkForwardCV (40 folds × 5, horizon=1), compared with true persistence y[t−1]:

```
clean lags                   signal-gate=HALT (p=0.010)  MAE model=0.798 persistence=0.816  suspicious-improvement=PASS (+2%)   DM p=0.215  n_test=200
lags + centered MA (leak)    signal-gate=HALT (p=0.010)  MAE model=0.479 persistence=0.816  suspicious-improvement=HALT (+41%)  DM p=7.57e-13  n_test=200
```

`grep` of `~/Claude/double_ml_time_series` (the consumer named in ADR 0001) for `gate_signal_verification|run_gates|GateStatus` → 0 hits.

**Observation**:
- The function name says "verification", the result name says `signal_verification`, and the status it returns for a working model is `HALT`. `GateStatus` documents HALT as "Critical failure - stop and investigate" (`gates.py:93`), and `run_gates` makes any HALT the report's status (`:170-171`).
- The prototype shows the signal gate cannot separate legitimate signal from leakage: it HALTs on both. A plausibility check against the right baseline does separate them.
- Users therefore get a status vocabulary meaning "stop" attached to a test whose positive outcome means "go on to the next check".

**Options**:
- **A. Language only (non-breaking; do now).** One canonical wording, included everywhere:
  - Concept: "**shuffled-target signal test**: does the model predict out-of-sample better than it does when the target is block-permuted?"
  - HALT: "**Signal present.** Expected for a working model; *not* evidence of leakage by itself. Next: check the signal is plausible (`gate_suspicious_improvement` against true persistence, `gate_synthetic_ar1`)."
  - PASS: "**No detectable signal.** The model does no better than on shuffled targets; check features and horizon."
  - Never mention WARN or SKIP for this gate.
  - Pro: zero risk. Con: `if report.status == "HALT": raise` stays a trap whenever this gate is in the report.
- **B. Additive API (non-breaking; next minor release).**
  - Add `details["signal_detected"]: bool` and `details["interpretation"]: str` to the result.
  - Add a first-class result: `test_predictive_signal(model, X, y, …) -> SignalTestResult(has_signal, pvalue, improvement_ratio, …)` with `.to_gate(on_signal="pass")`, so users can feed `run_gates` a status that means "stop" only when something is wrong.
  - Keep `gate_signal_verification` unchanged, documented as "diagnostic, not a stop condition".
  - Pro: no behavior change; gives correct defaults to new code. Con: two entry points for one test during the transition.
- **C. Flip the statuses in place** (PASS when signal). **Reject.** Old pipelines would raise on the opposite condition without any error; this is the worst kind of breaking change.
- **D. Split into two gates in 3.0** (breaking, with a deprecation cycle).
  - `gate_has_signal`: PASS if signal; HALT (or WARN) if none, meaning "model learned nothing".
  - Leakage-suspicion gates (`gate_suspicious_improvement`, `gate_synthetic_ar1`, possibly a "beats the theoretical bound on your own data" check) that HALT only when the result is implausibly good.
  - `run_gates` then means "stop" consistently.
  - Deprecate `gate_signal_verification` with `FutureWarning`, not `DeprecationWarning`: the repo's pytest config ignores DeprecationWarning (`pyproject.toml:119-121`) and default Python filters hide it from end users.
  - Pro: names match semantics; HALT means "stop". Con: a breaking change for unknown PyPI users; needs a migration page.

**Reasoning**: The status vocabulary is shared across gates (`GateStatus`), so it cannot carry gate-specific meaning on its own. The fix is to make each gate's HALT mean "something is wrong" (option D), or to stop presenting this test as a gate (option B). The one known consumer is unaffected either way.

**Recommendation**: A immediately, B in 2.4, D only if B's adoption shows users still route this test into `run_gates`. Caveat: the statistical validity of the block-permutation null under persistence is auditor A/B's call. The language above is deliberately silent on it, beyond "expected for a working model".

---

### CLAR-03: README rewrite outline: runnable quick start, sourced comparison, test-tied evidence

**Axis:** Big-picture coherence
**File(s):** `README.md:1-234`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**: DOC-02 (quick start raises and MASE call crashes), DOC-05 (evidence table overstates), DOC-14 (platforms, extras, examples), DOC-12 (BibTeX). PyPI renders this file (`pyproject.toml:5`).

**Observation**: The README currently orders logo → install → 4-line quick start → status table → "Why" → comparison → features → pipeline flowchart → pitfalls → extras → docs → evidence → citation. The two code paths a newcomer copies first do not run as written.

**Target outline** (each code block self-contained and CI-tested; see CLAR-05):
1. **One-sentence purpose and audience.** "Leakage-aware cross-validation and forecast-evaluation tools for time series: splitters that derive the train/test gap from the forecast horizon, persistence-aware metrics and tests, and diagnostic gates."
2. **Install.** Core install plus a table of extras generated from `pyproject.toml` (`pandas`, `changepoint`, `compare`, `fred`, `monash`, `gluonts`, `benchmarks`, `all`, `docs`, `dev`). State exactly what `all` omits.
3. **60-second quick start** (about 25 lines; runs end to end):

```python
import numpy as np
from sklearn.linear_model import LinearRegression
from temporalcv import WalkForwardCV, dm_test, compute_mase
from temporalcv.gates import gate_signal_verification, gate_suspicious_improvement

rng = np.random.default_rng(0)
s = np.zeros(600)
for t in range(1, 600):
    s[t] = 0.95 * s[t - 1] + rng.standard_normal()
y, X, naive = s[2:], np.column_stack([s[1:-1], s[:-2]]), s[1:-1]   # lags 1-2; persistence = y[t-1]

cv = WalkForwardCV(n_splits=40, horizon=1, test_size=5)            # gap derived from horizon
err_m, err_p = [], []
for tr, te in cv.split(X):
    pred = LinearRegression().fit(X[tr], y[tr]).predict(X[te])
    err_m += list(y[te] - pred); err_p += list(y[te] - naive[te])

print(gate_signal_verification(LinearRegression(), X, y, random_state=0))
# [HALT] signal_verification: ... (model has signal)   <- expected: the lags carry signal
print(gate_suspicious_improvement(np.mean(np.abs(err_m)), np.mean(np.abs(err_p))))
# [PASS] ... improvement is plausible vs persistence   <- leakage would show up here
print(dm_test(np.array(err_m), np.array(err_p), h=1, loss="absolute").pvalue)
```

   Follow it with three sentences: what HALT means here, what would indicate leakage, and a link to the gate explanation page. The exact printed lines must come from the CI run, not be typed by hand.
4. **What the gates mean.** The CLAR-02 option A wording, in a two-row table: signal test plus the plausibility gates. No WARN row for the signal test.
5. **Core features.** Splitters (walk-forward, purged/combinatorial, nested), tests (DM, PT, GW, CW, SPA), persistence metrics, conformal (with the existing exchangeability caveat, `README.md:60`), with one-line links to the how-to pages. Import only from top-level `temporalcv` (DOC-15).
6. **Comparison table, honest and dated.** Columns: capability | temporalcv | scikit-learn | sktime | darts. Each non-temporalcv cell carries a footnote with the package version checked, the doc URL and an "as of YYYY-MM" date. Use "not built in" instead of ✗ where a recipe exists. Keep the existing `TimeSeriesSplit(gap=…)` footnote (`README.md:74`) as the model. I did not verify the current sktime/darts cells (open question for EXT).
7. **Validation evidence** (generated; see CLAR-05):

| Claim | Test | DGP | Sims | Asserted bound |
|---|---|---|---|---|
| DM size under H0 | `tests/monte_carlo/test_dm_coverage.py::…type_i_error_control` | iid N(0,1) loss differentials | 500 | 2–10 % at α=0.05 |
| Split-conformal coverage | `tests/monte_carlo/test_conformal_coverage.py::…95_homoscedastic` | iid linear y=2x+1+ε | 500 | 90–99 % for 95 % nominal |
| DM sign/significance vs R | `tests/cross_validation/test_dm_vs_r_forecast.py` | comparable synthetic cases (not identical draws) | 6 cases | sign + reject agreement at α=0.10 |
| Gap enforcement | `tests/property/test_cv_invariants.py::…test_gap_always_respected` | Hypothesis, 100 examples | — | `min(test) − max(train) − 1 ≥ extra_gap` (horizon left unset, `:78-91`) |

   Benchmarks go under "Benchmarks (statsforecast models on an M4 subset, v1.0.0-rc1, 2025-12-31)", not "Validation".
   Note: the gap property test never sets `horizon`, so the horizon-derived part of the gap rule has no property test. That was verified directly in DOC-11 but is not in CI. This is for the testing auditor.
8. **Platforms and Python.** "Tested in CI on Linux and Windows, Python 3.10–3.12". Add macOS or 3.13/3.14 only after CI covers them.
9. **Citation.** "Use GitHub's *Cite this repository* (from `CITATION.cff`)". If BibTeX stays, generate it with `cffconvert` in the release workflow.
10. **Links.** Docs (stable), changelog, contributing, license.

Removed from the README: the "4 lines" claim, `raise` on HALT, the PASS→Deploy flowchart, "21 real-world cases", and the ecosystem section (move it to the docs "Project" page).

**Recommendation**: Adopt the outline. The quick start must be the CI-executed artifact; the README includes its output.

---

### CLAR-04: Quickstart rewrite: show the gate HALT on clean lags, then separate leakage

**Axis:** Domain methodology
**File(s):** `docs/quickstart.md:1-287`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**: DOC-03. Step 2 raises on the page's own data; the workflow asserts; the "persistence" baseline is zero and flips the DM conclusion (−5.44 vs +1.22). The `qs_proto.py` output is in CLAR-02.

**Observation**: The current quickstart teaches six features in six disconnected steps. They use three different train/test cut-offs (150, 120/160, 200) and two different lag counts. One deliberately "simple" model (Ridge α=1 on 2 lags) does not beat persistence on that data.

**Target outline** (one dataset, one forecast task, one narrative; every step prints its expected output, and CI checks it):
0. **The task, stated up front.** "At the close of day t, predict y[t+1]. The persistence forecast is y[t]." The earlier draft `05-documentation-and-examples.md` in this folder proposes the same framing.
1. **Data.** AR(1) φ=0.95 (n=600) with two feature sets: (a) lags 1–2, which is legitimate; (b) lags plus a centered 5-point moving average, a classic leak.
2. **Walk-forward split.** `WalkForwardCV(n_splits=40, horizon=1, test_size=5)`; show one `SplitInfo` and the derived gap.
3. **Signal test.** Run `gate_signal_verification` on both feature sets. Both HALT (p≈0.01). The text says: "HALT = signal present; expected; not a leakage verdict."
4. **Plausibility versus the right baseline.** Use out-of-sample MAE against true persistence, then `gate_suspicious_improvement`: (a) +2 % PASS, (b) +41 % HALT. This is the step that catches the leak.
5. **Is the clean model better than persistence?** `dm_test` on the 200 paired errors, with the minimum-n note. In the prototype, p=0.215: "no evidence the model beats persistence". That is an honest and instructive ending.
6. **Intervals.** Split conformal calibrated on a held-out block, with the coverage caveat for autocorrelated data. Link to `AdaptiveConformalPredictor`.
7. **Sticky-series metrics.** MC-SS on *changes* relative to the origin (`y[t+1] − y[t]` vs `ŷ[t+1] − y[t]`), with the threshold from training changes.
8. **Next steps.** Links to the gate explanation, the features how-to and the splitter how-to.

**Recommendation**: Adopt. Delete the "Complete Workflow" block: the page itself becomes the complete workflow, and Sybil runs it top to bottom (CLAR-05). Caveat: the numbers above come from one seed on `dev313` (numpy 2.x). Let CI pin and print them; do not hard-code them in prose.

---

### CLAR-05: Docs-testing harness: static API lint now, Sybil (MyST) execution next

**Axis:** Code quality
**File(s):** `.github/workflows/ci.yml:59-71` (docstring doctests only), `:118-141` (Sphinx), `:144-171` (examples), `:173-200` (notebooks); `pyproject.toml:43-54`
**Severity:** fix-recommended
**Confidence:** high
**Evidence**:
- CI runs `pytest --doctest-modules src/temporalcv/` (`ci.yml:71`). Nothing executes `README.md` or `docs/**/*.md`.
- PyPI JSON API, fetched 2026-12-08:

```
pytest-markdown-docs 0.9.2  2026-03-23  requires_python>=3.9
sybil               10.2.0  2026-11-22  requires_python>=3.11
myst-nb              1.4.0  2026-03-02  requires_python>=3.10
pytest-codeblocks   0.18.0  2026-06-15  requires_python>=3.10
mktestdocs           0.2.5  2025-07-25  requires_python>=3.8
phmdoctest           1.4.0  2022-03-19  (stale; do not adopt)
```

- Sybil docs (sybil.readthedocs.io, MyST page): parsers `sybil.parsers.myst.{PythonCodeBlockParser, DocTestDirectiveParser, SkipParser, ClearNamespaceParser}`; invisible setup blocks via `<!--- invisible-code-block: python … --->`; skip via `<!-- skip: next "reason" -->`; the namespace is shared within a document by default.
- pytest-markdown-docs README: `pytest --markdown-docs`; `python notest` and `python continuation` info strings; a `pytest_markdown_docs_globals` hook.

**Observation**: Docstring examples are tested and accurate. The prose docs are neither tested nor accurate (DOC-06: 60 of 317 executable blocks fail on the API).

**Proposed harness** (three tiers):
1. **Static API lint** (now; about 1 s; no data needed). Add `scripts/check_doc_api.py`, adapted from `$S/D/static_check_full.py`, to CI. It:
   - resolves every `from temporalcv… import` in `README.md`, `docs/**/*.md` and `examples/*.py`;
   - binds every call to an imported temporalcv callable with `inspect.signature(...).bind`;
   - compares every `def …` and `@dataclass` stub with the real signature and fields;
   - greps for forbidden patterns: `definitive leakage`, `LEAKAGE DETECTED`, `\.status == "(HALT|PASS|WARN)"` on a GateResult variable, `gap=` in calls, `run_gates(X`.
   - **Measured on this audit's 60 API-failing blocks: the call binder flags 34 of 48 FAILS-API blocks, and an undefined-temporalcv-name pass catches all 12 FAILS-IMPORT blocks (46 of 60). It also catches the 7 function-signature and 7 dataclass drifts (DOC-07; method stubs need class-qualified lookup), every DOC-01 phrase and all 6 DOC-08 sites.**
2. **Execution with Sybil** (MyST parsers; one CI job on Python 3.12, since Sybil needs ≥ 3.11):
   - `docs/conftest.py` with `Sybil(parsers=[PythonCodeBlockParser(), SkipParser(), ClearNamespaceParser()], patterns=["*.md"], path=".")`, plus a root-level instance for `README.md`.
   - Rule: every page runs top to bottom in one namespace. A page that needs shared data defines it in a visible first block or an invisible setup block. There is no global magic `X`/`y`, so pages stay copy-pasteable.
   - Illustrative "WRONG" fragments become self-contained (a 5-row DataFrame) or carry `<!-- skip: next "anti-pattern illustration" -->`. CI fails if the skip count rises above a recorded budget, so skipping cannot become the default.
   - Expected-output comments become assertions or doctest blocks. For example, `assert result.status is GateStatus.HALT` replaces `# Status: HALT (leakage detected!)`.
   - **This catches:**
     - the 12 FAILS-IMPORT blocks and the 28 FAILS-API blocks whose error is already visible at run time;
     - the 20 FAILS-API blocks hidden "behind context", once pages are self-contained;
     - quickstart Steps 2 and 7, the model-card dead branch and the leakage tutorial's `n_shuffles=5` PASS (all 5 WRONG-OUTPUT blocks), because each must assert the status it claims;
     - both FAILS-RUNTIME blocks.
3. **Rendered tutorials** (with the CLAR-01 restructure). Convert the 4 tutorial notebooks to MyST-NB text notebooks executed at docs build (`nb_execution_mode = "cache"`), so the outputs readers see are the outputs CI computed. Keep sphinx-gallery for `examples/`; it already executes them.

Alternatives considered:
- `pytest-markdown-docs`: simpler; runs on 3.10. Its skip and continuation markers live in the fence info string (`python notest`). I did not verify how MyST/Pygments render a fence whose info string has extra words; test that before choosing it.
- `pytest-codeblocks`: similar scope.
- `mktestdocs`: minimal; no skip or continuation semantics.

**Recommendation**: Tier 1 this week; tier 2 with the README/quickstart rewrite; tier 3 with the IA restructure. Add `sybil` (and `myst-nb` at tier 3) to the `docs` extra, pinned with lower bounds.

---

### CLAR-06: Generate the API reference from docstrings; keep hand-written pages as how-to

**Axis:** Style+consistency
**File(s):** `docs/api/*.md` (20 hand-written pages); `docs/api/viz.md:67-203` (the only autodoc usage); `docs/conf.py:23-63` (autodoc, napoleon, typehints already configured)
**Severity:** fix-recommended
**Confidence:** high
**Evidence**: DOC-07 (9 signature stubs differ; 7 of 22 dataclass blocks drift). The CI doctest job validates the docstrings (`ci.yml:59-71`). `docs/ASSESSMENT_CHECKLIST.md:112-118` records an automodule migration that never landed (`docs/api_reference/` does not exist).

**Observation**: The project maintains two references: NumPy-style docstrings, which are tested, and hand-written Markdown, which is not and has drifted. Readers of the hosted docs see only the drifted one.

**Proposal**:
- `docs/reference/index.rst` with `autosummary` over the top-level `__all__`, grouped by module, with `:toctree: generated/` and `autosummary_generate = True`. Generating from `__all__` also documents exactly the ADR 0002 stable surface.
- Each `docs/api/<module>.md` shrinks to a how-to intro: "when to use", one runnable example, and links into `generated/`. Signature blocks, parameter tables and dataclass field lists are deleted from Markdown.
- `sphinx-gallery`'s `doc_module` backreferences (`conf.py:169`) then attach example thumbnails to each generated entry automatically.

**Recommendation**: Do it alongside CLAR-01. It removes the largest drift source and is mostly configuration.

---

### CLAR-07: Model cards, examples and glossary: label synthetic data, real histories, add "signal"

**Axis:** Style+consistency
**File(s):**
- `docs/model_cards/README.md:1-78`, `gate_signal_verification.md`, `walk_forward_cv.md`, `TEMPLATE.md`
- `examples/README.rst:6-7,33`, examples 01–15 headers
- `examples/16_failure_rolling_stats.py:11,18,24`
- `docs/glossary.rst:1-161`

**Severity:** fix-recommended
**Confidence:** medium (some of these are editorial judgements)
**Evidence**:
- The glossary terms are T1, T2, T3, HAC, DM test, PT test, MC-SS, walk-forward CV, cross-fitting, gap, leakage, gate, HALT, WARN, PASS, SKIP, conformal prediction, wild bootstrap, coverage, volatility regime and direction regime. There is no "signal", "persistence (baseline)", "horizon", "extra_gap", "MASE", "block permutation", "permutation p-value", "move threshold" or "synthetic data".
- Model-card histories start in 2024; the first commit is 2025-12-04 (DOC-10).
- 15 example headers say "Real-World Case Study"; `examples/README.rst:33` says all use synthetic data.

**Proposals**:
- **Examples:**
  - Retitle 06–15 "Scenario: <domain> (synthetic data shaped like <domain>)".
  - Put a one-line provenance box at the top of each: "Data: synthetic AR(1)+seasonality, seed 42; optional real-data path: FRED DGS10 (needs `[fred]` + `FRED_API_KEY`)". Only 01 and 02 have one.
  - Fix example 16's docstring so it names `gate_suspicious_improvement` and says "includes y[t]".
  - Replace example 01's "should PASS" with the CLAR-04 contrast.
- **Model cards:** keep the Mitchell et al. structure (`model_cards/README.md:3`), but:
  - Generate the Parameters table from the signature.
  - Replace "Version 1.0.0" with "Applies to temporalcv ≥ 2.0 (see CHANGELOG)". Replace the invented history with links to the CHANGELOG entries that changed the component, or delete the history section.
  - Add an "Evaluation data" section that names the Monte Carlo test and its DGP, as a model card should.
  - Retire `walk_forward_cv.md` into the class docstring plus the how-to: a splitter has little "intended use / out-of-scope" content beyond the docstring.
  - For `gate_signal_verification`, the card's "Intended use" should become "verify a model has out-of-sample signal", and "Out-of-scope" should add "deciding whether signal is leakage".
- **Glossary:** add the missing terms above. Rewrite HALT/WARN/PASS as *generic* status definitions, with a "for the signal test, see …" pointer. Add "signal (in the shuffled-target test)" with the CLAR-02 wording. Link each term to its explanation page.

**Recommendation**: Adopt; it is low cost once CLAR-01 fixes the page set.

---

### CLAR-08: Planning and audit ledgers: one index per folder, lifecycle visible, out of reader path

**Axis:** Style+consistency
**File(s):**
- `docs/plans/INDEX.md:1-60`; `docs/plans/{active,archive,implemented,reference}/`
- `docs/plans/{gap-to-extra-gap-test-fix-plan.md, temporal-validation-ecosystem-plan.md, v2_roadmap.md}` (loose at the root)
- `docs/plans/active/phase1_gates.md:4`; `docs/plans/active/remediation_2026-04-29.md:6`
- `docs/audits/README.md:1-80`; `gemini-audit-report.md` (repo root)
- `docs/conf.py:95` (`exclude_patterns` includes `audits`, `plans`)

**Severity:** minor-observation
**Confidence:** high
**Evidence**:
- `docs/plans/INDEX.md:4` → "Status: v0.4.0 Complete, v1.0 Release Candidate".
- `phase1_gates.md:4` → "Status: ✓ COMPLETE (2025-12-04)", yet it sits in `active/`.
- The remediation plan declares a lifecycle `active → implemented → archived` "per `docs/plans/INDEX.md`" (`:6`); INDEX does not describe one. It has 25 `- [ ]` and 0 `- [x]` items.
- `docs/audits/README.md:12` marks a nonexistent file as "Current" (DOC-17). This audit's own folder now holds two naming schemes (`02-…`/`05-…` from another pass, and `08_…`/`09_…`).

**Observation**: A reader who wanders into `docs/plans/` or `docs/audits/` on GitHub cannot tell what is current. Sphinx correctly excludes both folders, but they are linked from user pages: `CHANGELOG.md:275` and `docs/validation_evidence.md`.

**Proposal**:
- **`docs/plans/README.md`** (replacing INDEX.md as the entry point):
  - A one-paragraph lifecycle: `active/` = being executed; `implemented/` = done, kept for rationale; `archive/` = abandoned or superseded; `reference/` = background.
  - A table of `active/` only, with owner, last-touched date and open-checkbox count, generated by a small script so it cannot go stale.
  - Move `phase1_gates.md` to `implemented/` and the three loose files into folders.
  - Move `ASSESSMENT_CHECKLIST.md` and `HUB_RELATIONSHIP.md` here from `docs/`.
- **`docs/audits/README.md`:**
  - First line: "Latest audit: `2026-12-08/` (summary: `2026-12-08/00_summary.md`)".
  - Then a generated table of every tracked audit (date, auditor, scope, status: open / remediated / superseded) and a "remediation tracking" link to the GitHub issues or plan, not to prose.
  - One folder per audit date, with one naming scheme inside.
  - Move the root `gemini-audit-report.md` into `docs/audits/2026-01-09/`.
  - Fix the `.gitignore` patterns that silently ignore audit files (C2's seed: `codex-*.md`, `AUDIT_*.md`), so the ledger is complete.
- **What a reader sees first.** Neither folder should be reachable from user docs except one "Project → audits and plans" link in the docs footer.

**Recommendation**: Adopt. It is a small, script-backed change. The generated tables are the point: hand-maintained status lines are what went stale here.

---

### CLAR-09: One canonical docs home with a `stable` that tracks PyPI

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), W4).** The evidence reads RTD's version settings, not what RTD serves. `stable` does point at v2.2.1, but no build of it has succeeded: `/en/stable/` and `/en/latest/` both serve the 1.0.0 docs built on 2026-04-29, because all 11 later builds failed under `fail_on_warning`, ten of them on an empty EPUB `version` (see the note under 07 CI-08). The README's `/en/latest/` links therefore show 1.0.0 today. Before RTD can be the canonical home, two things are needed. The owner must relink the RTD project to `brandon-behring/temporalcv`; it points at `brandonmbehring-dev/temporalcv`, which is not public. And the build must pass: set `version` in `docs/conf.py`, or drop EPUB from `formats`. Until both are done, GitHub Pages is the only current home.

**Axis:** Style+consistency
**File(s):** `.readthedocs.yaml:1-24`; `.github/workflows/docs.yml:1-60`; `pyproject.toml:96`; `README.md:12,19-21,183-186`
**Severity:** minor-observation
**Confidence:** high
**Evidence**:
- `readthedocs.org/api/v3/projects/temporalcv/versions/?active=true` → `[('latest','main'), ('stable','77d3d6a…')]`, and `git describe 77d3d6a` → `v2.2.1` (PyPI latest is 2.3.0).
- `https://brandon-behring.github.io/temporalcv/` → 200, deployed from `main` on every push (`docs.yml:3-5,45-54`).
- pyproject `Documentation = "https://github.com/brandon-behring/temporalcv#readme"`.

**Observation**: Readers can land on three homes. RTD `stable` describes 2.2.1, RTD `latest` and GitHub Pages describe unreleased main, and PyPI's "Documentation" link goes to the README. The README links to `/en/latest/`.

**Proposal**:
- Make RTD canonical. Activate a version per release tag and point `stable` at the newest tag; RTD's automation rules can activate new tags automatically.
- Set pyproject `Documentation` to `https://temporalcv.readthedocs.io/en/stable/`.
- Point README links at `/en/stable/`.
- Either retire the GitHub Pages deploy, or redirect it to RTD.
- Add a version switcher and a "you are reading docs for main" banner on `latest`.

**Recommendation**: Adopt with the next release. Caveat: I did not check RTD automation-rule settings, which need project-admin access.

---

## Open questions
1. Is a 3.0 with renamed gates (CLAR-02 option D) acceptable, given unknown PyPI users? PyPI download statistics were not checked.
2. Should the notebooks remain a separate "14-hour curriculum", or be folded into four rendered tutorials (CLAR-01)? This is an authoring-effort decision for the maintainer.
3. Is `SPECIFICATION.md` meant for users (publish it in docs) or for contributors (move to `CONTRIBUTING`)? Its "AUTHORITATIVE / Amendment Process" framing reads as contributor governance.
4. Should `mc_skill_score` require an explicit `threshold` (CLAR-03 and DOC-02)? That is a code-level API decision for C1/B.

## What I didn't look at
- **Notebook pedagogy:** I did not read the 15 notebooks for teaching quality, only grepped them for gate semantics.
- **Diátaxis mapping:** done from titles, headings and the code blocks I ran, not from a full read of every page's prose.
- **Sybil / pytest-markdown-docs:** not installed or trial-run on this repo. Recommendations rest on their docs and PyPI metadata (versions and dates above), not on a working prototype.
- **pytest-markdown-docs rendering:** not verified how MyST/Pygments render `python notest` info strings.
- **Comparison-table cells:** the sktime, darts and scikit-learn capability cells were not verified (left to EXT/LIT).
- **RTD project settings:** automation rules and redirects need admin access; I saw only the public versions API.
- **Accessibility and theme:** no review of furo theme or mermaid diagrams for accessibility or dark mode.
- **CLAR-04 prototype:** one seed, one environment (`dev313`); its numbers illustrate the design and are not a validated benchmark.
