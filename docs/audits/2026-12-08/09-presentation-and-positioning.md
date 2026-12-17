# Presentation and positioning

**Lead with “Backtesting and statistical evaluation for time-series ML.”** A reader should be able to bring an existing model, see what information was available at a forecast date, and judge its predictions against a baseline. The broader promise comes from following the same forecasts through timing checks, paired loss comparison, and interval evaluation. The published package has components for all of those steps. A worked example can establish how they fit together without claiming a single end-to-end API or exclusive capabilities. [Documentation audit](05-documentation-and-examples.md) · [Existing public-tool experiments](07-literature-and-public-tools.md)

This review uses the local `55b87d9` checkout and published wheel 2.3.0. It also examines the rendered GitHub, PyPI, Read the Docs, and GitHub Pages surfaces as observed December 8, 2026. The upstream cube-root correction at `e0d6106` does not change those presentation surfaces. The mockups below propose a first release-facing path and a deeper worked example. [Package release](https://pypi.org/project/temporalcv/2.3.0/) · [GitHub repository](https://github.com/brandon-behring/temporalcv) · [Stable docs](https://temporalcv.readthedocs.io/en/stable/)

## How much of the gap still exists?

The original observation is directionally right about the way tools are organized. Forecasting frameworks often start with fitting and backtesting. Statistics libraries often start with ordered errors or a statistic to resample. Several now bridge that boundary. In particular, a package offering time-series CV, bootstrap predictions, and interval coverage is already a familiar category. The narrower opportunity is an **evaluation workflow centered on an existing model and inspectable forecast origins**, with practical checks that expose when a model comparison is hard to trust.

| Tool or family | Verified overlap | What it means for temporalcv |
|---|---|---|
| **skforecast 0.27.0** | Executed a Ridge backtest with an explicit gap. Its bootstrap and conformal options both return forecast rows, point error, empirical interval coverage, and width. The docs show comparable backtests across statistical, ML, and foundation models. | This directly answers the claim about backtesting plus bootstrap and coverage in one Python package. A credible temporalcv example should go further into paired-loss inference and show how it verified the time boundaries. [Backtesting](https://skforecast.org/0.27.0/user_guides/backtesting) · [Probabilistic evaluation](https://skforecast.org/latest/user_guides/probabilistic-forecasting-overview.html) |
| **tsecon 0.6.0** | Executed rolling evaluation of two user-supplied Python callables, Diebold–Mariano on paired errors, and split-conformal backtesting with empirical coverage. The live docs additionally describe block-bootstrap multi-model inference using per-origin loss tables. The installed 0.6.0 top-level Python API did not expose the documented `spa_test` or `model_confidence_set`. | This is a close Python comparator even at the published version. Use sklearn-style estimators and explicit feature/label timing in the example. Label documentation-only capabilities separately from checks run on the wheel. [Published release](https://pypi.org/project/tsecon/0.6.0/) · [Tagged Python API](https://github.com/cacoleman16/tsecon/blob/v0.6.0/bindings/python/python/tsecon/__init__.pyi) · [Forecast evaluation model card](https://cacoleman16.github.io/tsecon/reference/model-cards/forecasting/) |
| **sktime 1.3.0** | Its published APIs combine chronological evaluation of point and probabilistic forecasts, empirical coverage and interval width, conformal wrappers, and moving-block resampling in EnbPI. The earlier audit exercised its split behavior on identical origins. | Broad time-series evaluation and bootstrap-based intervals already coexist. Put the focus on a transparent bridge between generic supervised estimators, timing checks, and statistical interpretation. [Evaluation](https://www.sktime.net/docs/api-reference/sktimeforecastingmodel-evaluationevaluate/) · [Probabilistic scores](https://www.sktime.net/docs/api-reference/performance-metrics/) · [EnbPI](https://www.sktime.net/docs/api-reference/sktimeforecastingenbpienbpiforecaster/) |
| **statsmodels 0.15.0 and arch 9.0.0** | statsmodels now exposes Diebold–Mariano and Pesaran–Timmermann. arch provides stationary-block bootstrap confidence intervals for user-defined statistics and SPA/MCS for aligned model losses. The prior audit executed a paired SPA comparison. | Combine clean, aligned loss series with well-tested inference. DM, directional testing and dependent-data bootstrap are shared capabilities and reference checks. [statsmodels 0.15 release notes](https://www.statsmodels.org/stable/release/) · [arch bootstrap](https://bashtage.github.io/arch/bootstrap/generated/arch.bootstrap.StationaryBootstrap.html) · [arch SPA](https://bashtage.github.io/arch/multiple-comparison/generated/arch.bootstrap.SPA.html) · [Numerical audit](03-statistical-validity.md) |
| **MAPIE 1.6.0 and Nixtla** | MAPIE documents time-series EnbPI with BlockBootstrap and an online adaptive method. Nixtla's MLForecast runs rolling backtests. Its ConformalForecast 0.1.0 and UtilsForecast cover interval construction and held-out evaluation by series or horizon, with coverage and width. | Interval construction and calibration are well-served. Show why a user would inspect nominal versus observed coverage or import existing interval bounds into an evaluation. [MAPIE time-series tutorial](https://mapie.readthedocs.io/en/stable/generated/regression/1-quickstart/plot_ts-tutorial/) · [MLForecast backtests](https://nixtlaverse.nixtla.io/mlforecast/docs/how-to-guides/cross_validation.html) · [ConformalForecast diagnostics](https://nixtlaverse.nixtla.io/conformalforecast/docs/capabilities/diagnostics.html) · [UtilsForecast losses](https://nixtlaverse.nixtla.io/utilsforecast/losses.html) |
| **4Cast Lab 6.2** | The 6.0 paper describes a browser application with chronological and rolling-origin evaluation, benchmark-first tests, stationary bootstrap for multiple comparisons, conformal intervals, and a target shuffle. The 6.2 release reports automatic removal of h−1 overlapping training rows and support for a larger manual gap. Evidence comes from the paper and release notes. | This is a counterexample to broad novelty claims about bundling validation checks with inference. TemporalCV can show a reusable Python workflow for a user's own data, estimator, forecast timing, and results. [4Cast Lab methods and settings](https://www.mdpi.com/2571-9394/8/6/115) · [Version 6.2](https://github.com/PerryGogas/4Cast-Lab/releases/tag/v6.2) |

Coverage measures the proportion of held-out observations inside forecast bounds. A prediction interval describes a future outcome at an origin. A confidence interval around mean paired loss describes uncertainty about average skill under its sampling assumptions. A block bootstrap can contribute to predictive construction through resampled residuals, or to inference through resampled ordered losses. Say which observations are resampled and what quantity their distribution estimates. A per-lead coverage rate describes that lead's targets. Simultaneous path coverage requires checking all leads in each path together.

TemporalCV currently offers positional splitters, optional fold dates, gates, paired tests, block bootstrap, and empirical interval diagnostics. A fold date describes the index supplied by the caller. The caller must supply publication or label-ready times, and keep the model's forecasts and baseline aligned to their actual targets. The prototype below uses a single series and lead so that alignment can be inspected in the code. For panels and varied leads, a reusable workflow should preserve series ID, issue time, target time, lead, model identity and exclusions, then establish the appropriate unit of inference before combining results. [Splitter and results](../../../src/temporalcv/cv.py) · [Coverage diagnostics](../../../src/temporalcv/conformal.py#L1463) · [Panel inference audit](04-tests-and-benchmarks.md#bench-02--high--pooled-losses-cross-unit-boundaries)

The most tempting existing showcase needs revision before it makes that case. The energy-load pipeline fits its scaler before creating the CV folds and before separating training from interval calibration. Its 24-hour-ahead target uses a “same hour last week” baseline from 168 hours before issue, 24 hours too early for the forecasted hour. Its headline “MASE” divides test MAEs, so it measures an out-of-sample error ratio. In a clean installed-wheel run it printed `Temporal Boundary: HALT - Gap 0 < required 24 for h=24`, treated aggregate HALT as evidence of predictive signal, and continued scoring. The final training issue at Nov 30, 2023 23:00 has a label dated Dec 1 23:00, after the first test issue at Dec 1 00:00. Use the smaller dated example to anchor the first view. [Feature timing](../../../examples/10_end_to_end_pipeline.py#L194) · [Boundary reporting and training](../../../examples/10_end_to_end_pipeline.py#L274) · [Baseline and metric](../../../examples/10_end_to_end_pipeline.py#L388) · [Calibration](../../../examples/10_end_to_end_pipeline.py#L454)

## Mockup for the shared README

Place the wordmark as a small supporting asset beside the HTML-readable title. Keep package version and CI status near the title. Give the first reader one path into the example and short links to the docs and evidence. The current README has six badges and 14 second-level headings, with an image in place of its first-level title. Its rendered PyPI copy displays the Mermaid source and resolves seven relative example or repository links under `pypi.org/project/temporalcv/`. The PyPI Documentation metadata points back to the GitHub README. Use absolute public destinations in this shared long description, including for downloads, asset references, contributing and license links. Use a release-matched docs landing in the package metadata. Read the Docs `stable` currently resolves to tag `v2.2.1` and the `2.3.0` version URL returns 404. Enable and build the 2.3.0 tag before publishing the mockup’s stable links. [README source](../../../README.md) · [Published description](https://pypi.org/project/temporalcv/#description) · [Package metadata](../../../pyproject.toml#L94) · [Read the Docs stable-version metadata](https://readthedocs.org/api/v3/projects/temporalcv/versions/stable/)

### Proposed opening copy

> # temporalcv
>
> **Backtesting and statistical evaluation for time-series ML**
>
> Use your existing Python model to run chronological backtests, investigate suspicious signal, and compare forecasts with a baseline. Measure how often prediction intervals cover held-out outcomes and how wide those intervals are.
>
> `pip install temporalcv`
>
> [Run your first backtest](https://temporalcv.readthedocs.io/en/stable/quickstart.html) · [Browse examples](https://temporalcv.readthedocs.io/en/stable/auto_examples/index.html) · [Review validation evidence](https://temporalcv.readthedocs.io/en/stable/validation_evidence.html)

Follow the opening with this example. Each row represents a daily forecast issue and predicts the level two days later. January 1, 2026 is day zero. The feature values for the first test issue come from that day and the previous day. The fitted model stays fixed throughout each five-issue test block.

```python
import numpy as np
from sklearn.linear_model import Ridge
from temporalcv import WalkForwardCV

levels = 100 + np.cumsum(np.random.default_rng(7).normal(size=70))
lead = 2
origins = np.arange(1, len(levels) - lead)
features = np.column_stack((levels[origins], levels[origins - 1]))
targets = levels[origins + lead]

cv = WalkForwardCV(n_splits=2, horizon=lead, test_size=5)
for train, test in cv.split(features):
    assert origins[train[-1]] + lead < origins[test[0]]
    model = Ridge().fit(features[train], targets[train])
    ridge_mae = np.abs(targets[test] - model.predict(features[test])).mean()
    baseline_mae = np.abs(targets[test] - levels[origins[test]]).mean()
    print(f"Ridge MAE {ridge_mae:.3f} | persistence MAE {baseline_mae:.3f}")
```

| First fold milestone | Date | Meaning |
|---|---|---|
| Last training issue | Feb 25 | Features recorded for the final training row |
| Last training label ready | Feb 27 | Final training outcome becomes known |
| First test issue | Feb 28 | Issue the forecast and use today's observed level as persistence |
| First test target | Mar 2 | Compare both forecasts with the same outcome |

The output is `0.457 / 0.779` and `1.093 / 1.164` in level units, Ridge first. The table describes one particular supervised row convention. In a task with revised data or delayed labels, show each input's actual ready time. A row gap only enforces index separation. The notebook or gallery counterpart can show how the split changes when the assumed delay changes. [Underlying dated fixture](05-documentation-and-examples.md#findings-and-suggested-copy)

Below the example, use three next steps titled **Check forecast timing**, **Compare forecast errors**, and **Evaluate prediction intervals**. The worked comparison and empirical results belong there. Link the shared-origin competitor example from the evaluation guide and put detailed test evidence in its own page. Keep optional extras, contributing, license and citation near the end. Give the GitHub About field the same concise tagline and link to the stable documentation. [Current GitHub About](https://github.com/brandon-behring/temporalcv)

## Mockup for the documentation homepage

In the fresh Sphinx build, the landing page offers 73 unique sidebar links. On the live Read the Docs and GitHub Pages landings at 390 × 844, the install code starts at y=1110. At 1366 × 900 it starts at y=843. The first gallery card starts at y=1194 on Read the Docs and y=1162 on GitHub Pages on mobile. These are document positions from headless Chrome on a fresh visit. The documentation currently puts a gate and move-conditional score into a single pre-install snippet. The first screen can offer the next action directly while retaining Sphinx search and deeper navigation. [Homepage source](../../index.rst) · [Sphinx configuration](../../conf.py) · [Rendered docs](https://temporalcv.readthedocs.io/en/latest/)

> # temporalcv documentation
>
> **Validate a time-series forecast**
>
> `pip install temporalcv`  
> Stable release · Development docs · Search
>
> **Run a backtest**  
> Predict two days ahead, check when the training labels arrive, and compare with persistence.
>
> **Find a method**  
> Choose a splitter, investigate suspicious signal, compare forecast errors, or measure interval coverage.
>
> **Review assumptions and evidence**  
> See the assumptions behind each method and how its reported results were reproduced.

Stack these routes on mobile. On desktop, place them in one row below the title and install command using the existing Sphinx theme and extensions. The install command and first route should remain visible at 390 × 844, with search and version selection accessible by keyboard. Use one visible task menu on the homepage and keep the full navigation tree in the sidebar. The stable and latest roots are live. Use a version marker that matches the installed package when directing readers from PyPI. The tested `/en/latest/api/` and Python module-index routes return 404. Link **Find a method** to a new API landing before publishing the mockup. [Stable homepage](https://temporalcv.readthedocs.io/en/stable/) · [Guides precedent for task-based routing](https://www.statsmodels.org/stable/index.html)

| Route | First destination | Content beneath it |
|---|---|---|
| Run a backtest | The runnable quickstart | Walk-forward how-to, timing example, gallery and notebook routes |
| Find a method | API landing and task selector | Splits and timing, gates and diagnostics, scores and comparisons, intervals and resampling, and tools for financial/other specialized use |
| Review assumptions and evidence | Validation evidence | Method assumptions, reference checks, benchmark design and reproduction, then changelog and support details |

**Gallery and notebooks.** Put a meaningful example title and link before the end of the first mobile viewport. Use four linked groups such as **Run a backtest**, **Investigate a timing error**, **Compare forecasts**, and **Evaluate intervals**. The existing gallery renders a flat card grid after four category descriptions. In the strict build ten of 21 cards share one fallback image. Use a text link with a one-line outcome when the image adds little. Keep charts that show folds, errors, calibration, or other information the reader needs. Label the real data path and bundled alternatives explicitly. The gallery calls all 21 examples real-world while its note calls all of them synthetic, and examples 01 and 02 attempt FRED and M3 before falling back. [Gallery source](../../../examples/README.rst) · [FRED example](../../../examples/01_leakage_detection.py) · [M3 example](../../../examples/02_walk_forward_cv.py)

Keep one complete lesson inventory. Link to it from the tutorials and notebooks landing pages and add short task-based paths for readers with different experience. Include the motivation notebook and the demo in that inventory. Use action labels such as **View the forecast timing notebook**, **Download the notebook**, and **Run the demo in Colab**. The current tutorial landing repeats links across multiple lists and renders 12 identical “Open” links for notebook downloads. The repository's curriculum tables show unlinked filenames. [Tutorials](../../tutorials/index.md) · [Notebook curriculum](../../../notebooks/README.md)

## Editorial and visual rules

| Current wording or pattern | Proposed wording or treatment |
|---|---|
| “Validate your model for temporal leakage in 4 lines” | “Compare your model's score with a shuffled-target reference.” For a signal gate HALT, give the observed result and an action such as checking feature timestamps. Define PASS as no finding at the configured cutoff and show individual SKIP results. |
| “Standard MAE lies” | “A persistent series can have low MAE even when a model adds little to a last-observation forecast. Compare both forecasts on the same targets.” |
| “47.8% fake improvement” | “In this seeded simulation, shuffled KFold reported MAE 0.5854 and walk-forward CV reported 0.8653.” Identify the differences in training information and name the denominator when converting to a percentage. |
| “95% nominal” with one coverage number | “90% target coverage. On 120 held-out two-day forecasts, 110 outcomes were inside the bounds. Mean width was 4.728 level units.” Keep any theoretical guarantee beside its assumptions and its implementation evidence. |
| “Everything” for an extras group | List the capabilities installed by that group. Keep the supported Python range and versioned docs easy to discover. |
| Architecture promises and current status in one undated style sheet | Use `STYLE.md` for stable implementation conventions. Date and link outstanding milestones, and put contributor-essential contracts in the repository. The current file still presents 1.0.0 and planned capability tags and export checks. The v2 public contract already records their implementation. [Style contract](../../../STYLE.md) · [Public contract ADR](../../adr/0002-public-contract-and-layout.md) |

Keep the existing blue wordmark and Furo typography. Give a timing diagram directly labeled issue, target, and label-ready dates, with the Markdown table as the text equivalent. Use patterns or direct labels in addition to color. Test the existing visualization against the rows it actually depicts. For example, a split from `CombinatorialPurgedCV(n_splits=5, n_test_splits=2, purge_gap=0, embargo_pct=0)` over 20 rows trains on 4–7 and 12–19 and tests on 0–3 and 8–11. Its current plot paints each set as a single span from the first row, implying overlap. Use the date table for the lead example. Require every rectangle to match the underlying index runs before promoting the purged visualization. [Fold renderer](../../../src/temporalcv/viz/cv.py#L285) · [W3C use-of-color criterion](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)

The gate display places white 14 pt bold text over color at 85% opacity. On a white background the calculated contrast is 2.45:1 for PASS, 2.37:1 for WARN, 2.76:1 for SKIP, and 3.61:1 for HALT. The first three fall below the 3:1 large-text threshold. Regular-sized text needs 4.5:1. The display also cuts messages at 57 characters, which can hide the reason or action. Favor readable status labels and wrap the reason in a caption or accessible text alongside the figure. [Gate display](../../../src/temporalcv/viz/gates.py#L177) · [W3C contrast guidance](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)

## Worked statistical evaluation

This prototype uses the published components to answer a concrete question. Does Ridge improve on persistence, and do its prediction intervals cover at the nominal rate? It uses 480 daily synthetic levels beginning January 1, 2025. The fit and calibration end before the last 120 forecast issues. The boundary gate returns HALT for the unfiltered calibration window. The code discards the final two calibration rows because their labels would arrive on or after the first test issue, then checks both the observed ready times and the gate result. It uses an empirical residual width and measures the result on serially dependent observations. The paired bootstrap summarizes consecutive two-day forecasts and keeps the model and baseline paired within each resampled observation. Its interval is a percentile estimate under a short-memory approximation with a declared block length.

| Quantity | Result on the seeded fixture |
|---|---:|
| Ridge / persistence MAE over the same 120 targets | 1.206 / 1.111 |
| Mean persistence loss minus Ridge loss | −0.095 level units |
| 95% moving-block bootstrap interval for that difference | [−0.170, −0.032] |
| Nominal / observed prediction interval coverage | 90% / 91.7% (110 of 120) |
| Mean interval width | 4.728 level units |
| Coverage in the three consecutive 40-target blocks | 87.5%, 97.5%, 90.0% |

The fitted Ridge model scored worse on this simulated sample. The observed coverage applies to the 120 held-out forecasts, with different rates across time blocks. The percentile bootstrap interval concerns the mean loss difference conditional on this fitted model, baseline, and simulated evaluation sequence. With block lengths of 4, 8, and 12 and the same bootstrap seed, bounds varied from [−0.161, −0.045] to [−0.175, −0.021]. The empirical interval diagnostic is a different calculation and the undercoverage flag uses a percentage-point tolerance. [Bootstrap mean API](../../../src/temporalcv/inference/block_bootstrap_ci.py#L391) · [Interval diagnostics](../../../src/temporalcv/conformal.py#L1463)

Run the two temporalcv code blocks independently in a clean Linux CPython 3.11 environment with the published package. The audit used NumPy 2.4.6 and scikit-learn 1.9.1. The assertions check chronological order and the two disjoint handoffs. Every scored forecast here has an origin, a target two days later, and a matching baseline. The dataset and seed are part of the example.

```bash
uv run --no-project --isolated --python 3.11 --with temporalcv==2.3.0 \
  --with numpy==2.4.6 --with scikit-learn==1.9.1 python evaluation.py
```

```python
import numpy as np
from sklearn.linear_model import Ridge
from temporalcv import (
    GateStatus,
    PredictionInterval,
    WalkForwardCV,
    compute_coverage_diagnostics,
    gate_temporal_boundary,
)
from temporalcv.inference.block_bootstrap_ci import bootstrap_ci_mean

levels = np.cumsum(np.random.default_rng(7).normal(size=480))
lead = 2
origins = np.arange(1, len(levels) - lead)
target_days = origins + lead
features = np.column_stack((levels[origins], levels[origins - 1]))
targets = levels[target_days]

cv = WalkForwardCV(n_splits=2, horizon=lead, test_size=120)
(train, calibration), (_, test) = list(cv.split(features))
first_test_issue = int(origins[test[0]])
unfiltered_boundary = gate_temporal_boundary(
    int(origins[calibration[-1]]), first_test_issue, lead
)
assert unfiltered_boundary.status == GateStatus.HALT
calibration = calibration[target_days[calibration] < first_test_issue]
checked_boundary = gate_temporal_boundary(
    int(origins[calibration[-1]]), first_test_issue, lead
)
assert checked_boundary.status == GateStatus.PASS
assert target_days[train[-1]] < origins[calibration[0]]
assert target_days[calibration[-1]] < first_test_issue
assert np.all(np.diff(origins[test]) == 1)
assert (len(train), len(calibration), len(test)) == (235, 118, 120)

model = Ridge().fit(features[train], targets[train])
actual = targets[test]
point = model.predict(features[test])
baseline = levels[origins[test]]
ridge_loss = np.abs(actual - point)
baseline_loss = np.abs(actual - baseline)
improvement = bootstrap_ci_mean(
    baseline_loss - ridge_loss,
    n_bootstrap=2000,
    block_length=8,
    random_state=7,
)

nominal = 0.90
residuals = np.sort(np.abs(targets[calibration] - model.predict(features[calibration])))
rank = int(np.ceil((len(residuals) + 1) * nominal))
assert 1 <= rank <= len(residuals)
radius = residuals[rank - 1]
intervals = PredictionInterval(
    point, point - radius, point + radius, nominal, "held-out absolute residuals"
)
diagnostics = compute_coverage_diagnostics(intervals, actual, window_size=40)
hits = np.count_nonzero((intervals.lower <= actual) & (actual <= intervals.upper))

print(f"Ridge MAE {ridge_loss.mean():.3f} | persistence MAE {baseline_loss.mean():.3f}")
print(f"Calibration boundary {unfiltered_boundary.status.value} → {checked_boundary.status.value}")
print(f"Mean improvement {improvement.estimate:.3f} "
      f"[{improvement.ci_lower:.3f}, {improvement.ci_upper:.3f}]")
print(f"Coverage {hits}/{len(actual)} | mean width {intervals.mean_width:.3f}")
print(diagnostics.coverage_by_window)
```

The explicit order statistic keeps the calculation inspectable. The 2.3.0 split-conformal implementation has a known finite-sample issue, and the adaptive and Bellman paths require separate validation. Stronger claims about intervals need the repairs and evidence in the statistical audit. The seed, dates, sample sizes, interval construction, and ordered pairing belong with any published result. [Interval findings](03-statistical-validity.md#stat-03--high--small-split-conformal-calibration-samples-can-under-cover-the-stated-guarantee)

## Reproduce the closest comparator checks

Run each block in its own environment using `uv run --no-project --isolated --python 3.11 --with skforecast==0.27.0 python competitor.py` or the corresponding `--with tsecon==0.6.0`. These runs establish operational overlap. They use different fixtures and produce no head-to-head ranking.

```python
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from skforecast.model_selection import TimeSeriesFold, backtesting_forecaster
from skforecast.recursive import ForecasterRecursive

series = pd.Series(np.random.default_rng(42).normal(size=180).cumsum())
for method in ("bootstrapping", "conformal"):
    model = ForecasterRecursive(Ridge(), lags=3)
    cv = TimeSeriesFold(steps=4, initial_train_size=120, refit=True, gap=2, verbose=False)
    metrics, forecasts = backtesting_forecaster(
        forecaster=model, y=series, cv=cv, metric="mean_absolute_error",
        interval_method=method, interval=[0.05, 0.95], n_boot=100,
        n_jobs=1, show_progress=False,
    )
    print(method, metrics.to_dict("records"), list(forecasts.columns))
```

Both methods returned 58 forecasts with lower and upper bounds. The point MAE was 1.964 in both. The bootstrap run gave 74.1% coverage and mean width 5.320, while conformal gave 53.4% coverage and width 2.950. This run used the residual and calibration defaults of the installed backtesting API, including in-sample residuals. The small synthetic fixture establishes that the API measures held-out coverage and width for both methods. A method evaluation would calibrate separately and repeat across seeds and conditions. [Backtesting defaults and calibration](https://skforecast.org/0.27.0/user_guides/backtesting)

```python
import numpy as np
import tsecon

series = np.random.default_rng(17).normal(size=160).cumsum()


def naive(train, horizon):
    return [train[-1]] * horizon


def drift(train, horizon):
    slope = (train[-1] - train[0]) / (len(train) - 1)
    return [train[-1] + step * slope for step in range(1, horizon + 1)]


first = tsecon.backtest(series, train=100, forecaster=naive)
second = tsecon.backtest(series, train=100, forecaster=drift)
assert first["origins"] == second["origins"]
np.testing.assert_array_equal(first["targets"], second["targets"])
errors = [
    (np.asarray(result["targets"]) - result["forecasts"]).ravel()
    for result in (first, second)
]
print(first["n_origins"], tsecon.dm_test(*errors, h=1))
print(tsecon.conformal_backtest(series, base=naive, calib=40, n_eval=60)["realized_coverage"])
```

The run compared 60 aligned one-step errors with a DM p-value of 0.0608. The separate interval run measured 93.3% empirical coverage. The example exercises the published callable and coverage capabilities while leaving fitness for any specific production protocol to its actual data and timing. [tsecon forecast evaluation](https://cacoleman16.github.io/tsecon/reference/model-cards/forecasting/)

## Acceptance for a future presentation refresh

1. **A new reader can start.** At 390 × 844 and 1366 × 900, the docs homepage exposes install, first backtest, and task navigation. The gallery shows a meaningful title in the first viewport. Check the GitHub README from the start of the article because GitHub controls the file listing above it. Keyboard users can reach version selection, search and each route in visible reading order. Light and dark modes keep text and controls legible. Tables and long code blocks remain readable at phone width.
2. **The same story renders across surfaces.** Render GitHub Markdown, a PyPI-compatible README preview and strict Sphinx HTML. Test stable and development links, API landing, example resources, and every visible download label. Match the stable docs tag to the PyPI release and preserve existing page URLs and useful anchors. Validate figures beside their data tables, with readable contrast and redundant text or patterns. Preserve one edit location for reusable tutorial snippets so caption, output, and runnable examples stay aligned.
3. **A reader can reproduce the evidence.** Execute both TemporalCV examples from their displayed source. Verify each forecast has an earlier training-label time and an aligned baseline, plus matched counts, finite metrics and the reported coverage denominator. Use a shifted-label fixture to show the timing assertion can detect an error. Keep claims tied to the exact release, split, sample and method.
4. **The scope is clear.** Link published caveats, show the gate result and full reason, and distinguish point skill, dependent-loss inference, and interval calibration. Describe peer tools through evidenced operations. [Prioritized project roadmap](08-prioritized-actions.md) · [Detailed documentation structure review](09_docs_clarity.md) · [Broader ecosystem comparison](11_external_landscape.md)
