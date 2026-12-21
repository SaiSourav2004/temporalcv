# Audit records

This folder keeps the audits of temporalcv. Each record is frozen as written: pre-commit excludes the
folder, and corrections go into a later record rather than into an old one.

## Current: the audits of 2026-12-08

[`2026-12-08/`](2026-12-08/) holds three independent audits of commit `55b87d9` and the work that merged them:

- Claude's audit: [`00_index.md`](2026-12-08/00_index.md) and the files `NN_name.md` (underscore).
- The Codex audit, run in parallel from the same prompt: [`README.md`](2026-12-08/README.md) and the files
  `NN-name.md` (hyphen).
- A Gemini audit, kept outside the repository.
- [`16_cross_audit_synthesis.md`](2026-12-08/16_cross_audit_synthesis.md) settles the disagreements among
  the three by code, experiment, primary source or owner decision.
- [`14_roadmap.md`](2026-12-08/14_roadmap.md) is the merged roadmap, and the work order since 2026-12-08.
- [`evidence/`](2026-12-08/evidence/README.md) holds the scripts and outputs behind every finding.

The roadmap names four releases (2.3.1, 2.3.2, 2.4.0, 3.0.0). Release 2.4.0 of 2026-12-17 shipped part of
the first, so the program plan [`../plans/active/2026-12-21_program_to_3.0.0.md`](../plans/active/2026-12-21_program_to_3.0.0.md)
maps them to the versions 2.4.1, 2.5.0, 2.6.0 and 3.0.0, and tracks their progress.

[`2026-12-21_finding_coverage.md`](2026-12-21_finding_coverage.md) lists every finding of Claude's audit
that asks for a fix, and every finding adopted from the other two, with its state on 2026-12-21: the
release that fixed it, the roadmap row or issue that holds it, the decision not to act, or no coverage.

## Earlier records

Every earlier record is superseded by the 2026-12-08 audits. They stay for their history.

| Record | Date | Auditor | Scope |
|---|---|---|---|
| [`claude-audit-2026-04-29.md`](claude-audit-2026-04-29.md) | 2026-04-29 | Claude | Consolidated audit; its remediation plan is [`../plans/archive/remediation_2026-04-29.md`](../plans/archive/remediation_2026-04-29.md) |
| [`codex-comprehensive-audit-2026-04-29.md`](codex-comprehensive-audit-2026-04-29.md) | 2026-04-29 | Codex | Comprehensive audit, parallel to Claude's |
| [`readme_audit_2026-01-09.md`](readme_audit_2026-01-09.md) | 2026-01-09 | Claude | README and visual assets |
| [`gemini-readme-audit-2026-01-09.md`](gemini-readme-audit-2026-01-09.md) | 2026-01-09 | Gemini | README presentation (see the note below) |
| [`gemini-audit-report.md`](gemini-audit-report.md) | 2026-01-05 | Gemini | Methodology of v1.0.0-rc1, chiefly the shuffled-target gate |
| [`gemini-critique-declarative-dancing-quiche.md`](gemini-critique-declarative-dancing-quiche.md) | 2026-01-05 | Gemini | A documentation and release plan |
| [`codex-audit-claude-sonnet-2026-01-05.md`](codex-audit-claude-sonnet-2026-01-05.md) | 2026-01-05 | Claude | v1.0.0-rc1 |
| [`codex-audit-2026-01-05.md`](codex-audit-2026-01-05.md) | 2026-01-05 | Codex | Documentation and notebooks against the API |
| [`codex-audit-2025-12-26.md`](codex-audit-2025-12-26.md) | 2025-12-26 | Codex | Comprehensive audit |
| [`codex-audit-2025-12-23.md`](codex-audit-2025-12-23.md), [`codex-audit-2025-12-23-critique.md`](codex-audit-2025-12-23-critique.md) | 2025-12-23 | Codex | First audit and its critique |
| [`codex-audit.md`](codex-audit.md) | 2025-12-23 | Codex | The first audit's working copy |

**A note on two file names.** Until 2026-12-21 the Gemini README audit of 2026-01-09 sat at the repository
root as `gemini-audit-report.md`. It is now `gemini-readme-audit-2026-01-09.md`. Two frozen records cite it
by its old name: `readme_audit_2026-01-09.md` (its table of prior findings) and `claude-audit-2026-04-29.md`
(the README section). In both, `gemini-audit-report.md` means the README audit, not this folder's
methodology audit of 2026-01-05.

This file previously named a Gemini audit of 2026-01-08 as current. That file was never in the repository,
and its verdict ("Release Candidate Ready") is superseded by the 2026-12-08 audits.

## How to audit

1. Run the test suite: `pytest tests/ --ignore=tests/benchmarks/`.
2. Run the docstring examples: `pytest --doctest-modules src/temporalcv`.
3. Check the golden references: `pytest tests/test_golden_reference.py -v`.
4. Read [`docs/validation_evidence.md`](../validation_evidence.md), including its Known caveats section.
5. Look for `[T3]` tags: they mark heuristic components that no paper validates.
6. Check a method against the acceptance lines of [`14_roadmap.md`](2026-12-08/14_roadmap.md) §2 and the
   evidence scripts beside it.

## Reporting issues

1. Check the roadmap and the open issues first: many known defects are already tracked.
2. Open a GitHub issue with the prefix `[Audit]`.
3. Report a security problem through the process in `SECURITY.md`.
