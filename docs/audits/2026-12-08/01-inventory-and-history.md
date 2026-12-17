# Inventory and history

The starting tree at `930c86a127f0ca635df21cd113ac02ed38177f4f` contains **364 tracked paths**. The September upstream tree at `55b87d90622b5ca8b5c639fe2c27c1ddb12ba477` contains the same paths. Four files differ across the two trees. CI changes its type-check target, two CV casts acquire type comments, and the lag-selection implementation and tests change. The local branch advanced to the upstream commit during the audit. Release and test results identify the tree that produced them. [Starting tree](https://github.com/brandon-behring/temporalcv/tree/930c86a127f0ca635df21cd113ac02ed38177f4f) · [Exact four-file diff](https://github.com/brandon-behring/temporalcv/compare/930c86a...55b87d9)

## Coverage of the material

| Material | Files | How it was examined |
|---|---:|---|
| Core and optional library | 66 | Python syntax and API inventory, full test suites, numerical counterexamples and targeted design review. Wheel-to-source comparison includes the typing marker. [Engineering](02-code-and-release-quality.md) · [Statistical validity](03-statistical-validity.md) |
| Tests, fixtures and reference generator | 95 | Collected and ran the suite, traced skip reasons, compared reference inputs and regenerated R numerical evidence. [Test evidence](04-tests-and-benchmarks.md) |
| Benchmark runners, logs, reports and checkpoints | 48 | Inventoried the seven run directories, reconciled published numbers, repeated the full M4 workflow, and compared the saved origins with competition train/test data. [Benchmarks](04-tests-and-benchmarks.md) |
| Documentation, historical plans, audits, model cards, assets and build inputs | 91 | Reviewed active guidance as user workflows. Checked examples, links, Sphinx behavior and historical claims against implementation and release history. [Documentation](05-documentation-and-examples.md) |
| Gallery and notebooks | 38 | Ran the 21 Python examples and 15 notebooks, reviewed entry points and outputs, inspected both collection indexes. [Executable material](05-documentation-and-examples.md) |
| GitHub workflows and contributor templates | 10 | Inspected jobs, release permissions, issue routing, tooling and live Actions status. [Release quality](02-code-and-release-quality.md) |
| Root documents and configuration | 16 | Compared public descriptions, packaging, citation, specification, release/support metadata, ignore rules and project configuration. [Release quality](02-code-and-release-quality.md) · [Documentation](05-documentation-and-examples.md) |
| **Total** | **364** | Complete path ledger below. Review depth varies by risk. Historical prose and generated artifacts were examined as evidence. |

The code review gives the greatest weight to results that could change a model choice, uncertainty interval, or interpretation of leakage. Passing an import test, building a page and independently reproducing an equation answer different questions. The accompanying reports identify which check supports each finding. The audit includes strengths, unresolved questions and directly reproduced errors.

## What changed since earlier reviews

| Earlier concern | Status on December 8, 2026 | Evidence or follow-up |
|---|---|---|
| January audit listed as the canonical review | The existing index points above the repository to an underscored filename. The tracked root report uses hyphens and covers README presentation. April's much broader report says it supersedes earlier work but is absent from that status table. | Keep dated reports as history and make the audit index point to a real, current entry. [Old index](../README.md) · [Root report](../../../gemini-audit-report.md) · [April reassessment](../claude-audit-2026-04-29.md) |
| Incorrect README call, hardcoded coverage badge, missing gap parameter, missing docs build checks | Fixed or materially improved. The current quick example uses the gate-list signature, the badge is dynamic, the splitter implements horizon-derived separation, and CI builds with Sphinx warnings treated as errors. The remaining quickstart problems concern runnable inputs and interpretation. | Keep the existing implementation and exercise the actual README workflow. [README](../../../README.md) · [Documentation tests and proposed text](05-documentation-and-examples.md) |
| Signal gate originally described as definitive leakage detection | Partially resolved. The September example docstring correctly explains that a HALT requests investigation. This interpretation still competes with claims in tutorials, the hub relationship document and earlier plans. A valid lag and a copied target both trigger the gate. | Reuse the paired examples and one dated origin diagram. [Changed example](../../../examples/01_leakage_detection.py) · [Independent comparison](07-literature-and-public-tools.md) |
| Incorrect DM call keywords and weak golden references | The current comparison runner calls the public test with the right keywords. Genuine numerical agreement is supported for one-step DM on identical errors. The archived R CSV, the hypothesis tests it supports and the self-normalized option each require separate treatment. | Retire the keyword bug. Repair the fixtures and calibrate the optional inference path. [Runner](../../../src/temporalcv/compare/runner.py#L270) · [Numerical evidence](04-tests-and-benchmarks.md) |
| Benchmark loader silently truncates series | The loader now records truncation and a flag for the official split. The published benchmark still aggregates a panel where most series end before the official origin. | Carry loader metadata through the result file, report and README. [M4 reconciliation](04-tests-and-benchmarks.md) |
| Unstable public API and mutable result objects | v2 introduced a top-level export snapshot, protocol conformance tests, frozen result objects and version tests. Real downstream tests passed on the audited wheel. A strict-JSON edge and stateful estimator fallback remain. | Preserve the downstream fixture contract while correcting numerics. [ADR 0002](../../adr/0002-public-contract-and-layout.md) · [Engineering](02-code-and-release-quality.md) · [Local consumers](06-local-ecosystem.md) |
| Unclear package identity, stale citation version, missing release | GitHub tags, PyPI, project metadata and citation all identify version 2.3.0. `src/` at the initial checkout matches the release. The newly merged upstream lag/CI fix has yet to reach PyPI. | Use tagged release results and installed-wheel checks in release notes. [Release](https://github.com/brandon-behring/temporalcv/releases/tag/v2.3.0) · [PyPI](https://pypi.org/project/temporalcv/2.3.0/) |
| Pre-release plans presented as current | The planning index says v0.4 is complete and v1.0-rc1 is next. It lists the Julia port as deferred. The Julia counterpart exists and a downstream Python project actually imports the v2 library. The April remediation checklist still proposes obsolete release numbers. | Add dates/status to historical plans and use the current issue tracker for live work. [Planning index](../../plans/INDEX.md) · [v2 roadmap](../../plans/v2_roadmap.md) · [Local ecosystem](06-local-ecosystem.md) |

### Public work already in progress

The last main commit was September 22, but issue activity continued in November and December. The open substantive issues on the audit date were [nonfinite lag criteria #52](https://github.com/brandon-behring/temporalcv/issues/52), [adaptive interval units #55](https://github.com/brandon-behring/temporalcv/issues/55), [a proposed HAR estimator #56](https://github.com/brandon-behring/temporalcv/issues/56), [two-sided cross-fitting #57](https://github.com/brandon-behring/temporalcv/issues/57), [regularization-bias wording #58](https://github.com/brandon-behring/temporalcv/issues/58), and [integer bandwidths at perfect cubes #59](https://github.com/brandon-behring/temporalcv/issues/59).

PR 60 proposes the cube-root correction and was open with CI marked `action_required`. There were also six open dependency/action PRs (#1–6). Several proposed action versions already appear in the audited workflows. Check the actual diff before treating those PRs as pending upgrades. [PR 60](https://github.com/brandon-behring/temporalcv/pull/60) · [December CI run](https://github.com/brandon-behring/temporalcv/actions/runs/47361017505) · [CI workflow](../../../.github/workflows/ci.yml)

### Material outside the tracked tree

One workstation setting is actually tracked. The filesystem tool configuration contains an absolute home-directory path, although the ignore file lists the configuration as local. A fresh clone on another machine inherits that path. Provide a portable example or a documented local setup if contributors need the tool. [Configuration](../../../.mcp.json) · [Ignore rule](../../../.gitignore#L74)

The working copy also contained older 1.0.0 release artifacts, previous coverage and Sphinx outputs, downloaded dataset files, an additional ignored April audit, local environment directories, and private development notes. The ignored technical-debt list predates the v2 work and still describes nested CV as missing. The current implementation and tests supersede that entry. Fresh isolated outputs were used for verification. Relevant independent local projects and papers are covered in the [local ecosystem report](06-local-ecosystem.md).

## Complete path ledger

Paths are grouped by their directory at the two pinned revisions. A directory heading contains the entry count. The linked files let a contributor verify the inventory or trace a finding without access to the audit machine. Reproduce the list with `git ls-tree -r --name-only 930c86a`. The audit folder itself postdates that tree.

**Repository root** (16)

[.gitignore](../../../.gitignore) · [.mcp.json](../../../.mcp.json) · [.pre-commit-config.yaml](../../../.pre-commit-config.yaml) · [.readthedocs.yaml](../../../.readthedocs.yaml) · [CHANGELOG.md](../../../CHANGELOG.md) · [CITATION.cff](../../../CITATION.cff) · [CODE_OF_CONDUCT.md](../../../CODE_OF_CONDUCT.md) · [CONTRIBUTING.md](../../../CONTRIBUTING.md) · [LICENSE](../../../LICENSE) · [README.md](../../../README.md) · [SECURITY.md](../../../SECURITY.md) · [SPECIFICATION.md](../../../SPECIFICATION.md) · [STYLE.md](../../../STYLE.md) · [gemini-audit-report.md](../../../gemini-audit-report.md) · [pyproject.toml](../../../pyproject.toml) · [requirements.lock](../../../requirements.lock)

**.github** (2)

[PULL_REQUEST_TEMPLATE.md](../../../.github/PULL_REQUEST_TEMPLATE.md) · [dependabot.yml](../../../.github/dependabot.yml)

**.github/ISSUE_TEMPLATE** (4)

[bug-report.md](../../../.github/ISSUE_TEMPLATE/bug-report.md) · [config.yml](../../../.github/ISSUE_TEMPLATE/config.yml) · [documentation.md](../../../.github/ISSUE_TEMPLATE/documentation.md) · [feature-request.md](../../../.github/ISSUE_TEMPLATE/feature-request.md)

**.github/workflows** (4)

[ci.yml](../../../.github/workflows/ci.yml) · [docs.yml](../../../.github/workflows/docs.yml) · [nightly-tests.yml](../../../.github/workflows/nightly-tests.yml) · [publish.yml](../../../.github/workflows/publish.yml)

**benchmarks/results** (1)

[.gitkeep](../../../benchmarks/results/.gitkeep)

**benchmarks/results/run_00b8ab66** (3)

[benchmark.log](../../../benchmarks/results/run_00b8ab66/benchmark.log) · [results.json](../../../benchmarks/results/run_00b8ab66/results.json) · [results.md](../../../benchmarks/results/run_00b8ab66/results.md)

**benchmarks/results/run_00b8ab66/checkpoints** (6)

[m4_daily.json](../../../benchmarks/results/run_00b8ab66/checkpoints/m4_daily.json) · [m4_hourly.json](../../../benchmarks/results/run_00b8ab66/checkpoints/m4_hourly.json) · [m4_monthly.json](../../../benchmarks/results/run_00b8ab66/checkpoints/m4_monthly.json) · [m4_quarterly.json](../../../benchmarks/results/run_00b8ab66/checkpoints/m4_quarterly.json) · [m4_weekly.json](../../../benchmarks/results/run_00b8ab66/checkpoints/m4_weekly.json) · [m4_yearly.json](../../../benchmarks/results/run_00b8ab66/checkpoints/m4_yearly.json)

**benchmarks/results/run_2bb9b2de** (3)

[benchmark.log](../../../benchmarks/results/run_2bb9b2de/benchmark.log) · [results.json](../../../benchmarks/results/run_2bb9b2de/results.json) · [results.md](../../../benchmarks/results/run_2bb9b2de/results.md)

**benchmarks/results/run_2bb9b2de/checkpoints** (6)

[m4_daily.json](../../../benchmarks/results/run_2bb9b2de/checkpoints/m4_daily.json) · [m4_hourly.json](../../../benchmarks/results/run_2bb9b2de/checkpoints/m4_hourly.json) · [m4_monthly.json](../../../benchmarks/results/run_2bb9b2de/checkpoints/m4_monthly.json) · [m4_quarterly.json](../../../benchmarks/results/run_2bb9b2de/checkpoints/m4_quarterly.json) · [m4_weekly.json](../../../benchmarks/results/run_2bb9b2de/checkpoints/m4_weekly.json) · [m4_yearly.json](../../../benchmarks/results/run_2bb9b2de/checkpoints/m4_yearly.json)

**benchmarks/results/run_54a88f20** (1)

[benchmark.log](../../../benchmarks/results/run_54a88f20/benchmark.log)

**benchmarks/results/run_68201652** (3)

[benchmark.log](../../../benchmarks/results/run_68201652/benchmark.log) · [results.json](../../../benchmarks/results/run_68201652/results.json) · [results.md](../../../benchmarks/results/run_68201652/results.md)

**benchmarks/results/run_68201652/checkpoints** (1)

[m4_monthly.json](../../../benchmarks/results/run_68201652/checkpoints/m4_monthly.json)

**benchmarks/results/run_83bd2932** (3)

[benchmark.log](../../../benchmarks/results/run_83bd2932/benchmark.log) · [results.json](../../../benchmarks/results/run_83bd2932/results.json) · [results.md](../../../benchmarks/results/run_83bd2932/results.md)

**benchmarks/results/run_83bd2932/checkpoints** (6)

[m4_daily.json](../../../benchmarks/results/run_83bd2932/checkpoints/m4_daily.json) · [m4_hourly.json](../../../benchmarks/results/run_83bd2932/checkpoints/m4_hourly.json) · [m4_monthly.json](../../../benchmarks/results/run_83bd2932/checkpoints/m4_monthly.json) · [m4_quarterly.json](../../../benchmarks/results/run_83bd2932/checkpoints/m4_quarterly.json) · [m4_weekly.json](../../../benchmarks/results/run_83bd2932/checkpoints/m4_weekly.json) · [m4_yearly.json](../../../benchmarks/results/run_83bd2932/checkpoints/m4_yearly.json)

**benchmarks/results/run_c700bfd9** (3)

[benchmark.log](../../../benchmarks/results/run_c700bfd9/benchmark.log) · [results.json](../../../benchmarks/results/run_c700bfd9/results.json) · [results.md](../../../benchmarks/results/run_c700bfd9/results.md)

**benchmarks/results/run_c700bfd9/checkpoints** (6)

[m4_daily.json](../../../benchmarks/results/run_c700bfd9/checkpoints/m4_daily.json) · [m4_hourly.json](../../../benchmarks/results/run_c700bfd9/checkpoints/m4_hourly.json) · [m4_monthly.json](../../../benchmarks/results/run_c700bfd9/checkpoints/m4_monthly.json) · [m4_quarterly.json](../../../benchmarks/results/run_c700bfd9/checkpoints/m4_quarterly.json) · [m4_weekly.json](../../../benchmarks/results/run_c700bfd9/checkpoints/m4_weekly.json) · [m4_yearly.json](../../../benchmarks/results/run_c700bfd9/checkpoints/m4_yearly.json)

**benchmarks/results/run_fd40e170** (3)

[benchmark.log](../../../benchmarks/results/run_fd40e170/benchmark.log) · [results.json](../../../benchmarks/results/run_fd40e170/results.json) · [results.md](../../../benchmarks/results/run_fd40e170/results.md)

**benchmarks/results/run_fd40e170/checkpoints** (1)

[m4_monthly.json](../../../benchmarks/results/run_fd40e170/checkpoints/m4_monthly.json)

**benchmarks/scripts** (2)

[benchmark_comparison.py](../../../benchmarks/scripts/benchmark_comparison.py) · [run_benchmark.py](../../../benchmarks/scripts/run_benchmark.py)

**docs** (12)

[ASSESSMENT_CHECKLIST.md](../../../docs/ASSESSMENT_CHECKLIST.md) · [HUB_RELATIONSHIP.md](../../../docs/HUB_RELATIONSHIP.md) · [Makefile](../../../docs/Makefile) · [benchmarks.md](../../../docs/benchmarks.md) · [conf.py](../../../docs/conf.py) · [glossary.rst](../../../docs/glossary.rst) · [index.rst](../../../docs/index.rst) · [quickstart.md](../../../docs/quickstart.md) · [requirements.txt](../../../docs/requirements.txt) · [testing_strategy.md](../../../docs/testing_strategy.md) · [troubleshooting.md](../../../docs/troubleshooting.md) · [validation_evidence.md](../../../docs/validation_evidence.md)

**docs/_static** (1)

[.gitkeep](../../../docs/_static/.gitkeep)

**docs/adr** (2)

[0001-v2-seams-and-layout.md](../../../docs/adr/0001-v2-seams-and-layout.md) · [0002-public-contract-and-layout.md](../../../docs/adr/0002-public-contract-and-layout.md)

**docs/api** (21)

[bagging.md](../../../docs/api/bagging.md) · [benchmarks.md](../../../docs/api/benchmarks.md) · [changepoint.md](../../../docs/api/changepoint.md) · [compare.md](../../../docs/api/compare.md) · [conformal.md](../../../docs/api/conformal.md) · [cv.md](../../../docs/api/cv.md) · [cv_financial.md](../../../docs/api/cv_financial.md) · [diagnostics.md](../../../docs/api/diagnostics.md) · [gates.md](../../../docs/api/gates.md) · [guardrails.md](../../../docs/api/guardrails.md) · [hac.md](../../../docs/api/hac.md) · [inference.md](../../../docs/api/inference.md) · [lag_selection.md](../../../docs/api/lag_selection.md) · [metrics.md](../../../docs/api/metrics.md) · [persistence.md](../../../docs/api/persistence.md) · [regimes.md](../../../docs/api/regimes.md) · [simulators.md](../../../docs/api/simulators.md) · [stationarity.md](../../../docs/api/stationarity.md) · [statistical_tests.md](../../../docs/api/statistical_tests.md) · [validators.md](../../../docs/api/validators.md) · [viz.md](../../../docs/api/viz.md)

**docs/audits** (11)

[README.md](../../../docs/audits/README.md) · [claude-audit-2026-04-29.md](../../../docs/audits/claude-audit-2026-04-29.md) · [codex-audit-2025-12-23-critique.md](../../../docs/audits/codex-audit-2025-12-23-critique.md) · [codex-audit-2025-12-23.md](../../../docs/audits/codex-audit-2025-12-23.md) · [codex-audit-2025-12-26.md](../../../docs/audits/codex-audit-2025-12-26.md) · [codex-audit-2026-01-05.md](../../../docs/audits/codex-audit-2026-01-05.md) · [codex-audit-claude-sonnet-2026-01-05.md](../../../docs/audits/codex-audit-claude-sonnet-2026-01-05.md) · [codex-audit.md](../../../docs/audits/codex-audit.md) · [gemini-audit-report.md](../../../docs/audits/gemini-audit-report.md) · [gemini-critique-declarative-dancing-quiche.md](../../../docs/audits/gemini-critique-declarative-dancing-quiche.md) · [readme_audit_2026-01-09.md](../../../docs/audits/readme_audit_2026-01-09.md)

**docs/benchmarks** (2)

[methodology.md](../../../docs/benchmarks/methodology.md) · [reproduce.md](../../../docs/benchmarks/reproduce.md)

**docs/guide** (3)

[algorithm_decision_tree.md](../../../docs/guide/algorithm_decision_tree.md) · [common_pitfalls.md](../../../docs/guide/common_pitfalls.md) · [why_time_series_is_different.md](../../../docs/guide/why_time_series_is_different.md)

**docs/images** (1)

[logo.svg](../../../docs/images/logo.svg)

**docs/knowledge** (4)

[assumptions.md](../../../docs/knowledge/assumptions.md) · [leakage_audit_trail.md](../../../docs/knowledge/leakage_audit_trail.md) · [mathematical_foundations.md](../../../docs/knowledge/mathematical_foundations.md) · [notation.md](../../../docs/knowledge/notation.md)

**docs/knowledge/episodes** (3)

[episode_01_lag_leakage.md](../../../docs/knowledge/episodes/episode_01_lag_leakage.md) · [episode_02_boundary_violations.md](../../../docs/knowledge/episodes/episode_02_boundary_violations.md) · [episode_03_suspicious_improvement.md](../../../docs/knowledge/episodes/episode_03_suspicious_improvement.md)

**docs/model_cards** (4)

[README.md](../../../docs/model_cards/README.md) · [TEMPLATE.md](../../../docs/model_cards/TEMPLATE.md) · [gate_signal_verification.md](../../../docs/model_cards/gate_signal_verification.md) · [walk_forward_cv.md](../../../docs/model_cards/walk_forward_cv.md)

**docs/plans** (4)

[INDEX.md](../../../docs/plans/INDEX.md) · [gap-to-extra-gap-test-fix-plan.md](../../../docs/plans/gap-to-extra-gap-test-fix-plan.md) · [temporal-validation-ecosystem-plan.md](../../../docs/plans/temporal-validation-ecosystem-plan.md) · [v2_roadmap.md](../../../docs/plans/v2_roadmap.md)

**docs/plans/active** (2)

[phase1_gates.md](../../../docs/plans/active/phase1_gates.md) · [remediation_2026-04-29.md](../../../docs/plans/active/remediation_2026-04-29.md)

**docs/plans/archive** (2)

[TEMPORALCV_PYPI_FIX.md](../../../docs/plans/archive/TEMPORALCV_PYPI_FIX.md) · [original_plan.md](../../../docs/plans/archive/original_plan.md)

**docs/plans/implemented** (1)

[phase4-uncertainty-ensemble.md](../../../docs/plans/implemented/phase4-uncertainty-ensemble.md)

**docs/plans/reference** (5)

[api_design.md](../../../docs/plans/reference/api_design.md) · [benchmark_strategy.md](../../../docs/plans/reference/benchmark_strategy.md) · [ecosystem_gaps.md](../../../docs/plans/reference/ecosystem_gaps.md) · [implementation_roadmap.md](../../../docs/plans/reference/implementation_roadmap.md) · [julia_strategy.md](../../../docs/plans/reference/julia_strategy.md)

**docs/tutorials** (13)

[diagnostic_flowchart.md](../../../docs/tutorials/diagnostic_flowchart.md) · [examples_index.md](../../../docs/tutorials/examples_index.md) · [failure_cases.md](../../../docs/tutorials/failure_cases.md) · [feature_engineering_safety.md](../../../docs/tutorials/feature_engineering_safety.md) · [guardrails.md](../../../docs/tutorials/guardrails.md) · [high_persistence.md](../../../docs/tutorials/high_persistence.md) · [index.md](../../../docs/tutorials/index.md) · [lag_selection.md](../../../docs/tutorials/lag_selection.md) · [leakage_detection.md](../../../docs/tutorials/leakage_detection.md) · [metric_selection.md](../../../docs/tutorials/metric_selection.md) · [multi_horizon.md](../../../docs/tutorials/multi_horizon.md) · [uncertainty.md](../../../docs/tutorials/uncertainty.md) · [walk_forward_cv.md](../../../docs/tutorials/walk_forward_cv.md)

**examples** (22)

[00_quickstart.py](../../../examples/00_quickstart.py) · [01_leakage_detection.py](../../../examples/01_leakage_detection.py) · [02_walk_forward_cv.py](../../../examples/02_walk_forward_cv.py) · [03_statistical_tests.py](../../../examples/03_statistical_tests.py) · [04_high_persistence.py](../../../examples/04_high_persistence.py) · [05_conformal_prediction.py](../../../examples/05_conformal_prediction.py) · [06_financial_cv.py](../../../examples/06_financial_cv.py) · [07_nested_cv_tuning.py](../../../examples/07_nested_cv_tuning.py) · [08_regime_stratified.py](../../../examples/08_regime_stratified.py) · [09_multi_horizon.py](../../../examples/09_multi_horizon.py) · [10_end_to_end_pipeline.py](../../../examples/10_end_to_end_pipeline.py) · [11_web_traffic.py](../../../examples/11_web_traffic.py) · [12_iot_sensor.py](../../../examples/12_iot_sensor.py) · [13_macro_gdp.py](../../../examples/13_macro_gdp.py) · [14_energy_load.py](../../../examples/14_energy_load.py) · [15_crypto_volatility.py](../../../examples/15_crypto_volatility.py) · [16_failure_rolling_stats.py](../../../examples/16_failure_rolling_stats.py) · [17_failure_threshold_leak.py](../../../examples/17_failure_threshold_leak.py) · [18_failure_nested_dm.py](../../../examples/18_failure_nested_dm.py) · [19_failure_missing_gap.py](../../../examples/19_failure_missing_gap.py) · [20_failure_kfold.py](../../../examples/20_failure_kfold.py) · [README.rst](../../../examples/README.rst)

**notebooks** (16)

[00_time_series_fundamentals.ipynb](../../../notebooks/00_time_series_fundamentals.ipynb) · [00b_real_world_motivation.ipynb](../../../notebooks/00b_real_world_motivation.ipynb) · [01_why_temporal_cv.ipynb](../../../notebooks/01_why_temporal_cv.ipynb) · [02_gap_enforcement.ipynb](../../../notebooks/02_gap_enforcement.ipynb) · [03_persistence_baseline.ipynb](../../../notebooks/03_persistence_baseline.ipynb) · [04_autocorrelation_matters.ipynb](../../../notebooks/04_autocorrelation_matters.ipynb) · [05_shuffled_target_gate.ipynb](../../../notebooks/05_shuffled_target_gate.ipynb) · [06_feature_engineering_pitfalls.ipynb](../../../notebooks/06_feature_engineering_pitfalls.ipynb) · [07_threshold_leakage.ipynb](../../../notebooks/07_threshold_leakage.ipynb) · [08_validation_workflow.ipynb](../../../notebooks/08_validation_workflow.ipynb) · [09_statistical_tests_dm_pt.ipynb](../../../notebooks/09_statistical_tests_dm_pt.ipynb) · [10_high_persistence_metrics.ipynb](../../../notebooks/10_high_persistence_metrics.ipynb) · [11_conformal_prediction.ipynb](../../../notebooks/11_conformal_prediction.ipynb) · [12_regime_stratified_evaluation.ipynb](../../../notebooks/12_regime_stratified_evaluation.ipynb) · [README.md](../../../notebooks/README.md) · [demo.ipynb](../../../notebooks/demo.ipynb)

**src/temporalcv** (20)

[__init__.py](../../../src/temporalcv/__init__.py) · [_serialization.py](../../../src/temporalcv/_serialization.py) · [_typing.py](../../../src/temporalcv/_typing.py) · [changepoint.py](../../../src/temporalcv/changepoint.py) · [conformal.py](../../../src/temporalcv/conformal.py) · [conformance.py](../../../src/temporalcv/conformance.py) · [cv.py](../../../src/temporalcv/cv.py) · [cv_financial.py](../../../src/temporalcv/cv_financial.py) · [gates.py](../../../src/temporalcv/gates.py) · [guardrails.py](../../../src/temporalcv/guardrails.py) · [hac.py](../../../src/temporalcv/hac.py) · [lag_selection.py](../../../src/temporalcv/lag_selection.py) · [persistence.py](../../../src/temporalcv/persistence.py) · [protocols.py](../../../src/temporalcv/protocols.py) · [py.typed](../../../src/temporalcv/py.typed) · [regimes.py](../../../src/temporalcv/regimes.py) · [simulators.py](../../../src/temporalcv/simulators.py) · [stationarity.py](../../../src/temporalcv/stationarity.py) · [statistical_tests.py](../../../src/temporalcv/statistical_tests.py) · [tags.py](../../../src/temporalcv/tags.py)

**src/temporalcv/bagging** (2)

[__init__.py](../../../src/temporalcv/bagging/__init__.py) · [base.py](../../../src/temporalcv/bagging/base.py)

**src/temporalcv/bagging/strategies** (5)

[__init__.py](../../../src/temporalcv/bagging/strategies/__init__.py) · [block_bootstrap.py](../../../src/temporalcv/bagging/strategies/block_bootstrap.py) · [feature_bagging.py](../../../src/temporalcv/bagging/strategies/feature_bagging.py) · [residual_bootstrap.py](../../../src/temporalcv/bagging/strategies/residual_bootstrap.py) · [stationary_bootstrap.py](../../../src/temporalcv/bagging/strategies/stationary_bootstrap.py)

**src/temporalcv/benchmarks** (6)

[__init__.py](../../../src/temporalcv/benchmarks/__init__.py) · [base.py](../../../src/temporalcv/benchmarks/base.py) · [fred.py](../../../src/temporalcv/benchmarks/fred.py) · [gluonts.py](../../../src/temporalcv/benchmarks/gluonts.py) · [m5.py](../../../src/temporalcv/benchmarks/m5.py) · [monash.py](../../../src/temporalcv/benchmarks/monash.py)

**src/temporalcv/compare** (5)

[__init__.py](../../../src/temporalcv/compare/__init__.py) · [base.py](../../../src/temporalcv/compare/base.py) · [docs.py](../../../src/temporalcv/compare/docs.py) · [results.py](../../../src/temporalcv/compare/results.py) · [runner.py](../../../src/temporalcv/compare/runner.py)

**src/temporalcv/compare/adapters** (3)

[__init__.py](../../../src/temporalcv/compare/adapters/__init__.py) · [multi_series.py](../../../src/temporalcv/compare/adapters/multi_series.py) · [statsforecast_adapter.py](../../../src/temporalcv/compare/adapters/statsforecast_adapter.py)

**src/temporalcv/diagnostics** (3)

[__init__.py](../../../src/temporalcv/diagnostics/__init__.py) · [influence.py](../../../src/temporalcv/diagnostics/influence.py) · [sensitivity.py](../../../src/temporalcv/diagnostics/sensitivity.py)

**src/temporalcv/inference** (3)

[__init__.py](../../../src/temporalcv/inference/__init__.py) · [block_bootstrap_ci.py](../../../src/temporalcv/inference/block_bootstrap_ci.py) · [wild_bootstrap.py](../../../src/temporalcv/inference/wild_bootstrap.py)

**src/temporalcv/metrics** (7)

[__init__.py](../../../src/temporalcv/metrics/__init__.py) · [asymmetric.py](../../../src/temporalcv/metrics/asymmetric.py) · [core.py](../../../src/temporalcv/metrics/core.py) · [event.py](../../../src/temporalcv/metrics/event.py) · [financial.py](../../../src/temporalcv/metrics/financial.py) · [quantile.py](../../../src/temporalcv/metrics/quantile.py) · [volatility_weighted.py](../../../src/temporalcv/metrics/volatility_weighted.py)

**src/temporalcv/validators** (3)

[__init__.py](../../../src/temporalcv/validators/__init__.py) · [numeric.py](../../../src/temporalcv/validators/numeric.py) · [theoretical.py](../../../src/temporalcv/validators/theoretical.py)

**src/temporalcv/viz** (9)

[__init__.py](../../../src/temporalcv/viz/__init__.py) · [_base.py](../../../src/temporalcv/viz/_base.py) · [_style.py](../../../src/temporalcv/viz/_style.py) · [comparison.py](../../../src/temporalcv/viz/comparison.py) · [cv.py](../../../src/temporalcv/viz/cv.py) · [gateplots.py](../../../src/temporalcv/viz/gateplots.py) · [gates.py](../../../src/temporalcv/viz/gates.py) · [intervals.py](../../../src/temporalcv/viz/intervals.py) · [tsplots.py](../../../src/temporalcv/viz/tsplots.py)

**tests** (50)

[__init__.py](../../../tests/__init__.py) · [conftest.py](../../../tests/conftest.py) · [test_arraylike_contract.py](../../../tests/test_arraylike_contract.py) · [test_bagging.py](../../../tests/test_bagging.py) · [test_benchmarks.py](../../../tests/test_benchmarks.py) · [test_block_bootstrap_ci.py](../../../tests/test_block_bootstrap_ci.py) · [test_changepoint.py](../../../tests/test_changepoint.py) · [test_compare.py](../../../tests/test_compare.py) · [test_conformal.py](../../../tests/test_conformal.py) · [test_conformance_all.py](../../../tests/test_conformance_all.py) · [test_cross_fit.py](../../../tests/test_cross_fit.py) · [test_cv.py](../../../tests/test_cv.py) · [test_cv_financial.py](../../../tests/test_cv_financial.py) · [test_cv_result_objects.py](../../../tests/test_cv_result_objects.py) · [test_cv_splitters_ported.py](../../../tests/test_cv_splitters_ported.py) · [test_edge_cases.py](../../../tests/test_edge_cases.py) · [test_gates.py](../../../tests/test_gates.py) · [test_gates_residual.py](../../../tests/test_gates_residual.py) · [test_gates_theoretical.py](../../../tests/test_gates_theoretical.py) · [test_golden_reference.py](../../../tests/test_golden_reference.py) · [test_guardrails.py](../../../tests/test_guardrails.py) · [test_hac.py](../../../tests/test_hac.py) · [test_influence.py](../../../tests/test_influence.py) · [test_integration.py](../../../tests/test_integration.py) · [test_lag_selection.py](../../../tests/test_lag_selection.py) · [test_metrics_asymmetric.py](../../../tests/test_metrics_asymmetric.py) · [test_metrics_core.py](../../../tests/test_metrics_core.py) · [test_metrics_event.py](../../../tests/test_metrics_event.py) · [test_metrics_financial.py](../../../tests/test_metrics_financial.py) · [test_metrics_quantile.py](../../../tests/test_metrics_quantile.py) · [test_metrics_volatility.py](../../../tests/test_metrics_volatility.py) · [test_numeric_validators.py](../../../tests/test_numeric_validators.py) · [test_persistence.py](../../../tests/test_persistence.py) · [test_pilot_crossfitter_seam.py](../../../tests/test_pilot_crossfitter_seam.py) · [test_public_api.py](../../../tests/test_public_api.py) · [test_purged_base_class_parity.py](../../../tests/test_purged_base_class_parity.py) · [test_regimes.py](../../../tests/test_regimes.py) · [test_residual_bootstrap.py](../../../tests/test_residual_bootstrap.py) · [test_result_eq_hash_safety.py](../../../tests/test_result_eq_hash_safety.py) · [test_result_objects.py](../../../tests/test_result_objects.py) · [test_seam_vocab.py](../../../tests/test_seam_vocab.py) · [test_sensitivity.py](../../../tests/test_sensitivity.py) · [test_simulators.py](../../../tests/test_simulators.py) · [test_stationarity.py](../../../tests/test_stationarity.py) · [test_statistical_tests.py](../../../tests/test_statistical_tests.py) · [test_stratified_reports.py](../../../tests/test_stratified_reports.py) · [test_theoretical_bounds.py](../../../tests/test_theoretical_bounds.py) · [test_validators.py](../../../tests/test_validators.py) · [test_version.py](../../../tests/test_version.py) · [test_wild_bootstrap.py](../../../tests/test_wild_bootstrap.py)

**tests/adversarial** (1)

[__init__.py](../../../tests/adversarial/__init__.py)

**tests/anti_patterns** (3)

[__init__.py](../../../tests/anti_patterns/__init__.py) · [test_boundary_violations.py](../../../tests/anti_patterns/test_boundary_violations.py) · [test_lag_leakage.py](../../../tests/anti_patterns/test_lag_leakage.py)

**tests/benchmarks** (4)

[__init__.py](../../../tests/benchmarks/__init__.py) · [test_cv_benchmarks.py](../../../tests/benchmarks/test_cv_benchmarks.py) · [test_gate_benchmarks.py](../../../tests/benchmarks/test_gate_benchmarks.py) · [test_metric_benchmarks.py](../../../tests/benchmarks/test_metric_benchmarks.py)

**tests/cross_validation** (3)

[__init__.py](../../../tests/cross_validation/__init__.py) · [test_dm_vs_r_forecast.py](../../../tests/cross_validation/test_dm_vs_r_forecast.py) · [test_hac_vs_statsmodels.py](../../../tests/cross_validation/test_hac_vs_statsmodels.py)

**tests/cross_validation/r_reference** (2)

[dm_reference.csv](../../../tests/cross_validation/r_reference/dm_reference.csv) · [generate_reference.R](../../../tests/cross_validation/r_reference/generate_reference.R)

**tests/fixtures** (1)

[golden_reference.json](../../../tests/fixtures/golden_reference.json)

**tests/integration** (3)

[__init__.py](../../../tests/integration/__init__.py) · [test_e2e_benchmark.py](../../../tests/integration/test_e2e_benchmark.py) · [test_full_workflow.py](../../../tests/integration/test_full_workflow.py)

**tests/known_answer** (4)

[__init__.py](../../../tests/known_answer/__init__.py) · [test_dm_paper_values.py](../../../tests/known_answer/test_dm_paper_values.py) · [test_pt_paper_values.py](../../../tests/known_answer/test_pt_paper_values.py) · [test_sn_critical_values.py](../../../tests/known_answer/test_sn_critical_values.py)

**tests/monte_carlo** (4)

[__init__.py](../../../tests/monte_carlo/__init__.py) · [test_conformal_coverage.py](../../../tests/monte_carlo/test_conformal_coverage.py) · [test_dm_coverage.py](../../../tests/monte_carlo/test_dm_coverage.py) · [test_wild_bootstrap_coverage.py](../../../tests/monte_carlo/test_wild_bootstrap_coverage.py)

**tests/property** (7)

[__init__.py](../../../tests/property/__init__.py) · [test_crossfit_residualize_invariants.py](../../../tests/property/test_crossfit_residualize_invariants.py) · [test_cv_invariants.py](../../../tests/property/test_cv_invariants.py) · [test_financial_cv_invariants.py](../../../tests/property/test_financial_cv_invariants.py) · [test_gate_invariants.py](../../../tests/property/test_gate_invariants.py) · [test_metric_invariants.py](../../../tests/property/test_metric_invariants.py) · [test_stationarity_invariants.py](../../../tests/property/test_stationarity_invariants.py)

**tests/reproducibility** (2)

[__init__.py](../../../tests/reproducibility/__init__.py) · [test_seed_determinism.py](../../../tests/reproducibility/test_seed_determinism.py)

**tests/validation** (5)

[__init__.py](../../../tests/validation/__init__.py) · [test_residual_diagnostics.py](../../../tests/validation/test_residual_diagnostics.py) · [test_shuffled_target.py](../../../tests/validation/test_shuffled_target.py) · [test_synthetic_ar1.py](../../../tests/validation/test_synthetic_ar1.py) · [test_theoretical_bounds.py](../../../tests/validation/test_theoretical_bounds.py)

**tests/viz** (6)

[__init__.py](../../../tests/viz/__init__.py) · [test_comparison_display.py](../../../tests/viz/test_comparison_display.py) · [test_cv_display.py](../../../tests/viz/test_cv_display.py) · [test_gate_display.py](../../../tests/viz/test_gate_display.py) · [test_interval_display.py](../../../tests/viz/test_interval_display.py) · [test_style.py](../../../tests/viz/test_style.py)
