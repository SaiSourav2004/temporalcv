# Evidence for the gate fixes of 2.6.0

Three gates HALTed forecasts that were correct. Each script here measures how often, on a
simulation with a stated design, and runs unchanged on release 2.5.0 and on the fixed source,
so the two outputs can be read side by side.

| Issue | Audit finding | Gate | Script | Outputs |
|---|---|---|---|---|
| [#132](https://github.com/brandon-behring/temporalcv/issues/132) | C05 CVG-10 | `gate_residual_diagnostics` | `residual_mean_test.py`, `mean_test_candidates.py` | `residual_mean_test_2.5.0.out`, `residual_mean_test_branch.out`, `mean_test_candidates.out` |
| [#128](https://github.com/brandon-behring/temporalcv/issues/128) | C05 CVG-08, C16 E7 | `gate_theoretical_bounds` | `theoretical_bounds_oracle.py` | `theoretical_bounds_oracle_2.5.0.out`, `theoretical_bounds_oracle_branch.out` |
| [#113](https://github.com/brandon-behring/temporalcv/issues/113) | C05 CVG-09 | `gate_suspicious_improvement`, `run_gates_stratified` | `suspicious_improvement_oracle.py` | `suspicious_improvement_oracle_2.5.0.out`, `suspicious_improvement_oracle_branch.out` |

`designs.py` holds the series generators the scripts share.

## How to run

From this folder, with the release to measure importable:

```bash
python residual_mean_test.py            > residual_mean_test_<release>.out
python mean_test_candidates.py          > mean_test_candidates.out
python theoretical_bounds_oracle.py     > theoretical_bounds_oracle_<release>.out
python suspicious_improvement_oracle.py > suspicious_improvement_oracle_<release>.out
```

- Each script takes the number of series per cell as an optional argument. The stored outputs
  use the defaults: 20,000, 10,000, 20,000 and 4,000.
- Seeds are fixed in each script, and a replicate's generator is seeded by the script's seed, the
  cell and the replicate number. A rerun gives the same numbers.
- The scripts use every core. `theoretical_bounds_oracle.py` is the largest: with 4,000 series
  per cell it took about two minutes on 128 cores, and its default is five times that.
- The files named `_2.5.0.out` were made with the source of the `v2.5.0` tag on `PYTHONPATH`, and
  the files named `_branch.out` with the source of the fix. **Both print `temporalcv 2.5.0` in
  their first line**, because the version number changes only at the release; the second line of
  two of the outputs says whether the new keyword exists.
- `mean_test_candidates.py` needs the fixed source, because one of its five tests is the gate's.

## What the outputs show

### `gate_residual_diagnostics`: HALT rate on zero-mean AR(1) residuals

Level 5%, 20,000 series per cell. Only the test of the mean can HALT with the default flags.

| Rows | Coefficient | 2.5.0 | Fixed |
|---|---|---|---|
| 200 | 0.0 | 4.9% | 5.5% |
| 200 | 0.3 | 14.7% | 5.5% |
| 200 | 0.6 | 32.5% | 6.0% |
| 200 | 0.9 | 65.7% | 7.2% |
| 500 | 0.9 | 65.5% | 6.1% |
| 50 | 0.9 | 68.4% | 12.8% |

- **The fixed test is still oversized near a unit root and in short samples**: 7.2% at
  coefficient 0.9 with 200 rows and 12.8% with 50 rows, against a level of 5%.
- `mean_test_candidates.out` compares five tests on the same design. At coefficient 0.9 with 200
  rows they rejected in 65.7% (one-sample t), 34.7% (`newey_west_se`), 10.4%
  (`newey_west_se(prewhiten=True)`), 9.4% (self-normalized) and 7.4% (the intercept of an
  autoregression, which the gate uses) of 10,000 series.
- The column "power at 3 s.e." shifts the residuals by three standard errors of their mean: the
  fixed gate HALTs 84%, 81% and 72% of such series at coefficients 0, 0.6 and 0.9 with 200 rows.

### `gate_theoretical_bounds`: HALT rate on the forecast whose errors are the innovations

20,000 series per cell. The first rows are `y_train`; the MAE is over the test rows.

| Series (training + test rows) | 2.5.0 | Fixed, with `n_test` | Fixed, without |
|---|---|---|---|
| Gaussian AR(1), 100 + 100 | 13.3% to 14.2% | 0.2% | 0.8% to 1.0% |
| Laplace AR(1), 100 + 100 | 50.3% to 50.7% | 0.4% to 0.5% | 2.0% to 2.2% |
| Student t(3) AR(1), 2,000 + 2,000 | 93.5% to 93.7% | 0.0% | 0.0% |
| AR(2), 1.2 and −0.5, 500 + 500 | 76.2% | 0.0% | 0.0% |
| Gaussian AR(1), 1,000 + 50 | 17.1% | 0.4% | 10.6% |
| A model with a regressor, 500 + 500 | 100.0% | 99.6% | 99.6% |
| Leak (errors halved), AR(1), 100 + 100 | 100.0% | 99.6% | 99.8% |

- The last column of the output sets `tolerance=1`, which leaves the sampling margin alone. The
  rate is 2.7% to 4.7% in the autoregressive cases, against the margin's level of 5%.
- **Not fixed, by design**: the bound is for a forecast from the series' own past. The correct
  model of `y = 0.8 x + 0.6 e` that uses `x` is HALTed as before.
- A leak is HALTed slightly less often than before (99.6% to 99.9%, from 100%): the price of the
  margin, and of the WARN when the residuals of the fit are autocorrelated.

### `gate_suspicious_improvement`: HALT rate on the conditional mean, against persistence

4,000 series per cell.

| Series | 2.5.0 call | With `actuals` | Stratified report, 2.5.0 | Stratified report, fixed |
|---|---|---|---|---|
| AR(1) 0.0, 500 rows | 100.0% | 0.0% | 100.0% | 0.0% (WARN 4.3%) |
| AR(1) 0.3, 500 rows | 37.4% | 0.0% | 85.2% | 0.0% (WARN 0.2%) |
| AR(1) 0.5, 500 rows | 0.0% (WARN 98.6%) | 0.0% (WARN 0.0%) | 2.9% | 0.0% (WARN 0.0%) |
| AR(1) 0.9, 500 rows | 0.0% | 0.0% | 0.0% | 0.0% |
| AR(1) 0.0, 200 rows | 99.8% | 0.0% | 100.0% | 0.1% (WARN 15.6%) |
| AR(2), 1.2 and −0.5, 500 rows | 17.5% | 0.0% | 76.6% | 0.0% (WARN 10.3%) |
| AR(1) 0.5, two steps ahead, 500 rows | 68.3% | 0.0% | not run | not run |
| Leak (errors halved), every case | 100.0% | 100.0% | 100.0% | 100.0% |

- **The call without `actuals` is unchanged**: the gate cannot know the persistence of a series
  it is not given.
- The stratified report still WARNs for the conditional mean in up to 15.6% of short series: a
  regime is a subset of the rows, each is judged against the expectation for the whole series,
  and the report takes the worst of three.

## What is not shown

- Every series is a linear autoregression with independent innovations. Nothing here measures
  the gates on series with changing variance, a trend, a season or a structural break.
- No real data set is used.
- The leak is one design: a forecast with half its weight on the outcome. A weaker leak is
  caught less often, and by how much was not measured.
