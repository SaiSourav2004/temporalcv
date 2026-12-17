# Web facts: W1–W5

Every script here is read-only. Each one makes HTTP requests or `gh api` calls and prints what it finds; none writes to any service. All scripts were run on 2026-12-08 with `$PY` (Python 3.13.17) and rerun from a scratch copy the same evening (19:52–20:10 UTC); "rerun" below compares the two. The raw responses go to a `downloads/` folder beside the scripts, which is not kept: it holds third-party pages, PDFs and API dumps. The user agent is `audit-script/1.0`.

**To rerun:** copy this folder to a scratch directory, `mkdir downloads`, and run each script with `$PY -I <script>.py > <script>.out`. Two scripts need inputs fetched first:
- `w1_pypistats.py` reads the pypistats and PyPI JSON. Fetch `https://pypistats.org/api/packages/temporalcv/{recent,overall,overall?mirrors=true,overall?mirrors=false,python_minor,system}` and `https://pypi.org/pypi/temporalcv/json` into `downloads/`, under the names the script opens.
- `w4_rtd.py` reads the Read the Docs project, versions and builds JSON and the served pages' headers. Fetch them into `downloads/` as `rtd_projects_temporalcv_.json`, `rtd_projects_temporalcv_versions__limit_100.json` (`/versions/?limit=100`), `rtd_builds_all.json` (`/builds/?limit=100`), `rtd_page_{stable,latest}.headers` (`curl -I`) and `rtd_docopts_{stable,latest}.js` (`_static/documentation_options.js`). The script downloads each build's v2 JSON itself.

`w1_gh_code_search.py`, `w1_fork.py`, `w1_mentions_and_owner.py` and `w3_joss_policy.py` need an authenticated `gh`. Results that depend on the date (downloads, search counts, latest versions) will drift.

| Item | Scripts | Rerun |
|---|---|---|
| W1 | `w1_fork.py`, `w1_pypistats.py`, `w1_gh_code_search.py`, `w1_mentions_and_owner.py` | Identical, byte for byte |
| W2 | `w2_registry.py`, `w2_source_checks.py` | `w2_source_checks`: identical. `w2_registry`: identical except that Crossref answered two of the title searches with HTTP 429; the saved, complete output is kept |
| W3 | `w3_joss_policy.py`, `w3_joss_2026.py` | Identical |
| W4 | `w4_pages.py`, `w4_rtd.py` | `w4_pages`: identical except the GitHub Pages `Last-Modified` second (16:53:22 → 16:53:17). `w4_rtd`: the first run skipped six builds whose JSON came back as a Cloudflare page; the rerun fetched all 13, and its output replaces the first |
| W5 | `w5_papers.py` | Identical, plus the full-text check of arXiv 2510.13654 at the end, which the first output lacked; the rerun output replaces it |

---

## W1: what the public record shows about use (Q7)

**Question.** The owner answered that temporalcv has outside users (16 Q7). What does the public record show: downloads, public code that imports the package, and public pages that cite it?

**Method.**
- `w1_pypistats.py`: pypistats.org daily downloads with and without mirrors (2026-06-10 to 2026-12-07), and PyPI's upload times.
- `w1_gh_code_search.py`: GitHub code search for `import temporalcv`, `from temporalcv`, and the name in Python, requirements, TOML and notebook files. Each of the 353 candidate files is fetched and classified: a real import, a lowercase mention, or a token match only (such as a class named `TemporalCV`).
- `w1_mentions_and_owner.py`: whole-word mentions in the non-owner files, and the dependency files of the owner's 29 public repositories. GitHub's SBOM endpoint returned 404 for all 29, so the script reads `pyproject.toml`, `requirements.txt`, `setup.cfg`, `setup.py` and `environment.yml` instead.
- `w1_fork.py`: stars, forks and the one fork's branches.

**Result.**
- **Downloads.** 4,792 downloads with mirrors and 1,726 without, over 159 days. 56.4% of the non-mirror downloads fall on the four release days, 2026-06-12 to 06-15. Since 2026-07-01: 349 non-mirror downloads, on 86 of 160 days, about 2.2 a day. The last month: 63. Mirrors are 64% of the total.
- **Code that imports it.** No public non-owner repository imports temporalcv or lists it as a requirement. The 26 files with a lowercase mention outside the owner's account fall in 19 repositories:
  - 15 mention the package: 12 cite or link its documentation (research notes, write-ups, a teaching site), one plans to use it, one borrows the idea of its testing strategy, and one vendors code adapted from it (below);
  - 4 use the string for something else: a module `pipeline.temporalcv` in a tutorial, `mlr3spatiotemporalcv` (two repositories), and an OCR'd Latin word.
- **A copy of the owner's code.** One outside repository vendors the owner's eval-toolkit (`code/reproduction/vendor/eval_toolkit_full/src/eval_toolkit/splits.py`), whose purged splitter says "Adapted from temporalcv (Behring 2026)". Which eval-toolkit version it copied, and whether the copy carries the embargo floor of 16 S19, was not checked.
- **The owner's repositories.** One of 29 declares temporalcv: double_ml_time_series, `temporalcv>=2.0.0,<3`.
- **GitHub.** 0 stars and 1 fork. The fork's one branch became PR #60, merged on 2026-12-08 as `e0d6106` with an identical tree.

**Verdict.** The public record shows people who read and cite the documentation. It shows nobody who installs the package in public code. That does not contradict Q7: private use leaves no public trace. Two consequences:
- The deprecation policy (D2) stands on the owner's answer, not on observed use.
- The public evidence of research use that JOSS asks for (W3) does not exist yet.

The "Read the Docs" links in those 15 repositories lead to the 1.0.0 docs (W4).

---

## W2: do the packages, versions and DOIs the audits cite exist?

**Question.** X07, X09 and G06 cite 17 PyPI packages and versions, 2 CRAN packages, and JOSS papers as comparables. G06 describes the APIs of several. Do the versions exist, and do the APIs match?

**Method.** `w2_registry.py` reads PyPI's JSON API, crandb.r-pkg.org and Crossref. `w2_source_checks.py` fetches the cited source file at the cited tag from GitHub and prints the lines that bear on each claim.

**Result.**
- **Versions.** All 17 PyPI versions and both CRAN versions exist. The dates checked against the audits match: Nixtla's `conformalforecast` 0.1.0 on 2026-10-14 (G06:14), conformal-tights 0.5.0 in March 2026 (G06:44), statsmodels 0.15.0 in August 2026 (G06:52). statsmodels' latest release is 0.15.0; there is no 0.16 (16 S2).
- **APIs that match.**
  - MAPIE 1.6.0 has `method="enbpi"` and `"aci"`, and its ACI updates α in probability space (`time_series_regression.py:329`), as G06:40 says.
  - `conformalforecast` 0.1.0 exports the seven methods G06:14 lists.
  - skfolio 1.15.10 `CombinatorialPurgedCV` takes `purged_size` and `embargo_size`.
  - arch 9.0.0 has `SPA`, `RealityCheck`, `StepM` and `MCS`.
  - tsecon 0.6.0 has `dm_test`, `cw_test`, `gw_test` and `conformal_backtest`, as X09:14 says.
  - ConformalPrediction.jl v0.2.1 has an EnbPI model (`TimeSeriesRegressorEnsembleBatch`).
  - conformal-tights 0.5.0 exports `ConformalCoherentQuantileRegressor` and a Darts wrapper.
- **An API that does not match.** G06:29 credits aeon 1.6.0 with `SlidingWindowSplitter`, `ExpandingWindowSplitter`, `CutoffSplitter`, `SingleWindowSplitter`, `ForecastingGridSearchCV`, `ConformalIntervals`, `NaiveVariance` and `SquaringResiduals`. aeon 1.6.0's `aeon/forecasting/__init__.py` exports three classes, and none of the 1,627 paths in its tree matches `splitter`, `conformal`, `model_selection`, `naive_variance` or `squaring_resid`. These are sktime's names.
- **A DOI that does not match.** G06:64 and G09:82 give 10.21105/joss.02704 as ConformalPrediction.jl's JOSS paper. That DOI is "MLJ: A Julia package for composable machine learning" (Blaom et al., 2020). A Crossref title search for ConformalPrediction.jl within JOSS returns nothing. The other four DOIs of G09:82 resolve to the papers named (IKPLS, k-diagram, floatCSEP, pyhctsa).
- **JOSS papers of the main comparables.** Title searches within JOSS return no paper for MAPIE, arch, skforecast, sktime, aeon or statsforecast. The two hits for "darts" are other software that shares the name.

**Verdict.** X's citations hold. G's hold except two, aeon's API and the ConformalPrediction.jl DOI (16 §7).

---

## W3: what JOSS requires in 2026 (16 S24)

**Question.** G09 rates JOSS readiness against a rubric. What do JOSS's own submission and paper guidelines require today, and since when?

**Method.**
- `w3_joss_policy.py` reads `docs/submitting.md` and `docs/paper.md` in `openjournals/joss` through `gh api`. For each requirement line it finds the commit that added it, among the last 60 and 21 commits of the two files.
- `w3_joss_2026.py` lists JOSS papers published in 2026 through Crossref, keeps the single-author ones, and fetches each paper to see whether it has an AI-usage section and a research-impact section.

**Result.** Requirements, with the date each line entered the guidelines:

| Requirement | Added |
|---|---|
| An AI usage disclosure: tools and versions, where they were used, the nature of the help, and the authors' confirmation that they reviewed it | 2025-12-07 |
| A "state of the field" section with a "build vs. contribute" justification | 2025-12-14 |
| "Design thinking": JOSS values work that "builds upon or extends existing software ecosystems rather than reinventing solutions" | 2026-01-05 |
| A research impact statement | 2026-01-20 |
| The repository public for more than six months before submission, with active development spanning that period; development "concentrated into a few days" counts against it | 2026-03-15 |
| "There **must be evidence that the software is being used for research**, at minimum by the developers themselves, and ideally by others"; "aspirational statements about future use are not sufficient" | 2026-03-15, sharpened 2026-06-24 |

Of the 474 JOSS papers published in 2026, 89 have one author. 36 of those have an AI-usage section, and 35 have both an AI-usage and a research-impact section.

**Verdict.** G09's rubric predates or omits four of these: research use, the six-month window, the AI disclosure, and the build-vs-contribute case. For temporalcv:
- **Research use.** It must be shown in public, and W1 finds none outside the owner's repositories yet. The double_ml_time_series study counts as use "by the developers themselves" once it is public (Q6).
- **The six-month window.** The repository dates from 2026-02-27. By month, the git history has 21, 44, 9, 1, 3, 97, 1 and 4 commits from 2025-12 to 2026-09, and the 2.x releases came out over three days in June. A reviewer could read that history as concentrated.
- **The AI disclosure** is required, and it is routine: 36 of the 89 single-author papers of 2026 carry one.
- **Build vs. contribute** is the delegation question that Q2 has already answered.

JOSS stays optional (14, Citability).

---

## W4: what Read the Docs and GitHub Pages serve

**Question.** C07 and C09 describe Read the Docs `stable` as v2.2.1 and `latest` as `main`. G01 and G08 report 22 `myst.xref_missing` warnings that break the strict build. What do the two documentation hosts actually serve, and why?

**Method.**
- `w4_rtd.py` reads the Read the Docs API v3 (project, versions, builds) and API v2 (each build's commands and output) for every build since 2026-04-29. It compares the served pages' `Last-Modified` header and the Sphinx `VERSION` in `_static/documentation_options.js` with each build.
- `w4_pages.py` does the same for GitHub Pages, and reads the latest `docs.yml` workflow log.

**Result.**
- **Read the Docs serves the 1.0.0 docs at both URLs.** `/en/stable/` and `/en/latest/` were last modified on 2026-04-29 at 22:36 and 22:34 UTC, and both report Sphinx `VERSION: '1.0.0'`. 1.0.0 is yanked on PyPI.
- **The settings say otherwise.** RTD's API points `stable` at tag v2.2.1 (`77d3d6a`) and `latest` at `main`, which is what C07 and C09 read. RTD keeps serving the last successful build when newer builds fail, and the last success was `3caa605`, on 2026-04-29.
- **All 11 builds since then failed:**
  - the first, at `8d65be3`, on 3 `myst.xref_missing` warnings in the HTML build;
  - the other ten in the EPUB build, on "conf value "version" should not be empty for EPUB3". Their HTML builds pass under `-W` with 0 warnings.
- **The cause.** `8d65be3` set `fail_on_warning: true` in `.readthedocs.yaml` (the "M11" item of the April plan). On Read the Docs the setting adds `-W` to the HTML and EPUB builds; the logs show `sphinx -W -b epub`, while the LaTeX build for the PDF runs without it. `docs/conf.py` sets `release` but not `version`, and Sphinx's EPUB3 builder warns when `version` is empty. At `3caa605` the setting was `false`.
- **The RTD project points at another repository.** Its repository URL is `https://github.com/brandonmbehring-dev/temporalcv.git`, which returns 404 to an anonymous request. The last build started was for `930c86a` (2026-09-08); `55b87d9` (2026-09-22) and `e0d6106` (2026-12-08) were never built.
- **GitHub Pages is current.** It was last modified at 16:53 UTC on 2026-12-08, reports `VERSION=2.3.0`, and was deployed by the `docs.yml` run for `e0d6106`. That run used `sphinx-build -W --keep-going` with Sphinx 9.0.4 and myst 5.2.0, and logged 0 warnings and 0 `myst.xref_missing`.

**Verdict.**
- **C07 CI-08 and C09 CLAR-09 described the settings, not the served pages.** Every link to `temporalcv.readthedocs.io` today, the README's included, shows the 1.0.0 docs.
- **G's 22 `xref_missing` warnings appear in no build.** The RTD builds show 0–3 and GitHub Pages shows 0 (16 S3). The strict RTD build does fail, but in EPUB.
- **The repair is small:**
  - set `version` in `docs/conf.py`, or drop EPUB from `formats`;
  - relink the RTD project to `brandon-behring/temporalcv`, which needs RTD admin access and is an owner action;
  - rebuild.

  Placement: 2.3.1. Which host is canonical (C07:532) stays an owner choice. Until the repair, only GitHub Pages is current.

---

## W5: do the papers the audits cite exist, and say what the audits say?

**Question.** X07 and G07 cite recent papers, some from the last weeks before the audit. Do they exist, with the authors and dates given, and does each abstract support the use made of it?

**Method.** `w5_papers.py` reads the arXiv export API for six arXiv ids and Crossref for three DOIs, and prints title, authors, dates, venue and abstract. For Meyer et al. it also counts terms in the v3 HTML full text.

**Result.**
- **All nine exist,** with the authors and dates the audits give:
  - G07:48–51 and :77: GIFT-Eval; Meyer et al.; MACROCAST (2026-06-27); TSFMAudit (2026-05-24); Chen and Lai on self-normalized multistep CPA (2026-05-08).
  - X07:111, :122 and :124: Jeon et al. (*Int. J. Energy Research*, 2026-10-09); Grant, Mrazik and Satchell (*J. Forecasting* 45(5), 2026-03-22); Saleem et al. (*Forecasting* 8(6), 2026-12-03).
  - No arXiv item in the set carries a journal reference.
- **arXiv 2510.04318 is Gauthier, Bach and Jordan, "Adaptive Coverage Policies in Conformal Prediction".** temporalcv's `.tracking/technical_debt.yaml:76` (TD-005) cites it for a self-normalized DM test. G07:16 is right that the citation is wrong.
- **Meyer et al. name two leakage sources, not three.** The v3 text identifies "direct information leakage", from the reuse of public datasets, and "indirect information leakage", from temporal overlap between correlated training and test series. G07:49's third kind, "temporal hindsight bias", does not occur in the paper: "hindsight" appears 0 times, as do "spatiotemporal" and "sibling". G's description of the first two is a fair paraphrase.

**Verdict.** The X and G literature citations hold, with one overstatement in G07:49 (16 §7). The TD-005 citation in the repository is wrong, and so should be fixed with the other citation errors in 2.3.1 (14 §2).
