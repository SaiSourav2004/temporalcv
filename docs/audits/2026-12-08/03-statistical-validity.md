# Statistical validity

The first three findings can change a model-comparison or coverage decision in ordinary use. Fix their numerical behavior and regression tests before extending the corresponding methods. The default HAC-based Diebold–Mariano test deserves separate treatment. On identical R and Python inputs, its one-step results agree in all five cases examined. The [test and benchmark report](04-tests-and-benchmarks.md) shows the values.

This review covers temporalcv 2.3.0 in the December 8 checkout. The statistical paths probed below are identical in commits `930c86a` and `55b87d9`. Numerical probes used CPython 3.11.15, NumPy 2.4.6 and SciPy 1.17.1. “High” marks results that can produce an incorrect scientific conclusion. “Medium” marks narrower correctness or interpretation risks. The last section identifies which areas received direct numerical checks.

The April audit marked self-normalization, wild-cluster bootstrap and adaptive conformal as passing. Its split-conformal assessment cited exchangeability. The independent size, interval and unit-scaling checks below revise those conclusions for the identified configurations. [April methodology verification](../claude-audit-2026-04-29.md#L496)

## Findings that change inference

### STAT-01 · High · Self-normalized DM and Clark–West statistics omit sample-size scaling

The code computes the self-normalizer `V = sum(cumsum(d - d.mean())**2) / n**2`. Shao’s scalar mean test uses the signed ratio `sqrt(n) * d.mean() / sqrt(V)`. Both public tests use `d.mean() / sqrt(V)` for this option. Under an IID zero-mean loss difference the numerator of the implemented ratio shrinks with sample size. The 2010 corrigendum strengthens assumptions for the limit theorem. The revised paper retains the factor of n in the squared mean statistic in Section 2.1. [Normalizer](../../../src/temporalcv/statistical_tests.py#L582) · [DM](../../../src/temporalcv/statistical_tests.py#L861) · [CW](../../../src/temporalcv/statistical_tests.py#L1493) · [Revised paper](https://arxiv.org/pdf/1005.2137#page=8) · [Corrigendum](https://doi.org/10.1111/j.1467-9868.2010.00754.x)

In 2,000 independently simulated null series at each length, the public test rejected zero times at the nominal 5% level. A functioning size-5% test would average 100 rejections. The empirical 95th percentiles of the absolute implemented statistic were 0.861 at n=64 and 0.335 at n=400. Applying the missing factor gave 6.886 and 6.707. The package's two-sided 5% critical value is 2.22, so repairing only the numerator would introduce a different calibration error. The following reproduces the experiment. [Current critical values](../../../src/temporalcv/statistical_tests.py#L517)

```python
import numpy as np
from temporalcv.statistical_tests import dm_test

for n in (64, 400):
    rng = np.random.default_rng(20261208)
    stats, rejected = [], 0
    for _ in range(2000):
        d = rng.standard_normal(n)
        result = dm_test(
            np.maximum(d, 0), np.maximum(-d, 0),
            loss="absolute", variance_method="self_normalized",
        )
        rejected += result.pvalue < .05
        stats.append(result.statistic)
    q = np.quantile(np.abs(stats), .95)
    print(n, rejected, q, np.sqrt(n) * q)
```

**Acceptance.** Verify an independently derived signed statistic against hand-computed vectors. Regenerate one- and two-sided reference quantiles with a recorded simulation and interval of Monte Carlo uncertainty. Test null rejection and power across n and dependence settings for both public entry points. Document the supported range and precision of interpolated p-values.

### STAT-02 · High · Wild-bootstrap intervals are centered near the null for nonzero means

The bootstrap draws average sign-weighted raw fold statistics. The implementation returns quantiles of these draws as a confidence interval for the *observed mean*. Their distribution centers near zero. The hypothesis test and the confidence interval can give incompatible conclusions on the same data. With 20 fold effects between 9.5 and 10.5, the reported estimate is 10, interval [−4.0684, 4.0842], and p-value 0.0. For the same effects shifted down by 10, the interval is [−0.1342, 0.1316]. Shifting the estimand causes the width to grow and leaves the interval near zero. [Implementation](../../../src/temporalcv/inference/wild_bootstrap.py#L298) · [Current interval test](../../../tests/test_wild_bootstrap.py#L48)

```python
import numpy as np
from temporalcv.inference.wild_bootstrap import wild_cluster_bootstrap

for mu in (0, 10):
    result = wild_cluster_bootstrap(
        mu + np.linspace(-.5, .5, 20), n_bootstrap=4999, random_state=7
    )
    print(result.estimate, result.ci_lower, result.ci_upper, result.p_value)
```

As a coverage check, I drew 200 independent samples of 20 Gaussian fold effects at each of two population means, using `default_rng(20261208)`, unit standard deviation and means 0 then 10. Each bootstrap used 499 draws with the replicate number as seed. At 95% nominal, the returned interval covered 200/200 times at mean 0 and **0/200** at mean 10. The conventional one-sample Student interval on those same independent Gaussian observations covered 193/200 and 189/200 respectively.

**Acceptance.** Specify a confidence-interval procedure for a mean of independent clusters, implement it separately from the null bootstrap, then verify translation behavior, interval coverage at nonzero means, and null rejection. Exercise few-cluster behavior separately. The existing caveat about overlapping training windows deserves to stay in the user guide. [Cluster assumption](../../../src/temporalcv/inference/wild_bootstrap.py#L210)

### STAT-03 · High · Small split-conformal calibration samples can under-cover the stated guarantee

At n=10 and α=.05 the required one-based rank is 11. The implementation caps the quantile at the largest of ten observed scores and tells the user the guarantee still holds. Let the eleven residuals be a uniformly random permutation of 1 through 11. Each is equally likely to be the test residual. Holding out the maximum is the single failure, giving exact coverage 10/11 (90.91%) under exchangeability. This is arithmetic, with no Monte Carlo uncertainty. For other ranks below n, NumPy’s `method="higher"` applied to the probability `k/n` can return rank k+1, creating avoidably wide intervals. At n=50, α=.05 gives k=49, yet the implementation selects the 50th score. With continuous exchangeable scores its expected coverage is 50/51 = 98.04%. The repository’s 500-seed experiment produced 98.076%. Evaluate both boundaries as actual order statistics. [Warning and quantile](../../../src/temporalcv/conformal.py#L295) · [Finite-sample conformal methods](https://arxiv.org/abs/2107.07511)

```python
import numpy as np
from temporalcv.conformal import SplitConformalPredictor

scores = np.arange(1., 12)
covered = []
for i, held in enumerate(scores):
    fit = SplitConformalPredictor(.05).calibrate(np.zeros(10), np.delete(scores, i))
    covered.append(held <= fit.quantile_)
print(sum(covered), len(covered))  # 10 11
```

**Acceptance.** For each supported (n, α) compute the specified order statistic directly. If it exceeds n, return an unbounded interval or reject that calibration configuration explicitly. Check n=10, 19 and 20 at α=.05 plus interior ranks and ties. State exchangeability and marginal coverage alongside the guarantee. Review the two online predictors’ copies of the initialization formula separately. [Adaptive initializer](../../../src/temporalcv/conformal.py#L478) · [Bellman initializer](../../../src/temporalcv/conformal.py#L753)

### STAT-04 · High · Online conformal attribution and the Bellman history need separate fixes

**Adaptive update.** Open issue #55 is reproducible. Initialize `AdaptiveConformalPredictor(.1, .1)` on 50 zero predictions with all absolute residuals equal to 1. After a miss of size 2, its half-width is 1.09. Multiply all inputs by 100 and repeat. The new half-width is 100.09, or 1.0009 in original units. The implementation adds a step to the residual radius. Gibbs and Candès update the probability level used to choose a quantile. The published coverage statement applies to their specified algorithm. Decide which estimator the public class implements, document its state and units, and verify scale behavior and online coverage after a variance change. [Update](../../../src/temporalcv/conformal.py#L518) · [Issue 55](https://github.com/brandon-behring/temporalcv/issues/55) · [Gibbs and Candès](https://arxiv.org/abs/2106.00170)

**Bellman update.** The class blends its current rule and a width update with equal weights. Every 50th history entry it keeps the last hundred entries from an already *sorted* array, appends just the current error, and sorts again. Starting with calibration residuals 1…200 and feeding 49 zeros gives a stored distribution of [0, 101, 102, …, 200]. The 48 other new observations never enter the updated sample. A changing scale can cause this policy to preserve historically large residuals long after they cease to represent current errors. The grid and initial value function also survive this history update. Preserve a chronological score history, define when to refresh the optimization, and test against a chosen version of the published policy or document the empirically validated departures. The paper’s October 2026 revision adds a coauthor and changes its coverage claims. [Update and history](../../../src/temporalcv/conformal.py#L909) · [Initialization](../../../src/temporalcv/conformal.py#L736) · [Paper, version 3](https://arxiv.org/abs/2402.05203v3)

### STAT-05 · High · Clark–West with absolute loss can reverse direction when units change

The public absolute-loss option subtracts a *squared* forecast difference from an *absolute* loss difference. For 50 zero observations, zero restricted forecasts and unrestricted forecasts linearly spaced from 0.4 through 0.8, the adjusted mean is +0.2261. Multiplying every observation and forecast by 100 produces −3678.7755. The test statistics are +60.05 and −18.48. The original Clark–West adjustment is derived for squared prediction error. Restrict the named test to that loss unless an independently derived and verified alternative is supplied. Check unit invariance for the squared-loss path and the error raised by unsupported losses. [Loss and adjustment](../../../src/temporalcv/statistical_tests.py#L1432) · [Clark and West](https://doi.org/10.1016/j.jeconom.2006.05.023)

### STAT-06 · High · Point metrics silently compare all pairs when a column vector meets a flat target

`compute_mae([[0], [2]], [0, 2])` returns 1.0. Both predictions are exactly right. The shared validator only checks lengths, and broadcasting produces a two-by-two matrix of differences. A model returning (n,1) against scikit-learn style (n,) labels is an ordinary integration path. Normalize a single output column or explicitly reject unsupported shapes. Test (n,), (n,1), (1,n), multi-output tensors and nonfinite values for each shared consumer. [Validator](../../../src/temporalcv/metrics/core.py#L80) · [MAE](../../../src/temporalcv/metrics/core.py#L106)

### STAT-11 · High · The primary SPA p-value recenters around an observed advantage

For a single superior competitor, the bootstrap code subtracts the observed mean loss advantage, computes the bootstrap statistic, then *adds the positive observed statistic back*. Comparing that sum to the observed statistic largely measures how often the centered bootstrap fluctuation is positive. The resulting primary p-value stays near .5 even for an overwhelming advantage. The variance helper already returns the variance of the sample mean, so the extra square-root-of-n in the reported studentized statistic also needs review. [Observed statistic](../../../src/temporalcv/statistical_tests.py#L3325) · [Null construction](../../../src/temporalcv/statistical_tests.py#L3360) · [Hansen's paper](https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Hansen.pdf)

I compared the same loss vectors against arch 9.0.0. In each simulation a candidate’s loss lies between 0.1 and 0.2 while benchmark loss lies between 1 and 2, so the candidate wins on *every* observation. For n=50, 200 and 1,000, temporalcv’s primary `pvalue` was .4985, .4895 and .5105. Its `pvalue_consistent` was zero on all three, as were all three of arch’s bootstrap p-values (zero exceedances in 999 replicates). This comparison tests the public default interpretation, without requiring the two implementations to draw identical bootstrap indices. [arch SPA documentation](https://arch.readthedocs.io/en/stable/multiple-comparison/generated/arch.bootstrap.SPA.html)

```python
import numpy as np
from arch.bootstrap import SPA
from temporalcv.statistical_tests import spa_test

rng = np.random.default_rng(20261208)
for n in (50, 200, 1000):
    baseline = rng.uniform(1, 2, n)
    candidate = .1 * rng.uniform(1, 2, n)
    observed = spa_test(baseline, {"candidate": candidate}, loss="absolute",
                        block_size=4, random_state=7, n_bootstrap=999)
    reference = SPA(baseline, candidate, block_size=4, reps=999, seed=7)
    reference.compute()
    print(n, observed.pvalue, observed.pvalue_consistent, reference.pvalues)
```

**Acceptance.** Map each of the three outputs to the paper’s recentering rule and document which drives the default decision. Validate lower/consistent/upper ordering, power for a superior model, behavior with additional poor models, and size under an equal-loss null. Include same-input comparison with an independent implementation.

## Narrower findings and assumptions

| ID | Evidence and consequence | Acceptance |
|---|---|---|
| STAT-07 · Medium | `newey_west_se(...).bandwidth` and `compute_block_length(n)` gave 3, 4 and 9 at n=64, 125 and 1000, where floor(cuberoot(n)) is 4, 5 and 10. The adjacent upper values gave 4, 5 and 10. The same floor-by-floating-point expression appears in reality-check/SPA and bagging defaults. [HAC](../../../src/temporalcv/hac.py#L355) · [Bootstrap CI](../../../src/temporalcv/inference/block_bootstrap_ci.py#L132) · [SPA](../../../src/temporalcv/statistical_tests.py#L3335) · [Open issue 59](https://github.com/brandon-behring/temporalcv/issues/59) | Check exact integer boundaries across affected defaults. Verify the chosen m satisfies m³ ≤ n < (m+1)³ using integer arithmetic. |
| STAT-08 · Medium | Binned Murphy components are reported alongside an unbinned Brier score. With probabilities [.01,.09] and outcomes [0,1], raw Brier = 0.4141. Reliability − resolution + uncertainty = 0.4525. Distinct predictions occupy a single bin. [Binning](../../../src/temporalcv/metrics/event.py#L245) · [Raw score](../../../src/temporalcv/metrics/event.py#L376) | Label the discretized decomposition and expose the binning gap if users need an identity, or group exact forecast levels. Test multiple distinct probabilities within one bin. |
| STAT-09 · Medium | `gate_signal_verification` uses an expanding-window internal splitter with the default horizon and offers no horizon argument for multi-step labels. Block permutations preserve within-block ordering while breaking other dependence. Its reported p-value is conditional on that null construction. At 19 shuffles the smallest possible p is exactly .05, so the documented advice about reaching p < .05 is one draw short. [CV helper](../../../src/temporalcv/gates.py#L273) · [Resolution warning](../../../src/temporalcv/gates.py#L527) · [Decision](../../../src/temporalcv/gates.py#L666) | Expose or document the split design and horizon, require the null to be stated, and test strict thresholds with 19/20 and 99/100 draws. Explain how genuine lag signal also triggers investigation. |
| STAT-10 · Medium | MC-SS computes its default move threshold on the supplied actuals. Volatility labels derive percentile cutoffs from the full series and the docstring warns about walk-forward use. These are descriptive labels whose membership can change if future observations are appended. [MC-SS](../../../src/temporalcv/persistence.py#L443) · [Volatility regimes](../../../src/temporalcv/regimes.py#L106) | In the prospective example, estimate cutoffs on past training data, reuse them on later folds, and report stratum counts alongside skill. Provide a callable way to apply frozen volatility thresholds. |

## Independent checks that passed

- **Temporal separation.** I enumerated 48 configurations of `WalkForwardCV` with n in {80,120}, horizon in {1,3,5}, extra gap in {0,2}, expanding or 15-row sliding windows, test size in {1,5} and three splits. All 144 returned folds gave `test[0] - train[-1] - 1 == horizon + extra_gap` and the requested test size. [Splitter](../../../src/temporalcv/cv.py#L683)
- **Newey–West standard errors.** On 100 standard-normal observations from `default_rng(20261208)`, temporalcv’s mean-mode standard errors agreed to 15 decimals with the square root of `statsmodels.stats.sandwich_covariance.cov_hac(OLS(y, ones).fit(), nlags=b, use_correction=False)[0,0]` at bandwidths 0, 1, 4 and 8. For bandwidth 4, both were 0.064728493489. This tests the explicit-bandwidth Bartlett path independently of the automatic bandwidth issue. [Mean-mode implementation](../../../src/temporalcv/hac.py#L537)
- **Pinball loss.** Using the next two 100-element standard-normal vectors from that generator as actuals and predictions, temporalcv matched scikit-learn’s `mean_pinball_loss` at levels .1, .5 and .9. Values were 0.5232300585, 0.5413402484 and 0.5594504384. [Quantile score](../../../src/temporalcv/metrics/quantile.py#L58)

## Method-family coverage

| Family | Evidence examined | Boundary of this review |
|---|---|---|
| Rolling, expanding, blocked, nested and cross-fit CV | Walk-forward builds positional indices with a horizon-derived gap. Cross-fit skips early observations without training history. The financial splitters purge sample intervals and can train on both sides of a test block. [Walk-forward contract](../../../src/temporalcv/cv.py#L668) · [Cross-fit invariants](../../../tests/property/test_crossfit_residualize_invariants.py) · [Purging](../../../src/temporalcv/cv_financial.py#L219) | Explicitly distinguish forecasting from retrospective purged splitting. Check feature publication time, revisions, delayed labels and irregular timestamps in application-specific validation. Position ordering alone cannot verify them. |
| Statistical tests and inference | DM/HAC received independent R-vector checks. Self-normalization, absolute-loss CW and wild intervals received direct probes. A same-input SPA comparison checked strong-alternative power. PT has analytic examples, GW tests conditional predictive ability, and multi-model comparisons apply Bonferroni. Horizon-wise significance, encompassing, reality check and SPA require distinct interpretation. [PT tests](../../../tests/known_answer/test_pt_paper_values.py) · [GW](../../../src/temporalcv/statistical_tests.py#L970) · [Comparison adjustment](../../../src/temporalcv/statistical_tests.py#L1984) | The GW, PT and encompassing alternatives and the full family of SPA null designs did not receive independent replication. Extend same-input reference cases before advertising general parity. Clustered-panel DM inference needs a separate design. |
| Adaptive, split and bootstrap uncertainty | Holdout scoring in `walk_forward_conformal` separates initial calibration points. Block bootstrap tests exercise dependent resampling. Conformal and wild-bootstrap claims have counterexamples above. [Holdout scoring](../../../src/temporalcv/conformal.py#L1398) · [Moving blocks](../../../src/temporalcv/inference/block_bootstrap_ci.py#L181) | Separate exchangeable marginal, long-run online, rolling empirical and post-selection coverage claims. Measure width as well as coverage. |
| Accuracy, financial, event, asymmetric, quantile and volatility-weighted scores | Reviewed score definitions and their tests. Training scale, event support, asymmetric cost conventions and target units determine interpretation. Event Brier and MAE received numerical probes. [Scoring API](../../../src/temporalcv/metrics/__init__.py) · [Quantile tests](../../../tests/test_metrics_quantile.py) · [Financial tests](../../../tests/test_metrics_financial.py) | A correct MAE on one level scale cannot support a scale-free comparison across heterogeneous series. Evaluate probabilistic scores on actual probability forecasts. |
| Lag, stationarity, regimes, changepoints and diagnostics | Common-sample lag selection, opposing ADF/KPSS nulls, optional PP/PELT, seeded shifts, gap sensitivity and DM influence diagnostics each have dedicated implementations. [Stationarity](../../../src/temporalcv/stationarity.py#L346) · [Change tests](../../../tests/test_changepoint.py) · [Influence](../../../src/temporalcv/diagnostics/influence.py#L83) | Refit data-driven transformations on each training fold. Retrospective segmentation and sensitivity rankings are exploratory. Test power near a unit root or a small break separately. |
| Simulators, bagging, validators and gates | Seeded AR/ARMA generation, block/stationary resampling, STL residual bagging, synthetic AR(1) checks and feature validation give controlled diagnostic cases. [Simulators](../../../src/temporalcv/simulators.py#L109) · [Residual bootstrap](../../../src/temporalcv/bagging/strategies/residual_bootstrap.py) · [Synthetic test](../../../tests/validation/test_synthetic_ar1.py) | Simulations support claims for the specified generating process. Empirical thresholds and volatility regimes need observed false-alarm rates before deployment in a new domain. |
