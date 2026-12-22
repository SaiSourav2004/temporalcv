# Evidence for the gate fixes of 2.6.0

Three gates HALTed forecasts that were correct. Each script here measures how often, on a
simulation with a stated design, and runs unchanged on release 2.5.0 and on the fixed source,
so the two outputs can be read side by side. Every rate quoted in a docstring, on the API page or
in the changelog for these gates is a number in one of the stored outputs, rounded half up to one decimal of a percent.

| Issue | Audit finding | Gate | Scripts | Outputs |
|---|---|---|---|---|
| [#132](https://github.com/brandon-behring/temporalcv/issues/132) | C05 CVG-10 | `gate_residual_diagnostics` | `residual_mean_test.py`, `mean_test_candidates.py`, `adequacy_test_candidates.py` | `residual_mean_test_2.5.0.out`, `residual_mean_test_branch.out`, `mean_test_candidates.out`, `adequacy_test_candidates.out` |
| [#128](https://github.com/brandon-behring/temporalcv/issues/128) | C05 CVG-08, C16 E7 | `gate_theoretical_bounds` | `theoretical_bounds_oracle.py`, `theoretical_bounds_short_test.py` | `theoretical_bounds_oracle_2.5.0.out`, `theoretical_bounds_oracle_branch.out`, `theoretical_bounds_short_test_2.5.0.out`, `theoretical_bounds_short_test_branch.out` |
| [#113](https://github.com/brandon-behring/temporalcv/issues/113) | C05 CVG-09 | `gate_suspicious_improvement`, `run_gates_stratified` | `suspicious_improvement_oracle.py` | `suspicious_improvement_oracle_2.5.0.out`, `suspicious_improvement_oracle_branch.out` |

`designs.py` holds what the scripts share: the series generators, the seeding, and the rule for
warnings.

## How to run

From this folder, with the source to measure importable. `release` names the output file; it is
`2.5.0` for the source of the `v2.5.0` tag and `branch` for the fixed source.

```bash
release=branch
python residual_mean_test.py            > "residual_mean_test_${release}.out"
python theoretical_bounds_oracle.py     > "theoretical_bounds_oracle_${release}.out"
python theoretical_bounds_short_test.py > "theoretical_bounds_short_test_${release}.out"
python suspicious_improvement_oracle.py > "suspicious_improvement_oracle_${release}.out"
python mean_test_candidates.py          > mean_test_candidates.out      # fixed source only
python adequacy_test_candidates.py      > adequacy_test_candidates.out  # fixed source only
```

- **Which source was measured.** The first line of an output gives the version, which changes
  only at a release (so **both sources print `temporalcv 2.5.0`**), and a digest of the code of
  `gates.py`: 12 hexadecimal digits of the SHA-256 of its syntax tree without the docstrings. The
  digest changes with a statement and not with a comment or a docstring, and it depends on the
  Python version, which the line also gives. The second line says which keywords the source has.
- **Series per cell.** Each script takes the number as an optional argument. The stored outputs
  use the defaults: 20,000 (residual test, both bounds scripts), 4,000 (improvement gate and
  adequacy candidates) and 10,000 (mean-test candidates). The last line of an output gives the
  standard error of a rate of 0.05 at that number.
- **Seeds.** A replicate's generator is seeded by the script's seed, the index of the cell and
  the replicate number. A rerun gives the same numbers on any number of cores.
- **Warnings.** Every warning raised inside a replicate is an error, except the notices the gates
  give on purpose (a missing `n_test` or `actuals`, and the two about `tolerance`). A replicate
  whose threshold is not finite is an error too. A stored output therefore comes from a run in
  which no arithmetic warning occurred.
- **Time.** The scripts use every core. On a busy machine with 128 cores
  `theoretical_bounds_oracle.py` took 16 minutes on the fixed source and the others under two.

## What the outputs show

"Best" is the forecast with the smallest expected absolute error given the series' own past, and
"leak" a forecast with half its weight on the outcome, so that its errors are half the best
forecast's.

### `gate_residual_diagnostics`: HALT on residuals whose mean is zero

Level 5%, 20,000 series per cell. With the default flags only the test of the mean can HALT.
"Inconclusive" is the share of series in which the fixed gate says that the mean cannot be tested
and gives WARN.

| Residuals | Rows | 2.5.0 HALT | Fixed HALT | Inconclusive |
|---|---|---|---|---|
| AR(1), coefficient 0, 0.3, 0.6, 0.9 | 200 | 4.9%, 14.7%, 32.5%, 65.7% | 5.5%, 5.5%, 5.9%, 7.1% | 0.2%, 0.2%, 0.3%, 16.6% |
| the same | 500 | 4.8%, 14.8%, 32.8%, 65.5% | 5.0%, 5.1%, 5.3%, 6.0% | 0.2%, 0.2%, 0.2%, 0.3% |
| the same | 50 | 5.0%, 15.0%, 32.8%, 68.4% | 6.6%, 8.8%, 7.7%, 7.5% | 2.1%, 4.6%, 16.2%, 83.9% |
| Random walk | 200 | 94.5% | 4.8% | 94.3% |
| Centred line plus noise | 200 | 0.0% | 0.0% | 100.0% |
| Season of 12, coefficient 0.8 | 240 | 46.3% | 0.0% | 100.0% |
| the same with `max_lag=12` | 240 | 47.0% | 4.9% | 90.9% |
| the same with `max_lag=12` | 480 | 49.3% | 6.8% | 76.4% |
| Weekly season, coefficient 0.9 | 50 | 44.4% | 3.9% | 95.0% |
| Weekly season, coefficient 0.9 | 200 | 60.1% | 5.0% | 92.1% |
| Errors of a three-step forecast | 200 | 25.7% | 3.2% | 32.9% |
| Exponential noise | 50 | 6.4% | 7.1% | 2.9% |
| Switching standard deviation | 200 | 4.9% | 5.2% | 2.2% |
| GARCH(1,1) | 200 | 4.9% | 5.3% | 0.9% |
| Mean −1 in the first half, +1 in the second | 200 | 0.6% | 0.0% | 97.9% |

- **Still oversized in short samples**: 6.6% to 8.8% with 50 rows, and 7.1% at coefficient 0.9
  with 200 rows, against a level of 5%.
- **Power.** The column "power" shifts AR(1) residuals by three standard errors of their mean
  (the exact standard error of the mean of an AR(1), not the asymptotic one). The fixed gate HALTs
  84%, 83%, 81% and 66% of such series of 200 rows, and 81%, 76%, 65% and 16% of series of 50
  rows: persistent residuals of a short sample are mostly inconclusive. The same column for 2.5.0
  (83% to 100%) is not power at a level of 5%, because its test rejects up to 68% of series
  whose mean is zero.
- **A real bias**: AR(1) residuals with coefficient 0.8 and mean 0.5, 300 rows, are HALT in 38.7%
  (2.5.0: 86.9%). Multiplying them by 1e8 or 1e-15 changes the status of no series.
- The three tests of the gate are not corrected for one another: Gaussian white noise is WARN or
  HALT in 14.5% of series of 200 rows (2.5.0: 14.0%) and in 17.2% of series of 50 rows.

`mean_test_candidates.out` compares five tests of the mean, and the gate, on the AR(1) design
(10,000 series). At coefficient 0.9 with 200 rows they rejected in 65.7% (one-sample t), 34.7%
(`newey_west_se`), 10.4% (`newey_west_se(prewhiten=True)`), 9.4% (self-normalized), 7.4% (the
intercept of an autoregression) and 7.4% (the gate, which adds the two checks); with 50 rows in
68.0%, 49.3%, 22.9%, 19.7%, 13.0% and 7.6%.

`adequacy_test_candidates.out` compares two tests of "the autoregression leaves no lags out"
(4,000 series): the Ljung–Box test of its residuals with the degrees of freedom reduced by the
order, and the F test that further lags add nothing, which the gates use at the 1% level.

| Case | Ljung–Box at 5%, 1% | F test at 5%, 1% |
|---|---|---|
| The lags are enough: season of 12 fitted with 12 lags, 150 to 1,000 rows | 23.8% to 24.5%, 6.6% to 8.3% | 3.1% to 4.4%, 0.5% to 0.9% |
| The lags are enough: AR(1), AR(2), white noise | 2.0% to 2.8%, 0.3% to 0.5% | 0.6% to 1.7%, 0.1% to 0.3% |
| Lags are left out: season of 12 (0.8), 10 lags | 100.0%, 100.0% | 100.0%, 100.0% |
| Lags are left out: season of 12 (0.3), 480 rows | 99.3%, 96.4% | 99.1%, 95.7% |
| Lags are left out: weekly season, 60 rows | 93.8%, 84.9% | 89.0%, 74.7% |

The Ljung–Box test rejects a correct seasonal fit in a quarter of series at 5%, because its
chi-square approximation is poor when the fit has many coefficients that are zero.

### `gate_theoretical_bounds`: the best forecast and the leak

20,000 series per cell. The first rows are `y_train`; the MAE is over the test rows. "2.5.0" is
the call `gate(mae, y_train)`; the other columns pass `n_test`.

| Series, training + test rows | Forecast | 2.5.0 HALT | Fixed: HALT | WARN | Fixed without `n_test`: HALT |
|---|---|---|---|---|---|
| Gaussian AR(1), 100 + 100 | best | 13.3% to 14.2% | 0.2% to 0.3% | 0.0% | 1.0% to 1.3% |
| Gaussian AR(1), 2,000 + 2,000 | best | 0.0% | 0.0% | 0.0% | 0.0% |
| Laplace AR(1), 100 + 100 | best | 50.3% to 50.7% | 0.4% to 0.6% | 0.0% | 2.3% to 2.6% |
| Laplace AR(1), 2,000 + 2,000 | best | 66.4% to 67.2% | 0.0% | 0.0% | 0.0% |
| Student t(3) AR(1), 100 + 100 | best | 55.7% to 57.2% | 0.3% to 0.4% | 0.0% | 2.1% to 2.2% |
| Student t(3) AR(1), 2,000 + 2,000 | best | 93.5% to 93.7% | 0.0% | 0.0% | 0.0% |
| AR(2), 1.2 and −0.5, 500 + 500 | best | 76.2% | 0.0% | 0.0% | 0.0% |
| AR(3), 150 + 100 | best | 41.5% | 0.1% | 0.0% | 1.3% |
| Random walk, 150 + 100 | best | 12.7% | 0.2% | 0.0% | 1.5% |
| Gaussian AR(1), 1,000 + 50 | best | 17.1% | 0.4% | 0.0% | 11.1% |
| AR(1), exponential innovations, 500 + 500 | best | 65.2% | 0.1% | 0.0% | 0.5% |
| Zeros and ones (37.5% ones), 500 + 500 | best | 10.2% | 0.2% | 0.0% | 1.1% |
| AR(1) and AR(2), 100 + 100 to 1,000 + 50 | leak | 100.0% | 97.3% to 98.7% | 1.4% to 2.6% | 97.4% to 98.7% |
| Season of 12 (0.8), 150 + 100, default `max_lag` | best | 99.7% | 0.0% | 67.7% | 0.0% |
| Season of 12 (0.8), 150 + 100, default `max_lag` | leak | 100.0% | 0.0% | 100.0% | 0.0% |
| the same with `max_lag=12` | best | 99.7% | 0.1% | 0.0% | not run |
| the same with `max_lag=12` | leak | 100.0% | 97.3% | 2.7% | not run |
| Season of 12 (0.8), 480 + 480, default `max_lag` | best | 100.0% | 0.0% | 100.0% | 0.0% |
| the same with `max_lag=12` | leak | 100.0% | 98.0% | 2.0% | not run |
| Weekly season (0.8), 100 + 100 | best | 98.7% | 0.1% | 0.0% | 0.6% |
| Weekly season (0.8), 60 + 60 (6 lags fit) | best | 95.1% | 1.6% | 27.7% | 3.9% |
| Weekly season (0.8), 60 + 60 (6 lags fit) | leak | 100.0% | 22.9% | 76.8% | 23.1% |
| Switching standard deviation, 500 + 500 | best | 49.5% | 0.5% | 16.6% | 0.6% |
| Switching standard deviation, 500 + 500 | leak | 99.9% | 0.6% | 97.4% | 0.6% |
| AR(1) with GARCH(1,1), 500 + 500 | best | 33.1% | 0.1% | 10.5% | 0.2% |
| AR(1) with GARCH(1,1), 500 + 500 | leak | 99.9% | 5.5% | 94.2% | 5.5% |
| AR(1), level +3 in mid-training, 500 + 500 | best | 46.7% | 0.1% | 0.0% | 0.8% |
| AR(1), level +3 in mid-training, 500 + 500 | leak | 100.0% | 83.0% | 17.0% | 83.0% |
| `y = 0.8 x + 0.6 e`, a model that uses `x`, 500 + 500 | correct | 100.0% | 98.6% | 1.4% | 98.6% |

- The column "old call" of an output is the call of 2.5.0, `gate(mae, y_train)`, on the source
  that was installed. In the `_2.5.0.out` file it is the rate of release 2.5.0. In the
  `_branch.out` file it is the rate of the fixed gate when `n_test` is not passed (the last
  column above), and with `max_lag` in the label the cell does not apply to it.
- **The level is nominal.** With `tolerance=1`, so that only the sampling margin separates the
  best forecast from the bound, the gate is not PASS in 2.2% to 4.6% of the Gaussian, Laplace
  and Student t(3) series, against a level of 5%; in 17.1% of the series with a level shift; and
  in 30.6% and 27.0% of the series with a switching standard deviation and with GARCH(1,1)
  innovations, which the check of the absolute residuals turns into WARN in most series.
- **A season longer than `max_lag`** is WARN for the best forecast and for the leak. A series
  too short for its season (60 rows of a weekly series) is the design in which the fixed gate
  still HALTs a best forecast in more than 1% of series.
- **Clustered volatility**: a leak is WARN, seldom HALT (0.6% and 5.5%).
- **Not fixed, by design**: the bound is for a forecast from the series' own past. The correct
  model of `y = 0.8 x + 0.6 e` that uses `x` is HALTed as before.
- A change of units (times 1e8, times 1e-12, plus 1e8) changes the status of no series.

`theoretical_bounds_short_test.out` files: 1,000 training rows of independent innovations and
1, 5 or 30 test rows.

| Innovations | Test rows | 2.5.0 HALT | Fixed: HALT | WARN | SKIP | Fixed without `n_test`: HALT |
|---|---|---|---|---|---|---|
| Gaussian | 1 | 53.0% | 0.0% | 0.0% | 53.4% | 50.8% |
| Gaussian | 5 | 41.3% | 0.0% | 1.1% | 0.0% | 37.3% |
| Gaussian | 30 | 23.8% | 0.7% | 0.0% | 0.0% | 17.7% |
| Laplace | 5 | 57.1% | 0.0% | 0.2% | 0.0% | 42.2% |
| Laplace | 30 | 55.1% | 0.6% | 0.0% | 0.0% | 23.1% |
| Exponential less 1 | 30 | 60.2% | 0.5% | 0.0% | 0.0% | 25.7% |
| −1, 0, 1 with probabilities 0.45, 0.10, 0.45 | 1 | 10.3% | 0.0% | 10.2% | 0.0% | 10.1% |
| the same | 5 | 8.4% | 0.0% | 4.3% | 0.0% | 29.7% |
| the same | 30 | 0.0% | 0.4% | 0.0% | 0.0% | 5.7% |

- Below 30 forecasts the fixed gate does not HALT: a MAE below the threshold is WARN, and with
  one forecast the margin is usually wider than the bound and the gate gives SKIP.
- **A call without `n_test` has no margin for the sampling error of `model_mae`.** For the
  three-point innovations it HALTs more often than 2.5.0 did (29.7% against 8.4% with 5 test
  rows), because the Gaussian formula of 2.5.0 put the bound of that series too low. The gate
  warns when `n_test` is missing.

### `gate_suspicious_improvement` and `run_gates_stratified`

4,000 series per cell; the baseline is persistence. "2.5.0 call" is `gate(model_mae,
persistence_mae)`, which gives the same result in both sources (with a `FutureWarning` in the
fixed one). The stratified report takes the worst of its regimes.

| Series, rows | Forecast | 2.5.0 call HALT | With `actuals`: HALT, WARN | Stratified, 2.5.0 HALT | Stratified, fixed: HALT, WARN |
|---|---|---|---|---|---|
| AR(1) 0.0, 500 | best | 100.0% | 0.0%, 0.0% | 100.0% | 0.0%, 0.0% |
| AR(1) 0.3, 500 | best | 37.4% | 0.0%, 0.0% | 85.2% | 0.0%, 0.0% |
| AR(1) 0.5, 500 | best | 0.0% (WARN 98.6%) | 0.0%, 0.0% | 2.9% | 0.0%, 0.0% |
| AR(1) 0.9, 500 | best | 0.0% | 0.0%, 0.0% | 0.0% | 0.0%, 0.0% |
| AR(1) 0.0, 200 | best | 99.8% | 0.0%, 0.0% | 100.0% | 0.0%, 0.0% |
| AR(2), 1.2 and −0.5, 500 | best | 17.5% | 0.0%, 0.0% | 76.6% | 0.0%, 0.0% |
| AR(1) 0.5, two steps ahead, 500 | best | 68.3% | 0.0%, 0.0% | not run | not run |
| AR(1), any coefficient, 200 or 500 | leak | 100.0% | 99.7% to 99.9%, the rest | 100.0% | the same as with `actuals` |
| Season of 12 (0.8), 400 | best | 100.0% | 0.0%, 100.0% | 100.0% | 0.0%, 100.0% |
| Season of 12 (0.8), 400 | leak | 100.0% | 0.0%, 100.0% | 100.0% | 0.0%, 100.0% |
| the same with `max_lag=12` | best | 100.0% | 0.0%, 0.0% | not run | not run |
| the same with `max_lag=12` | leak | 100.0% | 99.3%, 0.7% | not run | not run |
| Weekly season (0.8), 200 | best | 100.0% | 0.0%, 0.0% | 100.0% | 0.0%, 0.1% |
| Weekly season (0.8), 62 | best | 100.0% (3,998 of 4,000) | 4.8%, 78.8% | 100.0% | 15.1%, 81.4% |
| Weekly season (0.8), 62 | leak | 100.0% | 24.1%, 75.9% | 100.0% | 24.1%, 75.9% |
| AR(1) 0.6, exponential innovations, 500 | best | 0.1% (WARN 99.4%) | 0.0%, 0.0% | 78.8% | 0.0%, 0.0% |
| Zeros and ones (10% ones), 500 | forecast 0 | 100.0% | 0.0%, 0.0% | 100.0% | 2 and 1 of 4,000 series |
| Switching standard deviation, 500 | best | 100.0% | 0.0%, 0.0% | 100.0% | 0.0%, 0.0% |
| Switching standard deviation, 500 | leak | 100.0% | 96.2%, 3.8% | 100.0% | 96.2%, 3.8% |
| AR(1) 0.5 with GARCH(1,1), 500 | leak | 100.0% | 97.1%, 2.9% | 100.0% | 97.1%, 2.9% |
| AR(1) 0.5, level +3 at row 250, 500 | best | 0.0% (WARN 98.8%) | 0.0%, 0.0% | 5.1% | 0.0%, 1.6% |
| AR(1) 0.5, level +3 at row 250, 500 | leak | 100.0% | 84.2%, 15.9% | 100.0% | 84.2%, 15.9% |
| Random walk, 5 or 12 steps ahead, 31 or 60 rows per step | persistence | 0.0% | 0.0%, 0.0% | not run | not run |
| Random walk, 5 or 12 steps ahead | leak | 100.0% | 99.7% to 99.9%, the rest | not run | not run |
| White noise, 5,000, regimes by the size of the previous value | forecast 0 | 100.0% | 0.0%, 0.0% | 100.0% | 0.0%, 0.0% |
| the same, a leak in the SMALL regime only | leak | 0.0% | 0.0%, 0.0% | 100.0% | 99.7%, 0.3% |

- **The call without `actuals` is unchanged**: the gate cannot know the persistence of a series
  it is not given. It now says so with a `FutureWarning`.
- **A season longer than `max_lag`** is WARN for the best forecast and for the leak: the gate
  says that it cannot tell. With `max_lag` at the season the two are told apart.
- **A series too short for its season** (62 rows of a weekly series, which leave 6 lags) is the
  one design here in which the fixed gate still HALTs a best forecast in more than 1% of series.
- **A leak in one regime only**, where the forecast as a whole is no better than persistence, is
  invisible to the gate on the whole series and found by the stratified report. In 2.5.0 the
  stratified report was HALT for it too, as it was for the forecast without a leak.
- A change of units (times 1e8, times 1e-14, plus 1e8) changes the status of no series.

## What is not shown

- No real data set is used: every series is simulated, and the best forecast is known.
- The leak is one design: a forecast with half its weight on the outcome. A weaker leak is
  caught less often, and by how much was not measured.
- Seasons are pure seasonal autoregressions with one coefficient. A season on top of short-run
  dynamics, a moving-average season and a deterministic season were not measured.
- The break is one design: a level shift of 3 innovation standard deviations in the middle of
  the rows. A trend in the series given to the improvement gate or the bounds gate was not
  measured.
- The gates were not measured on series with missing rows or with rows that are not equally
  spaced; they assume consecutive rows.
