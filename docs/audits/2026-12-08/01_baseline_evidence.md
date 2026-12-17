# 01 · Baseline evidence

> Commit audited: `55b87d9` (GitHub `main` on 2026-12-08, before PR #60 merged). Auditor: Claude (main thread).
> Every number below was produced in this session. The commands that produced them are at the end of each section.
> `$S` = `$S` (session scratch; the environments live in `$S/venvs/`).

## Summary

The source tree at `55b87d9` is healthy:
- 2,700 tests pass with 8 skips, and line+branch coverage is 88%.
- ruff passes, and mypy passes on the interpreter CI uses.
- All 200 doctests pass, all 21 gallery examples run, and the Sphinx HTML build succeeds.
- pip-audit reports no known vulnerabilities, and the built wheel and sdist pass `twine check`.

**The package users install is not the same as that tree.** PyPI 2.3.0 under statsmodels 0.15 selects lag 1 for every series without any warning (BASE-01). The fix has been on `main` since 2026-09-22 and has not been released.

Six further findings concern packaging, tooling and repository hygiene; none affects numerical results.

| ID | Severity | Confidence | Finding |
|---|---|---|---|
| BASE-01 | **blocker** | high | PyPI 2.3.0 + statsmodels 0.15: `select_lag_aic`/`select_lag_bic` and the default `auto_select_lag(method="bic")` return 1 silently, so `suggest_cv_gap` falls back to the bare horizon; `method="pacf"` is unaffected |
| BASE-02 | fix-recommended | high | The sdist pattern `"README.md"` matches every README in the tree. It ships `docs/audits/**/README.md`, `docs/model_cards/README.md` and `notebooks/README.md`, but not the CHANGELOG |
| BASE-03 | fix-recommended | high | `[tool.mypy] python_version = "3.10"` makes bare `mypy` and the pre-commit hook fail in any environment with numpy ≥ 2.5. CI masks this with `--python-version` |
| BASE-04 | minor-observation | high | `arch` is imported by `metrics/volatility_weighted.py` but declared in no extra. With arch 9.0 installed, mypy reports `vol="Garch"` as an `arg-type` error |
| BASE-05 | minor-observation | high | `make linkcheck` exits 1. All 5 "broken" links are publisher 403s (Wiley, OUP, T&F), not dead links |
| BASE-06 | minor-observation | high | Five merged branches and two closed-dependabot branches remain on the remote. The Nightly workflow is `disabled_inactivity` |
| BASE-07 | minor-observation | high | Coverage is concentrated: `compare/docs.py` 9%, `benchmarks/gluonts.py` 12%, `compare/results.py` 16%, `benchmarks/monash.py` 21%. Two R-reference tests skip with the reason "not yet generated" |

## Environments

| Name | Python | Key versions | Purpose |
|---|---|---|---|
| `dev313` | 3.13.17 | numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, scikit-learn 1.9.1, pandas 2.3.3, arch 9.0.0, ruptures 1.1.10, statsforecast 2.1.1, mypy 1.20.2, pytest 9.2.0 | Editable install of `55b87d9` with `dev` + optional extras; the baseline |
| `pypi230` | 3.13.17 | `temporalcv==2.3.0` from PyPI, numpy 2.5.5, statsmodels 0.15.0, pandas 3.1.2 | What a user who runs `pip install temporalcv` gets today |
| `low310` | 3.10.22 | numpy 1.21.2, scipy 1.7.2, statsmodels 0.13.1, scikit-learn 1.0.2, matplotlib 3.5.0, pandas 2.0.3 | `uv --resolution lowest-direct --only-binary :all:` (statsmodels 0.13.0 has no wheel and its sdist fails to build without `pkg_resources`, so the resolver lands on 0.13.1) |
| `py314` | 3.14.4 | numpy 2.5.5, statsmodels 0.15.0, pandas 3.1.2 | Newest released CPython |
| `hooks` | 3.11 | numpy 2.4.6, `.[dev]` | Runs the repo's pre-commit hooks for PR #61 (see BASE-03) |

The repo's own `.venv/bin/python` is a dangling symlink, so no run used it.

## Results at `55b87d9`

| Check | Result | Command (from the repo root) |
|---|---|---|
| Test suite (non-benchmark) | **2,700 passed, 8 skipped**, 961 warnings, 38 s | `MPLBACKEND=Agg $S/venvs/dev313/bin/python -m pytest tests/ -q -p no:cacheprovider -o addopts="" --ignore=tests/benchmarks/ -rs` |
| Coverage (same run with `--cov --cov-branch`) | **88%** combined: 6,747 statements, 720 missed; 2,246 branches, 237 partial | add `--cov=temporalcv --cov-branch --cov-report=json:$S/main/cov.json` |
| ruff | `All checks passed!`; `157 files already formatted` | `ruff check src/temporalcv tests/` · `ruff format --check src/temporalcv tests/` |
| mypy (CI's way: runner Python) | Python 3.11 hooks env: `Success: no issues found in 65 source files` | `mypy src/temporalcv --show-error-codes` |
| mypy (Python 3.13, arch 9.0 installed) | 1 error: `volatility_weighted.py:228 … "Literal['Garch']" … [arg-type]` (BASE-04) | `mypy src/temporalcv --show-error-codes --python-version 3.13` |
| Doctests | **200 passed, 1 skipped** | `pytest --doctest-modules src/temporalcv/ --override-ini="addopts=" -q` |
| Gallery examples | **21 of 21 exit 0** (`00_quickstart` … `20_failure_kfold`) | `for f in examples/[0-9]*.py; do MPLBACKEND=Agg python "$f"; done` (log: `$S/main/examples_summary.txt`) |
| Sphinx HTML (`-W`) | exit 0 in 19.4 s (Sphinx 9.2.0); no warnings | `sphinx-build -W -b html docs $S/main/html` |
| Sphinx linkcheck | exit 1: 15 ok, 8 DOI redirects, 5 "broken", all `403 Forbidden` from Wiley/OUP/T&F (BASE-05) | `sphinx-build -b linkcheck docs $S/main/linkcheck` |
| pip-audit | `No known vulnerabilities found` in both `dev313` and `pypi230` (the latter audited from `uv pip freeze` with `--no-deps --disable-pip`) | `env -u VIRTUAL_ENV PIPAPI_PYTHON_LOCATION=$S/venvs/dev313/bin/python pip-audit` |
| Build | `temporalcv-2.3.0-py3-none-any.whl` (280 KB, 70 files, `py.typed` present) · `temporalcv-2.3.0.tar.gz` (557 KB) | `uv build --out-dir $S/main/dist` |
| `twine check` | wheel **PASSED** · sdist **PASSED** | `uvx twine check $S/main/dist/*` |
| Wheel metadata | `Requires-Python >=3.10`; `numpy>=1.21,<3.0`; `scipy>=1.7,<2.0`; `statsmodels>=0.13,<1.0`; `scikit-learn>=1.0,<2.0`; 10 extras | read from `METADATA` in the wheel |

### Skips (all 8, with reasons)

| Test | Reason | Assessment |
|---|---|---|
| `tests/integration/test_e2e_benchmark.py:311,340,383` | `datasetsforecast not installed` | Expected: optional `monash` extra |
| `tests/known_answer/test_dm_paper_values.py:389,394` | `R reference values not yet generated` | **Not expected.** The R reference was never produced; see [06 TEST-01](06_tests.md) for what real R output does to the test |
| `tests/test_benchmarks.py:455` | `could not import 'fredapi'` | Expected: optional `fred` extra |
| `tests/test_changepoint.py:532,541` | `ruptures is installed` | Expected: these test the *absent*-ruptures path |

### Warnings (961 in the full run)

Counted from the warnings summary of the coverage run: `UserWarning` 72 sites, `RuntimeWarning` 18, `FutureWarning` 5, `UndefinedMetricWarning` 2, `DeprecationWarning` 1 (that run used `-W default::DeprecationWarning`). Normally `pyproject.toml:119-121` sets `filterwarnings = ["ignore::DeprecationWarning"]`, which also hides the package's own deprecations. [06 TEST-09](06_tests.md) covers that.

### Other interpreters

These runs belong to auditor C2; details are in [06 TEST-10](06_tests.md) and [07](07_ci_packaging_release.md).
- **Declared floor (`low310`)**: 3 collection errors from `ImportError: cannot import name 'Int64Index' from 'pandas'` (statsmodels 0.13.1 + pandas 2.0.3). With pandas 1.5.3 the result is 28 failed / 577 passed (`_quantile_dispatcher() got an unexpected keyword argument 'method'`, numpy 1.21).
- **Python 3.14 (`py314`)**: non-slow suite 2,661 passed, 20 skipped.

## BASE-01: PyPI 2.3.0 silently selects lag 1 under statsmodels 0.15

- **Axis**: Correctness / Release
- **File**: `src/temporalcv/lag_selection.py` as released in 2.3.0 (fixed on `main` by `9d9183b`, PR #54)
- **Severity**: blocker · **Confidence**: high
- **Evidence**: run on an AR(2) series, n = 1,000, both environments with statsmodels 0.15.0 (`$S/main/lag_repro.py`):

  ```
  === PyPI 2.3.0 + statsmodels 0.15
  select_lag_aic -> 1 criteria: {1: inf, 2: inf, 3: inf}
  select_lag_bic -> 1 criteria: {1: inf, 2: inf, 3: inf}
  auto_select_lag -> 1
  suggest_cv_gap(horizon=1) -> 1
  warnings raised: 0 set()
  === main 55b87d9 + statsmodels 0.15
  select_lag_aic -> 2 criteria: {1: 5850.8, 2: 5660.5, 3: 5662.0}
  select_lag_bic -> 2 criteria: {1: 5867.6, 2: 5682.9, 3: 5690.0}
  auto_select_lag -> 2
  suggest_cv_gap(horizon=1) -> 2
  warnings raised: 0 set()
  ```

- **Observation**:
  - statsmodels 0.15.0 (2026-08-27) removed the `old_names` keyword. In 2.3.0 every `AutoReg(..., old_names=False)` raises `TypeError`.
  - A bare `except Exception` turns each of those errors into an information criterion of `inf`, and `min` over all-`inf` values returns the first candidate, lag 1.
  - Nothing warns. `pip install temporalcv` resolves `statsmodels<1.0` to 0.15.0, so a new install gets this behaviour by default.
  - Scope (narrowed by the Phase 3 refuter):
    - The information-criterion paths fail, and `auto_select_lag`'s default `method="bic"` is one of them.
    - `method="pacf"` still works.
    - `suggest_cv_gap` returns `max(horizon, auto_select_lag(...))`, so its lag contribution disappears and the gap falls back to the horizon.
- **Reasoning**:
  - `suggest_cv_gap` feeds the gap between training and test. A gap of 1 where the series needs 2 or more reintroduces exactly the leakage the library exists to prevent.
  - The failure is silent, so users cannot detect it from their own results.
  - Issue #52, about the same silent-1 shape on constant series, is still open. The broader pattern of returning lag 1 when every criterion is non-finite has been seen twice now.
- **Options**:
  - (A) Release 2.3.1 from `main` now (PR #54 + #60 [+ #61]).
  - (B) Also yank 2.3.0 on PyPI.
  - (C) Pin `statsmodels<0.15` in a 2.3.0.post1.
- **Recommendation**: (A) immediately. In the same release, close #52 by raising on all-non-finite criteria rather than returning 1. Yanking (B) is unnecessary once 2.3.1 exists. (C) only hides the problem.

## BASE-02: sdist include pattern ships every README in the tree

- **Axis**: Packaging · **File**: `pyproject.toml:107-114` · **Severity**: fix-recommended · **Confidence**: high
- **Evidence**: `tar tzf temporalcv-2.3.0.tar.gz | grep "/docs/\|/notebooks"` →
  `docs/audits/README.md`, `docs/audits/2026-12-08/README.md`, `docs/model_cards/README.md`, `notebooks/README.md`.
- **Observation**:
  - Hatch include patterns use gitignore semantics: `"README.md"` without a leading slash matches at any depth.
  - The audit build ran from a working tree that contained this (untracked) audit folder. That is why it picked up `docs/audits/2026-12-08/README.md`, which comes from the parallel Codex audit.
  - A CI build from a clean checkout would still ship the three tracked READMEs.
  - `CHANGELOG.md` is not in the sdist.
- **Options**:
  - (A) `"/README.md"`, plus `"/CHANGELOG.md"`.
  - (B) Leave it as it is.
- **Recommendation**: (A). This is a two-line change for 2.3.1.

## BASE-03: pre-commit `mypy` hook fails on Python ≥ 3.12 with numpy ≥ 2.5

- **Axis**: Tooling · **File**: `.pre-commit-config.yaml:19-25` (`entry: mypy src/temporalcv --show-error-codes`, `language: system`) · **Severity**: fix-recommended · **Confidence**: high
- **Evidence**: in a Python 3.13 environment with numpy 2.5.5 and mypy 1.20.2:
  `numpy/__init__.pyi:737: error: Type statement is only supported in Python 3.12 and greater [syntax]` → `Found 1 error … (errors prevented further checking)`.
  In a Python 3.11 environment (numpy 2.4.6) the hook passes.
- **Observation**:
  - The root cause is `pyproject.toml:124`, `[tool.mypy] python_version = "3.10"`. mypy parses installed stubs under that target. numpy 2.5 requires Python ≥ 3.12 and ships PEP 695 `type` statements, so any environment new enough to have numpy 2.5 cannot be checked "as 3.10". Bare `mypy src/temporalcv` in the 3.13 environment reproduces the error.
  - CI avoids the error in #54 by overriding the target with `--python-version ${{ matrix.python-version }}` (`.github/workflows/ci.yml:48`). The hook has no override.
  - The hook also inherits the hosting environment (`language: system`), so its result depends on whichever `mypy` and numpy happen to be on `PATH`.
  - This session found the failure when committing PR #61. The commit succeeded only because it ran the hooks from a Python 3.11 environment (numpy 2.4.6). No hook was skipped.
  - Auditor C1 found the same root cause independently ([03 CODE-20](03_code_quality_and_api.md)).
- **Options**:
  - (A) Delete `python_version` from `[tool.mypy]`. mypy then targets the running interpreter, and CI's 3.10 matrix job (which resolves numpy ≤ 2.4) still checks the floor.
  - (B) Keep the pin and add `--python-version` to the hook entry. This is fragile, because it must track whatever numpy the hook environment holds.
  - (C) Switch to `mirrors-mypy` with `additional_dependencies` that pin numpy < 2.5.
- **Recommendation**: (A). It is a one-line deletion that makes bare `mypy`, the hook and CI agree. This sharpens April task M10, which is still open ([02](02_prior_audit_reconciliation.md)).

## BASE-04: `arch` is used but undeclared; arch 9.0 types reject `vol="Garch"`

- **Axis**: Packaging / Typing · **File**: `src/temporalcv/metrics/volatility_weighted.py:215,228`; `pyproject.toml:148` (`arch.*` in mypy `ignore_missing_imports`) · **Severity**: minor-observation · **Confidence**: high
- **Evidence**:
  - mypy with arch 9.0.0 installed reports the `arg-type` error above.
  - At runtime `arch_model(r, vol="Garch", p=1, q=1)` builds a `GARCH` volatility process, so behaviour is unaffected.
  - No extra in `pyproject.toml` lists `arch`.
- **Recommendation**:
  - Use `vol="garch"`. arch 9.0's `Literal` lists only lowercase names (`'garch', 'arch', 'egarch', …`), so `"GARCH"` would fail the same check.
  - Add a `garch = ["arch>=…"]` extra, or document the import as optional in the class docstring.
  - Auditor C1 owns the broader extras question ([03](03_code_quality_and_api.md)).

## BASE-05: linkcheck fails on publisher 403s

- **Axis**: Docs tooling · **File**: `docs/conf.py` (no `linkcheck_ignore`); the links are DOI references in `docs/api/statistical_tests.md:726-738` · **Severity**: minor-observation · **Confidence**: high
- **Evidence**:
  - The failing links are `10.1111/j.1468-0262.2006.00718.x` (Wiley), `10.1111/j.1467-9868.2009.00737.x` (OUP), `10.1080/07350015.1995.10524599`, `10.1080/07350015.1992.10509922` and `10.1198/016214501753208726` (T&F). All return `403 Client Error: Forbidden`.
  - The 8 redirects are the normal DOI-resolver hops.
- **Observation**:
  - No link is actually dead.
  - CI does not run linkcheck, so this blocks nothing today. It would make any future linkcheck job fail on its first run.
- **Recommendation**: Add `linkcheck_ignore` patterns for the publisher hosts, or check DOIs through `https://api.crossref.org/works/<doi>` in a small script.

## BASE-06: stale remote branches; Nightly disabled

- **Axis**: Repo hygiene · **Severity**: minor-observation · **Confidence**: high
- **Evidence**:
  - `git rev-list --count origin/main..origin/<branch>` = 0 and the PR is merged for `fix/jsonify-tuple-keys` (#42), `fix/psd-rtol` (#41), `fix/purged-family-hardening` (#37), `refactor/purged-base-cross-validator` (#43) and `release/v2.1.0` (#44), all last committed 2026-06-12.
  - `dependabot/github_actions/actions/setup-python-6` and `…/upload-artifact-7` belong to PRs #3 and #5, which this session closed.
  - `gh workflow list --all` → `Nightly Tests: disabled_inactivity`.
- **Recommendation**:
  - Delete the five merged branches. Dependabot normally removes its own branches after a close.
  - Either re-enable Nightly or delete it. A disabled schedule gives a false sense that something runs every night.
  - Auditor C2 covers the Nightly question in [07](07_ci_packaging_release.md).

## BASE-07: where coverage is thin

- **Axis**: Tests · **Severity**: minor-observation · **Confidence**: high
- **Evidence** (from `cov.json`, line+branch):

  | Module | Coverage |
  |---|---|
  | `compare/docs.py` | 8.5% |
  | `benchmarks/gluonts.py` | 11.5% |
  | `compare/results.py` | 15.9% |
  | `benchmarks/monash.py` | 20.5% |
  | `benchmarks/fred.py` | 33.3% |
  | `benchmarks/m5.py` | 40.5% |
  | `compare/adapters/multi_series.py` | 60.6% |

  Every statistical, CV and gate module is above 85%.
- **Observation**:
  - The low numbers sit in dataset loaders, which need network access or optional extras, and in the comparison report layer.
  - The two R-reference skips (`test_dm_paper_values.py:389,394`) are a different matter. They are tests that never ran.
- **Recommendation**: [06](06_tests.md) covers the R reference. For the loaders, add one cached-fixture test each, or mark them `[T3]`/experimental in the API docs.

## GitHub state on 2026-12-08 (after the owner-approved actions in [15](15_open_prs_review.md))

| Item | State |
|---|---|
| Latest release / PyPI | v2.3.0 (2026-06-14); tags v2.0.0 … v2.3.0 |
| `main` | `e0d6106` (PR #60 merged 16:50 UTC). CI and Documentation both green on `e0d6106`; CI on `930c86a` (2026-09-08) was red until #54 |
| Open issues | #52 (2026-06-14, lag 1 on constant series), #55 (ACI learning rate in units of y), #56 (HAR / fixed-b), #57 (buffered cross-fitting vs `check_temporal_splitter`), #58 (CrossFitCV docstring) |
| Open PRs | #61 (this session's follow-up to #60), #6 (dependabot mypy `<3.0`; `@dependabot recreate` requested, not yet acted on) |
| Closed today | #60 merged; #59 closed by it; dependabot #1–#5 closed as superseded |
| Workflows | CI, Documentation, Publish to PyPI, Dependabot Updates: active · Nightly Tests: `disabled_inactivity` |

```bash
gh issue list --state open; gh pr list --state open
gh workflow list --all; gh run list --branch main --limit 6
git ls-remote --heads origin
```

## What I didn't look at

- I did not run `tests/benchmarks/` (pytest-benchmark timings), the `slow`-marked Monte Carlo suite beyond what the default run collects, or the notebooks. Codex's parallel audit reports that all 15 notebooks ran; I did not reproduce that.
- I did not run Windows or macOS. CI covers Windows; nothing covers macOS ([07](07_ci_packaging_release.md)).
- I ran `pip-audit` against the resolved environments, not against the sdist's declared ranges. A future vulnerable release inside those ranges would not appear here.
- I did not rebuild the Read the Docs or GitHub Pages sites. The "three homes" question is [08](08_docs_accuracy.md)'s.
- I did not re-run `twine check` against the PyPI-hosted 2.3.0 files, only against a local build of `55b87d9`.
