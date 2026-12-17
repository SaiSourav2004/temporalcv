# temporalcv audit · December 8, 2026

**The first maintenance release should address incorrect numerical results and the installed lag selector.** Independent checks found inputs that produce incorrect intervals, model rankings and scores even on the current upstream branch. The quickstart can be repaired independently by using dated forecast origins, a genuine persistence baseline and an explanation of why its seeded example triggers a gate. [Prioritized actions with acceptance checks](08-prioritized-actions.md) · [Tested replacement quickstart](05-documentation-and-examples.md)

## Findings that change decisions

| If you use temporalcv for… | What the audit found |
|---|---|
| **Conformal prediction** | With ten calibration scores and 95% requested coverage, the split implementation covers **10 of 11** equally likely held-out ranks, or **90.91%**. This counterexample satisfies exchangeability. Scaling the target also changes the adaptive predictor's behavior in the original units. Both points matter when presenting an interval as a guarantee. [Statistical validity, STAT-03–04](03-statistical-validity.md) |
| **Forecast comparison and inference** | Self-normalized Diebold–Mariano rejected zero times in 2,000 nominal-5% null experiments at each of two sample sizes. A wild-bootstrap interval for fold effects centered on 10 came out around −4.07 to 4.08. Default one-step HAC DM agreed with R on all five same-input cases examined. All six values in the repository's reference CSV differed from fresh R output. [Numerical probes](03-statistical-validity.md) · [R comparisons](04-tests-and-benchmarks.md) |
| **Model selection and scoring** | PyPI 2.3.0 can return lag 1 after every model fit fails under statsmodels 0.15. September main fixes that regression. Both trees select the consistently wrong forecaster as the winner when ranking by direction accuracy. Pairing a column of predictions with a flat target can make two perfect predictions produce MAE 1.0. [Engineering findings](02-code-and-release-quality.md) · [Metric example, STAT-06](03-statistical-validity.md) |
| **M4 benchmark evidence** | The full rerun (nine models, six frequency groups) reproduced **all six archived winners** on the package's split. **4,519 of the 4,773 sampled series were evaluated before the official competition origin.** For yearly series, the same persistence baseline scores MAE 704.53 at the package origins and 1,052.20 at the official origins. The benchmark report traces the sample, timing, model settings and fresh rerun. [M4 evidence](04-tests-and-benchmarks.md) |
| **Learning or teaching the package** | All 21 gallery programs and all 15 notebooks ran. The prose quickstart halts on legitimate seeded signal and compares a level forecast with a zero-level “persistence” baseline. A scan of active prose examples also identified 15 unresolved import occurrences and 29 direct signature-binding failures. [Documentation audit](05-documentation-and-examples.md) |
| **Downstream use and alternatives** | A real DML consumer passed **77/77** targeted compatibility tests. Five Python tools produced identical persistence forecasts on the same three forecast origins. The Julia counterpart enforced the same gap as Python while choosing different test dates. These examples give contributors concrete compatibility and documentation targets. [Local ecosystem](06-local-ecosystem.md) · [Public tools and recent research](07-literature-and-public-tools.md) |

## What was checked

The inventory covers **364 tracked paths**. At the starting revision `930c86a`, the full Linux Python 3.11 run had **2,717 passed, 25 skipped and 3 failed**. The failures all concerned lag selection. The working branch advanced to `55b87d9` during the audit. An isolated full run of that revision with optional dependencies installed had **2,745 passed and 5 skipped**. Two remaining skips mark missing R fixtures. The other three exercise behavior when optional packages are absent. The published June 14 version remained **2.3.0** on the audit date. [Inventory and history](01-inventory-and-history.md) · [Release verification and commands](02-code-and-release-quality.md) · [PyPI release](https://pypi.org/project/temporalcv/2.3.0/)

The public-API snapshot, temporal split properties, versioned result checks, runnable gallery and real consumer fixtures are worth preserving. The lag-selection tests caught a regression that the clean-install smoke test alone would have missed. The R regeneration, finite-rank example and official-origin comparison exercise different properties and should join those release checks. [Validation evidence](04-tests-and-benchmarks.md) · [Action sequence](08-prioritized-actions.md)

## Reports

| Report | Use it to… |
|---|---|
| [01 · Inventory and history](01-inventory-and-history.md) | Find any tracked path, reconcile earlier audits, and distinguish released work from open issues and PRs. |
| [02 · Code and release quality](02-code-and-release-quality.md) | Reproduce environment results, wrong rankings, state reuse, packaging gaps and CI findings. |
| [03 · Statistical validity](03-statistical-validity.md) | Inspect assumptions, equations, counterexamples and proposed regression tests by method. |
| [04 · Tests and benchmarks](04-tests-and-benchmarks.md) | Reproduce the independent R comparison and six-frequency M4 evaluation. |
| [05 · Documentation and examples](05-documentation-and-examples.md) | Use a runnable first example, replacement wording and specific repairs for broken reader paths. |
| [06 · Local ecosystem](06-local-ecosystem.md) | Find downstream compatibility checks, cross-language differences, research sources and original incident evidence. |
| [07 · Literature and public tools](07-literature-and-public-tools.md) | Compare current APIs on identical folds and connect recent research to concrete project decisions. |
| [08 · Prioritized actions](08-prioritized-actions.md) | Choose work by user impact, approximate effort, existing tracker activity and acceptance criteria. |
| [09 · Presentation and positioning](09-presentation-and-positioning.md) | See proposed README and docs layouts, verify how the project compares with current tools, and run a complete forecast evaluation example. |

**Evidence boundaries.** Experiments ran on Linux. Some optional loaders received code and fixture review, including a mock two-series FRED example. The audit did not run every external or licensed dataset, independently validate every statistical estimator, or conduct a systematic review of all forecasting literature. Local research was searched across project and document roots. Findings from unpublished material use shareable descriptions. Commands, versions and narrower limits accompany the relevant results.
