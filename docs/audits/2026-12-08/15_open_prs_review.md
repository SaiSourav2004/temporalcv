# Open pull requests: review and dispositions — temporalcv audit 2026-12-08

> Scope: PR #60 (outside contributor) and dependabot PRs #1–#6 · Commit: main `55b87d9`, PR #60 head `72c203e`
> Reviewers: Claude (main thread), plus independent reads from Codex (`gpt-6.2-astra`, effort max) and
> Gemini (`Gemini 4 Neon (High)`, run through `agy`), via the lever `/consult` wrapper; all three ran read-only.
> **Owner-approved actions taken on 2026-12-08** (see "Action log" at the end): approved and ran PR #60's CI,
> posted an approving review, squash-merged #60 after CI was green, closed dependabot #1–#5, asked dependabot to
> recreate #6, and opened follow-up PR #61 for the four remaining sites. PR #61 was opened but not merged.

## Summary

PR #60 is correct, well tested and ready to merge. One thing stands in the way: its CI has never run.
GitHub holds workflow runs from first-time contributors until a maintainer approves them (run
`47361017505`, status `action_required`, 0 checks). The PR has had no reply since it opened on
2026-12-04.

Three reviewers looked at it independently, and all three reached the same verdict:
**APPROVE-WITH-FOLLOWUP**. Merge #60 as it stands, then fix the four remaining sites with the same bug
in a separate maintainer PR. Requiring them here would be unfair, because the PR description scopes
them out in so many words.

Dependabot #1–#5 are exact no-ops: `main` already carries every bump. #6 (mypy `<3.0`) conflicts with
`main`. mypy 2.4.1 passes on `main`, so the bound should still be widened.

## PR #60 — `fix: use exact cube roots for automatic bandwidth and block length` (fixes #59)

**Author.** PandaHUN777, a first-time contributor (account created 2022, 215 public repos). The PR
discloses that "OpenAI's coding assistant prepared the patch, tests, and PR description."

**What it changes** (6 files, +42/−11):
- adds `src/temporalcv/_integer.py`, which defines `floor_cuberoot` as an integer binary search;
- `hac.py:356`: `optimal_bandwidth(method="newey_west" | "auto")` now returns `floor_cuberoot(n)`;
- `inference/block_bootstrap_ci.py:133`: `compute_block_length` now returns `floor_cuberoot(n)`;
- adds parametrized tests at the boundaries 63, 64 and 65, plus cases for 125 and 1000;
- adds a CHANGELOG entry under `[Unreleased]`.

### Evidence (main thread)

| Check | Command / method | Result |
|---|---|---|
| Helper is exact | exhaustive `floor_cuberoot(n)**3 <= n < (floor_cuberoot(n)+1)**3` for `n` in 0..2,000,000, plus `10**18`, `2**63-1`, `10**30+1` | 0 violations |
| New tests catch the bug | PR tests run against `main` | 6 failed (64, 125, 1000 × two APIs), 131 passed |
| New tests pass on PR | `pytest tests/test_hac.py tests/test_block_bootstrap_ci.py` on the PR tree | 137 passed |
| No regressions | full suite on the PR tree (Python 3.13, numpy 2.5.5, statsmodels 0.15.0) | **2712 passed, 8 skipped** (main: 2700 passed; the 12 extra are the new parametrized cases) |
| Lint / format / doctests | `ruff check`, `ruff format --check`, `pytest --doctest-modules src/temporalcv` | clean · 158 files formatted · 200 passed, 1 skipped |
| Types | `mypy src/temporalcv --python-version 3.13` | 1 error, which `main` also has (`metrics/volatility_weighted.py:228` `vol="Garch"` against arch 9.0.0's `Literal` stubs; it appears only when `arch` is installed) |
| Where the old rule was wrong | vectorized comparison over all `n` in [1, 2×10⁸) | wrong at **581 perfect cubes and 0 non-cubes**. Codex's non-cube example, `n = 10¹⁵+1`, is real, but no data array is that long. |

Scripts used: `pr60_check.py` and `noncube_check.py` in the session scratchpad. Each reproduces in a few lines from the table above.

### Review points

1. **Correctness.** All three reviewers agree. `hi = 2**ceil(b/3)` guarantees `hi**3 > n`. The loop keeps
   `lo**3 <= n < hi**3` true until `hi = lo + 1`, so `lo` is the exact floor cube root, including at
   `n = 0`. The `max(0, …)` and `max(1, …)` clamps it removes were redundant: `optimal_bandwidth` returns
   0 for `n < 2`, and `compute_block_length` raises for `n < 1`. NumPy integers are converted to Python
   `int`, so nothing overflows.
2. **Behavior change.** For realistic `n`, outputs change only at perfect cubes ≥ 64. One indirect
   path, found by Codex: with `prewhiten=True`, 65 observations leave 64 residuals, so the automatic
   bandwidth there also moves from 3 to 4. The CHANGELOG line covers this in substance.
3. **Tests.** Good. They straddle the boundary, exercise both HAC aliases, and compare the automatic SE
   with an explicit-bandwidth SE. They also replace an old assertion, `compute_block_length(1000) == 9`
   "due to float", that had written the bug into the test suite. Non-blocking gaps (Gemini): no direct
   unit test of `_integer.floor_cuberoot` at 0, at `np.int64`, or at a large `n`; no end-to-end
   `moving_block_bootstrap(block_length="auto")` check at `n = 64`.
4. **Minor wart, non-blocking.** `floor_cuberoot` returns 0 for negative input instead of raising. No
   caller can pass a negative. Add a guard in the follow-up.
5. **Scope.** Four sites with the same truncation remain, and the PR deliberately leaves them out
   ("Other bootstrap APIs are outside this change"):
   - `statistical_tests.py:3181`: `reality_check_test` auto block size;
   - `statistical_tests.py:3335`: `spa_test` auto block size;
   - `bagging/strategies/block_bootstrap.py:115`: `int(n ** (1/3))`;
   - `bagging/strategies/residual_bootstrap.py:206`: `int(n ** (1/3))`.

   `gates.py:546` rounds instead of truncating, so it is unaffected. `stationary_bootstrap.py:152`
   uses a float mean block length, so it is also unaffected. All three reviewers agree these four
   belong in a separate maintainer PR that reuses `floor_cuberoot`.

### Verdict: APPROVE-WITH-FOLLOWUP (unanimous: Claude, Codex, Gemini)

**Steps for the owner**:
1. Approve the pending workflow run, either in the GitHub UI ("Approve and run workflows" on the PR) or with `gh api -X POST repos/brandon-behring/temporalcv/actions/runs/47361017505/approve`.
2. When CI is green, approve the PR with the comment below, and merge it with a squash or a merge commit.
3. Open the follow-up for the four remaining sites. It can ride in the urgent 2.3.1 release (see `14_roadmap.md`).

**Draft review comment** (merges Codex's and Gemini's drafts):

> Thanks for this, @PandaHUN777, and for disclosing the AI assistance. `floor_cuberoot` is exact.
> We checked every n up to 2·10⁶ plus some very large integers, and the 63/64/65 cases show exactly
> where the bandwidth and block length should move. Comparing against an explicit bandwidth is a nice
> end-to-end check, and replacing the old `== 9  # due to float` assertion fixes a test that had the
> bug written into it. I've approved the CI run, and I'll merge once it's green. We'll reuse your
> helper at the four remaining `n ** (1/3)` sites (`reality_check_test`, `spa_test` and the two bagging
> bootstraps) in a follow-up on our side. Nothing more is needed here.

## Dependabot PRs

| PR | Change | State | Evidence | Disposition |
|---|---|---|---|---|
| #1 | `actions/download-artifact` 4 → 8 | CLEAN | `git merge-tree --write-tree main origin/<branch>` gives `main`'s tree unchanged | **Close** as superseded: `main` already has `@v8` |
| #2 | `actions/checkout` 4 → 6 | CLEAN | same: no-op | **Close**: `main` has `@v6` in all 10 uses |
| #3 | `actions/setup-python` 5 → 6 | CLEAN | same: no-op | **Close**: `main` has `@v6` in all 10 uses |
| #4 | `codecov/codecov-action` 4 → 5 | CLEAN | same: no-op | **Close**: `main` has `@v5` |
| #5 | `actions/upload-artifact` 4 → 7 | CLEAN | same: no-op | **Close**: `main` has `@v7` (3 uses) |
| #6 | dev extra `mypy>=1.0,<2.0` → `<3.0` | **CONFLICTING** | mypy 2.4.1 (latest on PyPI) on `main`: `Success: no issues found in 65 source files` | **Recreate** (comment `@dependabot recreate`) and merge when CI is green, or close it and widen the bound in the follow-up maintainer PR |

Reviewers agreed on all six. Merging #1–#5 would add only empty history and redundant CI runs. Their
remote branches should go once they are closed; dependabot deletes its own branches when a PR closes.

## Process observations

- **The contributor's PR went unanswered for 4 days, with CI never run, and dependabot PRs sat for up
  to 9 months.** The repo has no visible triage cadence. Branch protection or a CODEOWNERS file would
  not have helped here; a weekly `gh pr list` check, or GitHub's notification for pending
  first-time-contributor workflow runs, would have.
- **Lever tooling defect found during this review.** `lever_of_archimedes/docs/EXTERNAL_MODELS.md`
  sets `gemini_default: fast`, which resolves to "the newest Gemini Flash (High)". On 2026-12-08, agy
  lists no Flash model (it offers Gemini 4 Neon / Carbon / Hydrogen), so every default `/consult`,
  `/ask-gemini` and `/methodology-audit` Gemini call fails. This review overrode it with
  `ASK_GEMINI_MODEL="Gemini 4 Neon (High)"`. The defect belongs in lever, not temporalcv; it is
  listed in `14_roadmap.md` under fleet follow-ups.

## Raw reviewer outputs

- Codex: answer returned inline by `ask_model.py both … --label temporalcv-pr60-dependabot`. The Gemini voice of that run failed (see above).
- Gemini: answer returned inline by `ASK_GEMINI_MODEL="Gemini 4 Neon (High)" ask_model.py gemini … --label temporalcv-pr60-dependabot-gemini`.
- Both calls are logged in the lever call log (`ask_model` TSV).

## Action log (2026-12-08, each approved by the owner in this session)

| Time (ET) | Action | Result |
|---|---|---|
| 11:4x | `gh api -X POST …/actions/runs/47361017505/approve` | The CI run for PR #60 started. **All 11 jobs passed**: test on ubuntu 3.10/3.11/3.12 and windows 3.11/3.12, leakage-tests, security, docs, examples 3.10/3.12, notebooks |
| 11:4x | `gh pr review 60 --approve` with the drafted comment | Review posted |
| 11:4x | `gh pr close 1…5` with a "superseded by main (213d0bc); merge-tree no-op" comment | #1–#5 closed |
| 11:4x | `gh pr comment 6 --body "@dependabot recreate"` | Recreate requested |
| 11:50 | `gh pr merge 60 --squash --match-head-commit 72c203e…` | **Merged as `e0d6106`**; issue #59 closed automatically (`COMPLETED`) |
| 11:55 | Branch `fix/cuberoot-remaining-sites` (worktree `~/Claude/.worktrees/temporalcv-fix-cuberoot-remaining-sites`), commit `6c68ebb`, pushed to both remotes | **PR #61 opened**: <https://github.com/brandon-behring/temporalcv/pull/61>. Locally: 2744 passed / 8 skipped; ruff clean; doctests 200 passed; the repo's pre-commit hooks (gitleaks, whitespace, ruff, ruff-format, mypy) passed. 10 new cases fail on `main` and pass on the branch. **Not merged**; it awaits the owner's review |

**Found while committing.** The repo's pre-commit `mypy` hook (`.pre-commit-config.yaml:19-25`,
`entry: mypy src/temporalcv --show-error-codes`, `language: system`) fails on any Python ≥ 3.12
environment with numpy ≥ 2.5: `numpy/__init__.pyi:737: error: Type statement is only supported in
Python 3.12 and greater [syntax]`. The root cause is `pyproject.toml:124` (`python_version = "3.10"`):
numpy 2.5 stubs cannot be parsed as 3.10. CI overrides the pin with `--python-version ${{ matrix.python-version }}`
(added in #54); the hook has no override (see [01 BASE-03](01_baseline_evidence.md)). Commits succeeded only because the hook environment was built on
Python 3.11 (numpy 2.4.6), where the hook passes. No hook was skipped. This sharpens April task M10
(still open; see [02](02_prior_audit_reconciliation.md)) and is carried into [07](07_ci_packaging_release.md) and [14](14_roadmap.md).

**Follow-up state (17:10 UTC).** PR #61 CI: 11/11 jobs green (docs, examples 3.10/3.12, leakage-tests, notebooks, security, test on ubuntu 3.10/3.11/3.12 and windows 3.11/3.12). It awaits the owner's review and is not merged. Dependabot has not yet acted on the #6 recreate request; if it does not, replace #6 with a maintainer PR after BASE-03 lands ([14 §3](14_roadmap.md#3-pr-dispositions-state-on-2026-12-08)).
