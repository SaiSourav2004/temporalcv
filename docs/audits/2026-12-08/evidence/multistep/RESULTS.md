# Multi-step forecast-comparison tests (h > 1): E1, E3, E4

Repository: temporalcv at `55b87d9` (read-only). Environment: `PY=$PY` (Python 3.13, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0). R 4.5.2 with forecast 9.0.2 and sandwich 3.1.3 (`R_LIBS=$R_LIBS`).
Every script is run as `cd evidence/multistep && $PY -I <script>.py > <script>.out 2>&1`.
Wall-clock times: e1_dm_size 18 s, e1_parity under 10 s, e3_gw_size 10 s, e4_enc_size 50 s.

## How the code builds each variance today (`src/temporalcv/statistical_tests.py` at 55b87d9)

- **`compute_hac_variance(d, bandwidth=None)` (:445-506)**
  - It demeans d (:486).
  - Autocovariances are `np.mean(dd[j:]*dd[:-j])`, which divides by **n − j** (:493-498).
  - Bartlett weights are `1 − j/(bw+1)` (:424-442, applied at :500-504). The function returns `variance / n` (:506).
  - When `bandwidth=None` it uses `max(1, floor(4(n/100)^(2/9)))` (:489-490).
- **`dm_test` (:657)**
  - Defaults: `h=1`, `loss="squared"`, `alternative="two-sided"`, `harvey_correction=True`, `variance_method="hac"`.
  - The HAC branch sets `bandwidth = max(0, h−1)` (:882), so lag j gets weight 1 − j/h. At h = 2 the lag-1 autocovariance gets weight ½.
  - It warns when the bandwidth exceeds n/4 (:886-895).
  - If `var_d <= 0`, it warns and returns `pvalue=1.0` with a NaN statistic (:900-920).
  - The HLN factor is `sqrt((n+1−2h+h(h−1)/n)/n)` (:926-928), with t(n−1) critical values when `harvey_correction=True` and N(0,1) otherwise (:933-950). The Harvey correction is therefore on by default and is applied to a Bartlett estimate.
- **`gw_test` (:970)**
  - It has **no `h` argument**; `n_lags=1` by default.
  - Instruments are `[1, d_{t−1}, …, d_{t−n_lags}]` (:1155-1157). The current d is **demeaned** (:1163-1164), and Z = (d − d̄)·X (:1168).
  - The statistic is n_eff × the uncentred R² from regressing 1 on Z (:1177-1215), referred to χ²(1 + n_lags) (:1151, :1220).
  - There is no HAC term at all: the nR² form is the Wald test with Ω = Z'Z/n, which is valid only when Z is a martingale difference.
  - One-sided p-values are the χ² p-value divided by 2 (:1222-1236).
- **`forecast_encompassing_test` (:2671)**
  - Defaults: `h=1`, `alternative="two-sided"`. It runs OLS of e_A = α + λ(f_B − f_A) (:2756-2758).
  - For h > 1, `meat[i,j] = compute_hac_variance(u_X[:,i]*u_X[:,j], bw=h−1)·n` (:2768-2778). That is the long-run variance of a product series, not the HAC covariance of the scores, and :2777 is a dead expression.
  - For h = 1 it uses the homoskedastic σ²(X'X)⁻¹ with σ² computed over n − 2 (:2780-2783). p-values come from t(n−2) (:2789-2792).

---

## E1

### Question
At h > 1, which long-run-variance estimator should `dm_test` use: rectangular HLN, Bartlett(h−1), or a wider Bartlett? Which estimator does R use?

### Positions
- **C** (`docs/audits/2026-12-08/04_methodology_statistical_core.md:252-290`, STAT-07):
  - Option A (:284) is a rectangular (DM/HLN) window up to lag h−1, with a Bartlett fallback and a warning when it is not positive ("R's message suggests the same").
  - The recommendation (:290) is "A plus B's `bandwidth=` override".
  - C12:219 quotes DM (1995) prescribing "the uniform, or rectangular, lag window". I did not re-read DM (1995).
- **G** (`temporalcv_audit_2026-12/03-SCOPE-AND-V3-ARCHITECTURE-CRITIQUE.md:122`): route `dm_test` through `temporalcv.hac` with `bandwidth=max(0, h-1)`, i.e. Bartlett(h−1), the default kernel in hac.py.
- **X** (`docs/audits/2026-12-08/04-tests-and-benchmarks.md:18`, acceptance at :22): R's default uses the ACF estimator and temporalcv uses Bartlett; R with Bartlett gives 1.1473; the n−j denominators also differ. X picks neither.
- **Primary source:** Harvey's PhD thesis (Nottingham, Oct. 1997; `refuter/sources/hln/thesis.txt`), §2.3, pp. 31-35.
  - Eq. (2.15) derives the bias factor [n+1−2h+n⁻¹h(h−1)]/n for **the DM estimator γ̂₀ + 2Σ_{k=1}^{h−1} γ̂_k** (unit weights, γ̂_k divided by n).
  - Eq. (2.16) defines the modified statistic on that estimator. The HLN factor is therefore derived for the rectangular window only.

### Method
1. **Size study.** `e1_dm_size.py` uses seed 20261208 and 20,000 reps per cell, so the MC s.e. at 5% is 0.0015.
   - All three DGPs satisfy H0 with d ~ MA(h−1):
     - flat: θ_j = 1;
     - decay: θ_j = 0.8^j;
     - sqerr: d = e₁² − e₂², with e_i independent MA(h−1) and θ = 1.
   - Grid: h ∈ {2, 4, 8}, n ∈ {50, 100, 200}, plus n = 1000 beyond the grid.
   - Methods (all except DM95 use the HLN factor and t(n−1)):
     - **M1** is `dm_test` itself, called with its defaults;
     - **M2** is rectangular with divisor n and a Bartlett(h−1) fallback;
     - **M2R** is R's rule, which reruns at h = 1 when the variance is not positive;
     - **M3** is Bartlett(h−1) with divisor n, equal to `hac.long_run_covariance` (self-check difference 8.9e-16);
     - **M4a** is Bartlett with bandwidth 2(h−1);
     - **M4b** is Bartlett with the Newey–West (1994) automatic bandwidth;
     - **DM95** is rectangular with N(0,1) critical values.
2. **Parity.** `e1_parity.py` (seed 7) writes five fixed datasets to `data/` and calls `e1_parity.R` through Rscript.
   - It compares `dm_test` with R `forecast::dm.test` (`varestimator` "acf" and "bartlett") and with statsmodels `diebold_mariano_test` (`statsmodels/tsa/stattools/_stattools.py:2756`).
   - It also checks the M2 and M3 prototypes against R, and the NW94 bandwidth against `sandwich::bwNeweyWest(prewhite=0)`.

### Result
**Size** (`e1_dm_size.out`; two-sided, nominal 5%, 20,000 reps, s.e. 0.0015):

| DGP | M1 current `dm_test` | M2 rectangular | M3 Bartlett(h−1), hac.py | M4a Bartlett 2(h−1) | M4b NW94 |
|---|---|---|---|---|---|
| flat | 0.0887–0.1389 | 0.0505–0.1178 | 0.0891–0.1435 | 0.0746–0.1602 | 0.0737–0.1628 |
| decay | 0.0879–0.1247 | 0.0508–0.1212 | 0.0885–0.1278 | 0.0754–0.1502 | 0.0750–0.1411 |
| sqerr | 0.0666–0.0893 | 0.0483–0.1045 | 0.0668–0.0914 | 0.0638–0.1139 | 0.0657–0.0924 |
| n=1000, flat | 0.0902–0.1077 | **0.0486–0.0528** | 0.0902–0.1080 | 0.0750–0.0779 | 0.0626–0.0717 |
| n=1000, sqerr | 0.0724–0.0916 | **0.0500–0.0532** | 0.0725–0.0917 | 0.0636–0.0716 | 0.0583–0.0693 |

- **Mean (max) |size − 0.05| over all 27 grid cells:**

  | Method | Mean | Max |
  |---|---|---|
  | M1 | 0.0464 | 0.0888 |
  | **M2** | **0.0170** | **0.0712** |
  | M3 | 0.0478 | 0.0935 |
  | M4a | 0.0415 | 0.1102 |
  | M4b | 0.0455 | 0.1128 |
  | DM95 | 0.0348 | 0.1299 |
- **Closest to 0.05:** M2 is closest in **26 of 27** cells. The exception is sqerr, h=8, n=50, where M1 = 0.0830 and M2 = 0.1045.
- **Smallest samples:** at h=8, n=50 (n/h ≈ 6) every method over-rejects. M2 gives 0.1045–0.1212 and M1 gives 0.0830–0.1389.
- **M2's Bartlett fallback** fires in 1.29% of reps at sqerr/h=8/n=50, 0.43% at decay/h=8/n=50, 0.08% at flat/h=8/n=50, 0.07% or less in every other cell, and never at n ≥ 200. R's rule (M2R) differs from M2 by at most 0.0012.
- **M1 vs M3:** the n−j divisor (M1) and the n divisor (M3) differ by at most 0.0046. Routing through hac.py (G) leaves the size essentially unchanged.

**Parity** (`e1_parity.out`; datasets ds1 = h1, ds2 = h2, ds3 = h4, ds4 = h8 "less", ds5 = h4 absolute "greater"):

| Comparison | max abs diff | max rel diff |
|---|---|---|
| statistic: `dm_test` vs R `dm.test` default ("acf") | 1.347e-01 (ds2) | 1.274e-01 |
| p-value: `dm_test` vs R default | 3.864e-02 (ds2: 0.13866 vs 0.177301) | 2.179e-01 |
| statistic at h = 1 (ds1): `dm_test` vs R default | 0 | 0 |
| statistic: `dm_test` vs R `varestimator="bartlett"` | 5.656e-03 (ds5) | 5.316e-03 |
| p-value: `dm_test` vs R bartlett | 1.274e-03 | 4.859e-03 |
| statistic: `dm_test` vs statsmodels (`lags=h-1, harvey_adj=True`) | 5.656e-03 | 5.316e-03 |
| p-value (two-sided): `dm_test` vs statsmodels | 2.549e-03 | 8.739e-03 |
| statistic: R bartlett vs statsmodels (`lags=h-1, harvey_adj=True`) | 1.110e-15 | 6.9e-16 |
| prototype M2 vs R default (statistic / p) | 2.2e-16 / 1.7e-16 | — |
| prototype M3 vs R bartlett (statistic / p) | 4.4e-16 / 1.1e-16 | — |
| NW94 bandwidth: Python vs `sandwich::bwNeweyWest` | 3.1e-15 | — |

- statsmodels' own default (`lags=max(h−1, ceil(n^{1/3}))`, `harvey_adj=False`, N(0,1)) is a different test. On ds1 it gives −1.795970 against −1.814301.
- R's `dm.test` body (printed in this session from forecast 9.0.2):
  - the default `varestimator="acf"` is `sum(c(d.cov[1], 2*d.cov[-1]))/n`, with `acf(type="covariance")` (divisor n);
  - it applies the HLN factor `k` and uses `pt(…, df=n-1)`;
  - on a non-positive variance it warns "Variance is negative. Try varestimator = bartlett. Proceeding with horizon h=1." and reruns at **h = 1**. It does not fall back to Bartlett.

### Verdict
- **The rectangular HLN window (C's option A) is the estimator that keeps size closest to 5%.**
  - It is closest in 26 of 27 cells, and its mean error is 1.7 percentage points against 4.6 for the current code.
  - It is also the only candidate whose size converges to 5%: 0.0486–0.0532 at n = 1000.
- **Bartlett at h−1 is oversized and does not converge.**
  - This applies both to the current code (M1) and to G's routing through hac.py (M3). They give 0.0666–0.1435 on the grid and still 0.0724–0.1080 at n = 1000.
  - G's change would only switch the divisor from n−j to n. That makes `dm_test` match R's non-default "bartlett" option and statsmodels with `lags=h-1, harvey_adj=True` to about 1e-15, but it fixes no size.
- **Widening the Bartlett window (2(h−1) or NW94) helps at large n but not enough.** It gives 0.058–0.078 at n = 1000 and is worse than M1 at h = 8, n = 50.
- **R uses the rectangular window** with divisor n, the HLN factor and t(n−1) by default. On a negative variance R reruns at h = 1.
  - C's fallback "to Bartlett" therefore follows R's *message*, not R's *behaviour*.
  - In this study the choice of fallback rule moved size by at most 0.0012.
- **X's open question is settled for the rectangular window.**
- **Cost of the change:** `dm_test` at h > 1 differs from R's default today by up to 0.135 in the statistic and 0.039 in the p-value (12.7% and 21.8% relative). At h = 1 the two agree exactly.

### Still open
- Power was not compared. A size-adjusted power comparison of M2 against Bartlett is needed before any claim beyond size.
- The fixed-smoothing alternatives (Coroneo–Iacone, EWC/#56) were not simulated.
- At n/h ≈ 6 (h = 8, n = 50) no candidate is acceptable (all ≥ 0.083).
- The DGPs are Gaussian MA, plus products of Gaussian MA errors. Heteroskedastic or heavy-tailed d were not tried.
- The HLN 1997 IJF article itself was not read; its derivation was taken from Harvey's 1997 thesis §2.3.
- C's proposed `bandwidth=` override was not evaluated.

---

## E3

### Question
At h > 1, what is the size of `gw_test` under the multi-step null E[d_{t+h} | F_t] = 0, and what is the size of a paper-faithful multi-step GW test? Separately, what does the demeaning defect cost at h = 1?

### Positions
- **G** (`temporalcv_audit_2026-12/04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:98-108`, table row :22):
  - `gw_test` has no `h` argument and rejects 65.2% / 99.6% / 100% at h=4 (n = 52/150/500) under H0, against 1.4% / 5.8% / 8.0% for its "true GW".
  - G's fix (:108) is to drop the demeaning, add `h`, date the instruments at lags h, h+1, …, use `hac.long_run_covariance(Z, bandwidth=h-1)` (Bartlett), and reject one-sided alternatives.
  - G's probe is `probes/probe_stat_tests_and_hac.py:138-179`, uncentred Bartlett.
- **C** (`docs/audits/2026-12-08/04_methodology_statistical_core.md:132-161`, recommendation :157-159): drop the demeaning; remove or document the one-sided p/2. C covers h = 1 only.
- **X:** no finding.
- **Primary source:** Giacomini & White, working paper of April 2003 (`refuter/sources/gw/gw.txt`), §3.3 "Multi-step conditional predictive ability test", eqs. (6)-(8) and Theorem 5.
  - The null (6) is H0,τ: E[ΔL_{m,t+τ} | F_t] = 0.
  - The test function h_t is "a q × 1 F_t-measurable test function", with Z_{m,t+τ} ≡ h_t ΔL_{m,t+τ}. In target-date indexing, the instrument d_{s−τ} is known at the origin s−τ.
  - The statistic (8) is T = n Z̄' Ω̃⁻¹ Z̄, with Ω̃ = n⁻¹ΣZZ' + n⁻¹Σ_{j=1}^{τ−1} w_{n,j} Σ[Z_t Z'_{t−j} + Z_{t−j} Z'_t]. This Ω̃ is uncentred and truncated at τ−1, "with w_{n,j} a weight function such that w_{n,j} → 1 as n → ∞ for each j = 1, …, τ−1 (see, e.g., Newey and West, 1987 and Andrews, 1991)". The test rejects when T exceeds χ²_{q,1−α}.
  - The paper's application (§5.3) uses h_t = (1, ΔL_t)'. Its Monte Carlo (§4) covers only τ = 1.
  - The published Econometrica (2006) text was not read; the section and equation numbers above are the working paper's.
- **Circulated author code:** `CPAtest.m`, headed "Raffaella Giacomini, 2003". I read two third-party GitHub copies, saved in `downloads/`; both name runmycode.org companion 88 as their origin, which I did not access. For τ > 1 the code uses instruments `[1, lossdiff(1:end-tau)]` and `NeweyWest(reg2, tau-1)`, which applies Bartlett weights 1 − j/τ to the **column-demeaned** Z (`NeweyWest_MLSRVARs.m`).

### Method
`e3_gw_size.py` uses seed 20261209 and 10,000 reps per cell, so the MC s.e. at 5% is 0.0022. q = 2.

- **H0 DGPs:** e₁ and e₂ are independent MA(h−1) with θ_j = 1 (flat) or θ_j = 0.8^j (decay), and d = e₁² − e₂². Then E[d_s | F_{s−h}] = 0 exactly.
- **H1 (h = 1):** iid errors with sd 0.85 against 1.0, an unconditional difference.
- **Grid:** h ∈ {1, 4}, n ∈ {100, 250, 500}, plus n = 2000 at h = 4.
- **Variants:**
  - **tcv** is `gw_test(n_lags=1)` as shipped. **tcv_chi2_1** is the same statistic referred to χ²(1).
  - **proto_rect** is the paper-faithful prototype: Z_s = [1, d_{s−h}]·d_s without demeaning, an uncentred Ω truncated at h−1 with w_j = 1, a Bartlett fallback when Ω is not positive definite, and χ²(2).
  - **proto_bart** is G's fix, with w_j = 1 − j/h.
  - **code03** is the circulated code: Bartlett with demeaned Z.
  - Ablations: **noHAC** sets Ω = Γ₀; **lag1_rect** uses the instrument d_{s−1} with the rectangular HAC.
- **Self-check:** at h = 1 the Wald p-value equals Corollary 2's nR² p-value (0.042750237230 both ways).

### Result (`e3_gw_size.out`)

| design | h | n | tcv | tcv vs χ²(1) | proto_rect | proto_bart (G) | code03 | noHAC | lag1_rect |
|---|---|---|---|---|---|---|---|---|---|
| H0 flat | 1 | 100/250/500 | 0.0108/0.0110/0.0148 | 0.0489/0.0462/0.0552 | 0.0403/0.0454/0.0513 | = proto_rect | = | = | = |
| H0 flat | 4 | 100/250/500 | 0.9459/1.0000/1.0000 | — | 0.0196/0.0322/0.0434 | 0.0413/0.0622/0.0759 | 0.0965/0.0828/0.0864 | 0.2299/0.2506/0.2519 | 0.2456/0.9020/0.9949 |
| H0 decay | 4 | 100/250/500 | 0.8748/0.9994/1.0000 | — | 0.0226/0.0342/0.0387 | 0.0387/0.0601/0.0684 | 0.0887/0.0813/0.0795 | 0.2019/0.2139/0.2220 | 0.2150/0.8844/0.9929 |
| H0 flat | 4 | 2000 | 1.0000 | — | **0.0494** | **0.0862** | 0.0886 | 0.2642 | 1.0000 |
| H0 decay | 4 | 2000 | 1.0000 | — | **0.0476** | **0.0769** | 0.0798 | 0.2277 | 1.0000 |
| H1 uncond | 1 | 100/250/500 | 0.0099/0.0124/0.0144 | 0.0508/0.0542/0.0523 | 0.2446/0.6050/0.9089 | = | = | = | = |

The rectangular Ω was not positive definite in 0.39% (flat) and 0.44% (decay) of reps at n = 100, in 0.02% or fewer at n = 250, and never at n ≥ 500.

### Verdict
- **G's diagnosis is confirmed.**
  - Under the multi-step null, the shipped `gw_test` rejects 87–100% at h = 4 for n = 100–500, and 100% at n = 2000.
  - Both repairs are needed. Dating the instruments at the origin alone (noHAC) still gives 20–26%. The HAC alone with lag-1 instruments (lag1_rect) gives 21–100%, growing with n.
- **C's fix (drop the demeaning) is necessary but covers h = 1 only.** At h = 1 the demeaning cuts size to 1.1–1.5% (the prototype gives 4.0–5.1%). It also cuts power against an unconditional difference to 1.0–1.4%, against 24.5% / 60.5% / 90.9% for the prototype.
  - Referred to χ²(1), the demeaned statistic has size 4.6–5.5% and power 5.1–5.4%.
  - The demeaning therefore removes the unconditional moment completely; it is not merely a degrees-of-freedom error.
- **The paper-faithful prototype is the right repair, with one correction to G's fix.**
  - The prototype (instruments known at the origin, uncentred Ω truncated at h−1 with unit weights) converges to nominal size: 0.0494 and 0.0476 at n = 2000. It is undersized at small n (0.020–0.023 at n = 100).
  - G's Bartlett(h−1) weights break the paper's condition w_{n,j} → 1. Their size rises with n, to 0.0769–0.0862 at n = 2000.
  - The circulated CPAtest code (Bartlett, demeaned Z) gives 0.0795–0.0965.
- **Recommendation:** use G's structure (an `h` argument, instruments at lags h, h+1, …, a HAC truncated at h−1), but with rectangular weights and a positive-definite fallback, as for DM in E1.

### Still open
- Power of the h > 1 prototype was not measured.
- Only `n_lags = 1` was tested.
- The one-sided p/2 issue (C and G agree) was not simulated here.
- The prototype's under-rejection at n = 100 (2.0%) may warrant a small-sample correction, which was not studied.
- The published 2006 Econometrica wording of §3.3 was not checked against the 2003 working paper.
- The original runmycode copy of CPAtest.m was not accessed; only two third-party copies were read.

---

## E4

### Question
At h > 1, which repair of `forecast_encompassing_test` gives correct size: the Bartlett(h−1) HAC sandwich through `hac.newey_west_covariance`, or the MHLN statistic of Harvey, Leybourne and Newbold (1998)?

### Positions
- **C** (`docs/audits/2026-12-08/04_methodology_statistical_core.md:194-219`, recommendation :218): compute the meat with `hac.newey_west_covariance(residuals, X, bandwidth=h-1)`, or implement MHLN, a DM-type test on d_t = (e_A − e_B)e_A with the HLN factor and t(n−1).
- **G** (`temporalcv_audit_2026-12/04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:115-118`, table row :24): replace the meat with `hac.newey_west_covariance(residuals, X, bandwidth=max(0, h-1), kernel="bartlett").covariance` and "optionally add exact HLN (1998) modified-DM mode". G09:33 names `long_run_covariance` instead (per `cmp_stats.md`).
- **X:** no finding.
- **Primary source:** HLN 1998 (JBES) itself was not accessible. Harvey's 1997 thesis, chapter 3 (`refuter/sources/hln/thesis.txt`), is its precursor and cites HLN (1998).
  - §3.5, eqs. (3.40)-(3.42), pp. 110-112: under H0, E(e²₁ₜ − e₁ₜe₂ₜ) = 0. The test is DMm = n^{−1/2}[n+1−2h+n⁻¹h(h−1)]^{1/2} DM, with V̂ = n⁻¹(γ̂₀ + 2Σ_{k=1}^{h−1} γ̂ₖ) (divisor n, unit weights), "compare with t_{n−1} critical values". The test is one-sided, H1: λ > 0.
  - The thesis says the DM-type tests "can be readily used for multi-step-ahead prediction (the other tests require further modifications to account for error autocorrelation …)" (p. 113).
  - Its Table 3.4 (p. 115; h=2, normal errors, θ=0.9, one-sided 5%) gives DMm sizes of 5.37 / 5.38 / 5.47 / 5.43% at n = 64 / 128 / 256 / 512.

### Method
`e4_enc_size.py` uses seed 20261210 and 10,000 reps per cell, so the MC s.e. at 5% is 0.0022.

- **H0 DGP:** e_A = MA(h−1) with θ = 1 (scaled by 1/√h), u = an independent MA(h−1), and e_B = e_A + u, so E[e_A(e_A−e_B)] = 0. The innovations are either Gaussian ("gauss") or bivariate t5 with a shared scale ("t5": uncorrelated but dependent, heavy-tailed).
- **Grid:** h ∈ {2, 4}, n ∈ {50, 100, 200}.
- **Methods:**
  - **cur** is the shipped function, both two-sided and with `alternative="a-encompasses-b"`.
  - **sand** is the same regression with `hac.newey_west_covariance(..., bandwidth=h-1, kernel="bartlett")` and t(n−2).
  - **mhln** is MHLN with the rectangular window, the HLN factor, t(n−1) and a Bartlett fallback.
  - **mhlnb** (ablation) is MHLN with the Bartlett(h−1) variance.
- **Scale check:** the same data at scales 0.01, 1 and 100.

### Result (`e4_enc_size.out`)
**Scale check** (h = 4):

| Scale | current t | sandwich t | MHLN |
|---|---|---|---|
| 0.01 | −7975.2482 | −1.032446 | −0.871116 |
| 1 | −6.2385 | −1.032446 | −0.871116 |
| 100 | −0.0007 | −1.032446 | −0.871116 |

The sandwich and MHLN give the same value at every scale; the current statistic does not.

**Size under H0, nominal 5%:**

| Test | two-sided, all 12 cells | one-sided (λ > 0), all 12 cells | mean (max) \|size−0.05\|, two-sided | one-sided |
|---|---|---|---|---|
| current | 0.5853–0.7957 | 0.3183–0.4152 | — | — |
| Bartlett sandwich | 0.0860–0.2046 | 0.0772–0.1462 | 0.0828 (0.1546) | 0.0531 (0.0962) |
| **MHLN** | **0.0437–0.0739** | **0.0462–0.0646** | **0.0066 (0.0239)** | **0.0059 (0.0146)** |
| MHLN with Bartlett variance | 0.0625–0.0865 | 0.0641–0.0806 | 0.0278 (0.0365) | 0.0227 (0.0306) |

- **Sandwich, cell by cell:** at gauss h=4 it gives 0.1740 / 0.1333 / 0.1124 for n = 50/100/200, and at t5 h=4 it gives 0.2046 / 0.1628 / 0.1320.
- **MHLN at n ≥ 100:** 0.0457–0.0607 two-sided and 0.0468–0.0562 one-sided.
- **MHLN fallback:** at most 0.07% of reps.
- **Agreement with HLN:** MHLN's one-sided size at gauss h=2 (0.0561 / 0.0556 / 0.0550) agrees with the thesis's Table 3.4.

### Verdict
- **The evidence supports MHLN.**
  - It holds size within 2.4 percentage points of 5% in every cell, and within 1.1 points at n ≥ 100.
  - It does so for both Gaussian and heavy-tailed dependent errors, and it is scale-invariant.
- **The Bartlett(h−1) sandwich that C and G both name as the first option is not adequate.** It removes the scale dependence but over-rejects at 8.6–20.5% two-sided (7.7–14.6% one-sided). It is still 8.6–13.2% at n = 200.
- **Part of the sandwich's excess comes from the Bartlett(h−1) weights.** The same E1 defect shows here: MHLN with Bartlett weights gives 6.3–8.7%. The remainder comes from the regression sandwich itself.
- **The shipped code rejects a true null 59–80% of the time** (two-sided, unit scale) and depends on the units of y.
- **Recommendation:** implement MHLN (HLN 1998 / thesis eq. (3.42)) for h ≥ 1. It is one-sided against λ > 0 in the source, while the function's default is two-sided; the API needs a decision. Keep λ̂ from the regression only as the reported combination weight.

### Still open
- The HLN 1998 JBES article itself was not read; the thesis chapter and Clements & Harvey (2006, WP 774) stand in for it.
- Power was not compared.
- The current regression includes an intercept, whereas HLN's regression (3.5)/(3.6) has none; the effect of this on λ̂ was not studied.
- Behaviour at h = 1 (homoskedastic OLS SE with t5 errors, HLN's original motivation) was not re-simulated here.
- The two-sided versus one-sided default is a design decision for the maintainer.

---

## Files
All files are in `evidence/multistep/`:
- `RESULTS.md` (this file)
- `e1_dm_size.py` and `.out`
- `e1_parity.py`, `e1_parity.R` and `e1_parity.out`
- `data/` (ds1–ds5 CSVs and the manifest read by both R and Python)
- `e3_gw_size.py` and `.out`
- `e4_enc_size.py` and `.out`
- `downloads/` (third-party copies of CPAtest.m, NeweyWest.m and CPAtest.R, fetched with read-only `gh api` from GitHub repositories MichaelGrammmatikopoulos/MLSRVARs and cheaton/China-Forecasting; they were read but never executed)
