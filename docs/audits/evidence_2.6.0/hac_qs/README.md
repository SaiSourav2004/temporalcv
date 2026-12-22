# The quadratic spectral kernel weighs every lag (#89)

Evidence for the change that makes `long_run_covariance`, `newey_west_se` and
`newey_west_covariance` weigh every lag of the sample with the quadratic spectral (QS) kernel.
The audit of 2026-12-08 found the problem (C04 STAT-16): the estimate could be negative, and on
the audit's series it differed from R's `sandwich` by 0.45% (`2026-12-08/evidence/replication/`,
`r_parity.out`).

## What changed

- **Release 2.5.0:** `Omega = Γ_0 + Σ_{j=1}^{m} w_j (Γ_j + Γ_j′)` for every kernel, with `m` the
  bandwidth and `w_j = QS(j / (m + 1))` for QS. The QS kernel is not zero beyond `m`, and the
  truncated weights are not of positive type: the estimate need not be positive semi-definite.
- **This branch:** for QS at `m > 0` the sum runs over every lag `j = 1, …, n − 1`, as R's
  `kernHAC(bw = m + 1)` and `lrvar(bw = m + 1)` do with `adjust = FALSE` up to their last weight
  above `1e-7` (`weightsAndrews` leaves out the weights after it; on the series here none is
  that small). At `m = 0` every kernel weighs no lag. The spectral window
  of QS is nonnegative (Andrews 1991), so the estimate is positive semi-definite in exact
  arithmetic. The full sum is `U′ T U` with `T` the Toeplitz matrix of the weights; `T U` is
  formed by the fast Fourier transform of a circulant of size `2n` that contains `T`, in
  `O(k n log n + k² n)` operations. Below `x = 1` the weight `3 (sin x / x − cos x) / x²`
  is summed from its series, where the difference loses about `2 log2(1 / x)` bits. Bartlett
  and Parzen weights are zero beyond `m`, and their code path does not change.

## Scripts and outputs

The first line of each output is the start of the SHA-256 of the `hac.py` that was imported;
`*_2.5.0.out` imported release 2.5.0, `*_branch.out` this branch.

- `qs_reference.py` writes the series to a temporary folder and runs `qs_reference.R` on them
  (R 4.5.2 with `sandwich` 3.1.3), then prints each value of temporalcv beside R's with their
  relative difference. Every R call has `prewhite = FALSE` and `adjust = FALSE`, and R's `bw`
  is temporalcv's bandwidth plus one. The series: the audit's (n = 200, AR(1) with φ = 0.6),
  eight values checked by hand, the alternating series 1, −1, … of 12 and of 40 values, and the
  reference inputs of `tests/test_hac.py` (n = 120) as the residuals of a regression on three
  columns and as two columns of scores. Since temporalcv takes a bandwidth of `n` or more as
  `n − 1`, and says so in `HACResult.bandwidth`, only bandwidths below `n` are compared.
- `qs_psd.py` reruns the audit's three settings of negative estimates with draws of its own
  (seed 89), and 3,000 draws over sizes, columns, bandwidths and AR(1) coefficients.

## Results

| | 2.5.0 | This branch |
|---|---|---|
| QS against R, 45 values (`qs_reference_*.out`) | on the reference inputs, variances and standard errors off by 0.15% to 4.1% and covariances by up to 12%; one covariance near zero, R's −9.8e-05, given as 4.4e-04. On the short series, off by 0.45% to 23 times R's value | within 1.7e-13 of R in every value |
| The audit's series, bandwidth 4 | 2.394359714445 (R: 2.405144665459) | 2.405144665459 |
| Alternating series of 40, bandwidth 1 | −0.3395149236 | 0.0155278251 (R: 0.0155278251) |
| Two columns, n = 10, bandwidth 4: an eigenvalue below zero | 742 of 2,000 | 0 of 2,000 |
| AR(1), φ = −0.7, n = 40, bandwidth 3: a negative estimate | 1,101 of 10,000 (11.01%; the audit had 11.42%) | 0 of 10,000 |
| 3,000 draws: an eigenvalue below zero | 246 | 0 (smallest ratio to the largest eigenvalue 1.4e-11) |

Bartlett and Parzen equal R's values in both versions, within 2.4e-14 (30 values). The largest
QS differences are on the alternating series, whose terms nearly cancel. R takes each weight
from `sin(x) / x − cos(x)`, which loses digits below `x = 1`; temporalcv's values there are
within 5e-14 of the same sums in 60-digit arithmetic, and R's differ from temporalcv's by up
to 1.7e-13.

## Choices

- **R's convention for the bandwidth.** temporalcv weighs lag `j` with `QS(j / (m + 1))`, which
  is R's `bw = m + 1`. Keeping it changes no value at the lags up to `m`.
- **A bandwidth of 0** gives weight 0 to every nonzero lag for every kernel, as before. R's QS at
  `bw = 1` does not; that case was not compared.
- **Negative estimates still raise.** In exact arithmetic none of the three kernels gives one, so
  a negative variance can only come from rounding, where the estimate is zero within it. The
  messages say so. The tests exercise those branches with a kernel that is not of positive type,
  put in place for the test.

## Not measured

- Prewhitening (`prewhite = TRUE` in R) and the small-sample adjustment (`adjust = TRUE`).
- The data-driven bandwidths against R's `bwAndrews` and `bwNeweyWest`.
