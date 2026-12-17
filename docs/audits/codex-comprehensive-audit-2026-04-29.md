# Comprehensive temporalcv Audit Report

Date: 2026-04-29
Auditor: Codex
Scope: private-maintainer audit of code quality, professionalism, clarity, Pythonic practice, methodology, citation accuracy, tests, documentation, packaging, CI, and release risk.

## Executive Summary

temporalcv is not a hollow package. The core implementation has substantial engineering investment: strict typing is enabled, `mypy` passes, `ruff` passes, the practical non-benchmark test suite passes locally with 1,943 passed tests and 86% coverage, and the code contains thoughtful warnings around known statistical assumptions. The project also has a large body of validation-oriented tests, including property tests, Monte Carlo calibration tests, known-answer tests, and integration tests.

The main release risk is not that the package lacks substance. The main risk is that the public trust surface is inconsistent with the implementation. The README, PyPI long description, quickstart material, generated API references, validation evidence, CI documentation, and citation metadata disagree with each other in ways that matter. The most serious example is the shuffled-target gate: source docs say `HALT` means the model has signal and requires investigation, while public docs repeatedly teach users that `HALT` means leakage detected. That difference can cause a user to reject a legitimate model, misunderstand a diagnostic, or overstate what temporalcv proves.

My private-maintainer verdict: the codebase is a credible beta, but it is not release-polished for broad research/user trust until the docs, metadata, and methodological claims are reconciled with the implementation.

## Scorecards

### Release Readiness and User Trust: 6.0 / 10

Strengths:

- The package is installable and published as `temporalcv 1.0.0` on PyPI.
- Local static checks and practical tests passed.
- CI exists for tests, type checking, linting, security, docs, notebooks, and nightly tests.
- PyPI uses trusted publishing provenance.

Weaknesses:

- Public docs contain invalid API examples and incorrect semantics for validation gate statuses.
- Local metadata points at `github.com/brandon-behring/temporalcv`, while PyPI provenance points at `brandonmbehring-dev/temporalcv`.
- README dependency and platform claims conflict with `pyproject.toml`, CI, and PyPI.
- Local docs/security checks were not reproducible in the existing `.venv` because expected dev/docs tools were missing.

### Research and Methodology Rigor: 7.0 / 10

Strengths:

- Core statistical references for DM, PT, HAC, Harvey adjustment, GW, Shao self-normalization, stationary bootstrap, and M4/M5 metadata largely checked out against DOI/arXiv records.
- The source labels published methods versus heuristics with `[T1]`, `[T2]`, and `[T3]` tags.
- Tests include Monte Carlo calibration, property invariants, R-reference comparisons, and warning paths.
- The conformal module includes explicit warnings that split conformal exchangeability assumptions are violated for autocorrelated time series.

Weaknesses:

- Public-facing language overstates several claims, especially "definitive leakage detector" and "coverage guarantees" for time-series contexts.
- The citation inventory is incomplete relative to the implemented methods.
- At least one generated API citation link is wrong: `10.1198/016214501750333073` returns 404 via Crossref and Sphinx linkcheck.
- Benchmark and validation claims need stronger provenance and fresher reproduction instructions.

### Code Quality and Maintainability: 7.5 / 10

Strengths:

- Type checking and linting are clean.
- Test coverage is strong overall.
- The code uses typed public APIs, dataclasses, explicit warnings, and clear parameter validation.
- The central walk-forward gap design is explicit: `total_gap = horizon + extra_gap`.

Weaknesses:

- The public API is broad: `src/temporalcv/__init__.py` exports 162 names.
- The largest modules are large enough to slow review and increase coupling: `statistical_tests.py` is 3,223 lines, `cv.py` is 1,943 lines, `gates.py` is 1,802 lines, and `conformal.py` is 1,547 lines.
- Some docs use old or nonexistent signatures, which implies docs are not sufficiently executable against the public API.

## Validation Commands

Commands were run from `<repo>` (the repository root) on 2026-04-29 in the existing local environment. Local Python was 3.13.7 in `.venv`, while package classifiers and CI target 3.10-3.12.

| Command | Result | Notes |
|---|---:|---|
| `git status --short` | Passed | Clean before this audit file was added. |
| `.venv/bin/python -m pytest tests/ -v --cov=temporalcv --cov-report=term-missing --ignore=tests/benchmarks/` | Passed | 1,943 passed, 15 skipped, 345 warnings, 86% coverage, 160.38 seconds. |
| `.venv/bin/python -m mypy src/temporalcv --show-error-codes` | Passed | No issues in 57 source files. |
| `.venv/bin/python -m ruff check src/temporalcv tests/` | Passed | All checks passed. |
| `.venv/bin/python -m ruff format --check src/temporalcv tests/` | Passed | 134 files already formatted. |
| `.venv/bin/python -m pip-audit` | Failed to run | `No module named pip-audit`. The dependency is declared in `pyproject.toml:43-51`, and CI installs it directly in `.github/workflows/ci.yml:86-92`, but the local `.venv` does not contain it. |
| `cd docs && ../.venv/bin/sphinx-build -W --keep-going -b html . _build/html` | Failed to run | Sphinx started, then failed with `no theme named 'furo' found`. The docs extra declares `furo>=2024.1` in `pyproject.toml:68-80`, so this is a local environment mismatch. |
| `cd docs && ../.venv/bin/sphinx-build -b linkcheck . _build/linkcheck` | Failed advisory check | Sphinx-Gallery executed 21/21 examples, then linkcheck finished with problems. Most DOI failures were 403s from publishers, but `https://doi.org/10.1198/016214501750333073` returned 404 and should be corrected or removed. |

## Severity-Ranked Findings

### High 1: Public gate semantics conflict with implementation semantics

The most important user-trust issue is the shuffled-target/signal-verification gate.

Evidence:

- README quick start says `run_gates(model, X, y)` is valid and defines `HALT` as "Leakage detected" and `PASS` as "Validation passed" (`README.md:34-47`).
- The actual `run_gates` API accepts `list[GateResult]`, not a model and data (`src/temporalcv/gates.py:1483-1509`).
- The source implementation of `gate_signal_verification` says it tests whether a model has predictive signal, that `HALT` means the model has learned signal, and that signal may be legitimate temporal structure or leakage (`src/temporalcv/gates.py:306-315`, `src/temporalcv/gates.py:382-393`).
- `docs/quickstart.md:64-66` teaches users to raise `ValueError("Leakage detected!")` when `gate_signal_verification` returns `HALT`.
- `docs/guide/common_pitfalls.md:46-48` calls `gate_signal_verification(y_train, y_test)` and describes behavior that does not match the real function signature.
- The `gates.py` module-level docstring still says that beating a shuffled target is "likely learning from leakage" (`src/temporalcv/gates.py:10-11`), which conflicts with the more careful function-level explanation.

Why it matters:

The package is built around validation gates. If users misread `HALT` as definitive leakage instead of "signal detected, investigate source", they can misuse the central product promise. This is a release-blocking documentation issue because it affects user decisions, not just wording.

Recommended fix:

Make the implementation, README, docs, PyPI description, model card, and examples use one semantic contract:

- `HALT`: diagnostic found strong evidence that requires investigation.
- `PASS`: diagnostic did not find the specific evidence being tested.
- `WARN`: marginal or degraded evidence.
- For `gate_signal_verification`, say "signal detected" rather than "leakage detected" unless an additional leakage-specific condition is met.

### High 2: Repository, release, and citation metadata are inconsistent

Evidence:

- Local `pyproject.toml` URLs point to `https://github.com/brandon-behring/temporalcv` (`pyproject.toml:94-98`).
- `CITATION.cff` points to the same `brandon-behring` repository, includes placeholder ORCID `0000-0000-0000-0000`, and says `date-released: "2025-01-05"` (`CITATION.cff:9-14`).
- The local README BibTeX points to `https://github.com/brandon-behring/temporalcv` and year 2025 (`README.md:201-208`).
- PyPI says `temporalcv 1.0.0` was released on Jan 8, 2026 and its trusted publishing provenance points to `brandonmbehring-dev/temporalcv@5f2048b...` on tag `v1.0.0` ([PyPI temporalcv](https://pypi.org/project/temporalcv/), lines 23-31 and 504-591 in fetched page).
- The PyPI-rendered BibTeX points to `https://github.com/brandonmbehring-dev/temporalcv`, not the local README URL ([PyPI temporalcv](https://pypi.org/project/temporalcv/), lines 378-389).

Why it matters:

For a research-adjacent package, identity drift is not cosmetic. Users need to know which repository corresponds to the signed PyPI artifact, where to report issues, and what citation metadata is authoritative.

Recommended fix:

Pick one canonical repository and update `pyproject.toml`, `CITATION.cff`, README badges, docs `source_repository`, Colab links, issue links, and PyPI metadata together. Remove the placeholder ORCID unless a real ORCID exists. Align release date and citation year with the actual 1.0.0 release.

### High 3: README and PyPI claims overstate sklearn gaps and package guarantees

Evidence:

- README feature matrix says sklearn has no gap enforcement (`README.md:64-70`).
- scikit-learn's official `TimeSeriesSplit` docs show a `gap=0` parameter and define it as excluding samples from the end of each train set before the test set ([scikit-learn TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html), lines 669-703).
- The local source correctly acknowledges sklearn's gap parameter (`src/temporalcv/cv.py:39-40`).
- PyPI has a more accurate section saying sklearn gap enforcement exists, but later the same PyPI page says "sklearn: No gap, no horizon validation" in an example ([PyPI temporalcv](https://pypi.org/project/temporalcv/), lines 190-200 and 321-330).

Why it matters:

The honest differentiation is stronger than the inaccurate one: temporalcv adds horizon-aware semantics, validation gates, boundary audits, and statistical tools. Claiming sklearn has no gap parameter is easy for users to falsify and weakens trust in the rest of the technical claims.

Recommended fix:

Change the comparison to:

- sklearn supports a manual numeric gap.
- temporalcv derives the required minimum separation from forecast horizon and exposes leakage-specific gates around it.
- temporalcv adds validation and reporting layers that sklearn does not provide.

### High 4: Validation and CI documentation is stale relative to the repository

Evidence:

- `docs/validation_evidence.md` says the evidence is reproducible via `pytest tests/ -v --cov=temporalcv` and lists M4 4,773-series validation (`docs/validation_evidence.md:3-17`).
- The same file ends with "Coverage: 83% (318 tests passing)" and last updated 2026-01-09 (`docs/validation_evidence.md:254-255`), while the local run on 2026-04-29 had 1,943 passed, 15 skipped, and 86% coverage.
- `docs/validation_evidence.md:224` and `docs/audits/README.md:65` tell users to run Monte Carlo tests with `--run-slow`; the test configuration registers markers, not a `--run-slow` CLI option (`tests/conftest.py:25-29`).
- `docs/testing_strategy.md:294-297` says CI covers Ubuntu, macOS, Windows, Python 3.9-3.12, and min/latest dependencies; actual CI covers Ubuntu and Windows with Python 3.10-3.12 (`.github/workflows/ci.yml:15-16`).
- `docs/testing_strategy.md:276-280` references `python scripts/run_benchmark.py`, but benchmark scripts are not at that path.

Why it matters:

The repo has strong tests, but stale validation docs can make a careful user conclude the evidence is ornamental. Audit and reproducibility docs must be the freshest part of a research tool, not the stalest.

Recommended fix:

Add a release checklist that updates validation evidence from actual command output, with date, Python version, CI commit, test counts, coverage, skipped tests, and benchmark provenance.

### Medium 5: Local release validation is not reproducible from the existing environment

Evidence:

- `pip-audit` is in the dev extra (`pyproject.toml:43-51`) and CI installs it (`.github/workflows/ci.yml:86-92`), but `.venv/bin/python -m pip-audit` failed because the module was missing.
- The docs extra declares `furo` (`pyproject.toml:68-80`), but the local strict docs build failed because the theme was missing.
- The advisory linkcheck generated the gallery successfully, but failed on external links, including one likely-invalid DOI in `docs/api/statistical_tests.md:736`.

Why it matters:

The issue appears environmental, not necessarily a package defect. But for a release audit, the maintainer needs one command path that recreates CI locally. Right now `.venv` is not that path.

Recommended fix:

Create a documented `make audit` or `nox -s audit` workflow that builds a fresh environment from `.[dev,docs]`, runs the practical checks, and emits a small audit log. Do not rely on whichever `.venv` exists from prior work.

### Medium 6: Citation coverage is good for core papers but incomplete and uneven

External citation checks:

| Topic | Local citation | External check | Finding |
|---|---|---|---|
| Diebold-Mariano | `CITATION.cff:25-37`, `docs/api/statistical_tests.md:726` | DOI `10.1080/07350015.1995.10524599`; Crossref returned "Comparing Predictive Accuracy", JBES, 1995 | Accurate. Sphinx linkcheck gets 403 from the publisher, but the DOI metadata is valid. |
| Pesaran-Timmermann | `CITATION.cff:49-60`, `docs/api/statistical_tests.md:730` | DOI `10.1080/07350015.1992.10509922`; Crossref returned "A Simple Nonparametric Test of Predictive Performance", JBES, 1992 | Accurate, but DOI is missing from `CITATION.cff`. |
| Harvey-Leybourne-Newbold | `docs/api/statistical_tests.md:728` | DOI `10.1016/S0169-2070(96)00719-4`; Crossref returned IJF, 1997 | Accurate. |
| Newey-West HAC | `docs/api/statistical_tests.md:732` | DOI `10.2307/1913610`; Crossref returned Econometrica, 1987 | Accurate. Linkcheck gets 403 from JSTOR. |
| Shao self-normalization | `docs/api/statistical_tests.md:734` | DOI `10.1111/j.1467-9868.2009.00737.x`; Crossref returned JRSS B, 2010 | Accurate. |
| Lobato | `docs/api/statistical_tests.md:736` | DOI `10.1198/016214501750333073`; Crossref returned 404 | Incorrect or stale DOI. Needs correction. |
| Giacomini-White | `docs/api/statistical_tests.md:738` | DOI `10.1111/j.1468-0262.2006.00718.x`; Crossref returned Econometrica, 2006 | Accurate. |
| White reality check | Source docstrings around `src/temporalcv/statistical_tests.py:2730+` | DOI `10.1111/1468-0262.00152`; Crossref returned "A Reality Check for Data Snooping", Econometrica, 2000 | Accurate source should be linked in docs if method is public. |
| Hansen SPA | Source docstrings around `src/temporalcv/statistical_tests.py:2785+` | DOI `10.1198/073500105000000063`; publisher page confirms "A Test for Superior Predictive Ability", JBES, 2005 | Accurate source should be linked in docs if method is public. |
| Stationary bootstrap | `src/temporalcv/gates.py` and bootstrap modules | DOI `10.1080/01621459.1994.10476870`; publisher page confirms Politis and Romano, JASA, 1994 | Accurate source should be in the citation inventory. |
| Conformalized Quantile Regression | `CITATION.cff:38-48` | arXiv `1905.03222` lists Romano, Patterson, and Candes and provides DOI `10.48550/arXiv.1905.03222` | Accurate but missing arXiv DOI in `CITATION.cff`. |
| Adaptive conformal | `src/temporalcv/conformal.py:16` | arXiv `2106.00170` lists Gibbs and Candes and describes online distribution shift | Accurate. Needs clearer claim mapping. |
| M4/M5 benchmarks | README/docs claims | Crossref verified M4 DOI `10.1016/j.ijforecast.2019.04.014` and M5 DOI `10.1016/j.ijforecast.2021.11.013` | External metadata valid; local reproduction evidence needs refreshing. |

Why it matters:

The code uses many methods, but `CITATION.cff` includes only a small subset. Generated docs include at least one bad DOI. A research library should have a citation matrix that maps claims to sources and marks heuristics separately.

Recommended fix:

Create `docs/references.md` or `docs/methodology/citation_matrix.md` with method, implementation file, source DOI/arXiv, claim supported, and caveats. Use `[T1]`, `[T2]`, `[T3]` consistently and link each public claim to the matrix.

### Medium 7: Methodology language overclaims diagnostics

Evidence:

- PyPI describes the shuffled target test as "The definitive leakage detector" and says if a model beats a permuted baseline, features encode target position ([PyPI temporalcv](https://pypi.org/project/temporalcv/), lines 160-166).
- The source is more careful and says signal may be legitimate or leakage (`src/temporalcv/gates.py:306-315`, `src/temporalcv/gates.py:382-393`).
- `src/temporalcv/conformal.py:4-10` advertises finite-sample coverage guarantees, but the same module warns that split conformal assumes exchangeability and time-series autocorrelation may invalidate the guarantee (`src/temporalcv/conformal.py:230-235`).
- arXiv metadata for CQR states finite-sample validity in the usual conformal setting, while Gibbs and Candes address online distribution shift coverage frequency, which is a different claim ([CQR arXiv](https://arxiv.org/abs/1905.03222), [ACI arXiv](https://arxiv.org/abs/2106.00170)).

Why it matters:

The implementation largely knows its caveats. The marketing and quickstart copy needs to inherit that caution.

Recommended fix:

Use calibrated language:

- "Leakage diagnostic" instead of "definitive leakage detector".
- "Strong evidence requiring investigation" instead of "leakage detected".
- "Finite-sample marginal coverage under exchangeability" for split conformal.
- "Adaptive long-run coverage target under online distribution shift" for adaptive conformal, with method limitations.

### Medium 8: API breadth and large modules create maintainability risk

Evidence:

- `src/temporalcv/__init__.py` exports 162 names.
- Largest source modules by line count: `statistical_tests.py` 3,223 lines, `cv.py` 1,943 lines, `gates.py` 1,802 lines, `conformal.py` 1,547 lines.
- The package exposes many advanced topics from one namespace: CV splitters, gates, stationarity, inference, metrics, regimes, persistence, conformal, bootstrap, diagnostics, visualization, and benchmarks.

Why it matters:

The broad API is good for discovery but increases compatibility obligations. Large modules make future statistical review harder because related but distinct methods share files.

Recommended fix:

Do not refactor before fixing docs and metadata. After release trust is restored, split along stable conceptual boundaries:

- `statistical_tests/dm.py`, `pt.py`, `gw.py`, `cw.py`, `multiple_testing.py`, `variance.py`.
- `gates/signal.py`, `boundary.py`, `residuals.py`, `reporting.py`.
- Preserve old imports through deprecation shims for at least one minor release.

### Low 9: Dependency and Python-version claims disagree

Evidence:

- Local `pyproject.toml` requires Python `>=3.10` and classifiers 3.10-3.12 (`pyproject.toml:7`, `pyproject.toml:20-33`).
- PyPI metadata says Python `>=3.9` and classifiers include 3.9 ([PyPI temporalcv](https://pypi.org/project/temporalcv/), lines 64-71 and 440-455).
- README says core dependencies include `numpy >= 1.23`, `scipy >= 1.9`, `scikit-learn >= 1.1`, `pandas >= 1.5` (`README.md:169`).
- `pyproject.toml` requires lower minimums for numpy/scipy/sklearn, requires statsmodels and matplotlib, and makes pandas optional (`pyproject.toml:34-40`, `pyproject.toml:55`).

Why it matters:

This is lower risk than the gate semantics issue, but it affects install confidence and support expectations.

Recommended fix:

Regenerate the dependency table from `pyproject.toml`, and decide whether Python 3.9 is supported. If not, remove it from PyPI metadata on the next release.

## Improvement Options

### Option Set A: Fix gate semantics

Option A1: Keep `gate_signal_verification` and correct all docs to "signal detected, investigate".

- Pros: Minimal code change, aligns with the current function-level implementation, preserves API compatibility.
- Cons: Users may still expect a "leakage detector" because the function lives among gates.
- Recommendation: Best immediate path.

Option A2: Split signal verification from leakage detection.

- Pros: Cleaner model. `gate_signal_verification` can mean "model has signal"; a separate `gate_leakage_suspicion` can combine signal with leakage-specific evidence.
- Cons: Requires API design, docs rewrite, and migration guidance.
- Recommendation: Best medium-term path after docs are corrected.

Option A3: Change implementation semantics so `HALT` means definite leakage.

- Pros: Aligns with current marketing language.
- Cons: Statistically weaker and likely incorrect for legitimate temporal signal.
- Recommendation: Do not do this.

Sequencing:

1. Correct README, PyPI description source, quickstart, common pitfalls, model card, and module docstring.
2. Add tests that execute README/quickstart snippets.
3. Consider a new leakage-specific composite gate after the docs no longer mislead.

### Option Set B: Make docs executable

Option B1: Add doctest or pytest examples for public quickstarts.

- Pros: Catches signature drift like `run_gates(model, X, y)` and `WalkForwardCV(gap=...)`.
- Cons: Needs careful fixtures to avoid slow docs.
- Recommendation: Best path.

Option B2: Maintain examples manually with release checklist review.

- Pros: Cheap.
- Cons: This audit shows manual review has already failed.
- Recommendation: Use only as a temporary backstop.

Option B3: Shrink docs to fewer examples.

- Pros: Less surface to maintain.
- Cons: Reduces user learning value and does not solve stale API references.
- Recommendation: Consider only after executable docs reveal chronic failures.

Sequencing:

1. Put all first-screen examples in one tested examples directory.
2. Import snippets into README/docs from tested files where possible.
3. Make docs CI fail on example drift, while leaving external linkcheck advisory.

### Option Set C: Repair release identity and citation metadata

Option C1: Align all metadata to `brandonmbehring-dev/temporalcv`.

- Pros: Matches PyPI trusted publishing provenance.
- Cons: Requires updating README badges, docs links, `pyproject.toml`, `CITATION.cff`, and source repository settings.
- Recommendation: Best if this is the intended canonical repo.

Option C2: Move publishing provenance back to `brandon-behring/temporalcv`.

- Pros: Matches current local metadata.
- Cons: Requires GitHub release/publish reconfiguration and may create history confusion.
- Recommendation: Only if `brandon-behring` is the true long-term owner namespace.

Sequencing:

1. Choose canonical repository.
2. Update metadata and citation files.
3. Publish a patch release whose PyPI metadata, GitHub tag, README, and docs agree.

### Option Set D: Build a citation matrix

Option D1: Add a human-curated citation matrix.

- Pros: Highest accuracy and easiest to review.
- Cons: Needs maintenance.
- Recommendation: Best path.

Option D2: Generate the citation matrix from `[T1]` tags.

- Pros: Reduces drift between source and docs.
- Cons: Requires structured tag syntax and validation tooling.
- Recommendation: Useful later, after the manual matrix exists.

Sequencing:

1. Fix the bad Lobato DOI.
2. Add missing DOI/arXiv IDs for PT, CQR, White, Hansen, stationary bootstrap, M4, M5, and adaptive conformal.
3. Add a CI linkcheck allowlist for publisher 403s but fail on 404s.

### Option Set E: Improve local reproducibility

Option E1: Add `nox` sessions for audit, docs, tests, and security.

- Pros: Fresh virtualenvs, Python-version targeting, reproducible local CI.
- Cons: New tool dependency.
- Recommendation: Strong path for maintainability.

Option E2: Add Make targets around existing commands.

- Pros: Simple and familiar.
- Cons: Does not solve environment isolation by itself.
- Recommendation: Good companion to `nox`, not a substitute.

Option E3: Document manual install commands only.

- Pros: No tooling overhead.
- Cons: Easy for `.venv` drift to recur.
- Recommendation: Not enough for release audit needs.

Sequencing:

1. Add `nox -s tests,mypy,ruff,docs,security`.
2. Make `nox -s audit` run the practical validation plan.
3. Record command output in release notes or validation evidence.

### Option Set F: Refactor for maintainability after release-trust fixes

Option F1: Leave large modules alone for now.

- Pros: Avoids destabilizing working code.
- Cons: Review burden remains.
- Recommendation: Correct for the next patch release.

Option F2: Split statistical tests and gates into submodules with import shims.

- Pros: Better review boundaries and method ownership.
- Cons: Requires careful deprecation policy.
- Recommendation: Good for the next minor release.

Option F3: Narrow the top-level API.

- Pros: Reduces compatibility burden.
- Cons: Potentially breaking for users.
- Recommendation: Do only with deprecation warnings and a migration guide.

## Release-Readiness Recommendation

Do not treat the current state as a polished 1.0 public trust surface. The implementation and test base are much stronger than the docs and metadata. The next patch should be a trust repair release, not a feature release.

Suggested sequence:

1. Fix gate semantics everywhere users read first: README, PyPI description source, quickstart, model cards, examples, and generated docs.
2. Align repository URLs, `CITATION.cff`, release dates, Python classifiers, and dependency tables.
3. Fix citation matrix and bad DOI.
4. Add executable docs tests for quickstarts.
5. Rebuild validation evidence from fresh CI and local `nox`/fresh-env commands.
6. Only then consider broadening features or refactoring large modules.

## External Sources Used

- PyPI project page for `temporalcv`: https://pypi.org/project/temporalcv/
- scikit-learn `TimeSeriesSplit` official API docs: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html
- arXiv record for Conformalized Quantile Regression: https://arxiv.org/abs/1905.03222
- arXiv record for Adaptive Conformal Inference Under Distribution Shift: https://arxiv.org/abs/2106.00170
- Publisher DOI page for Politis and Romano stationary bootstrap: https://www.tandfonline.com/doi/abs/10.1080/01621459.1994.10476870
- Publisher DOI page for Hansen SPA: https://www.tandfonline.com/doi/abs/10.1198/073500105000000063
- DOI/Crossref checks for DM, PT, Harvey-Leybourne-Newbold, Newey-West, Giacomini-White, Shao, White reality check, M4, and M5 via the DOI records listed in the citation table above.
