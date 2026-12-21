# temporalcv plans

**Released:** 2.4.0 (2026-12-17, on PyPI). **Under way:** the program to 3.0.0.

Live work is tracked in GitHub issues, grouped by milestone. This folder keeps the plans that explain it.

## Lifecycle

A plan starts in `active/`. When its work has shipped it moves to `implemented/`; when it is superseded or
set aside it moves to `archive/`, with a note at its top saying why. `reference/` holds design notes that are
not plans. Nothing else lives at the top of this folder.

## Active

| Plan | What it does |
|---|---|
| [`active/2026-12-21_program_to_3.0.0.md`](active/2026-12-21_program_to_3.0.0.md) | Carries out the merged roadmap of the 2026-12-08 audits ([14](../audits/2026-12-08/14_roadmap.md)) through releases 2.4.1, 2.5.0, 2.6.0 and 3.0.0, and settles the ties to other repositories |

## Implemented

| Plan | Shipped |
|---|---|
| [`implemented/v2_roadmap.md`](implemented/v2_roadmap.md) | The v2.0 modernisation, released as 2.0.0. Its one open item, #17 (the overlap with eval-toolkit's purged splitter), was settled by a boundary note in #43 |
| [`implemented/gap-to-extra-gap-test-fix-plan.md`](implemented/gap-to-extra-gap-test-fix-plan.md) | The tests that followed the `gap` → `extra_gap` rename (2026-01) |
| [`implemented/phase4-uncertainty-ensemble.md`](implemented/phase4-uncertainty-ensemble.md) | Phase 4, uncertainty and ensembles (2025-12) |
| [`implemented/phase1_gates.md`](implemented/phase1_gates.md) | Phase 1, the gates and statistical tests (2025-12-04) |

## Archive

| Plan | Why it was set aside |
|---|---|
| [`archive/remediation_2026-04-29.md`](archive/remediation_2026-04-29.md) | Superseded by the 2026-12-08 audits; its 13 live tasks moved into their roadmap |
| [`archive/temporal-validation-ecosystem-plan.md`](archive/temporal-validation-ecosystem-plan.md) | Its Julia work is deferred (14 §8) |
| [`archive/TEMPORALCV_PYPI_FIX.md`](archive/TEMPORALCV_PYPI_FIX.md) | The PyPI repair of 2026-06, resolved |
| [`archive/original_plan.md`](archive/original_plan.md) | The founding research, split into the reference notes |

## Reference

| Note | Content |
|---|---|
| [`reference/ecosystem_gaps.md`](reference/ecosystem_gaps.md) | The gaps in other packages that temporalcv set out to fill (2026-01; the 2026-12-08 audit's file 11 revises it) |
| [`reference/api_design.md`](reference/api_design.md) | Early API sketches |
| [`reference/implementation_roadmap.md`](reference/implementation_roadmap.md) | The original phase timeline |
| [`reference/benchmark_strategy.md`](reference/benchmark_strategy.md) | Datasets for validation |
| [`reference/julia_strategy.md`](reference/julia_strategy.md) | The Julia port, deferred |

The founding claims of the reference notes are not current. In particular, the shuffled-target gate does
not detect leakage: a HALT means the model beats a shuffled target, which legitimate signal also does, and
calls for investigation (14 §1 row 10).
