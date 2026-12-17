# Test evidence and benchmarks

Two checks change how readers should interpret the validation page. The checked-in R reference CSV disagrees with its own generator on all six rows, even though the Python suite passes its reference tests. The six published M4 last-value MAEs reproduce against the repository’s truncated histories. Only 254 of the 4,773 sampled series retain the competition forecast origin.

## TEST-01 · High · Rebuild the Diebold–Mariano reference fixtures

I ran the repository’s generator using R 4.5.2 and the unmodified `dm.test` function from the CRAN forecast 9.0.2 source release. I also saved the actual R-generated errors for each case and gave those same numerical arrays to temporalcv 2.3.0, with matching loss, horizon and alternative. Using identical inputs isolates the estimator from the random number generator. The existing Python test instead generates new draws with NumPy using the R seed. [R generator](../../../tests/cross_validation/r_reference/generate_reference.R#L25) · [Committed CSV](../../../tests/cross_validation/r_reference/dm_reference.csv) · [Python draws](../../../tests/cross_validation/test_dm_vs_r_forecast.py#L51) · [R reference](https://pkg.robjhyndman.com/forecast/reference/dm.test.html)

| Case | Committed statistic / p | Regenerated R statistic / p | temporalcv on same R draws, statistic / p |
|---|---:|---:|---:|
| IID equal | 0.23 / .82 | 1.48447 / .140862 | 1.48447 / .140862 |
| Model 1 better | −4.21 / .0001 | −6.80507 / 7.82e−10 | −6.80507 / 7.82e−10 |
| Four-step | −1.87 / .064 | +1.14292 / .255826 | +1.14709 / .254108 |
| One-sided greater | −2.15 / .983 | −2.78750 / .996816 | −2.78750 / .996816 |
| Small sample | −1.92 / .065 | −2.12125 / .042571 | −2.12125 / .042571 |
| Absolute loss | −1.58 / .117 | −2.81220 / .005933 | −2.81220 / .005933 |

Running the same generator a second time with the CRAN forecast 8.24.0 source produced byte-identical regenerated CSVs. The four-step sign changes, and the small-sample and absolute-loss rows cross the 5% significance boundary. All five one-step same-input comparisons agree to the displayed precision. At h=4 the R generator uses the default ACF variance estimator, while temporalcv uses Bartlett weights. With Bartlett selected in R, its statistic is 1.1473. The lagged autocovariance denominator also differs, since temporalcv averages n−j products. The repository’s separate JSON “golden” fixture has ranges as wide as [.05, 1] for a p-value. Those tests can catch gross behavioral changes while allowing considerable numerical drift. [Variance implementation](../../../src/temporalcv/statistical_tests.py#L493) · [Golden ranges](../../../tests/fixtures/golden_reference.json#L18) · [Range assertions](../../../tests/test_golden_reference.py#L51)

**Reproduction.** In a scratch directory, unpack `R/DM2.R` from forecast 9.0.2 (source tarball SHA-256 `86dadffb846903b83fa6471d4e33d29e37435cc492641963a5b1daa925150653`). Copy the generator, replacing only `library(forecast)` with `source("DM2.R")`, and run `Rscript --vanilla generate_reference.R`. For the paired comparison, immediately before each `dm <- dm.test(...)` add `write.csv(data.frame(e1,e2), paste0("errors_", nrow(results), ".csv"), row.names=FALSE)`. Call `dm_test` on the two columns with squared loss except the last case, absolute loss. Set h=4 only for the four-step case and use a greater alternative only for the one-sided case. [CRAN 9.0.2 source](https://cran.r-project.org/src/contrib/forecast_9.0.2.tar.gz) · [Historical 8.24.0 source](https://cran.r-project.org/src/contrib/Archive/forecast/forecast_8.24.0.tar.gz)

**Acceptance.** Commit small identical vectors along with expected statistics, p-values, settings, generator and package versions. Compare outputs with justified tolerances and a reproducible regeneration check. Check nonzero-lag covariance denominator conventions in both implementations explicitly. Mark qualitative null/power cases accordingly.

## TEST-02 · Medium · Match public evidence claims to what the tests assert

| Current claim | Executable evidence | Recommended wording or check |
|---|---|---|
| 95% conformal coverage on synthetic AR(1) | The named Monte Carlo routine generates independent Gaussian features/noise and a linear regression outcome. At 95% nominal it accepts average coverage from 90% to 99%. The evidence page says 93–99%. [README](../../../README.md#validation-evidence) · [DGP](../../../tests/monte_carlo/test_conformal_coverage.py#L67) · [Assertion](../../../tests/monte_carlo/test_conformal_coverage.py#L104) | Cite the exact design, number of seeds, observed coverage, interval width and tolerance. Add a separate autocorrelated shift design if retaining the AR(1) claim. |
| Wild-bootstrap positive-mean case excludes zero | The documented criterion says CI excludes zero. The test checks point estimate and p-value. A positive-mean case yielding an interval centered near zero is directly reproducible in STAT-02. [Claim](../../validation_evidence.md#1-golden-reference-tests) · [Test](../../../tests/test_golden_reference.py#L115) · [Counterexample](03-statistical-validity.md#stat-02--high--wild-bootstrap-intervals-are-centered-near-the-null-for-nonzero-means) | Add nonzero-mean coverage and translation-invariance tests with a reference interval. Publish interval and p-value separately. |
| README’s “Type I error rate” row reports 500 simulations and “5% ± 2%” | Direction, power, empirical size and exact numerical agreement test different properties. The table does not specify the tested statistic or data-generating process. The named DM test accepts 2–10% and gave 24 rejections in 500 runs (4.8%) on this audit. The evidence page lists a narrower 3–7% band. This leaves the separate self-normalization failure in STAT-01 undetected. [README](../../../README.md#validation-evidence) · [DM calibration assertion](../../../tests/monte_carlo/test_dm_coverage.py#L78) · [Evidence page](../../validation_evidence.md#2-monte-carlo-calibration) | Give each public headline a test node ID, estimator configuration, acceptance region and date. Display confidence bounds on simulated error rates. |
| Audit instructions request `--run-slow` | Repository fixtures register `slow` and `monte_carlo` markers. The documented switch has no project implementation. [Audit instructions](../README.md#how-to-audit) · [Configuration](../../../tests/conftest.py#L24) | Use `python -m pytest tests/monte_carlo -m monte_carlo`. List optional packages and expected skips for network or licensed data. |

I reran the four split-conformal Monte Carlo test bodies and captured their per-seed coverage before each final assertion. The 95% and 90% homoscedastic cases averaged **98.076%** (500 seeds) and **91.520%** (400 seeds). The n=30 and n=150 calibration cases at 95% nominal gave **96.844%** (400 seeds) and **96.137%** (300 seeds). Approximate 95% Monte Carlo error margins were 0.243, 0.541, 0.396 and 0.275 percentage points respectively, calculated as 1.96 times the standard error across independent simulation runs. These are uncertainties on mean coverage for the specified experiments. The first value closely tracks the 50/51 order-statistic prediction in STAT-03. [Test bodies and sample settings](../../../tests/monte_carlo/test_conformal_coverage.py#L60)

Two current tests illustrate how a large passing suite can miss these errors. The self-normalized 5% check compares a test-local dictionary entry to the literal 2.22. It never evaluates a sampling distribution. A comparison labeled “SPA vs reality check” passes both tests a single candidate and asserts only that they choose the same best model. A test of the decision or the null rejection rate would exercise the consequential behavior. [Critical-value test](../../../tests/known_answer/test_sn_critical_values.py#L68) · [Single-candidate comparison](../../../tests/test_statistical_tests.py#L3593)

The focused command `python -m pytest -q -p no:cacheprovider -o addopts='' tests/test_golden_reference.py tests/cross_validation/` returned **36 passed, 2 warnings** in 1.86 seconds with the resident Linux Python 3.11.15 package set. The complete local suite at `930c86a` had 2,717 passes, 25 skips, three lag-selection failures and 87% combined coverage with branch measurement enabled. At `55b87d9` with development, full and changepoint extras enabled, 2,745 passed and five skipped, with 88% combined coverage. The two unimplemented R comparisons still skipped. The engineering report gives the isolated environment details. In addition to unit tests, retain the CV split property checks, anti-pattern controls, dependent-data resampling checks and known-answer tests. [CV invariants](../../../tests/property/test_cv_invariants.py) · [Boundary fixtures](../../../tests/anti_patterns/test_boundary_violations.py) · [Complete environment results](02-code-and-release-quality.md)

## BENCH-01 · High · M4 holdouts move to earlier dates for 94.7% of the sampled series

The loader picks up to 1,000 series per frequency, truncates each series to the *prefix* length of its shortest sampled neighbor, and scores the last h values of that prefix. The loader records this in `official_split` and `truncated` metadata. The benchmark output and headline totals obscure the distinction. I independently scored a last-value forecast twice per sampled ID using the official M4 train and test CSVs. First I reproduced the package split. Then I predicted the official test values using the last official training observation for each ID. Every prefix MAE matches the archived baseline at the shown precision. [Loader](../../../src/temporalcv/benchmarks/monash.py#L219) · [Published report](../../benchmarks.md#per-frequency-results) · [Official data and evaluation](https://github.com/Mcompetitions/M4-methods)

| Frequency | Sampled IDs | IDs with official origin | Min / max official training length | Prefix MAE | Official-origin MAE |
|---|---:|---:|---:|---:|---:|
| Yearly | 1,000 | 14 | 13 / 616 | 704.53 | 1,052.20 |
| Quarterly | 1,000 | 1 | 21 / 866 | 455.62 | 645.93 |
| Monthly | 1,000 | 4 | 60 / 1,502 | 537.45 | 631.33 |
| Weekly | 359 | 65 | 80 / 2,597 | 249.06 | 347.99 |
| Daily | 1,000 | 1 | 93 / 4,740 | 109.57 | 160.34 |
| Hourly | 414 | 169 | 700 / 960 | 1,220.74 | 1,218.06 |
| **Total** | **4,773** | **254** | | | |

**Reproduction.** Sort the IDs lexicographically for each frequency. If there are over 1,000, select 1,000 without replacement with a fresh `np.random.default_rng(42)` per frequency. Set m to the minimum official training length in the selected group. For series i concatenate its training and test values to form yᵢ. The prefix baseline errors are `abs(y_i[m:m+h] - y_i[m-1])`. The official counterpart is `abs(test_i - train_i[-1])`. Average over all horizons and series within each frequency. Count series with training length m to obtain the third column. This computation uses only CSV parsing and NumPy.

**Acceptance.** Keep ragged histories per series or use a per-series evaluator. Verify the target IDs and complete official test vectors for a ragged fixture and a fixed public sample. If a common history length is necessary, align training *ends* and preserve held-out values. Mark the existing table as a historical, single-origin experiment. Re-run the benchmark on aligned origins before making model-ranking claims about the competition.

## BENCH-02 · High · Pooled losses cross unit boundaries

The comparison runner flattens a series-by-lead matrix before applying the DM test. The HAC calculation then treats the last step for one series and the first step for another as adjacent observations. The default direction-accuracy calculation takes `np.diff` of the flattened arrays, creating the same boundary problem. Reordering entire series can change inference and the direction score without changing any forecast. In a reproducible 16-series, four-lead check with two sequential `default_rng(42).normal(size=(16,4))` arrays as errors, the two-sided absolute-loss DM p-value at h=4 was .85184 in row order and .85471 after applying the ascending row order `np.argsort(np.mean(np.abs(e1) - np.abs(e2), axis=1))` to both arrays before flattening. This does not establish a rejection reversal. It establishes dependence on an arbitrary ordering. Even within a frequency, M4 combines unrelated series on different scales. Pooled raw MAE reproduces the specified numerical summary, with greater influence from high-scale series and no common physical unit across the group. Averaging that score over frequencies adds another weighting choice. [Flattening and DM](../../../src/temporalcv/compare/runner.py#L253) · [Direction differences](../../../src/temporalcv/compare/base.py#L560) · [Reported cross-frequency ranking](../../benchmarks.md#mean-mae-across-all-frequencies)

**Acceptance.** Compute directions within each series. Specify whether the question concerns series, common calendar dates, or rolling forecast origins, then use an inference method with that unit of replication. For one forecast origin per series, show paired per-series score differences and report which cross-series assumptions underlie uncertainty estimates. Use a declared scale-free aggregation for cross-frequency rankings. Define how zero denominators, failed fits and multiple comparisons affect results.

## BENCH-03 · Medium · Historical provenance and reproduction commands

The archive contains seven run directories. The `run_c700bfd9` JSON identifies version 0.1.0 and run ID `13f36716`. The human summary identifies 1.0.0-rc1. The final JSON for each of the six completed directories has a separate generated run ID. The historical environment and full dependency versions are absent. Five other directories contain completed comparison outputs, including `run_83bd2932`, which requested nine models but serialized just two baselines after multi-series adapter failures. `run_54a88f20` records a failed data load and no results. Read actual output models and logs when comparing archives. [Canonical JSON](../../../benchmarks/results/run_c700bfd9/results.json#L2) · [Human summary](../../benchmarks.md#benchmark-results) · [Adapter failures](../../../benchmarks/results/run_83bd2932/benchmark.log#L19) · [Failed load](../../../benchmarks/results/run_54a88f20/benchmark.log)

The documented root-relative command uses a nonexistent `scripts/run_benchmark.py`. The actual entry point is under `benchmarks/scripts`. That runner assigns a seasonal period of 12 to every frequency, including yearly, for the seasonal baseline and automatic models that accept a seasonal period. It omits a failed loader if others load successfully. Preserve exact sample IDs, file hashes, package versions, per-frequency settings, model failure counts and the experiment’s single ID in a future manifest. Independently check for six expected groups and nine model records per group for the published configuration. [Docs command](../../benchmarks/reproduce.md#full-benchmark-8-10-hours) · [Runner settings](../../../benchmarks/scripts/run_benchmark.py#L406)

A second raw-data check isolates the effect of the chosen seasonal period. On the official hourly origins, repeating the last 12 values through the 48-step horizon gave MAE 1,452.53. Repeating the last 24 values, as specified by the hourly rows in M4-info.csv, gave **353.86** over the same 414 series. The last-value baseline was 1,218.06. This is a seasonal-naïve diagnostic, separate from the competition's Naïve2 algorithm. The corresponding quarterly values for a 12- and four-step season were 1,074.73 and 726.73. Reproduce with `np.resize(train_i[-period:], h)` for each series and compute its horizon errors as in BENCH-01. [M4 metadata](https://github.com/Mcompetitions/M4-methods/blob/master/Dataset/M4-info.csv)

## BENCH-04 · High · The FRED multi-series loader transposes the time axis

I injected two artificial, date-indexed, daily FRED series of length 20 into the documented `load_fred_rates(["A","B"], frequency="D")` path. The loader stacks columns into a (20,2) matrix. The shared dataset class interprets the second dimension as time. The default training index of 16 raises `ValueError: train_end_idx (16) leaves only -14 test observations`. The same code discards calendar indices before stacking, so unequal date coverage also needs an explicit alignment rule. No live FRED data or credentials were used for this check. [Stack and split](../../../src/temporalcv/benchmarks/fred.py#L149) · [Dataset contract](../../../src/temporalcv/benchmarks/base.py#L250)

**Acceptance.** Align the date-indexed inputs under an explicit join policy, then form (series, time), verify the output shape and actual train/test endpoints. Test mismatched dates, holidays, missing observations and both daily and resampled frequencies. For retrospective forecasting with revised macroeconomic series, distinguish the observation date, release/vintage date, and download date.

GluonTS electricity explicitly labels its 168-hour convenience holdout. M3 shares the M4 prefix truncation. M5 uses the last 28 columns in `sales_train_evaluation.csv`. A result should name the competition stage and distinguish aggregate from per-series scores. These paths received source review. Live FRED, GluonTS, M3 and credentialed M5 accuracy runs were outside the M4 reproduction. The integration suite also includes offline synthetic datasets. [GluonTS split](../../../src/temporalcv/benchmarks/gluonts.py#L90) · [M3 loader](../../../src/temporalcv/benchmarks/monash.py#L144) · [M5 split](../../../src/temporalcv/benchmarks/m5.py#L126) · [Integration cases](../../../tests/integration/test_e2e_benchmark.py#L55)

## December 8 full M4 reproduction

The exact runner configuration was `--full --models all`. I used a new temporary output directory with no preexisting checkpoints, and installed the optional packages into a fresh Linux CPython 3.11.15 environment. The benchmark program and numerical implementations used in the run are identical in the initial `930c86a` checkout and the subsequent `55b87d9` checkout. The code executed from local `src`. Dependencies included NumPy 2.4.6, SciPy 1.17.1, pandas 3.1.2, scikit-learn 1.9.1, statsmodels 0.15.0, StatsForecast 2.0.1, datasetsforecast 1.1.0, joblib 1.6.0 and Numba 0.68.1.

```bash
scratch=$(mktemp -d)
uv venv --python 3.11.15 "$scratch/env"
uv pip install --python "$scratch/env/bin/python" '.[compare,monash]' \
  'numpy==2.4.6' 'scipy==1.17.1' 'pandas==3.1.2' \
  'scikit-learn==1.9.1' 'statsmodels==0.15.0' 'statsforecast==2.0.1' \
  'datasetsforecast==1.1.0' 'joblib==1.6.0' 'numba==0.68.1'
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONPATH=src \
  "$scratch/env/bin/python" benchmarks/scripts/run_benchmark.py \
  --full --models all --output-dir "$scratch/m4"
```

The raw inputs were the six official training CSVs, six test CSVs and M4-info.csv. In the data directory, `sha256sum *-train.csv *-test.csv M4-info.csv | LC_ALL=C sort -k2 | sha256sum` gave `632f6f4f5cf803d3b12eab99db2e77960b283ddece8d9ffd4dcf28ae984c56c7`. This fingerprint and the sampling rule above identify the data used for the independent checks.

The run started at 16:19:08 UTC and finished at 16:38:08 UTC on December 8. Fetching and loading took about 3 minutes 46 seconds. The timed evaluation took 914.27 seconds (15.24 minutes). The process exited successfully and produced six checkpoints, the final result JSON and the Markdown summary. The final JSON contained 54 model/frequency combinations with finite values for all four reported metrics. The console emitted ARIMA differencing warnings and a statsmodels autocorrelation division warning. The run directory ID was `27a23f64` and the final JSON identifies itself as `74c26e47`. Its SHA-256 was `51da6b4767baf49f517e8535f085e6be03ffa667d93734324f6dbb3635a414bc`.

**Fresh MAE on the repository-defined origins.** Bold marks the lowest score in each frequency. Automatic model names omit the wrapper suffix `_multi`. Seasonal naïve used period 12 throughout.

| Frequency | Naïve | Seasonal naïve | AutoARIMA | AutoETS | AutoTheta | CrostonClassic | ADIDA | IMAPA | HistoricAverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Yearly | 704.534 | 1548.371 | 703.310 | 628.809 | **625.640** | 1277.544 | 896.330 | 896.330 | 1256.074 |
| Quarterly | 455.625 | 692.377 | 444.327 | **426.209** | 434.960 | 629.758 | 482.611 | 482.611 | 700.187 |
| Monthly | 537.451 | 587.875 | 487.459 | **479.684** | 492.651 | 573.694 | 516.125 | 516.125 | 868.569 |
| Weekly | 249.060 | 366.070 | 266.575 | **247.205** | 251.826 | 318.072 | 276.335 | 276.335 | 408.235 |
| Daily | **109.572** | 156.263 | 114.246 | 110.781 | 111.511 | 147.981 | 120.399 | 120.399 | 287.238 |
| Hourly | 1220.742 | 1451.487 | **840.088** | 1219.806 | 1214.290 | 1245.476 | 1365.214 | 1365.214 | 1186.176 |

All six winning models matched the December 2025 archive. The largest absolute MAE change among the 54 cells was 0.62933 for monthly AutoARIMA (486.82947 then, 487.45880 now). Hourly AutoARIMA changed from 840.18360 to 840.08789. BENCH-01 and BENCH-03 show how changing the evaluation design can move the baseline by much more than these rerun differences. Only the independent last-value and seasonal-naïve checks used official forecast endpoints. [Historical results](../../../benchmarks/results/run_c700bfd9/results.json)
