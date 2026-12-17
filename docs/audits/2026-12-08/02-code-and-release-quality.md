# Code and release quality

The published 2.3.0 wheel installs and interoperates with scikit-learn. With statsmodels 0.15 it also returns a plausible lag order after every candidate fit fails. Upstream fixed that incompatibility in September. The two versions still share problems with model ranking, checkpoint reuse and state isolation. These can change conclusions in a successful run.

## Release and test evidence

The audit started at `930c86a`. The working branch fast-forwarded to `55b87d9` during the review. Both sets of results below come from isolated source snapshots. PyPI's June 14 wheel and the locally built wheel have byte-identical contents for all 66 paths under `temporalcv/`, including `py.typed`. Their archive hashes differ. The published wheel SHA-256 is `96eec20402042f3afd49226b67ce4ea0fea98f1acd475729344e27f41e64a044`. [PyPI metadata and file hashes](https://pypi.org/pypi/temporalcv/2.3.0/json) · [September merge](https://github.com/brandon-behring/temporalcv/pull/54)

| Check | Inputs and observed result |
|---|---|
| Full checkout suite | Linux CPython 3.11.15, `[dev]`, all 2,745 collected tests including performance tests. **2,717 passed, 25 skipped, 3 failed**, 956 warnings, 107.74 s. Combined statement/branch coverage rounded to 87%. All 27 slow-marked and 20 Monte Carlo-marked tests were selected. |
| Skips | 10 integration cases requiring datasetsforecast or statsforecast, 12 ruptures cases, one fredapi case, and two R reference placeholders. The 31 tests under `cross_validation/` passed. Their reference strength is assessed separately. [Numerical evidence](04-tests-and-benchmarks.md) |
| Checkout compatibility | The same three lag-selection tests failed on 3.10.22 and 3.12.13 with statsmodels 0.15.0. Each targeted run passed its other 55 lag, version and public-API tests. |
| Declared older dependency versions | A separate Python 3.10.22 wheel environment resolved NumPy 1.21.6, SciPy 1.7.3, sklearn 1.0.2, statsmodels 0.13.5, Matplotlib 3.5.3 and pandas 1.5.3. Import and three walk-forward splits succeeded. Split-conformal calibration on 100 rows raised `TypeError: _quantile_dispatcher() got an unexpected keyword argument 'method'`. The declared NumPy lower bound admits this version. |
| Upstream compatibility | On CPython 3.11, all 147 tests in `test_lag_selection.py` and `test_cv.py` passed at `55b87d9`. The separate full run with `[dev,all,changepoint]` had **2,745 passed, 5 skipped**, 968 warnings, 185.34 s and 88% combined coverage. Two missing R reference cases and three checks for absent optional dependencies accounted for the skips. |
| Doctests | With `[dev,compare,changepoint]`, checkout had 199 passed, 1 skipped, 1 failed. The seeded AR(2) example returned lag 1 instead of 2. Upstream had **200 passed, 1 skipped** with the same interpreter and dependencies. |
| Lint and types | Ruff 0.15.22 passed lint and formatting on 157 source/test files. Mypy 1.20.2 passed on 65 source files with Python 3.11. With NumPy 2.5.5 on 3.12 the checkout's fixed 3.10 target could not parse a NumPy stub. Upstream passed with its CI setting `--python-version 3.12`. |
| Build and install | Isolated sdist → wheel build passed. Both archives passed `twine check`. Clean wheel dependency check passed. All **189** distinct top-level exports resolved. A three-fold sklearn `cross_val_score(Ridge(), …)` completed with temporalcv's splitter and a one-row separation each time. |
| Dependency advisory snapshot | pip-audit checked all 24 pinned third-party packages in the clean 3.11 wheel environment on December 8. It reported zero known advisories. Scope was this resolved core environment. |
| Release automation | Trusted publishing via a release-triggered build and OIDC is in place. GitHub reported successful CI and documentation builds on September main. It reported `disabled_inactivity` for Nightly Tests, with August 22 the latest listed nightly run. [Publish workflow](../../../.github/workflows/publish.yml) · [Upstream CI](https://github.com/brandon-behring/temporalcv/actions/runs/35762812452) · [Nightly workflow state](https://api.github.com/repos/brandon-behring/temporalcv/actions/workflows/nightly-tests.yml) |

The 3.11 core run used NumPy 2.4.6, SciPy 1.17.1, scikit-learn 1.9.1, statsmodels 0.15.0, pandas 3.1.2, Matplotlib 3.11.2 and pytest 9.2.0. The two supported-version smoke runs used NumPy 2.2.6 on 3.10 and 2.5.5 on 3.12. The archived repository virtualenv's interpreter link was broken, so these results use fresh environments. Tests ran on Linux. [Package requirements](../../../pyproject.toml)

## Findings that affect computed results

| ID and exposure | Reproduction and consequence | Acceptance check |
|---|---|---|
| **ENG-01 · Lag selection**. Released 2.3.0 and starting checkout | `select_lag_aic(default_rng(5).normal(size=100), 3)` returns lag 1 with all three AICs infinite. The removed `old_names` keyword raises on every fit, then the handler scores every candidate as infinity. Upstream fixes that path. A separate upstream run of `select_lag_bic(np.zeros(100), 3)` still returned lag 1 with three negative infinities. [Released implementation](https://github.com/brandon-behring/temporalcv/blob/v2.3.0/src/temporalcv/lag_selection.py#L245) · [Open issue 52](https://github.com/brandon-behring/temporalcv/issues/52) | Ship the existing compatibility fix. Exercise a nondegenerate AR(2) and an all-nonfinite series against the installed release. Require a diagnostic when no candidate is comparable. |
| **ENG-02 · Selecting the winning model**. Both revisions and wheel | With held-out values 16,17,18,19 and adapters predicting those values in forward and reverse order, `run_comparison(..., primary_metric="direction_accuracy")` declares the reverse predictor best. Its score is 0.0 and the perfect predictor's is 1.0. The ranking helper always minimizes, and the selected winner also drives DM comparisons. `compare_to_baseline` makes the same assumption. The historical M4 ranking used MAE. [Ranking](../../../src/temporalcv/compare/base.py#L113) · [Comparison runner](../../../src/temporalcv/compare/runner.py#L198) | A named direction-accuracy comparison, its ranking, reported improvement and better-model flag must favor the perfect predictor. Keep an MAE case alongside it. |
| **ENG-03 · Stale benchmark checkpoints**. Both revisions and wheel | Run a synthetic dataset with seed 0, Naive and MAE, then seed 1, SeasonalNaive(2) and RMSE in the same checkpoint directory. The second request returns the first run's Naive/MAE result, down to MAE 0.4173909555. Lookup uses the dataset name. Reusing a research run directory can silently misattribute results. [Cache lookup](../../../src/temporalcv/compare/runner.py#L374) · [Stored checkpoint](../../../src/temporalcv/compare/results.py#L281) | Reuse requires matching data/split identity, adapters and parameters, aggregation, metric, test settings and software identity. Repeat the changed-input example and an identical-input resume. |
| **ENG-04 · Model state crosses folds and shuffles**. Both revisions and wheel | A non-cloneable estimator with cumulative `fit` state satisfies the fit/predict interface. On 160 rows and 10 shuffles the gate fitted the *caller’s object* 33 times on 2,640 rows. With gap sensitivity, a predictor returning its fit count yielded MAEs 2 and 5 in either gap order. Assignment to the second position alone made a gap look worse. The fallback reuses the instance. [Gate cloning](../../../src/temporalcv/gates.py#L218) · [Gap sensitivity](../../../src/temporalcv/diagnostics/sensitivity.py#L194) · [Estimator protocol](../../../src/temporalcv/protocols.py) | Use a fresh working estimator for every independent evaluation or reject unsupported stateful estimators before fitting. Test that reversing the experiment order preserves each gap's score and leaves the caller's state intact. Exercise equivalent fallback paths in cross-fitting and nested CV. |
| **ENG-05 · Tail observations disappear from block influence**. Both revisions and wheel | Set `errors1 = [0]*10 + [100]`, `errors2 = [0]*11`, `h=3`. The observation diagnostic flags the last row. The block diagnostic returns only `(0,3),(3,6),(6,9)`, and flags no blocks. The final two rows never enter a leave-block-out deletion. Its block calculation measures change in the mean loss differential. [Block calculation](../../../src/temporalcv/diagnostics/influence.py#L201) | Display the actual statistic and account for every row in the declared block policy. Test a dominant observation inside the final partial block. |

Run the ENG-02 and ENG-03 probes from outside the source tree with the wheel installed.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from temporalcv.benchmarks import DatasetMetadata, TimeSeriesDataset, create_synthetic_dataset
from temporalcv.compare import run_benchmark_suite, run_comparison
from temporalcv.compare.adapters import NaiveAdapter, SeasonalNaiveAdapter

class Fixed:
    package_name = "fixture"

    def __init__(self, name, values):
        self.model_name = name
        self.values = values

    def fit_predict(self, train, test_size, horizon):
        return np.asarray(self.values)

    def get_params(self):
        return {}

data = TimeSeriesDataset(DatasetMetadata("up", "D", 4, 1, 20, 16), np.arange(20.0))
models = [Fixed("up", [16, 17, 18, 19]), Fixed("down", [19, 18, 17, 16])]
print(run_comparison(data, models, primary_metric="direction_accuracy",
                     include_dm_test=False).best_model)  # down

with TemporaryDirectory() as directory:
    for seed, adapter, metric in [(0, NaiveAdapter(), "mae"), (1, SeasonalNaiveAdapter(2), "rmse")]:
        result = run_benchmark_suite([create_synthetic_dataset(seed=seed)], [adapter],
                                     primary_metric=metric, checkpoint_dir=Path(directory)).results[0]
        print(seed, result.best_model, result.primary_metric)  # Naive mae both times
```

## Other public entry points checked independently

| ID | Reproducible observation on 2.3.0 | Acceptance check |
|---|---|---|
| **ENG-10 · Shared feature subsets alter an already fitted bagger** | Make `X = np.random.default_rng(55).normal(size=(100,4))`, `y = X[:,0] + 10*X[:,1]`. Use the same `FeatureBagging(.5)` object for two `TimeSeriesBagger(LinearRegression(), strategy, n_estimators=3, random_state=seed)` fits with seeds 1 and 2. After fitting the second bagger, the first bagger's predictions on X change by up to **15.1852**. The strategy stores new feature subsets and the first bagger consults that shared object at prediction time. [Strategy state](../../../src/temporalcv/bagging/strategies/feature_bagging.py#L116) · [Prediction](../../../src/temporalcv/bagging/base.py#L306) | Fitting or refitting another bagger that received the same strategy must preserve the first fitted ensemble's predictions. |
| **ENG-11 · Tied forecast probabilities give order-dependent PR-AUC** | With all four probabilities equal to .5, `temporalcv.metrics.event.compute_pr_auc` reports .875 for labels [1,1,0,0] and .291667 for [0,0,1,1]. Precision at 50% recall changes from 1 to 1/3. All four predictions share one realizable decision threshold. [Threshold calculation](../../../src/temporalcv/metrics/event.py#L535) | Group tied scores before constructing the curve. State the integration convention. Jointly permuting labels and scores must preserve all summary metrics. |
| **ENG-12 · Regime indicators report changes in a series with no break** | `create_regime_indicators(np.arange(10.), [], recent_window=2)["is_regime_change"]` gives [0,1,1,0,0,0,0,0,0,0]. Distance from the start is interpreted as distance from an observed event. In a separate direction-regime check, a missing value was labeled DOWN. [Change indicator](../../../src/temporalcv/changepoint.py#L570) · [Direction classification](../../../src/temporalcv/regimes.py#L238) | Test no-event, event-at-start and later-event inputs. Define the inclusive boundary and require explicit missing-value handling. |
| **ENG-13 · Input-shape errors reach plots and regime reports** | For point forecasts [0,1] with bounds [−.1,.9] and [.1,1.1], the interval display reports empirical coverage .5 with column-shaped actuals, versus 1.0 with flat actuals. A perfect four-point comparison using a column and a vector reports stratified MAE 1.25. Move-conditional skill also changes with this shape pairing. [Interval display](../../../src/temporalcv/viz/intervals.py#L120) · [Regimes](../../../src/temporalcv/regimes.py) · [Metric counterexample](03-statistical-validity.md) | Test all entry points from metric calculation through visualization with (n,), (n,1) and multi-output inputs. Reject incompatible shapes or normalize before comparisons. |
| **ENG-14 · Simulated near-unit-root series need longer initialization** | With coefficient .9999, 10,000 paths, default burn-in and seed 42, `simulate_ar([.9999], n=1, n_paths=10000, rng=42)` gives empirical first-point variance 98.686. At stationarity the variance with unit innovation variance is 5,000.25. The observed ratio agrees with the finite-run formula for initialization at zero. [AR simulator](../../../src/temporalcv/simulators.py#L183) | State the initialization and provide a persistence-aware burn-in example for calibration studies. Check simulated scale at the first retained point. |

## Contracts, maintenance and release hygiene

The 2.3.0 citation version agrees with the release, but validating the YAML against the official 1.2.0 JSON schema reports one type error at `references[1].conference`. The entry stores the string `NeurIPS` where the schema expects an object. Correct the reference and validate the entire file when checking version consistency. [Citation file](../../../CITATION.cff) · [Pinned CFF schema](https://github.com/citation-file-format/citation-file-format/blob/1.2.0/schema.json)

For the dependency-floor check, install the versions in the table alongside the 2.3.0 wheel and run `SplitConformalPredictor(alpha=.05).calibrate(np.zeros(100), np.arange(100.))`. Either support the accepted NumPy version when selecting the order statistic, or declare and test a working floor. This compatibility defect and the finite-rank statistical error need separate assertions. [Quantile call](../../../src/temporalcv/conformal.py#L321) · [Statistical counterexample](03-statistical-validity.md)

- **ENG-06 · Validate the artifacts contributors actually receive.** The published sdist ships `tests/test_version.py` but omits three files it reads. Running that module in the freshly built, unpacked sdist gave one pass and three `FileNotFoundError` failures for `docs/conf.py`, `CITATION.cff` and `SPECIFICATION.md`. The public sdist has the same omissions. The lockfile came from Python 3.13 and does not even list the current required Matplotlib dependency. Document the supported lock environment and test both published artifact shapes. [Packaging configuration](../../../pyproject.toml#L100) · [Version tests](../../../tests/test_version.py) · [Lockfile](../../../requirements.lock)
- **ENG-07 · Make CI evidence retrievable.** Scheduled tests require reactivation. PR and nightly notebook steps write executed copies to `/tmp` and inspect the source notebooks. The nightly upload also takes the source copies. A failing execution can fail the command itself, but the uploaded files cannot establish what ran. The nightly pytest pipelines pipe into `tee` and later look for the literal `FAILED`. Under the workflow's unspecified Linux shell a pytest collection error can evade that text check. Preserve pytest's exit code and validate/upload the executed directory. The linkcheck step is advisory. [Nightly tests](../../../.github/workflows/nightly-tests.yml) · [CI](../../../.github/workflows/ci.yml)
- **ENG-08 · Align support and usage promises.** The security support table names 1.0.x. It describes all processing as in-memory and network-free while optional dataset loaders download/cache data. The specification lists CLI exit codes but the clean wheel has no console entry point or `temporalcv.__main__`. The `all` extra omits `changepoint`, and package metadata points the Documentation URL to the GitHub README. Identify supported release lines, data paths, extras, and the actual Python gate interface wherever users discover them. [Security policy](../../../SECURITY.md) · [FRED loader](../../../src/temporalcv/benchmarks/fred.py) · [CLI table](../../../SPECIFICATION.md#8-exit-codes-cli-t1) · [Published project](https://pypi.org/project/temporalcv/2.3.0/)
- **ENG-09 · Define the serialization boundary.** Versioned result dataclasses, explicit pairwise records and a top-level export snapshot give consumers useful drift checks. Tests call Python's permissive `json.dumps`. The actual result in ENG-01 has nonfinite criteria and fails `json.dumps(result.to_dict(), allow_nan=False)`. Downstream stores using strict JSON need a documented encoding for legitimately undefined statistics, as well as diagnostics for failed fits. [Registry tests](../../../tests/test_result_objects.py#L532) · [Serialization helpers](../../../src/temporalcv/_serialization.py) · [Public contract](../../adr/0002-public-contract-and-layout.md)
- **Preserve the behavioral tests during changes.** The property suite exercises 80 cases, including OOF masks and temporal boundary rules. Splitter conformance checks observable forward-only, deterministic behavior. Numeric validators and result registry tests cover behavior that users of the public API rely on. Four large modules concentrate maintenance work, led by `statistical_tests.py` (3,425 lines) and `cv.py` (2,624). Fix the demonstrated problems behind the existing public names before moving modules. [Conformance harness](../../../src/temporalcv/conformance.py) · [Public-API test](../../../tests/test_public_api.py) · [Validators](../../../src/temporalcv/validators/numeric.py)

## Reproduce the release checks

Run in an isolated copy of each revision with the working directory at its root. Pin the environment versions above when reproducing the December observations. For the upstream checkout, pass the runner's Python version to mypy as configured in CI.

```bash
uv venv --python 3.11 .audit-env
. .audit-env/bin/activate
uv pip install '.[dev]' build twine
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg \
  python -m pytest tests -o addopts= -q -ra --cov=temporalcv --cov-report=term
ruff check src tests
ruff format --check src tests
mypy src/temporalcv
uv build
twine check dist/*
uv pip install '.[dev,compare,changepoint]'
MPLBACKEND=Agg python -m pytest --doctest-modules src/temporalcv -o addopts= -q -ra
```

Use a second empty environment for the built wheel, a third for `temporalcv==2.3.0` from PyPI, and run imports from outside the checkout. To reproduce the sdist result, unpack it to an empty directory and run the included version tests there with the matching wheel installed.
