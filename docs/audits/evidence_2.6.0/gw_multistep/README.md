# `gw_test` at a horizon above 1 (#124)

Evidence for the change that gives `gw_test` a `horizon` argument. The audit of 2026-12-08
measured the problem in E3 (`docs/audits/2026-12-08/evidence/multistep/RESULTS.md`), and
the acceptance line of #124 is "size 2–5% at h = 4 for n = 100 to 2,000 on E3's design".

## What changed

- **Release 2.5.0:** no horizon. The instrument is the loss differential one period back,
  `d_{t−1}`, and the statistic is `n · R²`, the uncentered R² of the regression of one on the
  products `Z_t = [1, d_{t−1}] · d_t` (Corollary 2 of the working paper). Both are right for
  one-step forecasts only.
- **This branch:** `gw_test(..., horizon=h)`, as in section 3.3 of Giacomini and White's working
  paper of April 2003 (equations (6) to (8), Theorem 5), read for this change:
  - The instruments are known when the forecast is made: `d_{t−h}, …, d_{t−h−n_lags+1}`.
  - The statistic is `n · Z̄′ Ω⁻¹ Z̄` with `Ω = Γ_0 + Σ_{j=1}^{h−1} (Γ_j + Γ_j′)` and
    `Γ_j = n⁻¹ Σ_t Z_t Z_{t−j}′`. The products are not centred, and every lag up to `h − 1`
    has the weight one: the paper asks for weights that tend to one as `n` grows.
  - Directions in which the products do not vary (products that are combinations of the
    others in the sample) are left out first, and the statistic has one degree of freedom for
    each direction kept. Where `Ω` is not positive definite on the directions kept, the
    function warns and uses the Bartlett weights `1 − j/h` for that call.
  - At `h = 1` the two forms are the same number, and the function computes `n · R²` as in
    2.5.0.
- **Also in this branch, at every horizon:** `GWTestResult.q` is the number of products that
  vary (release 2.5.0 compared the statistic with χ²(1 + `n_lags`) even where a product was
  zero in every period); a period whose loss differential is within the precision of the
  losses of zero counts as zero; each column of products is formed relative to its own
  largest product, so that a product far smaller than those of another column does not
  vanish; `mean_loss_diff` and the direction of the one-sided alternatives are those of the
  periods tested; `n_lags` needs ten periods per coefficient
  among those the horizon leaves, and `horizon` must be below the number of periods tested.

## 1. Rejection rates when the hypothesis holds

`gw_size.py` keeps the design, the seed and the order of the random draws of the audit's
`e3_gw_size.py`, so its first 14 cells can be compared with the audit's stored output line by
line. The first line of each output is the start of the SHA-256 of the
`statistical_tests.py` that was imported.

```bash
PYTHONPATH=<source tree> python docs/audits/evidence_2.6.0/gw_multistep/gw_size.py
```

Two independent moving averages of order `h − 1` of standard normal shocks, with weights 1
(`H0_flat`) or `0.8 ** j` (`H0_decay`) that are not normalized, squared loss, `n_lags=1`,
10,000 samples per cell (standard error 0.0022 at 0.05). The column `as_one_step` is
`gw_test(e1, e2)`, all that 2.5.0 offers; `horizon` is `gw_test(e1, e2, horizon=h)`.

| h | n = 100 | n = 250 | n = 500 | n = 2,000 | `as_one_step` |
|---|---|---|---|---|---|
| 1 | 0.0403 | 0.0454 | 0.0513 | not run | the same call |
| 2 | 0.0329 | 0.0391 | 0.0441 | 0.0466 | 0.2962 to 1.0000 |
| 4 (flat) | 0.0196 | 0.0322 | 0.0434 | 0.0494 | 0.9333 to 1.0000 |
| 4 (decay) | 0.0226 | 0.0342 | 0.0387 | 0.0476 | 0.8755 to 1.0000 |
| 8 | 0.0121 | 0.0258 | 0.0347 | 0.0420 | 0.9959 to 1.0000 |
| 12 | 0.0153 | 0.0147 | 0.0254 | 0.0416 | 0.9993 to 1.0000 |

- At `h = 4` the rates are from 0.0196 to 0.0494 for n = 100 to 2,000. One cell is below the
  2% of the acceptance line: the flat design at n = 100, by four rejections in 10,000, which is
  0.29 standard errors (0.0014 at 0.02). Every other cell is within 2% to 5%. The test is
  conservative there, not liberal.
- `gw_test(horizon=h)` equals the column `prototype` in every cell. That column is the audit's
  own computation of equation (8) (`proto_rect` in `e3_gw_size.py`), copied into the script; in
  the audit's 14 cells it also equals the audit's stored output.
- `as_one_step` is the same on 2.5.0 and on this branch in every cell
  (`gw_size_2.5.0.out`, `gw_size_branch.out`). On 2.5.0 the column `horizon` is `nan`.
- The test rejects less often than its level where there are few observations for each step
  of the horizon, as the audit found at n = 100. No small-sample correction was studied.
- The unit weights gave a matrix that is not positive definite in 0.39% (flat) and 0.44%
  (decay) of the samples at `h = 4` and n = 100, 1.9% at `h = 8` and n = 100, and 5.4% at
  `h = 12` and n = 100 (column `fallback`, equal to the audit's `rect_fallback` in its cells);
  in at most 0.11% with 500 observations or more.

## 2. Power

The same script, with the hypothesis false (new in this record):

- `H1_uncond`: the first model's shocks have standard deviation 0.85, the second's 1: a
  difference on average.
- `H1_cond`: the first model's errors are multiplied by 1.25 or 0.75 in regimes of mean
  length 20, and divided by the root mean square of those multipliers over the sample: the
  same variance on average, and past differentials predict the next one.
- `H1_strong`: multipliers 1.6 and 0.4 in regimes of mean length 50.

| Design | h | n = 100 | n = 250 | n = 500 | n = 2,000 |
|---|---|---|---|---|---|
| `H1_uncond` | 1 | 0.2446 | 0.6050 | 0.9089 | not run |
| `H1_uncond` | 4 | 0.0457 | 0.1955 | 0.4328 | 0.9797 |
| `H1_cond` | 1 | not run | 0.0690 | 0.1059 | 0.3319 |
| `H1_cond` | 4 | not run | 0.0307 | 0.0371 | 0.0945 |
| `H1_strong` | 1 | not run | 0.3121 | 0.5480 | 0.9778 |
| `H1_strong` | 4 | not run | 0.1127 | 0.2306 | 0.7805 |

At `h = 4` the moving average of the errors smooths the regimes, and the instruments are four
periods old: the test has much less power than at one step. `H1_cond` at `h = 4` with 250 or
500 observations rejects no more often than the level.

## 3. Exact values

`tests/known_answer/test_gw_multistep_reference.py` computes the statistic of equation (8) in
exact rational arithmetic, in the test file itself, for three integer series, one to three
lagged instruments and horizons 1, 2, 3, 4 and 6 (45 cases). Whether the matrix with unit
weights is positive definite is decided exactly, by its leading minors: it is not in 25 of the
45 cases, and `gw_test` warns in exactly those. Every statistic agrees to a relative 1e-10;
ten of them are also written out as numbers.

## 4. Choices

- **Unit weights, not Bartlett's.** With Bartlett weights `1 − j/h` the audit measured 0.0769
  to 0.0862 at `h = 4` and n = 2,000, rising with n, since those weights do not tend to one.
  It recorded the circulated `CPAtest.m` ("Raffaella Giacomini, 2003", read in two third-party
  copies) as Bartlett weights on column-demeaned products, and measured it at 0.0795 to 0.0965.
  This change follows equation (8) of the working paper, not that code.
- **A warned fallback to Bartlett weights** where the unit weights do not give a positive
  definite matrix, as `dm_test` does since this release.
- **`horizon` is keyword-only**, as ADR 0003 asks of new parameters.
- **The one-sided alternatives are the same heuristic**: they halve the p-value of the Wald
  test when the mean loss differential has the stated sign. The mean is now that of the
  periods tested; 2.5.0 included the first `n_lags` periods, which are instruments only. A
  mean within its precision of zero, the mean of the uncertainties of the differentials that
  count and its rounding, has no sign that the data decide, and both alternatives return 1.0.
  In 400 pairs in which one model's errors are the other's in another order
  (`gw_permutations.py`), no period is taken as zero, and the mean of the periods tested is
  exactly zero. Release 2.5.0, whose mean included the period that is an instrument only,
  gave one alternative half the p-value in all 400; the rounding of the mean did so in 243
  at commit f30330b of this branch, before this rule, and does so in none now
  (`gw_permutations_2.5.0.out`, `gw_permutations_branch.out`; a pair counts where `"less"`
  and `"greater"` do not both return 1.0). Where some periods are taken as zero, each counts
  as zero in the mean, which still divides by the number of periods tested, and the mean need
  not be zero.
- **Products that do not vary lose their degree of freedom.** A singular `Ω` on all the
  products is not by itself a reason for Bartlett weights: the directions in which the
  products do not vary are left out first (from the singular values of the products, the
  rank that `np.linalg.lstsq` finds at `h = 1`), and the weights are chosen on the others.
- **Each period in its own unit.** The loss differential of a period is formed from its two
  errors divided by the power of two above the larger of them, and kept with that power; the
  products and the mean are formed from those pairs. A period of large errors sets no unit in
  which the others vanish or lose their precision. Where the mean is below the smallest
  normal float it is computed again, exactly, and rounded once: of 12,000 series in which
  large differentials cancel exactly among small ones (`gw_subnormal_mean.py`), 7,619 have
  an exact mean below `2⁻¹⁰²²`, and `mean_loss_diff` is the nearest float to it in all of
  them (`gw_subnormal_mean_branch.out`). At commit 2cfb9b5 of this branch, which took the
  mean of two passes in the unit of the largest differential, it was another value in
  2,719, most often 0.
- **The rounding of the products and of the change of coordinates counts, entry by entry.**
  The products are expressed in the directions of their singular vectors, each scaled to a
  mean square of one. A direction of small variance is a combination of products that nearly
  cancel. Whether the matrix with unit weights is positive definite is decided with one bound
  on the rounding of every eigenvalue: no eigenvalue moves by more than the norm of the errors
  in the matrix (Weyl's inequality), which is at most the largest row sum of the bounds on its
  entries. The error of each coordinate is bounded in each row: `ε` of each product, which
  was rounded when formed and when divided by its column's root mean square, and `γ_q` of the
  magnitudes of the terms of the change of coordinates. Each entry of a lag covariance is
  bounded from the magnitudes and the errors of the pairs of rows that it sums, so that a pair
  of which one row is zero adds nothing. Where a coordinate may err by more than `2⁻⁴⁰`, or
  the bound leaves the weights or a direction undecided, the coordinates are computed again
  with compensated dot products (Ogita, Rump and Oishi 2005) from the products as they are
  exactly, each the sum of two floats (Dekker's TwoProduct), before the division by their root
  mean square, which the change of coordinates takes over: no rounding of the products is left
  to count. Each earlier form of the bound failed a case, compared with exact arithmetic on
  the same errors:
  - One bound for each column lost both directions of a series whose nonzero differentials are
    ten periods apart at `h = 10`, so that every lag covariance is zero: a statistic of 0
    (p = 1), where exact arithmetic gives 7 (p = 0.0302).
  - The same error in every row and every lag did so again for a series nonzero in every
    eighth period at `h = 8` with four lags, three of whose five columns of products are zero.
  - Coordinates computed again from the rounded products kept unit weights for a series whose
    exact `Ω` with unit weights is not positive definite (p = 0.119): dividing its products by
    their root mean square reversed the sign of a determinant. With Bartlett weights, as in
    exact arithmetic, p = 0.0437.
  - A bound that counted that rounding instead, which coordinates computed again could not
    lower, gave Bartlett weights (p = 0.0161) to series whose exact `Ω` is positive definite
    (p = 0.0619), and for one of them only with its errors times 5.
  - Where every decision was clear but a direction of small variance was not, plain
    coordinates gave a statistic of 6.3738 and an R-squared of 0.32622, where exact arithmetic
    gives 6.3827 and 0.32684. Coordinates computed again from the rounded products gave
    6.00004 for another series, and 5.98392 with its errors times 3 (p = 0.04979 and 0.05019),
    where exact arithmetic gives 5.99558 (p = 0.04990) in both units.

  The exact products give the exact values in each of these cases. Where the smallest
  eigenvalue is still within the bound of zero, the arithmetic does not decide its sign, and
  Bartlett weights are used.
- **A decomposition that fails raises.** Through 2.5.0 a `LinAlgError` of the
  least-squares routine, which does not fail on singular matrices, returned a p-value of 1.0
  with a warning of a singular instrument matrix.
- **Not taken:** a guard on the cost of the lag covariances. Their computation is
  `O(n · h · q²)`, the cost of the estimator; `dm_test` has the same order at a horizon.
- **No warning for long horizons.** Where there are few observations for each step the test is
  conservative (section 1), not liberal.

## Not measured

- Table 1 of the working paper (one-step forecasts, a design built on CPI data). It is left to
  the replication suite.
- Only `n_lags = 1` was simulated. The exact values of section 3 cover one to three lags.
- The one-sided alternatives under the hypothesis.
- The published Econometrica (2006) text was not read; section and equation numbers are the
  working paper's.
