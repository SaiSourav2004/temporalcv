# `dm_test` at a horizon above 1: the variance with unit weights

Evidence for the repair of C04 STAT-07 (issue #123) and of C06 TEST-01 (issue #87), both
decided by experiments E1 and E13 of the audit of 2026-12-08
([16](../../2026-12-08/16_cross_audit_synthesis.md)).

## What changed

- **Release 2.5.0:** the variance of the mean loss differential used the autocovariances up
  to lag `h − 1` with Bartlett weights `1 − k/h`, each divided by `n − k`.
- **This branch:** the same autocovariances with weight one, each divided by `n`. This is
  the default of R's `forecast::dm.test` (`varestimator = "acf"`), whose body was read in
  forecast 9.1.0. Where that sum is not positive, Bartlett weights are used for the call,
  with a warning. R repeats its test at `h = 1` there.

## 1. Rejection rates when the hypothesis holds

`size_2.5.0.out` and `size_branch.out` are the output of the audit's own script, unchanged,
run against each source tree:

```bash
cd docs/audits/2026-12-08/evidence/multistep
PYTHONPATH=<source tree> python e1_dm_size.py
```

The column `M1_tcv` is `dm_test` itself; the other columns are the script's own estimators
and do not depend on the source tree. Two-sided test at 5%, 20,000 samples per cell
(standard error 0.0015), loss differential a moving average of order `h − 1` in three
designs.

| | `dm_test`, 2.5.0 | `dm_test`, this branch |
|---|---|---|
| The 27 cells with n = 50, 100, 200 and h = 2, 4, 8 | 0.067 to 0.139 | 0.048 to 0.121 |
| The 6 cells with n = 1,000 | 0.072 to 0.108 | 0.049 to 0.053 |
| Mean distance from 0.05 over the 27 cells | 0.046 | 0.017 |

- On this branch `dm_test` equals the script's `M2_rect` column in all 33 cells: that
  column is the estimator the audit recommended, computed by the script.
- `size_2.5.0.out` equals the audit's stored `e1_dm_size.out` in every column.
- **What remains.** With few observations for each step of the horizon the test rejects too
  often: 0.070 to 0.075 at n = 50 and h = 4, 0.079 to 0.081 at n = 100 and h = 8, and 0.105 to
  0.121 at n = 50 and h = 8. Every estimator in the study does so in those cells. The
  docstring of `dm_test` carries the table.
- The fallback to Bartlett weights fired in at most 1.29% of the samples of a cell (n = 50,
  h = 8, squared errors) and in none with n = 200 or more (column `M2_fb`).

## 2. Equality with R on shared data

`tests/cross_validation/r_reference` holds twelve pairs of error series, and what R 4.5.2
with forecast 9.1.0 returned for them at h = 1, 2, 4 and 8, for two losses and three
alternatives: 288 rows. The data go to R as hexadecimal floats, and the generator checks that
R read every number bit for bit.

```bash
PYTHONPATH=<source tree> python docs/audits/evidence_2.6.0/dm_multistep/r_parity.py <label>
```

Largest absolute difference from R's default, over the 270 rows where R's variance estimate
is positive (`r_parity_2.5.0.out`, `r_parity_branch.out`):

| h | Rows | Statistic, 2.5.0 | Statistic, this branch | p-value, 2.5.0 | p-value, this branch |
|---|---|---|---|---|---|
| 1 | 72 | 7.1e-15 | 7.1e-15 | 3.9e-16 | 3.2e-16 |
| 2 | 66 | 0.588 | 3.6e-15 | 0.074 | 5.6e-16 |
| 4 | 66 | 0.220 | 1.1e-14 | 0.076 | 3.9e-16 |
| 8 | 66 | 3.456 | 7.1e-15 | 0.111 | 6.7e-16 |

- On the 18 rows of the case built to make R's variance negative, this branch warns in every
  row and equals R's `varestimator = "bartlett"` to 1.2e-13 in the statistic.
- The audit's five data sets (`e1_ds1` to `e1_ds5` in the reference) are among the twelve.
  R's statistics for them are those the audit recorded with forecast 9.0.2.

## Not measured

- Power. The audit left it open, and so does this record.
- `cw_test` at a horizon above 1, which still uses Bartlett weights with the same
  small-sample factor.
