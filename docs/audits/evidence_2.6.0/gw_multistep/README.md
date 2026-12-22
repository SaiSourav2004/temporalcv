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
    function warns and uses the Bartlett weights `1 − j/h` for that call. That choice, and
    the statistic to within `2⁻³⁰` of its size, are those of exact arithmetic on the
    products as formed, along the directions kept (section 4). A statistic below the
    smallest normal float, `2⁻¹⁰²²`, is the float nearest to it, and one beyond the largest
    float is infinity, with a warning.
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
ten of them are also written out as numbers. The same file holds, against exact arithmetic,
each case in which an earlier form of the weighing failed (section 4), the series of
section 4 whose mean is below the smallest normal float, and 150 series of five designs on
which floating point and exact arithmetic are compared (section 5).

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
  which the others vanish or lose their precision. The mean is that of the differentials as
  formed: each rounded in the unit of its period, and zero where within its precision of
  zero. It is computed in two passes in the unit of the largest differential; where the
  exact mean may be below `2⁻¹⁰²¹`, or is within the precision of the two passes of zero, it
  is computed again, exactly, and rounded once, below the smallest normal float to a
  subnormal float or a zero of its sign. `gw_subnormal_mean.py` builds 6,000 series of each
  of two designs, runs each in both orders of the models, and counts a result as wrong
  unless it is the nearest float to the exact mean, with its sign bit:

  | Design | Calls with an exact mean below `2⁻¹⁰²²` (negative) | Wrong at 2cfb9b5 | At e33b73e | Now |
  |---|---|---|---|---|
  | Large values that cancel exactly among small ones | 7,570 (3,579) | 2,715 | 0 | 0 |
  | Small values that round one way in the unit of the largest | 4,716 (2,358) | 4,716 | 3,082 | 0 |

  At 2cfb9b5 the mean was that of the two passes, most often 0 where wrong. At e33b73e it was
  computed again only where that mean was below `2⁻¹⁰²¹`. In the second design the small
  values are, in the unit of the largest, `a` and `b` times `2⁻¹⁰⁷⁴` with `a` above one
  half and `b` at most one half: each of the first rounds up and each of the second to zero
  (one half is a tie, which goes to the even neighbour, zero), and the two passes gave 2,
  4, 8 or 16 times `2⁻¹⁰²²` (2 times in 2,146 of the 3,082 calls), where the exact mean is
  0.13 to 0.997 times it. The seventh review of the change found such a series (16 times
  `2⁻¹⁰²²` for 0.7578); it is a test. In all three commits 4,666 calls warn that one of the
  two products does not vary and 2 that the losses differ only in their last digits
  (`gw_subnormal_mean_2cfb9b5.out`, `gw_subnormal_mean_e33b73e.out`,
  `gw_subnormal_mean_branch.out`).
- **Floating point where a bound on its rounding shows the answer, exact arithmetic
  where it does not.** The products are expressed in the directions of their singular
  vectors, each scaled so that `Γ_0` is near the identity; call them `W`, with `b` the sum
  of its rows. With unit weights `n·Ω` is `M = W′W + W′P + P′W`, where row `s` of `P` is the
  sum of the `h − 1` rows of `W` before it, and the statistic is `b′M⁻¹b`. With Bartlett
  weights `n·Ω` is `S′S / h`, where row `t` of `S`, for `t = 1, …, n + h − 1`, is the sum of
  rows `t − h + 1` to `t` of `W`, the rows outside `1, …, n` taken as zero, so that the last
  `h − 1` rows of `S` hold the sums that end after row `n`; the statistic is
  `h·b′(S′S)⁻¹b`. `S′S` is positive definite wherever `W` has full column rank. Both
  matrices are formed in floating point with a bound on the error of every entry: of each
  product, rounded when formed; of the change of coordinates, `γ_q` of the magnitudes of
  its terms; of the sums of rows, formed by doubling, each term rounded at most twice for
  each binary digit of `h`; and of the sums over rows, in blocks of 64 and then in pairs. The
  errors are carried entry by entry, so that a pair of rows of which one is zero adds
  nothing. No eigenvalue moves by more than the norm of the errors (Weyl's inequality), at
  most the largest row sum of their bounds. A Cholesky factorization of the matrix less a
  multiple of the identity that covers those errors, the rounding of the factorization and
  that of the solve (Higham 2002, Theorems 8.5 and 10.3; Rump 2006, "Verification of
  positive definiteness", BIT 46) shows the matrix positive definite and the statistic
  within `2⁻³⁰` of its size of the exact one; a vector `x` with `x′Mx` below zero by more
  than its rounding shows it not positive definite. The multiple of the identity is first
  chosen so that the errors are below `2⁻³²` of it, and where that factorization fails,
  three quarters of an estimate of the smallest eigenvalue, if that still leaves room for
  the bound; the factorization, not the estimate, shows the bound. The errors of the steps
  compound, `(1 + a)(1 + b)… − 1`, with the rounding lost to underflow in the solve and in
  the sum of squares; a form, or a bound on the smallest eigenvalue, below `2⁻⁵⁰⁰` is not
  shown. Where neither is shown, the matrix and the statistic are computed in exact
  arithmetic and the statistic is rounded once: on the products as exact integers, formed
  from the significands and powers of two of the loss differentials, so that none is lost
  however far apart their sizes, along the directions kept. Where every direction is kept,
  their coordinates do not matter. Where one is left out, or a singular value is within 16
  times the cutoff, the directions are chosen again in coordinates that every exact change
  of the unit of the errors shares: each column of exact products divided by its largest,
  rounded once, then by its root mean square. The sums are formed on the columns of
  integers, and only the `q × q` matrices taken along the basis. Each earlier form of the
  weighing failed a case, compared with exact arithmetic on the same errors; each case is
  now a test:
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
  - Coordinates computed again with compensated dot products (Ogita, Rump and Oishi 2005)
    from the exact products, at e33b73e, still summed the lag covariances in floating point,
    and the bound covered the signs of the eigenvalues, not the statistic. Four blocks
    `[1, −1 + u, 0, 0]` of loss differentials, `u = 1375·2⁻³³`, at `h = 2` have a long-run
    variance with unit weights of about `1.3·10⁻¹⁴` of `Γ_0`: the statistic was 3.94511
    (p = 0.04701) where exact arithmetic gives 4 (p = 0.04550), and with the errors times 3
    Bartlett weights gave 0 (p = 1). With `u = 2⁻²²` and a fifth block, so that two
    directions vary, it was 6.01257 (p = 0.04948), and 6.00226 times 3, where exact
    arithmetic gives 5.98689 (p = 0.05011): the rounding moved the p-value across 5%. The
    seventh review of the change found both.
  - The exact arithmetic of e77b9aa started from the products in floating point, each column
    relative to its largest: `2⁻⁶⁰⁰` beside `2⁶⁰⁰` was lost, and its product with `−2⁶⁰⁰` in a
    lag covariance is −1, of the size of the other terms. Unit weights and a statistic of
    10 (p = 0.0067), where exact arithmetic gives Bartlett weights and 4/3 (p = 0.513). Where
    a direction was left out, it divided the basis by the root mean square of each column in
    floating point: for a series whose statistic along the direction kept rests on rows that
    cancel to `2⁻¹⁰¹`, the errors gave 8 (p = 0.0047) and the errors times 7 gave 0.174
    (p = 0.676). A statistic of `2⁻¹⁰⁷¹` raised a `ZeroDivisionError`, one beyond the largest
    float was infinity without a warning, and a fixed multiple of the identity sent
    near-collinear products with ten lags to exact arithmetic, 440 ms for a call that now
    takes 29 ms. The eighth review found these.
  - Through 510d8f1 the directions were chosen in each unit's products in floating point. A
    series whose statistic rests on rows that cancel to about `2⁻¹⁰¹` gave Bartlett weights
    and `1.6·10⁻¹²³` (p = 1) for its errors and for them times 2, 2.16 (p = 0.142) times 3,
    and unit weights and 163 (p = `2.1·10⁻³⁷`) times 7; the eighth review's series gave 8
    (p = 0.0047), and 1.20 (p = 0.273) times 3. Each now gives one statistic in the four
    units, `5.1·10⁻⁸⁵` (p = 1) and 1.263 (p = 0.261). A statistic within half a unit of the
    last place above the largest float was that float, without a warning; the warning gave a
    p-value of 0 also to the one-sided alternative whose p-value is 1. The allowances for
    underflow in the bound were `2.0**-1075`, which is zero; `μ(μ − φ)` overflowed above
    `2⁵¹²`, which dropped the error of the matrix from the bound; and a multiple of the
    identity from the estimate of the smallest eigenvalue was not held to `2⁻⁵⁰⁰`. With a
    basis of fewer directions, exact arithmetic multiplied every row by it: a call on ten
    values repeated a thousand times, with ten lags, took 1.96 s. The ninth review found
    these.
- **A decomposition that fails raises.** Through 2.5.0 a `LinAlgError` of the
  least-squares routine, which does not fail on singular matrices, returned a p-value of 1.0
  with a warning of a singular instrument matrix.
- **The cost.** In floating point the weighing costs `O(n·q²)` for the sums over rows and
  `O(n·q·log h)` for the sums of rows, whatever the horizon; through e33b73e the lag
  covariances cost `O(n·h·q²)`. Exact arithmetic costs more, and only the calls that need it
  pay it (section 6). No guard on the cost was added.
- **No warning for long horizons.** Where there are few observations for each step the test is
  conservative (section 1), not liberal.

## 5. Floating point against exact arithmetic

`gw_certified.py` runs `gw_test` on 4,000 series of five designs, three of them built so
that the long-run covariance is near singular, at horizons 2 to 12 with one to three lags.
Each call records what the floating-point weighing returned, discards it and goes on in
exact arithmetic; a case fails where floating point settled it with other weights than
exact arithmetic, or with a statistic farther than `2⁻³⁰` of its size from the exact one
(`gw_certified_branch.out`):

| Design | Calls | Settled in floating point | Of them with Bartlett weights | Exact arithmetic |
|---|---|---|---|---|
| Independent normal errors | 788 | 788 | 23 | 0 |
| Blocks `[1, −1 + u, 0, 0]`, as in the seventh review | 758 | 540 | 224 | 218 |
| Differentials nearly constant | 784 | 250 | 4 | 534 |
| Differentials of alternating sign | 783 | 291 | 228 | 492 |
| Student's t with 1.5 degrees of freedom | 793 | 793 | 53 | 0 |

No case failed. The largest relative error of a settled statistic is `3.4·10⁻¹²`, and of a
settled R-squared `1.4·10⁻¹⁴`; the bound is `2⁻³⁰`, `9.3·10⁻¹⁰`. Of the 4,000 series, 94
are left out: 67 have too few periods for the lags at the horizon, and in 27 no product
varies, so there is nothing to weigh. At e77b9aa, whose multiple of the identity was fixed,
fewer calls were settled (537, 241, 282 and 791 in the last four designs) and the largest
error was `1.4·10⁻¹³`: a multiple that follows the smallest eigenvalue settles more calls,
and their errors are larger, though still under the bound by a factor of 270.

## 6. How often exact arithmetic is needed, and its cost

`gw_exact_rate.py` counts the calls that reach exact arithmetic on four ordinary designs
(independent normal errors, moving averages of order `h − 1`, Student's t with 2 degrees of
freedom, and one model far better than the other), for 100 to 2,000 errors, horizons 2 to 24
and one to ten lags, 900 calls each (`gw_exact_rate_branch.out`): 1, 3, 2 and 1, 7 of 3,600
in all (17 at e77b9aa). Bartlett weights were used in 478 of them. Another 240 calls, ten
lags on 100 errors, have too few periods for the lags and raise.

`gw_timing.py` times one call on two independent normal series, best of five, on one core of
one machine, in milliseconds. The last column forces exact arithmetic (`--exact`) after the
floating-point weighing, as a call that needs it pays both; at `h = 1` the weighing is not
used, and the columns are the same path (`gw_timing_*.out`). The last row is ten values
repeated a thousand times, with ten lags at `h = 2` and absolute loss: its eleven products
vary in ten directions, and every call reaches exact arithmetic along a basis of ten. At
510d8f1, which multiplied every row by that basis, it took 1,986 ms
(`gw_timing_510d8f1.out`):

| n | h | `n_lags` | 2cfb9b5 | e33b73e | Now | Now, exact arithmetic |
|---|---|---|---|---|---|---|
| 250 | 1 | 1 | 0.285 | 0.285 | 0.284 | 0.290 |
| 1,000 | 1 | 1 | 0.357 | 0.353 | 0.351 | 0.359 |
| 250 | 4 | 1 | 0.415 | 0.524 | 0.549 | 1.058 |
| 1,000 | 4 | 1 | 0.521 | 0.710 | 0.673 | 2.162 |
| 2,000 | 12 | 1 | 0.862 | 1.577 | 0.830 | 3.604 |
| 2,000 | 12 | 10 | 3.024 | 7.914 | 3.952 | 70.780 |
| 10,000 | 30 | 10 | 29.072 | 87.504 | 20.891 | 294.881 |
| 10,000 | 100 | 1 | 11.368 | 32.298 | 2.108 | 16.623 |
| 10,000, ten values repeated | 2 | 10 | — | — | 404.882 | 408.091 |

## Not measured

- Table 1 of the working paper (one-step forecasts, a design built on CPI data). It is left to
  the replication suite.
- Only `n_lags = 1` was simulated. The exact values of section 3 cover one to three lags.
- The one-sided alternatives under the hypothesis.
- The published Econometrica (2006) text was not read; section and equation numbers are the
  working paper's.
- Which directions of the products are kept is decided in floating point, from the singular
  values at a relative tolerance of `max(n, q)·ε`, as `np.linalg.lstsq` decides a rank; the
  comparisons with exact arithmetic start from those directions. Where a direction is left
  out, the statistic is exact along the direction kept as floating point computed it, in
  coordinates that every exact change of the unit of the errors shares. A statistic that
  rests on a cancellation at the level of the rounding of the loss differentials changes
  where the errors change in their last digits: the series of the eighth review gives 1.263
  for its errors times 1, 2, 3 or 7, and 8.0 times 0.1, which rounds them.
