# Documentation, examples, and the first-use experience

A new user can install the package, run every gallery program and execute every notebook. Following the published quickstart from the first cell stops at Step 2. Following its statistical comparison after bypassing that stop can produce a convincing result against the wrong baseline. Fix the tutorial's data alignment and exercise the tutorial itself in CI. Passing gallery builds currently give no assurance about the examples in the prose.

## What ran

The runs used an archive of `930c86a`, CPython 3.11.15, NumPy 2.4.6, SciPy 1.17.1, scikit-learn 1.9.1, statsmodels 0.15.0, pandas 3.1.2 and Matplotlib 3.11.2. All source and output directories for the checks were outside the checkout. The subsequent update to `55b87d9` changes none of the reviewed README, narrative docs, gallery scripts or notebooks. Results below describe the archived revision.

| Reader path | Observed result |
|---|---|
| Clean installation | An ordinary wheel install from the archived source in an empty environment resolved 25 packages. Import outside the source directory reported `2.3.0` from `site-packages`. A second empty environment using `python -m pip install --index-url https://pypi.org/simple temporalcv` independently installed and imported public release 2.3.0. `pip check` passed, and the MASE call reproduced the same error on the public wheel. |
| README | All four Python blocks need inputs. With an estimator, NumPy arrays and scalar scores supplied, the signal test, splitter and gate list ran. The high-persistence block failed at `mase` with an array in the scalar denominator slot. |
| Sphinx HTML, warnings as errors | Sphinx 9.0.4 built 95 HTML pages. Sphinx-Gallery executed 21/21 scripts with its cache empty. The configured warning filters include `docutils` and `ref.python`. |
| Standalone scripts | All 21 returned exit code 0 with `MPLBACKEND=Agg`. This independently tests script execution outside the Sphinx namespace. |
| Jupyter | All 15 notebooks executed in fresh kernels. All 190 nonempty code cells in newly written notebooks had execution counts. Zero error outputs. |
| Documentation quickstart | Step 1 ran. Step 2 raised after a legitimate seeded signal, `p=0.0099`. When continuing for diagnosis, Steps 3–6 ran. The final workflow asserted at the same gate. Removing that assertion for diagnosis produced five observations, below `dm_test`'s minimum of 30. Running that final block alone also requires `create_lag_features` from Step 1. |

The inventory below identifies each execution by its unique filename prefix in [examples](../../../examples/) and [notebooks](../../../notebooks/). Each entry passed execution. These checks did not assess the pedagogy by execution alone.

| Gallery programs | Notebooks |
|---|---|
| 00 quickstart, 01 leakage detection, 02 walk-forward CV, 03 statistical tests, 04 high persistence | 00 time-series fundamentals, 00b real-world motivation, 01 why temporal CV, 02 gap enforcement |
| 05 conformal prediction, 06 financial CV, 07 nested CV tuning, 08 regime stratification, 09 multi-horizon | 03 persistence baseline, 04 autocorrelation, 05 shuffled-target gate, 06 feature engineering pitfalls |
| 10 end-to-end pipeline, 11 web traffic, 12 IoT sensor, 13 macro GDP, 14 energy load, 15 crypto volatility | 07 threshold leakage, 08 validation workflow, 09 DM/PT tests, 10 high-persistence metrics |
| 16 rolling-statistics leak, 17 threshold leak, 18 nested DM, 19 missing gap, 20 KFold | 11 conformal prediction, 12 regime evaluation, demo |

## Findings and suggested copy

**DOC-01 · High · Give the introductory forecast a time origin.** Step 3 fits a one-lag/one-step relationship, then supplies the last training observations as test lags across a two-row gap. Step 4 compares predictions of an AR **level** with a zero level called persistence. Step 6 takes differences of *successive predictions*, which generally differ from forecasted changes relative to the level known when each forecast was issued. The complete workflow repeats these issues. Introduce the task with “At the close of each day, observe today's level and predict the level two days ahead. The persistence forecast for that target is today's level.” Train on completed labels, evaluate predictions and persistence at the same origins, and compute each change relative to that observation. If retaining the DM example, collect at least 30 paired out-of-sample errors and use the matching horizon. [Quickstart guide](../../quickstart.md) · [Splitter](../../../src/temporalcv/cv.py) · [Move-conditional implementation](../../../src/temporalcv/persistence.py)

A tested first example for that task follows. Rows are **daily forecast origins**. January 1, 2026 is day 0. For the first fold the last training origin is February 25 and its label arrives February 27. The first test forecast uses February 28 observations, targets March 2 and comes from a model held fixed for five daily forecast origins. Any rolling transform that learns parameters still needs fold-local fitting.

```python
import numpy as np
from sklearn.linear_model import Ridge
from temporalcv import WalkForwardCV
from temporalcv.metrics import compute_mase, compute_naive_error

levels = 100 + np.cumsum(np.random.default_rng(7).normal(size=70))
h = 2
origin = np.arange(1, len(levels) - h)
X = np.column_stack((levels[origin], levels[origin - 1]))
y = levels[origin + h]

for train, test in WalkForwardCV(n_splits=2, horizon=h, test_size=5).split(X):
    last_label = origin[train[-1]] + h
    assert last_label < origin[test[0]]
    pred = Ridge().fit(X[train], y[train]).predict(X[test])
    persistence = levels[origin[test]]
    scale = compute_naive_error(levels[:last_label + 1])
    print(round(compute_mase(pred, y[test], scale), 3),
          round(float(np.mean(np.abs(y[test] - persistence))), 3))
```

The columns are model MASE scaled by the training one-step naive MAE and the two-step persistence MAE in level units. The observed pairs were `(0.657, 0.779)` and `(1.590, 1.164)`. The MASE denominator and the horizon-matched comparator answer different questions. This continuation computes the move score for the last fold. Across folds, repeat this calculation inside the loop and report move counts.

```python
from temporalcv import compute_move_conditional_metrics, compute_move_threshold

training_levels = levels[:last_label + 1]
training_changes = training_levels[h:] - training_levels[:-h]
threshold = compute_move_threshold(training_changes)
result = compute_move_conditional_metrics(
    pred - persistence, y[test] - persistence, threshold=threshold
)
print(round(result.skill_score, 3))  # 0.052 for the last fold
```

**DOC-02 · High · Explain what triggers investigation.** The model card calls the permutation check definitive. The learning-path table, introductory notebook, feature-engineering tutorial and hub repeat the claim. The README has a more accurate HALT explanation, but its PASS table says the model has no predictive power. A skipped individual gate can also contribute to an aggregate PASS. Explain the decision with “HALT means the observed score beat the shuffled-reference scores at the configured cutoff. Inspect feature availability and split boundaries to explain the signal. PASS means this check did not detect signal at that cutoff. Inspect individual gate statuses, including SKIP, before interpreting a report.” In the teaching example print the gate message, walk through one timestamp check and let readers finish the seeded exercise. [Gate implementation](../../../src/temporalcv/gates.py) · [Model card](../../model_cards/gate_signal_verification.md) · [Notebook paths](../../../notebooks/README.md) · [Feature safety](../../tutorials/feature_engineering_safety.md)

**DOC-03 · High · Validate narrative API examples against the installed wheel.** Across the README and the active `docs/**/*.md` pages, 446 Python fences were identified. Python's AST parsed 355. The other 91 include signature outlines, templates and placeholders. The parsed blocks included 300 explicit TemporalCV symbol imports. Fifteen import occurrences failed. Twenty-nine direct calls failed binding to the imported callable's signature or attempted to call a module. These are occurrence counts. Indirect calls, chained return attributes, RST snippets, inferred types and semantic errors are outside this scan. Imports that happen to resolve can still be invoked incorrectly, as the README MASE example demonstrates.

| Retrieved evidence | Proposed change |
|---|---|
| `select_lag_order` fails at three imports. `run_adf_test`, `run_kpss_test` and `joint_stationarity_test` fail at five imports combined. | Show `select_lag_aic` or `select_lag_bic`, plus `adf_test`, `kpss_test`, `check_stationarity`. Confirm the documented result fields with a seeded call. Choose forecast horizon from the operational task, then choose candidate model lags using the training window. [Lag guide](../../api/lag_selection.md) · [Stationarity guide](../../api/stationarity.md) |
| Decision tree passes `min_train_periods` to `WalkForwardCV` and `embargo_days` to `PurgedKFold`. It also refers to a `SlidingWindowCV`. A first-time reader can reach this page from Getting Started. | Use `WalkForwardCV(window_type="sliding", window_size=...)` and document gap units for each distinct splitter. Reuse the tested splitter example on the decision page. [Decision tree](../../guide/algorithm_decision_tree.md) |
| A pitfalls example imports `gate_regime_leakage`. Two guides call `run_gates` with model and arrays. `gate_temporal_boundary` examples omit indices or pass `gap` with an unsupported signature. | Give readers one executable, deliberately misaligned fold. Call the boundary gate on the fold's actual indices, then aggregate the returned `GateResult` objects. [Pitfalls](../../guide/common_pitfalls.md) · [Guardrails tutorial](../../tutorials/guardrails.md) · [Leakage tutorial](../../tutorials/leakage_detection.md) |
| Benchmark loader examples pass `data_dir` to `load_m5` or `category` to `load_m3` and `load_m4`. The inference guide calls a module as `block_bootstrap_ci` and passes `confidence_level` to `wild_cluster_bootstrap`. Metric and multi-horizon tutorials give incompatible DM/CW call signatures. | Generate API signatures from code. Validate prose calls against tiny fixtures for datasets, fold statistics and paired forecast errors. Label network-dependent examples with their actual data prerequisites. [Benchmark APIs](../../api/benchmarks.md) · [Inference](../../api/inference.md) · [Metric selection](../../tutorials/metric_selection.md) · [Multi-horizon](../../tutorials/multi_horizon.md) |

**DOC-04 · Medium · Name the split and denominator.** Example 20 explicitly sets `KFold(shuffle=True)`. The README says standard CV shuffles randomly. Ordinary scikit-learn `KFold` defaults to `shuffle=False` and can still train on observations after an earlier test block. The example printed shuffled KFold MAE 0.5854 versus walk-forward MAE 0.8653. Its “47.8% better” divides the difference by 0.5854. Report the comparison as “In this seeded simulation shuffled KFold reported MAE 0.5854, 32.3% below the walk-forward estimate of 0.8653. The two validation designs give the model different information.” Report both denominators when comparing studies. [Example 20](../../../examples/20_failure_kfold.py) · [README](../../../README.md) · [KFold API](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.KFold.html)

**DOC-05 · Medium · Put uncertainty assumptions next to promises.** The landing page promises intervals with coverage guarantees, while the README and assumptions guide explain exchangeability. On the generated AR process the quickstart measured 86.8% coverage for nominal 90%, an observation on one small test set. Put the assumption beside the example with wording such as “Split conformal targets marginal coverage under exchangeability. With serial dependence or drift, report observed coverage and width by forecast horizon and time period. State the assumptions of the calibration method.” Phrase the historical validation table as specific simulations or datasets with sizes, dates, and links to reproducible evidence. [Landing page](../../index.rst) · [Assumptions](../../knowledge/assumptions.md) · [Validation evidence](../../validation_evidence.md)

**DOC-06 · Medium · Fix navigation and install labels.** The fresh HTML has `api/gates.html` and 20 other API pages but no `api/index.html` for the README's “Full API docs” link. A scan of 10,842 relative HTML anchor links across 95 pages found one absent file, `py-modindex.html`, linked from the homepage. All 3,115 fragment references with existing HTML targets resolved. The fresh HTML excludes `audits` and `plans` as configured. A separate source-level scan of 106 tracked Markdown/RST files found four template placeholders and one incorrect relative path in the historical remediation plan. Automated direct requests to the hosted docs received HTTP 403 even for pages visible via web search, so those Read the Docs URLs could not be verified directly. On the separate live GitHub Pages deployment, `api/index.html` and `py-modindex.html` each returned 404 while the gates API, quickstart, gallery and leakage tutorial each returned 200. Add a navigable API landing and remove or generate the missing module-index destination. Replace “Everything” beside `[all]` with the extras it actually includes. The separately declared `[changepoint]`, `[docs]` and `[dev]` are absent from `[all]`. Point package metadata at the documentation landing. [README](../../../README.md) · [Sphinx configuration](../../conf.py) · [Package metadata](../../../pyproject.toml) · [Read the Docs](https://temporalcv.readthedocs.io/en/latest/) · [Working GitHub Pages API page](https://brandon-behring.github.io/temporalcv/api/gates.html)

## A shorter reader path

Open the README by answering “How do I score a forecast using only observations available when it was issued?” Use the two-day example above with its concrete dates. Link the example to the splitter page for comparing deployment schedules, the signal model card for investigating an unexpectedly strong score, and the high-persistence tutorial for evaluating a sluggish target. Give each lesson its required inputs, timestamp convention, expected output and one failure to investigate. Put the dataset or environment identifier next to each numerical claim. This lets an experienced user reach the API immediately and gives a newcomer a reproducible example before introducing inference, regimes or intervals. [Splitter API](../../api/cv.md) · [Gate model card](../../model_cards/gate_signal_verification.md) · [High-persistence tutorial](../../tutorials/high_persistence.md)

## Reproduction and acceptance

Run the checks from the repository root with `uv` and Python 3.11 available.

```bash
set -eu
audit_tmp=$(mktemp -d)
mkdir "$audit_tmp/tree" "$audit_tmp/executed"
git archive 930c86a | tar -x -C "$audit_tmp/tree"
uv venv --python 3.11 "$audit_tmp/venv"
export PATH="$audit_tmp/venv/bin:$PATH" MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
uv pip install --python "$audit_tmp/venv/bin/python" "$audit_tmp/tree"
(cd "$audit_tmp" && python -c 'import temporalcv; print(temporalcv.__file__)')
uv pip install --python "$audit_tmp/venv/bin/python" "$audit_tmp/tree[docs,pandas]" nbconvert ipykernel seaborn
cd "$audit_tmp/tree"
sphinx-build -W --keep-going -b html docs "$audit_tmp/html"
for f in examples/*.py; do python "$f"; done
for f in notebooks/*.ipynb; do
  jupyter nbconvert --to notebook --execute --output-dir "$audit_tmp/executed" \
    --ExecutePreprocessor.kernel_name=python3 --ExecutePreprocessor.timeout=120 "$f"
done
```

For a short first-use regression test, extract the Python fences from `docs/quickstart.md` in order and execute them in a shared namespace. For the broader Markdown check, parse fences with `ast.parse`, resolve each `ImportFrom` with `importlib`, and use `inspect.signature(...).bind` on directly imported names with the literal number of arguments and keywords. Skip starred and dynamic argument packs. For navigation, resolve each local HTML `a[href]` against its source page including `index.html` for directories. Verify each nonempty fragment against an element ID.

Revised documentation should pass four checks. The standalone first example prints its advertised values from a clean environment, each lesson reproduces its stated decision and baseline, publishing produces working README entry points, and each active prose snippet labeled runnable resolves its actual imports and call signatures. The existing notebook CI executes copies in `/tmp` but its follow-up check reads the committed notebooks. Point that check at the executed copies. The gallery and notebook suites already provide broad executable material to reuse for the prose examples. [CI workflow](../../../.github/workflows/ci.yml)
