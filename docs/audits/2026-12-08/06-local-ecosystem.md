# What the local computer adds to this audit

> **Note, 2026-12-08: an edit by the Claude cross-audit pass, not by the Codex audit.** Before publication, the names of two private repositories are replaced by the labels that [10_local_ecosystem.md](10_local_ecosystem.md) uses (private repo B and C). Nothing else in this file was changed.

The most useful adjacent project is `double_ml_time_series`. It exercises the package's splitters and long-run variance estimators through real downstream APIs and has saved reference outputs from before several functions moved to TemporalCV. A separate Julia implementation exposes a design difference in fold placement. Archived project postmortems explain where the leakage warning thresholds came from. These sources answer different questions about compatibility, mathematical validity and provenance.

## Projects and evidence

| ID and relationship | What was verified locally | Action supported by the evidence |
|---|---|---|
| **LOC-01 · High · Direct consumer** | At `double_ml_time_series@66aef23`, `pyproject.toml` requires `temporalcv>=2.0.0,<3`, while `uv.lock` resolves 2.2.0. The CV factory imports multiple splitter classes. Estimator code imports HAC and numerical validators. Its golden suite compares splitter indices, HAC values and estimator outputs to saved fixtures. A clean install with the audited 2.3.0 source passed **77/77** targeted downstream cases. | Change the hub's “could use” entry to “uses”. For changes to splitter ordering, error conventions, HAC bandwidth, standard errors or public validators, run the downstream checks below and publish the two tested revisions. Protect the saved references from automatic regeneration. [Hub relationship](../../HUB_RELATIONSHIP.md) · [Public DML repository](https://github.com/brandon-behring/double_ml_time_series) |
| **LOC-02 · Medium · Transitive consumer** | In private repo C at `4e084a2`, the constraints section reproduces a downstream DML environment with `temporalcv==2.2.0`. The DML git revision is pinned separately. | Document this as a historical, reproducible application environment. An upstream release does not automatically update its constrained result. Use its version combination when a downstream result changes. |
| **LOC-03 · Medium · Parallel implementation** | Private repo G (at `d3b25da`) identifies itself as Julia `0.1.0-dev`. It implements walk-forward splits, gates, regime/conditional metrics, DM/PT and Bartlett HAC. Its checks include time ordering, gap arithmetic and window lengths. The default expanding algorithm distributes test windows over the series. Python's `WalkForwardCV` places its requested windows contiguously at the end. | Write down which invariants are intended to match and which fold-placement behavior each language promises. If parity is a goal, compare actual train/test endpoints and forecast loss arrays with index bases aligned. [Existing Julia strategy](../../plans/reference/julia_strategy.md) |
| **LOC-04 · Medium · Recorded failure cases** | The March project archive contains the original MYGA `BUG-001_lag_leakage.md` and `BUG-003_threshold_leakage.md`, plus a separate annuity temporal-audit report and independent persistence scripts. BUG-001 identifies full-series normalization and rolling calculations as sources of lookahead. BUG-003 identifies full-series volatility quantiles. The hub pattern treats >20% improvement as a warning drawn from these experiences. | Label these as retrospective empirical cases. Link each transferable mistake to a synthetic, public reproducer and specify feature or threshold fit cutoff. Document that the 20% trigger depends on the task and baseline. Preserve the crucial difference between a deterministic past-only lag and a scaler fitted on future rows. [Recorded episodes](../../knowledge/episodes/) · [Threshold provenance](../../knowledge/episodes/episode_03_suspicious_improvement.md) |
| **LOC-05 · Low · Test design reused** | `eval-toolkit@2213863` explicitly credits TemporalCV's Monte Carlo helpers and adjusts its bootstrap acceptance band. This is reuse of a test design. Private repo B similarly credits packaging/lint guidance. | Reuse the distinction between golden numerical outputs and repeated-sampling calibration. A downstream reuse or a wider acceptance band provides no independent certification of TemporalCV's coverage rate. |
| **LOC-06 · Medium · Teaching artifact drift** | A downloaded January copy and the tracked introductory notebook both contain 28 cells. Nine differ in code or Markdown source, including renamed gate functions and changed horizon/gap syntax. Both still describe the gate as definitive in the summary cell. | Treat the repository copy as the editable source. Publish a version tag with downloaded notebooks and revise the interpretation in the canonical notebook. [Introductory notebook](../../../notebooks/01_why_temporal_cv.ipynb) · [Documentation findings](05-documentation-and-examples.md) |

### Downstream compatibility check

The run installed ordinary wheels built from clean archives of both projects in a fresh CPython 3.11.15 environment, with 2.3.0 supplied directly instead of the DML lock's 2.2.0. The 77 cases completed in 2.19 seconds. Two runtime warnings identified weak nuisance-model diagnostics in one rolling estimator test. An additional warning identified an unknown pytest timeout marker, because only core downstream dependencies and pytest were installed. The tested scenarios come from the golden and factory suites. A parity fixture can preserve a shared mistake, so keep independent mathematical checks alongside this test.

The pinned DML commit and Julia source returned HTTP 404 from their public remote URLs. The reproductions here require the local revisions listed above. The DML review is in the local project’s November mathematical-review folder.

From the TemporalCV checkout with the pinned sibling DML repository available, run the following commands.

```bash
set -eu
compat_tmp=$(mktemp -d)
mkdir "$compat_tmp/temporalcv" "$compat_tmp/dml"
git archive 930c86a | tar -x -C "$compat_tmp/temporalcv"
git -C ../double_ml_time_series archive 66aef23 | tar -x -C "$compat_tmp/dml"
uv venv --python 3.11 "$compat_tmp/venv"
uv pip install --python "$compat_tmp/venv/bin/python" "$compat_tmp/dml" "$compat_tmp/temporalcv" pytest
cd "$compat_tmp/dml"
unset DML_REGEN_GOLDEN
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg \
  "$compat_tmp/venv/bin/python" -m pytest -o addopts= -q \
  test/golden/test_golden_parity.py test/dml/test_cv_factory.py
```

The November DML mathematical review includes design-specific tests for temporal cross-fitting and inference. It distinguishes forward production forecasts from estimands that can permit two-sided nuisance fitting. Use that distinction when describing `PurgedKFold`, `PurgedWalkForward` and their intended estimands. Keep directions of training and validation explicit in the public splitter documentation. [Financial CV](../../api/cv_financial.md)

### One independent Julia comparison

With 60 observations, three expanding folds, a two-row horizon, a two-row total gap and two test rows, both implementations preserve two unused rows between training and test. They evaluate different dates. This was measured using the installed Python package and Julia 1.11.7 with the sibling project and its local manifest in a temporary directory. The Julia run used `--startup-file=no --compiled-modules=no --compile=min -O0` after a first run timed out during startup.

| Fold | Python `(last train, first test, last test)` | Julia, indices converted to zero-based |
|---|---|---|
| 1 | `(51, 54, 55)` | `(17, 20, 21)` |
| 2 | `(53, 56, 57)` | `(36, 39, 40)` |
| 3 | `(55, 58, 59)` | `(55, 58, 59)` |

Reproduce the endpoints in Python with `WalkForwardCV(n_splits=3, horizon=2, test_size=2).split(np.zeros(60))`. In Julia use `get_splits(WalkForwardCV(n_splits=3, horizon=2, gap=2, test_size=2), 60)` and subtract one from each returned index. This probe establishes fold placement for the stated configuration. No numerical cross-language agreement for DM/PT, HAC or conditional metrics was inferred from it.

## Local research material

| Material inspected | How it can change the documentation or verification |
|---|---|
| The `research-kb` paper fixtures contain Tashman's out-of-sample evaluation review, Bergmeir and Benítez on CV, Diebold and Mariano, the Harvey–Leybourne–Newbold adjustment, both the 1992 and 2009 Pesaran–Timmermann works, and Newey–West. Selected PDF title pages were checked. | Trace each formula or recommendation to the relevant page, equation, assumptions and horizon convention. Keep the 1992 directional test distinct from the later work on dependence. Use Tashman's rolling-origin design discussion to explain how resampling choices correspond to deployment. [TemporalCV mathematical foundations](../../knowledge/mathematical_foundations.md) |
| `research-kb/fixtures/papers` also holds Gibbs–Candès adaptive conformal inference and Angelopoulos–Candès–Tibshirani's conformal PID paper. The local research dossiers have a calibration chapter covering exchangeable, weighted and adaptive methods. | Use original papers to identify exactly which quantity is controlled over which sequence. The dossier is an index to the papers. A method mentioned in it still needs validation against the actual code, score quantile and update rule. [Conformal API](../../api/conformal.md) · [Adaptive conformal paper](https://arxiv.org/abs/2106.00170) |
| The local book library has forecasting and time-series reference texts including Shumway–Stoffer and Box–Jenkins et al. User document/download areas additionally contain *Time Series Forecasting in Python*, *Demand Forecasting Best Practices*, the Bergmeir–Benítez and Harvey et al. papers. The collection has repeated copies. | Use a textbook for an accessible explanation of forecast origin, forecast horizon, data availability and persistence. Use the original forecast comparison paper and amendment for the implementation claim. Deduplicate by DOI, title and edition before counting corroboration. [Bergmeir and Benítez](https://doi.org/10.1016/j.ins.2011.12.028) · [Harvey, Leybourne and Newbold](https://doi.org/10.1016/S0169-2070%2896%2900719-4) |
| The engineering hub maintains a bibliography, test patterns and project-specific leakage prevention notes. Local research caches and backup volumes include duplicate paper collections, a copy of the source knowledge base, old DML material and MYGA archive bundles. | Retain the primary paper identifier or pinned source revision in a research note. An archive of a sibling, cached paper, dossier summary and source PDF can all trace back to the same original observation. |

## Search coverage and limits

The inventory started with the repository's named hub, historical ecosystem plan, sibling checkouts and project dependency manifests. Searches used `temporalcv`, the name of private repo G, time-series CV, forecast, conformal, walk-forward, leakage, backtest, known author names and file-type filters. The scan inspected project source, imports and tests in promising matches to confirm dependencies in use. A targeted pass also checked code, data, document, download and project-archive roots, both locally mounted storage volumes, the research cache and the local library. PDF discovery used filenames and selected title pages. The 73 distinct matching filenames found in a bounded library search include multiple editions and copies. That count is neither a tally of independent papers nor a systematic literature search.

The current machine has a remote cloud-storage mount. The inventory treated remote-only material, unrelated personal folders, credentials and private contents of datasets as outside the local research search. The public report uses project-relative names, revision identifiers and bibliographic links. Historical datasets, backups and model output files were not copied or re-executed. Assertions in the archived case studies remain historical reports. [Ecosystem plan](../../plans/temporal-validation-ecosystem-plan.md) · [Recorded leakage audit trail](../../knowledge/leakage_audit_trail.md)
