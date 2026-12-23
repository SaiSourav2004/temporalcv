# The block length of the block bootstrap (#135)

Evidence for the change that corrects what the documentation says about the default block length
of `moving_block_bootstrap`, and adds `block_length="politis_white"`. The audit of 2026-12-08
found the problem (04 STAT-21, 12 LIT-06): `floor(n ** (1/3))` was tagged "[T1] optimal" and
credited to Politis and Romano (1994), and the 95% moving-block interval for the mean of an AR(1)
series with coefficient 0.9 covered 62%.

## What changed

- **What the documentation says.** `n ** (1/3)` is the order at which the block length that
  minimizes the mean squared error of a bootstrap bias or variance grows. Künsch (1989) derived
  the bias, of order 1/b, and the variance, of order b/n, of the moving-block variance, as
  footnote d of Politis and White (2004) restates; Hall, Horowitz and Jing (1995) give the orders
  1/3, 1/4 and 1/5 for a variance, a one-sided distribution function and a symmetric two-sided
  one, `P(|T| ≤ t)`, as Horowitz's survey quotes them (arXiv 1809.04016, page 49; the 1995 paper
  itself was not read).
  The constant depends on the spectral density of the data. For an AR(1) series with coefficient
  φ the optimal length is `(1.5 (2φ / (1 − φ²))²)^(1/3) n^(1/3)` (Table 1 of Patton, Politis and
  White 2009), whose constant is 0, 1.39, 2.24 and 5.13 at φ = 0, 0.5, 0.7 and 0.9. So
  `floor(n ** (1/3))` is [T1] in its order and [T3] in its constant 1. Politis and Romano (1994)
  introduced the stationary bootstrap and do not give the rule. The module of
  `moving_block_bootstrap`, `compute_block_length`, the gates, `MovingBlockBootstrap`,
  `SPECIFICATION.md` §6 and §9, `docs/api/gates.md`, `docs/api/inference.md` and the model card of
  `gate_signal_verification` now say this. No number changes.
- **`block_length="politis_white"`** in `moving_block_bootstrap`, `bootstrap_ci_mean` and
  `bootstrap_ci_mae`, and `bootstrap_block_length="politis_white"` in the three gates that take a
  bootstrap interval. It estimates the length that minimizes the mean squared error of the
  bootstrap variance of a mean (Politis and White 2004, equation (14), with `D̂ = (4/3) ĝ²(0)` of
  the circular bootstrap, which is the moving block bootstrap's, page 61):
  1. The autocovariances `R(k) = n⁻¹ Σ (x_i − x̄)(x_{i+k} − x̄)` for `k = 0, …, m_max`, where
     `m_max = ⌈√n⌉ + K` and `K = max(5, ⌈√log₁₀ n⌉)`.
  2. `m̂` is the first lag of the first run of `K` autocorrelations `|R(k) / R(0)|` below
     `2 √(log₁₀ n / n)`; where no run starts by lag `m_max − K + 1`, the largest lag above it.
  3. `M = min(2 m̂, m_max)`; `Ĝ = Σ_{|k| ≤ M} λ(k / M) |k| R(k)` and `ĝ = Σ_{|k| ≤ M} λ(k / M) R(k)`,
     with the flat-top window `λ` of Politis and Romano (1995): 1 up to 1/2, then `2(1 − |t|)`.
  4. `b̂ = (2 Ĝ² / D̂)^(1/3) n^(1/3)`, at most `⌈min(3 √n, n / 3)⌉`, rounded to the nearest whole
     number and at least 1.

  Choices that the paper or the authors' R code (ppw.R v1.47, by Parmeter and Racine after
  Patton) leaves open, or makes differently:
  - **`m̂`.** Footnote c of the 2004 paper takes the lag before the run; the R code takes its first
    lag, as here. Only the second comes near Table 3 of the correction (section 2 below). The
    fallback where no run exists is the R code's.
  - **`c = 2`** of footnote c. The R code's default is `qnorm(0.975)`, 1.96; the comparison with it
    passes `c = 2`.
  - **`K`** of footnote c. The R code uses `max(5, ⌈log₁₀ n⌉)`; the two are 5 up to 10⁵ rows.
  - **Rounding.** Equation (14) takes the closest integer. The R code with `round = TRUE` rounds
    the circular length up and the stationary one to the closest integer ("BstarCB is rounded
    up, BstarSB simply rounded"): on the series of section 1 the two roundings of the circular
    length differ by one on 8 of 14.
  - **The bound** `⌈min(3 √n, n / 3)⌉` is the R code's; the paper gives none.
  - **Several columns:** the largest length over the columns that vary, a convention [T3]; 1 if
    none varies. **The MAE:** the length of the absolute errors, whose mean it is.
  - **At least 9 rows,** so that the lags searched, to `⌈√n⌉ + 5`, lie inside the series (the R
    code accepts 9; arch 9.0 refuses fewer than 11), at least one column, and finite values.
  - **Scaling.** The series is divided by the power of two above its largest absolute value, which
    changes no autocorrelation. Without it, values near 1e200 overflowed the autocovariances, and
    the length was the upper bound.
  - **Centring.** The mean is subtracted twice, the second time the mean of what the first
    subtraction left. Once leaves, where the values vary little about a large level (`x + 2**52`
    for draws of 0 and 1), an offset as large as the variation, which raises every
    autocorrelation (`test_a_level_changes_nothing`).
- **Validation.** Every `block_length` that is neither an integer nor a keyword raises an error
  naming the keywords that is both a `ValueError`, as the other options of the library raise, and
  a `TypeError`, as release 2.5.0 raised (`InvalidOptionError`), so that code catching either
  goes on working. Release 2.5.0 took `True` for 1 and refused `np.int64(10)`. A NumPy duration,
  which NumPy counts among its integers, raises.

## Scripts and outputs

The first line of each output is the start of the SHA-256 of the `block_bootstrap_ci.py` that
was imported.

- `pw_reference.py` writes 14 series to a temporary folder and runs `pw_reference.R` on them, which
  sources the authors' R code and calls `b.star(x, c = 2)`. The R code is not copied here: save
  <https://mathweb.ucsd.edu/~politis/SOFT/ppwR.txt> and pass its path. R runs that file, so the
  script first checks its SHA-256 (`7fe57b4a7da6cbb4…`, ppw.R v1.47 as served on 2026-12-22) and
  stops on any other. The output prints R's estimate beside temporalcv's, both before rounding,
  with arch 9.0's where arch is installed. R 4.5.2. Output: `pw_reference_branch.out`.
- `pw_table3.py` draws the 1,000 AR(1) series of each row of Tables 2 and 3 of the correction
  (seed 2009 per row, 500 periods of burn-in) and prints the mean, standard deviation and root
  mean squared error of the estimate over the optimal length, rounded in three ways, and the
  distance of each published mean from each column's, in standard errors of their difference.
  Output: `pw_table3_branch.out`.
- `pw_coverage.py` measures the coverage of the 95% percentile interval of
  `moving_block_bootstrap` for the mean of an AR(1) series (1,000 series per row, 500 bootstrap
  replications, the same series and seeds for every block length). Output:
  `pw_coverage_branch.out`.

`block_length="auto"` did not change, so its rows of `pw_coverage_branch.out` are also the
numbers of release 2.5.0.

## Results

### 1. The authors' R code

On the 14 series of `pw_reference.py`, temporalcv's estimate equals R's to a relative 1.5e-14.
They include a series where no run of five small autocorrelations exists (AR(1) at 0.99, 100
rows), two where `2 m̂` exceeds `m_max` (0.9 at 200 rows, 0.95 at 500), one above the bound (0.5
at 30 rows: R and temporalcv give 10) and one of 9 rows. arch 9.0 agrees with temporalcv to a
relative 3.5e-15 on the 13 series it accepts. Two of its choices can give another bandwidth `M`
(the docstring of `pw_reference.py` lists them); on these series neither did.

### 2. Tables 2 and 3 of Patton, Politis and White (2009)

Mean, standard deviation and root mean squared error of `b̂_CB / b_CB` over 1,000 series per row:

| φ | N | `b_CB` | Table 3 | temporalcv | rounded up | footnote c |
|---|---|---|---|---|---|---|
| 0.7 | 200 | 13.12 | 0.896 0.329 0.345 | 0.842 0.353 0.387 | 0.880 0.351 0.370 | 0.804 0.351 0.402 |
| 0.7 | 800 | 20.83 | 0.951 0.244 0.249 | 0.914 0.217 0.233 | 0.938 0.218 0.226 | 0.894 0.206 0.232 |
| 0.1 | 200 | 2.30 | 1.142 0.911 0.922 | 0.854 0.612 0.629 | 1.070 0.616 0.620 | 0.850 0.553 0.573 |
| 0.1 | 800 | 3.66 | 1.022 0.336 0.337 | 0.871 0.304 0.330 | 1.013 0.313 0.314 | 0.850 0.199 0.250 |
| −0.4 | 200 | 6.48 | 1.135 0.638 0.652 | 1.115 0.618 0.629 | 1.192 0.618 0.647 | 2.277 1.387 1.886 |
| −0.4 | 800 | 10.29 | 1.128 0.369 0.391 | 1.073 0.354 0.362 | 1.123 0.357 0.378 | 1.121 0.557 0.570 |

Mean, standard deviation and root mean squared error of `b̂_SB / b_SB` on the same series:

| φ | N | Table 2 | not rounded | rounded | rounded up |
|---|---|---|---|---|---|
| 0.7 | 200 | 0.859 0.342 0.370 | 0.846 0.384 0.413 | 0.847 0.384 0.413 | 0.888 0.382 0.398 |
| 0.7 | 800 | 0.927 0.244 0.254 | 0.914 0.217 0.233 | 0.914 0.217 0.233 | 0.942 0.218 0.225 |
| 0.1 | 200 | 0.959 0.943 0.943 | 0.854 0.612 0.629 | 0.877 0.591 0.603 | 1.110 0.629 0.639 |
| 0.1 | 800 | 0.881 0.323 0.344 | 0.871 0.304 0.330 | 0.880 0.313 0.336 | 1.016 0.317 0.317 |
| −0.4 | 200 | 1.062 0.644 0.646 | 1.115 0.618 0.629 | 1.117 0.618 0.629 | 1.202 0.618 0.650 |
| −0.4 | 800 | 1.081 0.368 0.377 | 1.073 0.354 0.362 | 1.072 0.353 0.360 | 1.130 0.356 0.379 |

- **`m̂`.** With the lag before the run (footnote c), the mean at −0.4 and 200 rows is 2.277,
  twice the table's 1.135; with the first lag of the run, 1.115.
- **How the published tables rounded, a reading.** Before rounding and below the bound,
  `b̂_SB / b_SB` equals `b̂_CB / b_CB` for every series, since both estimates share `Ĝ` and `ĝ` and
  differ by the factor `1.5^(1/3)`. The columns "not rounded" of the two tables above differ
  where the bound cuts an estimate: the bound is the same for both and the optimal lengths are
  not, so that the bound of 43 rows at 0.7 and 200 rows is 3.28 times `b_CB` and 3.75 times
  `b_SB`. There it cuts 9 of the 1,000 estimates of each table, and in the other rows none
  (`pw_table3_branch.out`). The published tables differ
  more (0.959 and 1.142 at 0.1 and 200 rows), and the correction does not say how its
  simulations rounded. The rounding of the authors' R code with `round = TRUE`, the circular
  length up and the stationary one to the closest integer, fits both. Measured in
  standard errors of the difference of two means of 1,000 draws, `√((s₁² + s₂²) / 1000)` with
  the published standard deviation and ours (`ddof = 1`; `pw_table3_branch.out`): Table 3 lies
  within 2.1 of
  the circular length rounded up in all six rows, and more than 3.3 above the unrounded one and
  the one rounded to the closest integer (the column "rounded" of the output) in five; Table 2 lies within 2.4 of the stationary length rounded to the closest integer in all
  six, and more than 3.0 below the one rounded up in four. This is a reading of the numbers, not a
  statement of the authors. The correction names Patton's MATLAB code as its corrected code;
  that code could not be fetched (its host did not answer on 2026-12-22), and the comments of
  the R code say that it computes the correlations and the covariances after dropping the first
  `m_max` observations, which no column here models.
- **Table 1.** From an AR(1)'s own autocovariances the formula gives 13.1244, 20.8337, 2.3048,
  3.6587, 6.4801 and 10.2865 (`test_optimal_length_of_an_ar1`). Table 1 prints 2.31 and 10.23 for
  the third and the last. Its stationary-bootstrap column, these values divided by `1.5^(1/3)`,
  prints 2.01 and 8.99, which round them.

### 3. Coverage

| φ | n | block length | coverage | its standard error | mean length (range) | mean width |
|---|---|---|---|---|---|---|
| 0 | 200 | `"auto"` | 0.935 | 0.008 | 5 | 0.272 |
| 0 | 200 | `"politis_white"` | 0.934 | 0.008 | 1.66 (1–24) | 0.273 |
| 0.5 | 200 | `"auto"` | 0.904 | 0.009 | 5 | 0.461 |
| 0.5 | 200 | `"politis_white"` | 0.908 | 0.009 | 6.93 (2–43) | 0.478 |
| 0.9 | 200 | `"auto"` | 0.614 | 0.015 | 5 | 1.205 |
| 0.9 | 200 | `"politis_white"` | 0.793 | 0.013 | 18.35 (9–43) | 1.833 |
| 0 | 800 | `"auto"` | 0.932 | 0.008 | 9 | 0.136 |
| 0 | 800 | `"politis_white"` | 0.938 | 0.008 | 1.61 (1–11) | 0.137 |
| 0.5 | 800 | `"auto"` | 0.922 | 0.008 | 9 | 0.252 |
| 0.5 | 800 | `"politis_white"` | 0.923 | 0.008 | 11.87 (6–54) | 0.257 |
| 0.9 | 800 | `"auto"` | 0.710 | 0.014 | 9 | 0.798 |
| 0.9 | 800 | `"politis_white"` | 0.851 | 0.011 | 37.51 (19–52) | 1.144 |

Fixed lengths at φ = 0.9 and 200 rows: 0.614 (5), 0.732 (10), 0.768 (15), 0.792 (20), 0.789
(30), 0.766 (40), 0.738 (50), 0.722 (60).

- At 0 and 0.5 the two cover alike, within one standard error.
- At 0.9 the estimated length covers 18 points more than the default with 200 rows and 14 more with
  800. Its mean, 18.35 rows, lies where the fixed lengths cover most. The length that minimizes the
  error of the variance is 30 there (the formula of Table 1); the estimate is below it, as the
  means of Table 3 below 1 are.
- No length tried brings the interval to its level at 0.9 and 200 rows. The best of the eight
  fixed lengths, 20, covers 79.2%, and the estimated length 79.3%; lengths between those tried
  were not run.
- The issue measured 92.3%, 87.3% and 57.0% for the default on 300 series; the rows above
  differ from those by 0.7, 1.4 and 1.4 standard errors of the difference.

The gates take the interval of `bootstrap_ci_mae`, the MAE of their errors. On the same series and
seeds, whether that interval holds the mean absolute value of the process, `√(2/π) / √(1 − φ²)`:

| φ | n | block length | coverage | its standard error | mean length (range) | mean width |
|---|---|---|---|---|---|---|
| 0 | 200 | `"auto"` | 0.923 | 0.008 | 5 | 0.163 |
| 0 | 200 | `"politis_white"` | 0.929 | 0.008 | 1.62 (1–12) | 0.164 |
| 0.5 | 200 | `"auto"` | 0.918 | 0.009 | 5 | 0.224 |
| 0.5 | 200 | `"politis_white"` | 0.913 | 0.009 | 3.41 (1–41) | 0.220 |
| 0.9 | 200 | `"auto"` | 0.740 | 0.014 | 5 | 0.671 |
| 0.9 | 200 | `"politis_white"` | 0.818 | 0.012 | 13.03 (5–43) | 0.850 |
| 0 | 800 | `"auto"` | 0.944 | 0.007 | 9 | 0.082 |
| 0 | 800 | `"politis_white"` | 0.948 | 0.007 | 1.57 (1–8) | 0.083 |
| 0.5 | 800 | `"auto"` | 0.917 | 0.009 | 9 | 0.116 |
| 0.5 | 800 | `"politis_white"` | 0.910 | 0.009 | 6.03 (1–41) | 0.115 |
| 0.9 | 800 | `"auto"` | 0.840 | 0.012 | 9 | 0.416 |
| 0.9 | 800 | `"politis_white"` | 0.895 | 0.010 | 24.81 (10–50) | 0.495 |

- At 0.9 the estimated length, from the absolute values, covers 7.8 points more than the default
  with 200 rows and 5.5 more with 800. At 0 and 0.5 the two differ by 0.4 to 0.6 standard
  errors of the difference.
- The interval for the MAE misses at 0.9 less often than the one for the mean, with either
  length; neither reaches its level there.

## Limits

- The rule estimates the best length for the **variance of a mean**. Each end of a percentile
  interval estimates a one-sided distribution function, whose best length grows as `n^(1/4)`,
  and a symmetric two-sided one, `P(|T| ≤ t)`, as `n^(1/5)` (Hall, Horowitz and Jing 1995); for
  other statistics than the mean the rule applied to the data is a heuristic. The coverage above
  is measured; it is not implied by the rule.
- For several columns the largest length is a convention.
- Above 10⁵ rows `K` is 5 here and at least 6 in the R code.
- **Cost.** The autocovariances to lag `⌈√n⌉ + 5` cost `O(n^1.5)` for each column. On the
  machine of this evidence, one thread, the length of an AR(1) series at 0.9 took 0.4 ms for 10⁴
  rows, 4.6 ms for 10⁵, 122 ms for 10⁶ and 5.4 s for 4 × 10⁶, where the series no longer fits in
  the processor's cache.
- The default stays `floor(n ** (1/3))` until a major version (ADR 0003).

## Reproduce

From this folder, with the repository's `src` on `PYTHONPATH`:

```bash
python pw_reference.py path/to/ppwR.txt   # needs R
python pw_table3.py
python pw_coverage.py
```
