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
  - "Not positive" includes a sum too close to zero to be told from it at the precision of
    the losses. Each error is taken as known to one unit in its last place. The loss
    differential of a period is then known to `6ε(e1² + e2²)` with squared loss and to
    `2ε(|e1| + |e2|)` with absolute loss (ε = 2⁻⁵²), and exactly where the two errors are
    equal in size. Below 2⁻¹⁰²² the last place of a float is 2⁻¹⁰⁷⁴ whatever its size: an
    error is taken as known to the larger of ε|e| and 2⁻¹⁰⁷⁴, which are equal at 2⁻¹⁰²², so
    the precision has no jump there. The threshold `T` is how far
    those uncertainties could lower the sum: a bound through the Cauchy–Schwarz inequality,
    and where that does not settle the sign, a bound through the gradient of the sum, which
    is far closer for a series that alternates. A Bartlett sum, and any sum at `h = 1`, is a
    positive semidefinite form, which the second-order part of a change can raise but not
    lower. The rounding of the function's own arithmetic is bounded separately (`R`).
    Where the computed sum is within `R` of `T`, or `R` is more than 2⁻²⁰ of the sum, the
    sum is computed again in exact integer arithmetic.
  - The loss differential is computed as `(e1 − e2)(e1 + e2)` for squared loss, after the
    errors are divided by a power of two: equal losses give exactly zero, in any unit. Where
    a product would lose digits to underflow while `|e1| ≠ |e2|`, the power of two is that
    of the largest error whose loss differs, so that an equal loss far larger than the
    others cannot erase them.
  - Series built to cancel or to sit at the threshold are pinned in
    `tests/known_answer/test_dm_multistep_reference.py`: an exact zero in eight units, a long-run
    variance of 1/16 beside a variance of 4.4e12 (used), a zero that the rounded mean made positive,
    a sum that one unit in the last place moves past zero, losses that differ only in their
    last digits, the same decision in another unit and in reversed time, differentials far
    below the errors whose variation the errors still fix, errors at both ends of the
    floats, subnormal errors that differ in their last place, the same decision on both
    sides of 2⁻¹⁰²², products below the smallest float in one unit only, an equal loss far
    larger than the others, and the same result under `np.errstate(under="raise")`, also
    for errors in long double.
  - The mean is removed in two passes for both variance methods: the self-normalizer of
    values that agree in most digits was decided by the rounding of a mean of one pass.
  - `compute_dm_influence` uses the same differential, the same centring and the same
    variance. The block sums are compensated. Where one mean is within the precision of
    every block's sum (the uncertainty of its losses and the rounding of the sum), every
    score is zero: the blocks' losses are equal up to their precision. Otherwise, where a
    block's centred sum is within the error of the mean of two passes, the values are
    centred again on a mean to twice the precision of a float, the rounding of each
    subtraction kept. The flags compare the scores relative to the largest centred sum, and
    each returned score is formed from its own centred sum, so that none vanishes on the way.
    A block of one value, the last block included, is its own sum, with no rounding. A flag
    whose score is within the precision of the threshold is not decided by the data, and
    can differ with the order of the values in a block; so is every flag where the scores of
    some blocks are within their precision of any value near zero.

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

The label is typed by whoever runs the script. The second line of each output is not: it is
the start of the SHA-256 of the `statistical_tests.py` that was imported (`cb2b9069df64b002`
for the file of release 2.5.0).

Largest absolute difference from R's default, over the 270 rows where R's variance estimate
is positive (`r_parity_2.5.0.out`, `r_parity_branch.out`):

| h | Rows | Statistic, 2.5.0 | Statistic, this branch | p-value, 2.5.0 | p-value, this branch |
|---|---|---|---|---|---|
| 1 | 72 | 7.1e-15 | 3.6e-15 | 3.9e-16 | 3.9e-16 |
| 2 | 66 | 0.588 | 7.1e-15 | 0.074 | 4.4e-16 |
| 4 | 66 | 0.220 | 7.1e-15 | 0.076 | 3.3e-16 |
| 8 | 66 | 3.456 | 7.1e-15 | 0.111 | 3.3e-16 |

- On the 18 rows of the case built to make R's variance negative, this branch warns in every
  row and equals R's `varestimator = "bartlett"` to 2.6e-13 in the statistic.
- R's p-values go down to 2.4e-48, where an absolute bound says nothing. Over the 270 rows
  the largest relative difference in the p-value is 4.3e-14 (2.5.0: 1.5e7); the tests hold
  each row to 1e-15 absolutely and to 1e-9 relatively.
- The audit's five data sets (`e1_ds1` to `e1_ds5` in the reference) are among the twelve.
  R's statistics for them are those the audit recorded with forecast 9.0.2.

## 3. How near the samples come to the threshold

`threshold_margin.py` draws the loss differentials of the size study (the 33 cells of
section 1, 20,000 samples each, from its own seed), takes from `dm_test` whether it used the
sum with unit weights, and compares each sum with `T` and `R` (`threshold_margin.out`):

- `dm_test` did not take 408 of the 660,000 sums as positive, and used Bartlett weights for
  them. Each of the 408 was zero or negative: the threshold sent no positive sum to Bartlett
  weights.
- No sum came within `R` of `T`, and the exact arithmetic was never called. The closest sum
  was 1.3e9 times `R` away from `T`.

```bash
PYTHONPATH=<source tree> python docs/audits/evidence_2.6.0/dm_multistep/threshold_margin.py
```

## 4. The self-normalized variance does not hold the level either

`sn_size.py` runs `dm_test` with each variance method on the same three designs (10,000
samples per cell, standard error 0.0022; `sn_size.out`). Ranges over the three designs:

| h | n | Observations per step | `"hac"` | `"self_normalized"` |
|---|---|---|---|---|
| 2 | 50 to 1,000 | 25 to 500 | 0.046 to 0.060 | 0.048 to 0.061 |
| 4 | 50 | 12.5 | 0.068 to 0.075 | 0.058 to 0.076 |
| 8 | 100 | 12.5 | 0.075 to 0.081 | 0.058 to 0.070 |
| 8 | 50 | 6.2 | 0.110 to 0.123 | 0.066 to 0.101 |
| 12 | 60 (flat) | 5 | 0.1429 | 0.1152 |
| 12 | 30 (decay) | 2.5 | 0.1925 | 0.1452 |
| 29 | 30 (flat) | 1 | 0.1573 | 0.3855 |

- The first draft of this change recommended the self-normalized variance below 25
  observations for each step. A review asked for the measurement; the recommendation is
  withdrawn from the docstring, the API page and the warnings.

## Not measured

- Power. The audit left it open, and so does this record.
- `cw_test` at a horizon above 1, which still uses Bartlett weights with the same
  small-sample factor: one design is measured in issue #175.
