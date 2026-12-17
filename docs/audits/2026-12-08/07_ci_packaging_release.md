# CI, packaging and release — temporalcv audit 2026-12-08
> Scope: `.github/workflows/*.yml`, `.github/dependabot.yml`, Dependabot PRs #1–#6, `pyproject.toml` packaging/metadata/extras/bounds, built sdist and wheel, PyPI/GitHub release history, Python support window, repo hygiene, breaking-change migration coverage for 2.0.0–2.3.0 · Commit: 55b87d9 · Auditor: Claude (subagent C2) · Method: read workflows and config; `gh api` / `gh run` / `gh pr` (read-only); CI job logs for run 35762812452; `python -m build` + `twine check --strict`; PyPI JSON and integrity APIs; replays in the `pypi230`, `low310`, `py314` venvs plus scratch 3.15 and floor venvs; python.org devguide, SPEC 0, GitHub and Dependabot docs. Scratch files are in `$S/C2/`.

## Summary
**PyPI 2.3.0 is silently wrong for everyone who installs it today.** With statsmodels 0.15, which has been on PyPI since 2026-08-27, `select_lag_aic`, `select_lag_bic`, `auto_select_lag` and `suggest_cv_gap` all return lag 1 with no warning. The fix has sat unreleased on `main` for 77 days, and the CHANGELOG still says "No unreleased changes", so 2.3.1 is urgent.

Nothing in CI would have warned about this, and several checks report green without checking anything:
- The Nightly workflow is `disabled_inactivity`. Even when it ran, it selected only the 27 slow/Monte Carlo tests, which pass against the broken combination, and it detected failures by grepping for "FAILED".
- Codecov uploads have been failing with "Token required", so the README badge reads "unknown".
- The CI matrix stops at Python 3.12 on Linux and Windows. It misses 3.13 (the most-downloaded Python), 3.14, 3.15 and macOS, and no job tests the declared dependency floor, which is broken.

The rest is routine maintenance. The Dependabot action PRs #1–#5 are already on `main` (in `213d0bc`) and block new action updates. The sdist cannot run its own `test_version.py`. The documentation URL points at a README although two documentation sites are live. The CHANGELOG has two phantom versions. Publishing itself is sound: trusted publishing, attestations, and twine check via the action.

## Findings index
| ID | Severity | Confidence | One-line summary |
|---|---|---|---|
| CI-01 | blocker | high | PyPI 2.3.0 + statsmodels 0.15 silently returns lag 1; fix unreleased 77 days |
| CI-02 | fix-recommended | high | No dependency-drift canary: Nightly disabled, mis-scoped, and blind to ERRORs |
| CI-03 | fix-recommended | high | Non-gating steps report green: Codecov fails tokenless, linkcheck, notebooks |
| CI-04 | fix-recommended | high | Matrix gaps: no 3.13/3.14/3.15, no macOS, no lowest-deps job |
| CI-05 | fix-recommended | high | Support window: 3.10 is EOL; floors wrong; adopt an explicit policy |
| CI-06 | minor-observation | high | Publish path: sound OIDC + attestations, but no test gate or protections |
| CI-07 | fix-recommended | high | Dependabot #1–#5 are superseded and block new action PRs; #6 conflicts |
| CI-08 | fix-recommended | high | Packaging: sdist fails its own test; stray READMEs; URLs and extras drift |
| CI-09 | fix-recommended | high | Release history: phantom CHANGELOG versions, 1.0.1 never on PyPI, stale notes |
| CI-10 | minor-observation | high | Breaking-change migration coverage is thin outside 2.2.0 |
| CI-11 | minor-observation | high | Repo hygiene: stale lock, tracked ignored files, ignored audit file, branches |

---

### CI-01: PyPI 2.3.0 + statsmodels 0.15 silently returns lag 1; fix unreleased 77 days

**Axis:** Correctness / Big-picture coherence
**File(s):**
- `src/temporalcv/lag_selection.py:184-275`, `:364-430` (2.3.0 vs 55b87d9)
- `CHANGELOG.md:8-10`

**Severity:** blocker
**Confidence:** high
**Evidence:** I ran `C2/scripts/lag_repro.py` with `python -I` from outside the repo. The series is AR(2) with φ = (0.5, 0.3), n = 1000, seed 42.
```
== pypi230  (temporalcv 2.3.0 from PyPI, statsmodels 0.15.0, numpy 2.5.5)
AIC optimal_lag: 1 criterion values: [inf, inf, inf, inf]
BIC optimal_lag: 1
PACF optimal_lag: 2
suggest_cv_gap: {'aic': 1, 'bic': 1, 'pacf': 2}
warnings raised: 0 []
== dev313   (main 55b87d9, same statsmodels)
AIC optimal_lag: 2 ... BIC optimal_lag: 2 ... suggest_cv_gap: {'aic': 2, 'bic': 2, 'pacf': 2}
```
| Fact | Source |
|---|---|
| statsmodels 0.15.0 uploaded 2026-08-27 | PyPI JSON |
| PR #54 merged 2026-09-22 | `gh pr view 54` |
| 5 commits since `v2.3.0` | `git log v2.3.0..HEAD` |
| CHANGELOG `[Unreleased]` reads "No unreleased changes." | `CHANGELOG.md:10` |

**Observation**:
- `auto_select_lag` and `suggest_cv_gap` default to `method="bic"` (`lag_selection.py:366`, `:416`), so the default path is affected.
- The bad lag is returned with no warning or error.
- The fix (PR #54) is on `main` and not on PyPI.
- Days elapsed as of today: 103 since statsmodels 0.15, 77 since the fix merged, 177 since the last release.

**Reasoning**:
- Any fresh `pip install temporalcv` resolves to statsmodels 0.15.
- `suggest_cv_gap` exists to size the CV gap. A silently too-small gap is a leakage risk, inside the library whose purpose is preventing leakage.
- This is a wrong result on the main install path, which meets the constitution's definition of a blocker.

**Options**:
- **A — Release 2.3.1 now** from `main`, plus CHANGELOG entries for #54 and the floor fixes in CI-05 / TEST-10.
  - Pro: fixes every new install.
  - Con: none.
- **B — Release 2.3.1 with `statsmodels<0.15`.**
  - Con: pins users to an old statsmodels, and the code fix already exists.
- **C — Wait for 2.4.0.**
  - Con: more months of silent wrong answers.

**Recommendation**:
- Do A, keeping the release minimal: #54 plus metadata floors (`numpy>=1.22`, `statsmodels>=0.14`).
- Add a CHANGELOG "Fixed" entry naming the affected functions and the statsmodels version.
- Consider noting in the GitHub release that results from 2.3.0 with statsmodels ≥ 0.15 should be recomputed.

---

### CI-02: No dependency-drift canary: Nightly disabled, mis-scoped, and blind to ERRORs

**Axis:** Big-picture coherence
**File(s):**
- `.github/workflows/nightly-tests.yml:3-54`
- `.github/workflows/ci.yml:3-7`

**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
```
$ gh api repos/brandon-behring/temporalcv/actions/workflows
Nightly Tests  .github/workflows/nightly-tests.yml  disabled_inactivity  2026-08-21T23:34:18-04:00
$ gh run list --branch main  -> last Nightly 2026-08-22 (b3b5f7a, success); CI red at 930c86a (2026-09-08), green at 55b87d9 (2026-09-22)
# replay of the Nightly selection against PyPI 2.3.0 + statsmodels 0.15 (the broken combination):
pytest tests/monte_carlo/ -m monte_carlo  -> 16 passed
pytest tests/ -m slow                     -> 24 passed, 3 skipped, 2718 deselected
# Nightly's failure check under GitHub's default `bash -e` (no pipefail), with a collection error and a fixture error:
step 1 exit: 0 ; grep -q "FAILED" -> no match ; "Check-for-failures step: exit 0 -> job GREEN"
```

**Observation**:
1. **GitHub disabled the Nightly workflow** for inactivity. Its last run was 2026-08-22, five days before statsmodels 0.15 shipped.
2. **Even when active, it could not have caught the break.**
   - It runs only `-m monte_carlo` and `-m slow` (27 tests; `nightly-tests.yml:31-37`).
   - No slow test touches `lag_selection`, and the replay above is green against the broken combination.
3. **Its failure detection is broken.**
   - `pytest … | tee` runs without `pipefail`. GitHub's default shell on Linux is `bash -e {0}`; only an explicit `shell: bash` adds `-o pipefail` (docs.github.com, workflow syntax, `jobs.<job_id>.steps[*].shell`).
   - The check step then greps for `FAILED` (`:49-54`). Collection errors, fixture errors and import errors print `ERROR` and pass.
4. **The break surfaced by accident.** A docs-only commit pushed directly to `main` (`930c86a`, no PR) triggered CI 12 days after statsmodels 0.15 shipped. `main` then stayed red for 14 days.

**Reasoning**:
- The project has no scheduled job that runs the full suite against the newest dependencies.
- Its only scheduled job was mis-scoped and can report green on errors.
- Upstream breaks, like statsmodels 0.15 and the announced statsmodels 0.16 `adfuller` change (06 TEST-09), will keep reaching users first.

**Options**:
- **A — Replace Nightly with a weekly "latest-deps" workflow.**
  - Run the full suite with `--pre` / `-U` and `-W error::FutureWarning` as a separate allowed-failure step.
  - Use `shell: bash` or `set -o pipefail` and rely on pytest's exit code instead of grep.
  - Keep it alive. A scheduled workflow is re-enabled with `gh workflow enable`. Do not commit just to keep it running.
- **B — Re-enable Nightly** and fix only the pipe and grep.
  - Con: it still never runs the tests that matter.
- **C — Status quo.**

**Recommendation**: A. It costs about 3 minutes per week. Also add GitHub's "notify on scheduled workflow failure" setting, or an issue-opening step.

---

### CI-03: Non-gating steps report green: Codecov fails tokenless, linkcheck, notebooks

**Axis:** Code quality
**File(s):**
- `.github/workflows/ci.yml:38-44` (Codecov), `:138-141` (linkcheck), `:189-223` (notebooks)
- `.github/workflows/nightly-tests.yml:85-130`
- `README.md:14`

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** From the log of job 106864805264 (`test (ubuntu-latest, 3.11)`, run 35762812452 on 55b87d9):
```
-> Token length: 0
error - 2026-09-22 17:48:08,105 -- Upload queued for processing failed: {"message":"Token required - not valid tokenless upload"}
##[end-action id=__codecov_codecov-action.__run_8;outcome=success;conclusion=success
$ curl -sL https://codecov.io/gh/brandon-behring/temporalcv/branch/main/graph/badge.svg  -> text: "codecov" "unknown"
```

**Observation**:
1. **Codecov fails silently.** The upload fails for want of a token, and `fail_ci_if_error: false` reports success. The README's coverage badge shows "unknown". The real coverage, 86.87%, appears only in the job log ("Required test coverage of 80% reached").
2. **Linkcheck never fails.** It runs with `|| true` (`ci.yml:141`).
3. **The notebook checks read the wrong files.**
   - CI executes the notebooks into `/tmp` (`ci.yml:194`), then the "Check notebook outputs" step reads the *committed* `notebooks/*.ipynb` (`:208`), not the executed copies.
   - The real gate is `nbconvert --execute`'s own non-zero exit.
   - Nightly uploads the unexecuted originals as "executed-notebooks" (`nightly-tests.yml:124-130`).
4. **Smaller points.**
   - The `leakage-tests` job reruns subsets already in the matrix (`ci.yml:74-92`).
   - No job sets `timeout-minutes`.

**Reasoning**: Each of these steps looks like a gate but checks nothing. The coverage badge, a trust signal on the README, is broken and nobody notices.

**Options**:
- **A — Fix or remove each step.**
  - Codecov: add `CODECOV_TOKEN` (or enable tokenless upload in Codecov's org settings), set `fail_ci_if_error: true` on the one upload cell, and rename the deprecated `file:` input to `files:`. The rename is per codecov-action v5's changelog, which I did not verify; treat it as low confidence.
  - Linkcheck: make it a scheduled job that opens an issue, rather than `|| true`.
  - Notebooks: point the check at `/tmp`, or delete it.
- **B — Drop Codecov and the badge.** Keep `--cov-fail-under` as the gate.
- **C — Status quo.**

**Recommendation**: A for Codecov, or B if the badge is not wanted. Either way, fix the notebook check.

---

### CI-04: Matrix gaps: no 3.13/3.14/3.15, no macOS, no lowest-deps job

**Axis:** Big-picture coherence
**File(s):**
- `.github/workflows/ci.yml:12-20`, `:149`
- `pyproject.toml:26-29`
- `README.md:175`
- `docs/testing_strategy.md:294-297`

**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
- **The current matrix:** ubuntu 3.10, 3.11, 3.12 and windows 3.11, 3.12.
- **Classifiers** list 3.10–3.12 only (PyPI JSON agrees).
- **The README claims** "Platforms: Linux, macOS, Windows | Python: 3.10+".
- **pypistats `python_minor`, 2026-06-10 to 2026-12-07:**
  ```
  {'3.13': 400, '3.12': 109, '3.11': 56, '3.10': 29, '3.14': 6, 'null': 1125}
  ```
- **My runs (06 TEST-10):** 3.14.4 and 3.15.2 pass all non-slow tests (2,661 passed). The declared floor fails.
- **Dependency versions CI actually installs** (job logs, run 35762812452):

  | Cell | numpy | scipy | scikit-learn | statsmodels |
  |---|---|---|---|---|
  | ubuntu 3.10 | 2.2.6 | 1.15.3 | 1.7.2 | 0.15.0 |
  | ubuntu 3.11 | 2.4.6 | 1.17.1 | 1.9.1 | 0.15.0 |
  | windows 3.12 | 2.5.3 | 1.18.1 | — | — |

**Observation**:
- The interpreter most users run (3.13) is untested.
- 3.14 and 3.15, both in bugfix status per python.org, are untested and unclassified.
- macOS is claimed but never run.
- No job resolves the lowest declared versions. The lowest numpy any cell sees is 2.2.6, while the declared floor is 1.21.

**Reasoning**: Every claim beyond the tested surface is unverified. The floor is in fact broken (06 TEST-10), and the gap between "3.10+" and the classifiers confuses users.

**Options**:
- **A — Widen the matrix.**
  - ubuntu: 3.11, 3.12, 3.13, 3.14, 3.15.
  - windows and macos: 3.13.
  - Add one `lowest-direct` job on the oldest supported Python, e.g. `uv pip install --resolution lowest-direct -e .[dev]`.
  - Update the classifiers to match.
  - Cost: about 4 more jobs of roughly 3 minutes each.
- **B — The minimum version of A.** Add 3.13 and one macOS cell, and soften the README claim.
- **C — Status quo.**

**Recommendation**: A, together with the support window in CI-05.

---

### CI-05: Support window: 3.10 is EOL; floors wrong; adopt an explicit policy

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), D4).** This finding drops Python 3.10 in 2.4.0, while 14 drops it in 3.0.0. The merged roadmap keeps 3.10 until 3.0.0, the later of the two, so that a minor release does not remove a supported interpreter.

**Axis:** API design (compatibility contract)
**File(s):**
- `pyproject.toml:7`, `:20-40`
- `CHANGELOG.md:43-44` (2.2.1 "supports `numpy>=1.21`")

**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
- **Python status** (devguide.python.org/versions, fetched today):

  | Version | Status | End of life |
  |---|---|---|
  | 3.10 | end-of-life | 2026-10-01 |
  | 3.11 | security | 2027-10 (scheduled) |
  | 3.12 | security | 2028-10 (scheduled) |
  | 3.13 | security | 2029-10 (scheduled) |
  | 3.14 | bugfix | 2030-10 (scheduled) |
  | 3.15 | bugfix; first release 2026-10-09 | 2031-10 (scheduled) |

- **What each dependency's latest release requires, and the newest version 3.10 can still get** (PyPI JSON):

  | Package | Latest | Its requires-python | Newest for 3.10 |
  |---|---|---|---|
  | numpy | 2.5.5 | ≥3.12 | 2.2.6 |
  | scipy | 1.18.1 | ≥3.12 | 1.15.3 |
  | scikit-learn | 1.9.1 | ≥3.11 | 1.7.2 |
  | matplotlib | 3.11.2 | ≥3.11 | 3.10.9 |
  | pandas | 3.1.2 | ≥3.11 | 2.3.3 |
  | statsmodels | 0.15.0 | ≥3.10 | — |

- **Oldest wheels.** On cp310: numpy 1.21.2, scipy 1.7.2, sklearn 1.0.2, statsmodels 0.13.1, matplotlib 3.5.0. On cp311: numpy 1.23.2, scipy 1.9.2, sklearn 1.1.3, statsmodels 0.13.3, matplotlib 3.6.0, pandas 1.5.0.
- **SPEC 0** (scientific-python.org/specs/spec-0000, fetched today):
  - The rule: "Support for Python versions be dropped 3 years after their initial release", and "Support for core package dependencies be dropped 2 years after their initial release".
  - Its 2026 Q4 entries drop Python 3.12, numpy 2.2.0, scikit-learn 1.6.0 and matplotlib 3.10.0. Its 2027 Q1 entry drops scipy 1.15.0.
  - SPEC 0 describes itself as building on NEP 29. I did not fetch NEP 29.

**Observation**:
- `requires-python>=3.10` now includes an end-of-life interpreter.
- The declared floors include versions that do not work: `numpy 1.21` breaks the conformal predictors, and `statsmodels 0.13` breaks with pandas ≥ 2 (06 TEST-10).
- There is no written support policy. STYLE.md covers deprecations, not platforms.

**Reasoning**:
- A small library cannot test a five-year dependency span, and the current floor is already wrong.
- Taking an explicit, cited policy turns these into mechanical yearly bumps instead of judgment calls.

**Options**:
- **A — Follow python.org support plus a lowest-deps CI job.**
  - Next minor (2.4.0): `requires-python>=3.11`.
  - Floors at the oldest cp311 wheels, proven by the CI-04 lowest-direct job: numpy ≥ 1.23.2, scipy ≥ 1.9.2, scikit-learn ≥ 1.1.3, statsmodels ≥ 0.14.0 (pandas-2-compatible), matplotlib ≥ 3.6.
  - Drop each Python at its python.org EOL.
- **B — Adopt SPEC 0 literally.**
  - Python ≥ 3.13 from 2026 Q4; numpy ≥ 2.3; scikit-learn ≥ 1.7; matplotlib ≥ 3.11.
  - Pro: matches the scientific-Python ecosystem.
  - Con: aggressive for a small library whose 3.11/3.12 users are about 27% of identified downloads.
- **C — Keep 3.10.** Untestable against current dependencies.

**Recommendation**:
- In 2.3.1, fix only the broken floors (`numpy>=1.22`, `statsmodels>=0.14`), keeping Python 3.10.
- In 2.4.0, adopt A and write the policy into CONTRIBUTING.md or SECURITY.md.
- Revisit SPEC 0 when 3.11 reaches end of life (2027-10).

---

### CI-06: Publish path: sound OIDC + attestations, but no test gate or protections

**Axis:** Security+safe defaults
**File(s):** `.github/workflows/publish.yml:1-46`
**Severity:** minor-observation
**Confidence:** high
**Evidence:**
```
PyPI integrity API (2.3.0 wheel): publisher {'environment': 'pypi', 'kind': 'GitHub', 'repository': 'brandon-behring/temporalcv', 'workflow': 'publish.yml'}, 1 attestation
gh api .../environments/pypi -> {"protection_rules":[], "deployment_branch_policy":null}
gh api .../branches/main/protection -> 404 "Branch not protected" ; rulesets -> none
gh api .../actions/permissions -> {"allowed_actions":"all","sha_pinning_required":false}; default_workflow_permissions "read"
```

**Observation**:
- **Already sound (accepted as design).**
  - The workflow uses trusted publishing (OIDC, `id-token: write` scoped to the publish job).
  - Attestations are produced. The action's README states they are on by default with trusted publishing.
  - `twine check` runs inside `pypa/gh-action-pypi-publish` (its `verify-metadata` step, per the README).
  - The default token is read-only.
  - My local `twine check --strict` passes on both artifacts.
- **Gaps.**
  - Publishing does not depend on tests: there is no `needs:` and no re-run of CI on the tag.
  - The `pypi` environment has no required reviewers or tag policy.
  - `main` is unprotected; `930c86a` and `2b4d41b` went in without PRs.
  - Every action is pinned to a mutable tag. The publish action uses a branch (`release/v1`). That action's README advises pinning "to tagged versions or sha1 commit identifiers".

**Reasoning**: The publish path is good for a one-maintainer project. The residual risks are publishing a commit that never passed CI, and a compromised third-party action tag (codecov, pypi-publish) running with `id-token`.

**Recommendation**:
- Add a `test` job, or `workflow_call` of CI, as a `needs:` of `publish-pypi`.
- Add a tag-pattern rule (`v*`) on the `pypi` environment.
- Pin `pypa/gh-action-pypi-publish` and `codecov/codecov-action` to SHAs; Dependabot can still update them.
- Branch protection on `main` with required CI would also have prevented the 14-day red `main` (CI-02).

---

### CI-07: Dependabot #1–#5 are superseded and block new action PRs; #6 conflicts

**Axis:** Code quality
**File(s):**
- `.github/dependabot.yml:1-10`
- PRs #1–#6

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** From `gh pr diff` and `gh pr view` (read-only):

| PR | Opened | Change | Same version already on `main`? | Mergeable |
|---|---|---|---|---|
| #1 | 2026-02-28 | download-artifact v4→v8 | yes (`publish.yml:40`) | yes (no-op) |
| #2 | 2026-02-28 | checkout v4→v6 | yes (every workflow) | yes (no-op) |
| #3 | 2026-02-28 | setup-python v5→v6 | yes | yes (no-op) |
| #4 | 2026-02-28 | codecov-action v4→v5 | yes (`ci.yml:40`) | yes (no-op) |
| #5 | 2026-02-28 | upload-artifact v4→v7 | yes | yes (no-op) |
| #6 | 2026-05-09 | `mypy>=1.0,<2.0` → `<3.0` | no | CONFLICTING (base `8d65be3`; `main` changed the adjacent ruff line) |

- The superseding commit is `213d0bc` (2026-06-09): "fix(ci): bump Node-20 actions to Node-24 majors".
- Dependabot docs: "If five pull requests with version updates are open, no further pull requests are raised."
- mypy: PyPI's latest is 2.4.1. `mypy 2.4.1` on `src/temporalcv` in an environment without `arch` reports "Success: no issues found in 65 source files". In dev313, which has `arch` installed, `mypy 1.20.2` reports one error: `volatility_weighted.py:228` `vol="Garch"` vs arch's `Literal['garch', …]`.

**Observation**:
- #1–#5 are no-ops against `main`. They occupy all five of Dependabot's slots for `github-actions`, so no new action update (including security bumps) can be proposed.
- **Disagreement with the seed:** merging #6 would *not* revert the version or the ruff pin. A three-way merge applies only #6's one-line mypy change, and here it conflicts with `main`'s adjacent ruff edit.
- PR #60, from an outside contributor, has CI in `action_required` since 2026-12-04: first-time contributor approval is pending.

**Recommendation**:
- **#1–#5:** close as superseded by `213d0bc`. That frees the Dependabot slots.
- **#6:** close it and apply `mypy>=1.0,<3.0` on `main` by hand, or have Dependabot rebase it. mypy 2.4.1 is clean in the CI environment.
- **Optional:** add `groups:` to `dependabot.yml`, so future action bumps arrive as one PR.
- **PR #60:** approve its CI run.

---

### CI-08: Packaging: sdist fails its own test; stray READMEs; URLs and extras drift

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), W4).** "Two full documentation builds of `main` are live" is wrong for Read the Docs. All 11 RTD builds since `fail_on_warning: true` was set (`.readthedocs.yaml:20`, commit `8d65be3`, 2026-04-29) have failed. The first failed on 3 `myst.xref_missing` warnings in the HTML build. The other ten passed HTML and failed in EPUB, where the setting also applies, on "conf value "version" should not be empty for EPUB3": `docs/conf.py` sets `release` but not `version`. RTD keeps serving its last successful build, so `/en/stable/` and `/en/latest/` both serve the 1.0.0 docs built from `3caa605` on 2026-04-29 (1.0.0 is yanked on PyPI). The RTD project is linked to `brandonmbehring-dev/temporalcv`, which returns 404 to an anonymous request, and no RTD build has started since `930c86a` (2026-09-08). Only GitHub Pages serves current docs (`evidence/web/w4_rtd.py`, `w4_pages.py`). Placement: 2.3.1.

**Axis:** Code quality / API design
**File(s):**
- `pyproject.toml:42-98`, `:104-114`
- `src/temporalcv/metrics/volatility_weighted.py:202-228`

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `python -m build --outdir C2/dist` (hatchling 1.33.0), then `twine check --strict`, then inspection:
```
wheel 280,221 B, 70 files, 993 KB unpacked; temporalcv/py.typed present; only temporalcv/ + dist-info (no tests/examples) — OK
sdist 556,581 B, 192 members: src 66, tests 95, examples 22, plus docs/audits/README.md, docs/model_cards/README.md, notebooks/README.md
PyPI 2.3.0 sdist (downloaded) also contains docs/audits/README.md, docs/model_cards/README.md, notebooks/README.md; no CHANGELOG.md, CITATION.cff
unpacked PyPI sdist: pytest tests/test_version.py -> 3 failed, 1 passed (FileNotFoundError: docs/conf.py, CITATION.cff, SPECIFICATION.md)
unpacked PyPI sdist, full tests vs 2.3.0 + statsmodels 0.15 -> 6 failed, 2689 passed, 8 skipped (3 test_version, 3 lag_selection)
https://temporalcv.readthedocs.io/en/latest/ 200 ; /en/stable/ 200 ; https://brandon-behring.github.io/temporalcv/ 200
```

**Observation**:
1. **sdist contents.**
   - The sdist `include` lists an unanchored `"README.md"` (`pyproject.toml:112`), which matches every README.md in the tree.
   - It omits `CHANGELOG.md`, `CITATION.cff`, `SPECIFICATION.md` and `docs/conf.py`, yet ships `tests/test_version.py`, which reads them. A downstream packager running the sdist's tests gets three failures, plus the lag failures from CI-01.
2. **Metadata.**
   - `Documentation` points at the GitHub README (`:96`). Two full documentation builds of `main` are live: Read the Docs (with `stable` = latest tag) and GitHub Pages, deployed by `docs.yml` on every push.
   - There is no Changelog URL.
   - The classifiers stop at 3.12 (CI-04).
   - `Development Status :: 4 - Beta` sits beside a 2.x version and the README's production positioning. That is a choice, flagged for the owner.
3. **Extras.**
   - `all` (`:87-92`) omits `changepoint` (ruptures). It includes `gluonts`, which is heavy.
   - `arch` is imported by `GARCHVolatility` (`volatility_weighted.py:204-215`; the guarded ImportError says "pip install arch"), but no extra declares it. No test exercises `GARCHVolatility`, it is not exported, and with `arch` installed, mypy flags `vol="Garch"` (CI-07).
   - The `dev` extra lists `nbval`, which no workflow uses.

**Recommendation**:
- Anchor the include: `"/README.md"`.
- Either add `/CHANGELOG.md`, `/CITATION.cff`, `/SPECIFICATION.md` and `/docs/conf.py` to the sdist, or make `test_version.py` skip when they are absent.
- Set `Documentation` to the Read the Docs `stable` URL and add `Changelog`. Choose one documentation host and retire the other (doc auditor's call).
- Add a `garch = ["arch>=…"]` extra, include it and `changepoint` in `all`, and add one `importorskip("arch")` test.

---

### CI-09: Release history: phantom CHANGELOG versions, 1.0.1 never on PyPI, stale notes

**Axis:** Big-picture coherence
**File(s):**
- `CHANGELOG.md:8-10`, `:57-61`, `:273-414`
- `docs/plans/archive/TEMPORALCV_PYPI_FIX.md`

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** From `git tag`, `gh release list`, the PyPI JSON, and the publish run history:

| Version | Git tag → commit | GitHub release | PyPI |
|---|---|---|---|
| 1.0.0rc1 | `v1.0.0-rc1` → ded8b82 | — | 2026-01-05, **yanked** |
| 1.0.0 | `v1.0.0` → 5f2048b | — | 2026-01-08, **yanked** ("superseded by 2.0.0; predate the v1.0.1 trust-repair-patch") |
| 1.0.1 | `v1.0.1` → 3caa605 | 2026-04-29 | **absent** (publish run 25137515461 failed: `invalid-publisher`) |
| 1.1.0, 1.2.0 | — | — | — (CHANGELOG-only, dated 2026-01-01) |
| 2.0.0 | `v2.0.0` → 3e43849 | 2026-06-10 | 2026-06-12 (rerun after the publisher fix) |
| 2.0.1 … 2.3.0 | 80ca6ac … b3b5f7a | 06-12 … 06-14 | 06-12 … 06-14 |

`git grep` finds `gw_test`, `cw_test`, `spa_test`, `reality_check_test`, `NestedWalkForwardCV` and `compare_horizons` already present at both `v1.0.0-rc1` and `v1.0.0`.

**Observation**:
- **Phantom versions.** CHANGELOG `[1.1.0]` and `[1.2.0]` describe features that shipped in 1.0.0-rc1/1.0.0. They are numbered above 1.0.1, listed out of order, and there is no `[1.0.0]` section.
- **Undocumented Python drop.** Python 3.9 support was dropped (`5d83ee3`, 2026-01-09; PyPI 1.0.0 had `>=3.9`), but the change is not in the 1.0.1 or 2.0.0 notes.
- **Stale cross-reference.** The 2.2.1 "Known issues" points to an `[Unreleased]` entry that moved to 2.3.0 (`:57-61`).
- **Wrong "Unreleased".** `[Unreleased]` says nothing is unreleased (CI-01).
- **Tag/release mismatch.** `v1.0.1` has a GitHub release but no PyPI artifact. `v1.0.0` and `v1.0.0-rc1` have no GitHub release.

**Recommendation**:
- Fold `[1.1.0]` and `[1.2.0]` into a `[1.0.0]` section, marked "released as 1.0.0, notes written retroactively".
- Mark `[1.0.1]` "GitHub-only; never published to PyPI".
- Add the Python 3.9 drop to 2.0.0's Breaking list.
- Fix the 2.2.1 cross-reference.
- Maintain `[Unreleased]` in every PR. A CI check could require a CHANGELOG diff when `src/` changes.

---

### CI-10: Breaking-change migration coverage is thin outside 2.2.0

**Axis:** API design
**File(s):**
- `CHANGELOG.md:14-26`, `:65-120`, `:123-180`, `:182-271`
- `STYLE.md:49-50`
- `src/temporalcv/cv_financial.py:317-328`

**Severity:** minor-observation
**Confidence:** high
**Evidence:**
- `grep DeprecationWarning src/` finds one site, the #39 shuffle deprecation (`cv_financial.py:326`). It is tested with `pytest.warns` (`tests/test_cv_financial.py:143-158`).
- The CHANGELOG has `### Migration` only in 2.2.0 (`:112-120`).
- `STYLE.md:50` promises a "~2-cycle user / ~1-cycle dev deprecation".
- `git grep` at `v1.0.0` (the last 1.x on PyPI) finds no `CVFold`, `get_fold_info`, `BlockedTimeSeriesCV` or `TimeSeriesCrossValidator`.

**Observation**:

| Release | Change | Migration entry | Deprecation warning | Note |
|---|---|---|---|---|
| 2.0.0 | Frozen/identity-equality result objects | none (no `dataclasses.replace` recipe) | none | PyPI-visible |
| 2.0.0 | Python 3.9 dropped | not even listed | n/a | PyPI-visible |
| 2.0.0 | `CVFold` / `get_fold_info` removed | listed under "Breaking" | n/a | never on PyPI |
| 2.0.0 | `BlockedTimeSeriesCV` fail-loud | listed under "Breaking" | n/a | class never on PyPI |
| 2.0.1, 2.1.0 | Fail-loud `ValueError` behavior changes (in a patch and a minor) | none | none | defensible as fixes of silent wrong results |
| 2.1.0 | `to_dict()` schema v2; `jsonify_key` rejects tuple keys | none | none | minor release; `SCHEMA_VERSION` bumped; no `from_dict` reader, so only JSON consumers are affected |
| 2.2.0 | Embargo change; `shuffle=True` deprecation | **yes** | **yes, tested** | the model to copy |
| 2.3.0 | Lag-selection values change | none (described inline) | n/a | — |

**Reasoning**: The only known consumer (dml_ts) migrates in lockstep, so the practical damage is small. Still, the CHANGELOG and STYLE.md promise more than the releases deliver.

**Recommendation**:
- Add a `### Migration` stub to 2.0.0 (frozen results → `dataclasses.replace`; equality → compare `to_dict()`; Python ≥ 3.10), to 2.1.0 (`to_dict` v2 shape) and to 2.3.0 (recompute lags).
- From now on, apply STYLE.md's two-cycle deprecation to any rename or removal on the `__all__` surface.

---

### CI-11: Repo hygiene: stale lock, tracked ignored files, ignored audit file, branches

**Axis:** Style+consistency
**File(s):**
- `requirements.lock`
- `docs/requirements.txt`
- `.mcp.json`
- `.gitignore:10`, `:36`, `:68`, `:73-82`
- `gemini-audit-report.md`

**Severity:** minor-observation
**Confidence:** high
**Evidence:**
```
requirements.lock (last change e18e6e9, 2026-01-05): "pip-compile --output-file=<repo>/requirements.lock ..."
  pins numpy==2.4.0 scikit-learn==1.8.0 scipy==1.16.3 statsmodels==0.14.6 ... no matplotlib; referenced by no workflow/doc/config
docs/requirements.txt (fef0775, 2026-02-28): sphinx… + "-e .."; unreferenced (.readthedocs.yaml installs .[docs]); lacks sphinx-gallery
.mcp.json tracked (added bba7010) although .gitignore:74 lists it (rule added b94d921); contains an absolute local path, no secret
git check-ignore -v --no-index docs/audits/codex-comprehensive-audit-2026-04-29.md -> .gitignore:80:codex-*.md   (file exists, untracked)
  the six other docs/audits/codex-*.md are tracked (committed before the rule)
remote heads still present after merge: fix/jsonify-tuple-keys (#42), fix/psd-rtol (#41), fix/purged-family-hardening (#37),
  refactor/purged-base-cross-validator (#43), release/v2.1.0 (#44); delete_branch_on_merge=false
local: 11 branches whose upstream is "gone" (git branch -vv | grep -c ': gone]')
ignored local artifacts: dist/ (1.0.0 wheel+sdist, 2026-01-09), htmlcov/ (2025-12-23), examples/None/ (1.7 MB datasetsforecast cache)
gemini-audit-report.md tracked at repo root (c37b1af); docs/audits/README.md names ../../../gemini_audit_report.md "Current"
```

**Observation**:
- **Unused, stale files.** `requirements.lock` and `docs/requirements.txt` are stale and used by nothing.
- **Ignore rules that don't match reality.**
  - `.mcp.json` is tracked even though `.gitignore:74` lists it.
  - `codex-*.md`, `gemini_*.md` and `AUDIT_*.md` are meant for scratch files. They already silently exclude one real audit report, while the other `codex-*` reports are tracked.
- **Leftover branches.** Five merged branches remain on the remote, and twelve local branches track deleted upstreams.
- **Stray report.** A root-level audit report sits outside `docs/audits/`.

**Recommendation**:
- Delete `requirements.lock` and `docs/requirements.txt`, or regenerate the lock and wire it into CI.
- `git rm --cached .mcp.json`.
- Scope the ignore patterns to the repo root (`/codex-*.md`), so that `docs/audits/` is never ignored, and decide whether to track `codex-comprehensive-audit-2026-04-29.md`.
- Move `gemini-audit-report.md` into `docs/audits/`.
- Enable "Automatically delete head branches", and prune the merged remote branches and gone local branches.
- These are owner actions; I made no changes.

---

## Open questions
1. **Should 2.3.1 carry anything beyond #54 and the floor fixes?** The conformal off-by-one (06 TEST-02) and the A-reported PT and SN problems are behavior changes better suited to 2.4.0, with notes. The owner decides.
2. **Is the Codecov badge wanted?** If yes, a `CODECOV_TOKEN` secret is needed. If no, remove the badge and the step.
3. **Which documentation host is canonical?** Read the Docs (versioned, with `stable`) or GitHub Pages (built from `main` only)? Both are live.
4. **How should Nightly be re-enabled?** `gh workflow enable` is a GitHub write, so I left it alone. Recommended only after the CI-02 rewrite.

## What I didn't look at
- **Old CI logs.** The run 34274587420 logs (the red `main` of 2026-09-08) had expired (`HTTP 410`). I used PR #54's description for its cause.
- **Docs build.** I did not run `sphinx-build -b linkcheck` or the docs build; the main thread owns Sphinx.
- **Platforms.** I did not run anything on macOS or Windows, so the macOS claim is untested rather than refuted.
- **Codecov inputs.** I did not verify codecov-action v5's `file` → `files` rename against its changelog (low confidence, flagged inline).
- **NEP 29.** I relied on SPEC 0's own statement of its relation to NEP 29 and did not fetch NEP 29.
- **Download statistics.** I did not audit pypistats beyond the `python_minor` aggregate. The figures include mirrors and bots, and 1,125 downloads have an unknown Python.
- **Security scan.** I did not run `pip-audit` myself; CI's security job passed on 55b87d9.
- **Out of scope.** Issue #52 (the all-non-finite lag case) and PR #60's code belong to auditors A and C1. I noted only that PR #60's CI is awaiting approval.
- **Lowest-deps resolution.** I did not run `uv --resolution lowest-direct` against the full `pyproject.toml`. The floor results come from the constitution's `low310` venv and my pandas-1.5.3 variant (06 TEST-10).
