# Methodology of the statistical core — temporalcv audit 2026-12-08
> Scope: `statistical_tests.py`, `hac.py`, `inference/`, `bagging/strategies/*` (bootstrap math only), `conformal.py`, `lag_selection.py`, `stationarity.py`, and the formula-bearing parts of `SPECIFICATION.md`, `docs/knowledge/mathematical_foundations.md`, `docs/api/{statistical_tests,hac,conformal}.md`; open issues #52 #55 #56 #59; open PR #60 · Commit: 55b87d9 · Auditor: Claude (subagent A) · Method: line-by-line comparison with primary sources (research-kb chunks, the GW working paper, the Stata manual) and reference implementations (R `forecast` 9.0.2 `dm.test`, R `sandwich` `bwNeweyWest`, statsmodels 0.15 `pesaran_timmermann` and `cov_hac`, `rugarch::DACTest`, `arch` 9.0.0 `SPA`/`PhillipsPerron`/`optimal_block_length`), plus Monte Carlo checks of size, power and coverage. Scripts and outputs: `$S/A/` (each finding names its script; outputs are in the matching `.out` files).

## Summary
**Six inferential procedures give wrong answers at their defaults, each reproduced on 55b87d9.** They are:
- the self-normalized DM/CW test (size 0, power flat in n);
- the Pesaran–Timmermann test (1% size at nominal 5%);
- the Giacomini–White test (no power against an unconditional difference);
- Hansen's SPA "main" p-value (zero power);
- `forecast_encompassing_test` at h > 1 (its verdict depends on the units of y);
- `wild_cluster_bootstrap` (its "CI" is the null distribution centred at zero).

All six carry `[T1]` tags. The SN and PT errors survived because their "known-answer" tests restate the code's own constants and formula.

The well-trodden paths are sound: `dm_test` at h = 1 matches R `forecast::dm.test` to 4e-15 on identical data, and `hac.py` matches statsmodels to 1e-15.

Beyond those two paths the problems are moderate but systematic:
- DM at h > 1 stays oversized as n grows, because it uses Bartlett weights at a fixed bandwidth h−1.
- `compare_horizons` reruns the same errors at every horizon.
- Both "adaptive" conformal predictors depend on the units of y, and the Bellman one does not implement Yang–Candès–Lei.
- Split conformal uses one order statistic too many.

The #59 cube-root bug lives at six sites; PR #60 is correct but fixes only two of them.

## Findings index
| ID | Severity | Confidence | One-line summary |
|---|---|---|---|
| STAT-01 | blocker | high | Self-normalized DM/CW: statistic lacks √n and critical values are wrong; size 0, power flat in n |
| STAT-02 | blocker | high | `pt_test` adds V(P*) instead of subtracting it (and uses n⁻¹ for an n⁻² term): size ≈1% |
| STAT-03 | blocker | high | `gw_test` demeans d before forming h_t·d_t: no power against unconditional differences |
| STAT-04 | blocker | high | `spa_test` main p-value recentres in the wrong direction: zero power; labels swapped |
| STAT-05 | blocker | high | `forecast_encompassing_test` (h>1) HAC meat is the LRV of products: not scale-invariant |
| STAT-06 | blocker | high | `wild_cluster_bootstrap`: "CI" centred at 0, SE uncentred, Webb weights have variance 7/6 |
| STAT-07 | fix-recommended | high | DM at h>1: Bartlett at fixed bandwidth h−1 is inconsistent; size 8–9% at n=512 |
| STAT-08 | fix-recommended | high | `compare_horizons` runs DM on the same errors at every h; reports spurious horizons |
| STAT-09 | fix-recommended | high | RC/SPA report statistics inflated by √n; silent 1e-10 SE floor; RC is not White's |
| STAT-10 | fix-recommended | high | #59 floor(n^(1/3)) one short at cubes: six sites, issue names two |
| STAT-11 | fix-recommended | high | PR #60: correct for its two sites; misses four; CI has not run |
| STAT-12 | fix-recommended | high | #55 reproduced on 55b87d9; Bellman shares the unit dependence; "γ=0.1 per paper" false |
| STAT-13 | fix-recommended | high | `BellmanConformalPredictor` is not BCI: DP ignores forecasts; keeps the 100 largest residuals |
| STAT-14 | fix-recommended | high | Split conformal uses the (k+1)-th order statistic; k>n silently gives a finite interval |
| STAT-15 | fix-recommended | high | Conformal docs promise coverage under "stationary" data; 0.80 at φ=0.98 for a 0.90 target |
| STAT-16 | fix-recommended | high | QS kernel truncated at the bandwidth: non-PSD (silent in `long_run_covariance`) |
| STAT-17 | fix-recommended | high | Two HAC implementations with different divisors, bandwidths and floors; foundations doc says 1/n |
| STAT-18 | fix-recommended | high | #52 on main: constant series gives FINITE garbage ICs and lag 5; proposed fix misses it |
| STAT-19 | fix-recommended | medium | #56 real: no fixed-b or EWC; automatic-bandwidth HAC t-tests are 8–15% at nominal 5% |
| STAT-20 | fix-recommended | high | `pp_test` is Dickey–Fuller with 0 lags, not Phillips–Perron |
| STAT-21 | fix-recommended | medium | n^(1/3) block rule called "[T1] optimal"; MBB CI covers 62% at φ=0.9 |
| STAT-22 | minor-observation | high | 4(T/100)^(2/9) is labelled "Andrews (1991) rule" and "NW 1994's rule of thumb"; it is neither |
| STAT-23 | minor-observation | medium | CW: two-sided default, absolute loss with squared adjustment, "CW = DM" claim false |
| STAT-24 | minor-observation | high | PT: n checked before zero filtering (n_eff=5 accepted); "3-class unpublished" is false |
| STAT-25 | minor-observation | medium | `BootstrapUncertainty`: iid residual percentile intervals with noisy per-point widths |
| STAT-26 | accepted-as-design | high | `hac.py` equals statsmodels `cov_hac` (mean, sandwich, matrix) to ~1e-15 |
| STAT-27 | accepted-as-design | high | `dm_test` at h=1 equals R `forecast::dm.test` exactly on identical data |

---

### STAT-01: Self-normalized DM/CW: statistic lacks √n and critical values are wrong

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S8).** The one-sided values in option A (3.83 / 5.29 / 8.59) are slightly off. A recorded simulation with 400,000 draws at n = 2,000 gives one-sided 3.876 / 5.331 / 8.572 and two-sided 5.316 / 6.728 / 9.997 (`evidence/resolve/r3_sn_critical_values.py`). Lobato's table gives two-sided 5.321 / 6.738 / 9.988. Use Lobato's values for two-sided tests and the recorded simulation for one-sided ones.

**Axis:** Correctness · Domain methodology
**File(s):** `src/temporalcv/statistical_tests.py:514-525` (critical values), `:584-585` (variance), `:861` (DM statistic), `:1464`, `:1494`, `:1517` (CW), `:609-649` (`_sn_pvalue`); `SPECIFICATION.md:178-213`; `tests/known_answer/test_sn_critical_values.py:44-53,139-149`
**Severity:** blocker
**Confidence:** high
**Evidence:** `A/sim_sn.py` → `sim_sn.out`
```
Simulated quantiles of |W(1)|/sqrt(int B^2):  90%: 5.29  95%: 6.72  99%: 9.97
Lobato (2001) U = t^2 critical values 28.31/45.40/99.76 -> sqrt: [5.32 6.74 9.99]
temporalcv _SN_CRITICAL_VALUES: ('two-sided', 0.05): 2.22, ('two-sided', 0.1): 1.82, ...
n=100: tcv stat=-1.8628; dbar/sqrt(V)=-1.8628; sqrt(n)*dbar/sqrt(V)=-18.6282
    n   sd2  reject@5% (SN)  reject@5% (HAC)
  100   1.0           0.000            0.044      <- size
  100   1.5           0.027            0.979
 2000   1.5           0.017            1.000      <- SN power FALLS with n
```
(Abridged; the full table, including sd2 = 3.0 at ≈0.31 for every n, is in `sim_sn.out`.)

**Observation**
- `compute_self_normalized_variance` returns V = n⁻²ΣS_k². This is Shao/Lobato's normalizer D_n, which converges to σ²∫B(r)²dr and stays O(1).
- `dm_test` then forms `d_bar / sqrt(var_d)` (`:861`). The √n is missing, so under H0 the statistic shrinks like n^(-1/2).
- The critical values (2.22 two-sided at 5%) are attributed to "simulation (Shao 2010, Lobato 2001)" of "W(1)²/∫W(r)²dr". The correct functional has a Brownian **bridge** in the denominator. Its |t| quantiles are 5.32 / 6.74 / 9.99, which equal √ of Lobato's U critical values 28.31 / 45.40 / 99.76; my simulation gives 5.29 / 6.72 / 9.97.
- CW uses the same code path.

**Reasoning**
- The two errors partly offset, but not in a way that yields a test.
- The statistic converges to a constant times d̄/σ under the alternative. It never diverges, so the test is **inconsistent**: at a standard-deviation ratio of 1.5, power is 2.7% at n=100 and 1.7% at n=2000.
- Under H0 the rejection rate is 0.000.
- The docstring (`:694-696`) and SPEC §3.4 advertise "more robust size control … slightly lower power", and SPEC recommends the method for small samples. A user who follows that advice never finds a difference.
- The "known-answer" test compares the source table with an identical copy kept in the test file (`:44-53`). It also asserts the values lie in [1, 5] (`:139-149`), which rules out the correct values. Its Lobato citation (96(453), 169-176) disagrees with the source's (96(455), 1066-1076).

**Options**
- A: Statistic `sqrt(n)*d_bar/sqrt(V)`. Critical values from the bridge functional; tabulate several α, or simulate once and ship a quantile table. Two-sided 5% = 6.74. One-sided: the 90/95/99% quantiles of t are 3.83 / 5.29 / 8.59 (my simulation: 100,000 draws, each path discretized at N = 2000 steps).
  - Pros: correct.
  - Cons: changes every SN result.
- B: Remove `variance_method="self_normalized"` until A lands.
- C: Status quo. Indefensible.

**Recommendation:** A. Rewrite the known-answer test to simulate the functional rather than restate constants. Add an MC size test at n ∈ {50, 200}.

### STAT-02: `pt_test` adds V(P*) instead of subtracting it: size ≈1%

**Axis:** Correctness
**File(s):** `statistical_tests.py:1719-1727,1748`; `SPECIFICATION.md:219-220`; `docs/knowledge/mathematical_foundations.md:128-139`; `tests/known_answer/test_pt_paper_values.py:13,54-79`
**Severity:** blocker
**Confidence:** high
**Evidence:** `A/pt_check.py` → `pt_check.out`
```
one sample n=120: temporalcv z=1.4851 p=0.0688 | rugarch-formula z=2.1885 p=0.0143 | statsmodels z=2.1794
    n  mu_a  beta     tcv  PT1992
  100   0.0   0.0   0.010   0.051     <- size, balanced signs
  100   0.8   0.0   0.003   0.065     <- size, skewed signs
  100   0.0  0.25   0.224   0.479     <- power
```
- `rugarch::DACTest` (fetched from the CRAN mirror): `s_n = (p_hat - p_star)/sqrt(p_hat_var - p_star_var)`, with `(4*p_x*p_y*(1-p_x)*(1-p_y))/n^2`.
- statsmodels 0.15 `pesaran_timmermann`: `variance = v_hat - w_hat`.

**Observation**
- The code uses `var_total = var_p_hat + var_p_star` (`:1727`), and its 4-term is divided by n (`:1723`).
- PT (1992) define S_n = (P̂ − P̂*)/{V̂(P̂) − V̂(P̂*)}^½, and the 4-term carries n⁻².
- Two independent implementations above agree with PT (1992).
- `mathematical_foundations.md:132-133` has the n⁻² term right but the "+" wrong. So docs and code also disagree with each other.
- The "paper values" test re-implements the code's formula (`test_pt_paper_values.py:70-79`).

**Reasoning**
- Under H0, Var(P̂ − P̂*) = V(P̂) − V(P̂*), because P̂* is estimated from the same data.
- Adding instead of subtracting inflates the denominator by about √2 at balanced signs, and by more with skewed signs.
- Consequences: size 0.2–1% at nominal 5%, and the power to detect directional skill is roughly halved. This is a primary trust-surface test, and it is tagged `[T1] PT test 2-class formulas`.

**Recommendation:** Use the PT formula (sign and n⁻²), and guard against a non-positive denominator. Replace the known-answer test with a cross-check against `statsmodels.stats.diagnostic.pesaran_timmermann`, which is available from statsmodels 0.15; it drops the O(n⁻²) term, so compare with a tolerance. Fix SPEC §3.5 and mathematical_foundations §3.3–3.4.

### STAT-03: `gw_test` demeans d before forming h_t·d_t, killing the unconditional moment

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E3).** The fix is necessary but covers only h = 1. `gw_test` has no `h` argument, and at h = 4 it rejects 87–100% under the null (found by the Gemini audit, G04 §2.2). A version written from the paper, with instruments dated at the forecast origin and a rectangular HAC truncated at h−1, rejects 2.0–4.3% for n = 100–500 and 4.8–4.9% at n = 2,000. Both parts are needed (`evidence/multistep/e3_gw_size.py`). Placement: the demeaning in 2.3.2; `h` in 2.4.0.

**Axis:** Correctness
**File(s):** `statistical_tests.py:1023-1030` (algorithm text), `:1162-1168` (demeaning), `:1218-1236` (p-value), `:1043-1048` (interpretation table); `SPECIFICATION.md:252-256`
**Severity:** blocker
**Confidence:** high
**Evidence:** `A/gw_check.py` → `gw_check.out`
```
design                                        n  tcv_gw  GW_cor2     dm
H0: equal accuracy, iid                     100   0.009    0.039  0.046
H1: model 2 worse by sd 1.5, no dynamics    100   0.018    0.939  0.979
H1: model 2 worse by sd 1.3, no dynamics    300   0.015    0.981  0.991
```
Primary source: Giacomini & White, working-paper version of April 2003 (eScholarship 5jk0j5jh), Corollary 2: "nR², where R² is the uncentered squared multiple correlation coefficient for the artificial regression of the constant unity on the 1 × q vector (h_t ΔL_{m,t+1})". ΔL is not demeaned.

**Observation**
- The code regresses 1 on `(d − d̄)·[1, d_{t−1}, …]`.
- The first regressor sums to zero in-sample, so the E[d_{t+1}] = 0 moment contributes nothing, yet the degrees of freedom still count it (q = 1 + τ).
- One-sided p-values are `chi2_p / 2` (`:1232,1236`). A χ² Wald test has no one-sided version.

**Reasoning**
- Size is about 1% instead of 5%.
- A model that is better uniformly, with no dynamics, is rejected 1.5–1.8% of the time, against 94–100% for GW proper.
- The docstring table's "Sig DM / Not sig GW → better on average, but not predictably" is an artifact of this bug: under GW, an unconditional difference also rejects.

**Recommendation:**
- Drop the demeaning; this is a one-line fix.
- Remove the one-sided alternatives, or document them as a heuristic.
- Fix SPEC §3.6 step 3.
- Add an MC test: a uniform mean shift must reject.

### STAT-04: `spa_test` main p-value recentres in the wrong direction; labels swapped

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), P5, Q2, E5).** The algorithm in the recommendation is Hansen's, but the labels are wrong. The three values listed (max(d̄, 0), the thresholded value, d̄) are the amounts g_l, g_c, g_u that the bootstrap subtracts, not the estimators μ̂. Hansen (2005, pp. 368–372) defines μ̂ˡ = min(d̄, 0) and μ̂ᵘ = 0; the identity d̄ − g_i(d̄) = μ̂_i holds exactly (`evidence/sources/p5_recentring.out`). The owner chose delegation (Q2): `spa_test` becomes a wrapper over `arch.bootstrap.SPA` in 2.4.0, accepted on the parity measured in E5.

**Axis:** Correctness
**File(s):** `statistical_tests.py:3340-3377` (recentring at `:3359-3365`, "lower" at `:3367-3373`); docstrings `:2971-2977,3261-3264`
**Severity:** blocker
**Confidence:** high
**Evidence:** `A/spa_check.py` → `spa_check.out` (arch 9.0.0 SPA on identical losses, stationary bootstrap, block 5)
```
one clearly better model (sd .8) + 2 equal
  temporalcv spa: pvalue(main)=0.483 consistent=0.006 lower=0.113
  arch SPA      : lower=0.014 consistent=0.035 upper=0.035
MC (R=200, n=200, 3 models, B=199): rejection rate at 5%
  H0 all equal: tcv_main=0.000, tcv_cons=0.060, arch_cons=0.060
  H1 one model sd .8: tcv_main=0.000, tcv_cons=0.820, arch_cons=0.830
```

**Observation**
- In loss-differential units, the code's "main" bootstrap draw is (d̄* − d̄) + max(d̄, 0).
- Hansen's "lower" (arch's `lower_mean[lower_mean<0]=0`, printed source) is d̄* − max(d̄, 0) = (d̄* − d̄) + min(d̄, 0).
- The effect: good models are shifted **up** by their own mean, so the bootstrap reproduces the observed statistic and p ≈ 0.5.
- "pvalue_consistent" is the fully recentred draw. That is Hansen's **upper** (RC-like) p-value, not the consistent one.
- "pvalue_lower" subtracts the minimum d̄ across all models from every model. This corresponds to no estimator in Hansen (2005).
- T^SPA lacks the max(0, ·).

**Reasoning**
- The recommended p-value ("Main SPA p-value (recommended)", `:3262`) has zero power: 0/200 rejections when one model is clearly better.
- The p-value that does work is labelled "Conservative".
- Users reading the docstring will conclude no model beats the benchmark.

**Recommendation:** Implement Hansen's three μ̂ estimators exactly (μ̂ˡ = max(d̄,0); μ̂ᶜ with the √(2 log log n) threshold; μ̂ᵘ = d̄). Alternatively, delegate to `arch.bootstrap.SPA` (arch is already the de facto dependency of the volatility metrics). Add an arch-parity test.

### STAT-05: `forecast_encompassing_test` (h>1) HAC meat is the LRV of products: not scale-invariant

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E4).** The first remedy is oversized: the Bartlett sandwich at h−1 is unit-free but rejects 8.6–20.5% two-sided under the null. The second, MHLN, rejects 4.4–7.4% two-sided and matches Harvey's 1997 thesis, Table 3.4 (`evidence/multistep/e4_enc_size.py`). Use MHLN. Placement: 2.3.2.

**Axis:** Correctness
**File(s):** `statistical_tests.py:2768-2779` (meat; dead expression at `:2777`), `:2780-2783` (h=1 OLS variance), `:2790-2792`
**Severity:** blocker
**Confidence:** high
**Evidence:** `A/enc_check.py` → `enc_check.out`
```
scale=   1.0: tcv lambda=0.4139 t=14.8738 p=0 | statsmodels HAC(Bartlett, maxlags=2) t=8.9400
scale=1000.0: tcv lambda=0.4139 t=0.0000 p=1 | statsmodels HAC(Bartlett, maxlags=2) t=8.9400
h=1: tcv t=12.4007 vs statsmodels nonrobust OLS t=12.4007
```

**Observation**
- `meat[i,j] = compute_hac_variance(u_X[:,i]*u_X[:,j], bw)*n` computes the long-run variance of the **product series** u_i·u_j. That is a fourth-moment quantity, in units of y⁴x⁴.
- The HAC meat Σ_j w_j Γ_j of u_t = e_t x_t is what is needed. For comparison, `hac.newey_west_covariance` does this correctly.
- At h = 1 the code uses the homoskedastic σ²(X'X)⁻¹.

**Reasoning**
- The same data expressed in thousands flips the decision from "B adds information" (t = 15) to "A encompasses B" (t = 0, p = 1).
- `forecast_encompassing_bidirectional` inherits the problem, so its "use_a/use_b/combine" recommendation is unit-dependent.
- At h = 1, HLN (1998) proposed their robust MHLN statistic precisely because the regression t-test is unreliable under non-normal errors; the code ships the non-robust version.

**Recommendation:**
- Compute the meat with `hac.newey_west_covariance(residuals, X, bandwidth=h-1)`, or implement HLN's MHLN directly: a DM-type test on d_t = (e_A − e_B)e_A with the HLN factor and t(n−1).
- Add a scale-invariance test.

### STAT-06: `wild_cluster_bootstrap`: "CI" centred at zero, SE uncentred, wrong Webb weights

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E2).** Of the two interval options, only the t interval over clusters works: it covers 0.948–0.952 at G = 5–50. The centred percentile interval (the first option, which Gemini also proposes) under-covers: 0.820 / 0.885 / 0.902 at G = 5 / 8 / 12 (`evidence/bootstrap_spa/e2_wild_cluster.out`). The corrected Webb points bring the p-value's size from 0.009–0.031 to 0.044–0.053 at G = 5–12, so keeping the p-value is supported. Placement: 2.3.2.

**Axis:** Correctness · Domain methodology
**File(s):** `src/temporalcv/inference/wild_bootstrap.py:145` (weights), `:307` (draws), `:310` (SE), `:313-314` (CI), `:319-320` (p-value), `:78-79` ("divide p by 2")
**Severity:** blocker
**Confidence:** high
**Evidence:** `A/wild_check.py` → `wild_check.out`
```
temporalcv Webb weights: mean 0.0 E[w^2] 1.1667 (Webb: E[w^2]=1)
folds=[0.3, 0.32, 0.29, 0.31, 0.33, 0.3, 0.28]: estimate=0.304  CI=[-0.241, 0.240]  contains estimate? False  se=0.1244  sd/sqrt(K)=0.0065
K=10 iid N(1.0,1) folds: coverage of 95% 'CI' for the true mean = 0.297
```
Stata `[R] wildbootstrap` manual (text extracted from the PDF): "webb six-point distribution assigns probability of 1/6 to the points ±√1/2, ±1, and ±√3/2".

**Observation**
- Each bootstrap draw is mean(w_k·d_k), with E[w] = 0. That is a sign-flip null distribution centred at 0.
- The returned `ci_lower/ci_upper` are its percentiles, so they bracket zero, not the estimate.
- The SE (`:310`) is the SD of those uncentred draws, ≈ √(E[w²]·mean(d²)/K). It therefore includes d̄².
- The Webb points are ±0.5, ±1, ±1.5, which have variance 7/6, instead of ±√½, ±1, ±√(3/2).

**Reasoning**
- The p-value is a defensible randomization test of a symmetric null. The CI and SE are not estimates of anything about the statistic.
- With 7 folds near 0.30, the "95% CI" [−0.24, 0.24] excludes the estimate, and the SE is 19 times the sampling SE.
- The Monte Carlo test (`tests/monte_carlo/test_wild_bootstrap_coverage.py:27-112`) checks only type I error and power, never CI coverage.

**Recommendation:**
- CI: build it from (d̄ + mean(w·(d − d̄))), i.e. resample the centred fold residuals and add back d̄, or use a t-interval with s/√K.
- SE: use the centred residuals.
- Weights: use the correct Webb points.
- Docs: drop "divide p by 2" unless the estimate's sign matches the alternative.

### STAT-07: DM at h>1 uses Bartlett at fixed bandwidth h−1: inconsistent, oversized

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E1).** The diagnosis stands, and a larger grid confirms it. Over h ∈ {2, 4, 8} and n ∈ {50, 100, 200}, with 20,000 reps per cell, the rectangular estimator is closest to 5% in 26 of 27 cells. At n = 1,000 it gives 0.049–0.053, while the current Bartlett estimator still gives 0.072–0.108 (`evidence/multistep/e1_dm_size.out`). Option A's fallback needs correcting. R does not fall back to Bartlett: on a negative variance `forecast::dm.test` warns and reruns at h = 1. temporalcv should not switch estimators silently either; it should raise or warn and report the event. The rectangular variance was non-positive in at most 1.29% of reps, and never at n ≥ 200. Placement: 2.4.0.

**Axis:** Domain methodology
**File(s):** `statistical_tests.py:880-897` (bandwidth h−1 with Bartlett weights from `:500-504`), `:925-928` (HLN factor), `:736-738` (docstring rationale); `SPECIFICATION.md:150,165-176`; `mathematical_foundations.md:68-97`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
- `A/sim_dm_size.py` → `sim_dm_size.out`: H0, MA(h−1) errors with θ = 0.9, R = 4000, nominal 5%.
```
    n   h  tcv_reject  rect_reject
  128   4       0.084        0.058
  512   2       0.078        0.056
  512   8       0.093        0.058
(ii) h=1, AR(1) errors, n=30..500:  phi=0.5 -> 0.115-0.134;  phi=0.8 -> 0.339-0.358;  phi=0.95 -> 0.647-0.668
```
(Abridged; full table in `sim_dm_size.out`.)
- HLN (1997) §2 (research-kb chunks `4ff722f5`, `5aefa62b`): "The estimator employed by Diebold and Mariano can then be written as (5) … employing an approximately unbiased estimator … leads to a modified Diebold-Mariano test statistic (9)". The correction is derived for the DM estimator with rectangular weights.
- R `forecast::dm.test` default `varestimator="acf"` (body printed): `sum(c(d.cov[1], 2 * d.cov[-1]))/n`.

**Observation**
- With bandwidth h−1, the code's Bartlett weights are 1 − j/h. For h = 2 the lag-1 autocovariance gets weight ½.
- For an MA(h−1) loss differential the LRV is γ₀ + 2Σ_{j<h} γ_j. A fixed-bandwidth Bartlett estimate converges to γ₀ + 2Σ(1 − j/h)γ_j, which is not the LRV.
- The HLN factor and t(n−1) are applied to that estimator anyway.
- `dm_test` exposes no bandwidth or kernel argument.
- At h = 1 the bandwidth is 0, which is valid only for optimal one-step forecasts.

**Reasoning**
- The over-rejection does not shrink with n (7.8–9.3% at n = 512); the rectangular HLN estimator converges to 5%.
- The Bartlett choice buys non-negativity, which the rectangular estimator lacks (5% negative variance at n = 32, h = 8). It is an undocumented trade of consistency for positivity.
- The AR(1) result shows that ML forecasters' autocorrelated one-step errors give 11.5–67% size with no way to request HAC.

**Options**
- A: Default to the HLN/DM rectangular estimator. When it is negative, fall back to Bartlett with a warning (R's message suggests the same).
  - Pros: matches the papers and R.
  - Cons: changes h>1 results.
- B: Keep Bartlett, but add `bandwidth=`/`kernel=` and a data-driven option; document that Bartlett at h−1 is not the HLN estimator.
- C: Status quo plus a docs warning.

**Recommendation:** A plus B's `bandwidth=` override. Changing results needs a CHANGELOG "Changed" entry.

### STAT-08: `compare_horizons` reruns DM on the same errors at every h

**Axis:** Domain methodology · API design
**File(s):** `statistical_tests.py:2346-2478` (loop at `:2456-2465`), `:2481-2583` (`compare_models_horizons`), properties `:2104-2171`; `docs/api/statistical_tests.md:585-600`; `docs/auto_examples/09_multi_horizon.rst:98-101`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `A/horizons2.py` → `horizons2.out`
```
seed 6: identical data at every h; p by h = {1: 0.0212, 2: 0.0283, 4: 0.0359, 8: 0.0593, 12: 0.0796}; 'predictability horizon' = 8; pattern = degrading
seeds (of 400) where a 'predictability horizon' >1 is reported from identical data: 47
```

**Observation:** The function takes a single pair of error arrays and runs `dm_test(errors_1, errors_2, h=h)` for each h. Only the bandwidth and the HLN factor change across horizons.

**Reasoning**
- h-step errors are different series for each h. Feeding one-step errors through h = 8 settings manufactures a "degrading" pattern from the HLN factor alone.
- In 12% of seeds the function reports a "predictability horizon" from identical data.
- `first_insignificant_horizon`, `degradation_pattern` and `best_horizon` are therefore not interpretable.

**Recommendation:**
- Change the input to `{h: (errors_1_h, errors_2_h)}`, or to a 2-D array of shape (n, H).
- Deprecate the current signature with a warning.
- Apply a multiplicity correction across horizons.
- Mention the Quaedvlieg (2021) multi-horizon SPA in the docs as the joint alternative. I have not verified that paper; it is a pointer only.

### STAT-09: RC/SPA statistics inflated by √n; silent SE floor; RC is not White's

**Axis:** Correctness · Style+consistency
**File(s):** `statistical_tests.py:3171-3173`, `:3196-3198`, `:3325-3327` (`√n · mean / sqrt(compute_hac_variance)`, where that function already returns var/n, `:506`); the 1e-10 floors at `:3172`, `:3197`, `:3326`; `:3101-3102` (docstring formula); h=1 bandwidth `None` at `:3171`, `:3196`, `:3325`
**Severity:** fix-recommended
**Confidence:** high for the scaling; medium for the White label
**Evidence:** `spa_check.out`: "tcv individual stat = 41.12 … ratio = 14.9, sqrt(n) = 15.8".

**Observation**
- `compute_hac_variance` returns the variance of the mean, so √n·d̄/√var = n·d̄/σ̂.
- RC p-values are unaffected, because the bootstrap uses the same scaling. The reported `statistic` and `individual_statistics` are √n too large.
- When var ≤ 0, the SE becomes 1e-10 and the statistic explodes without a warning.
- At h = 1 the RC/SPA studentization uses the automatic 4(n/100)^(2/9) bandwidth, whereas `dm_test` at h = 1 uses bandwidth 0. This difference is undocumented.
- White (2000) defines the RC statistic without studentization (max_k √n f̄_k); studentization is Hansen's proposal. I recall this from the literature and did not re-read the paper text, hence medium confidence.

**Reasoning**
- A user who reads `statistic = 41.1` as a t-value sees overwhelming evidence, when the per-model t is 2.8.
- When a variance is non-positive, the 1e-10 floor makes that column's statistic enormous, and it dominates the max. The p-value is then driven by a numerical accident, with no warning.

**Recommendation:**
- Divide by `sqrt(var)`, without the extra √n.
- Raise or warn when the variance is non-positive.
- State the studentization choice and its source.
- Use one bandwidth convention for DM, RC and SPA.

### STAT-10: #59 cube-root off-by-one lives at six sites; the issue names two

**Axis:** Correctness
**File(s):**
- Named in the issue: `hac.py:355`; `inference/block_bootstrap_ci.py:132`.
- Not named: `statistical_tests.py:3181`, `statistical_tests.py:3335`, `bagging/strategies/block_bootstrap.py:115`, `bagging/strategies/residual_bootstrap.py:206`.
- Not affected: `gates.py:546` (round), `bagging/strategies/stationary_bootstrap.py:152` (float), `statistical_tests.py:490` (4(n/100)^(2/9) is exact only at n=100, and 1.0**x is exact there).

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `A/cube_sites.py` → `cube_sites.out`, and `A/cube_bag.py` → `cube_bag.out`. The bagging value is the actual run length observed in 300 draws; `cube_sites.out`'s "inferred" column only recomputes the formula. Merged:
```
perfect cubes 8..1e6 where floor(n**(1/3)) is one short: 97 of 99; first: [64, 125, 216, 343, 512]
n=64: hac.optimal_bandwidth=3; newey_west_se(..).bandwidth=3; compute_block_length=3; moving_block_bootstrap(..).block_length=3;
      reality_check_test(..).block_size=3; spa_test(..).block_size=3; MovingBlockBootstrap actual block length=3
```

**Observation:** Every listed site returns one less than the stated rule at 97 of the 99 cubes between 8 and 10⁶. The issue says "43 of 43 cubes 64..97336", and my count agrees: only 8 and 27 are spared. The cubes 216, 343 and 512 are on the list.

Public outputs that change at a perfect-cube n:
- `HACResult.bandwidth/se/variance` (and `newey_west_covariance`);
- `BlockBootstrapResult.block_length` and its CI;
- `RealityCheckResult.block_size/pvalue`;
- `SPATestResult.block_size/pvalues`;
- the bootstrap samples of the `MovingBlockBootstrap` and `ResidualBootstrap` bagging strategies.

**Reasoning:** The effect on any single result is small, one lag or one block unit. But it is a reproducibility trap: results jump when n moves from 63 to 64 to 65. And four of the six sites will stay wrong after PR #60.

**Recommendation:** One exact helper (PR #60's `floor_cuberoot`) used at all six sites, and one test per site at n = 64 and 1000.

### STAT-11: PR #60 review: correct for its two sites; misses four; CI has not run

**Axis:** Correctness · Code quality
**File(s):** PR #60 `src/temporalcv/_integer.py` (new), `hac.py:355`, `inference/block_bootstrap_ci.py:132`, `tests/test_hac.py`, `tests/test_block_bootstrap_ci.py`, `CHANGELOG.md`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
- `gh pr diff 60`, and `gh pr checks 60` → "no checks reported on the 'fix/exact-cube-root-bandwidth' branch".
- `A/pr60_fcr.py` → `pr60_fcr.out`, which runs the PR's function verbatim: "exhaustive 0..2e6 violations: 0; random up to 1e30 + cube neighbours violations: 0; negative input: 0; float input 64.9: 4".

**Observation**
- `floor_cuberoot` is a correct bisection: hi = 2^⌈bits/3⌉ guarantees hi³ > n.
- Both call sites keep their old minimums: n ≥ 1 gives a result ≥ 1, and n ≥ 2 gives ≥ 1.
- The tests cover 63, 64, 65, 125 and 1000, and assert that the automatic SE equals the explicit-bandwidth SE.
- The CHANGELOG entry sits under [Unreleased]/Fixed.
- The PR body discloses AI preparation.

Gaps:
- (1) It does not touch the four sites in STAT-10. RC/SPA default `block_size` and both bagging strategies stay one short.
- (2) `floor_cuberoot` has no docstring example, which the project standard requires, and no direct property test.
- (3) `int(n)` silently truncates floats and maps negatives to 0. The callers never pass these, but a private helper should raise on n < 0.
- (4) The CHANGELOG should say results change at perfect-cube sample sizes, a reproducibility note.
- (5) CI has not run: no check runs are reported. The likely cause is first-contributor approval, which I did not verify.

**Reasoning:** Merging only these two sites would leave the library with two cube-root conventions. That mismatch is what #59 is about, so a half-fix recreates the problem. The contributor's helper is the natural single place to fix all six sites.

**Options**
- A: Ask the contributor to add the four sites, with tests, plus a hypothesis property test (r³ ≤ n < (r+1)³), and a `ValueError` on n < 0.
- B: Merge as is and file a follow-up for the four sites.
- C: Close and fix in-house.

**Recommendation:** A. The patch is clean and correct. Merge it once CI is approved and green and the four sites are in. If the contributor is unavailable, B with a tracked issue.

### STAT-12: #55 reproduced on 55b87d9; Bellman shares the unit dependence; the γ default is misattributed

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S16 and Q5).** This finding's recommended fix (scaled quantile tracking) contradicts 12 LIT-02, which recommends α-space ACI. Both candidates are unit-free (`evidence/resolve/r2_aci_variants.py`), so the choice was a trade-off, and the owner made it. `AdaptiveConformalPredictor` will implement α-space ACI (Gibbs and Candès 2021), with default step 0.005 and unbounded intervals allowed. Quantile tracking moves to the backlog. The severity is raised to blocker under the single scale of 16 §8, because the current class silently returns intervals whose coverage depends on the units of y. The Bellman part of this finding is raised to blocker too: after a break, `BellmanConformalPredictor` covers 0.518 for a 0.90 target, and none of 200 paths recovers (16 E9a G14). It is rewritten from the paper in 2.4.0 and must reproduce a published number (Q4).

**Axis:** Domain methodology
**File(s):** `conformal.py:515-526` (ACI update and clamp), `:440-441` (0<γ<1), `:20` ("Default gamma=0.1 … recommended in paper"), `:911-924` (Bellman); `SPECIFICATION.md:366-378`; `mathematical_foundations.md:202-213`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `A/aci_scale.py` → `aci_scale.out` (the issue's design, 20 seeds)
```
AdaptiveConformalPredictor   break=True  scale=1       coverage=0.931 first200_after_break=0.805 width/oracle=0.68
AdaptiveConformalPredictor   break=True  scale=1000    coverage=0.729 first200_after_break=0.498 width/oracle=0.35
AdaptiveConformalPredictor   break=False scale=0.001   coverage=0.950 width/oracle=24.24
BellmanConformalPredictor    break=False scale=0.001   coverage=0.812 width/oracle=8.21
BellmanConformalPredictor    break=True  scale=1       coverage=0.792 first200_after_break=0.559
```

**Observation**
- The issue's numbers reproduce on main to two decimals.
- `BellmanConformalPredictor` is also unit-dependent. At scale 0.001 its ½γ step (0.05) dwarfs the scores, so the quantile oscillates and is clamped to 0: 81% coverage with intervals 8 times too wide.
- The module claims γ = 0.1 is "recommended in paper". Gibbs & Candès use γ = 0.005, quoted in #55 from arXiv 2106.00170.
- The 0 < γ < 1 bound is meaningless for a step measured in units of y.
- The clamp `max(0, ·)` (`:526`) breaks the telescoping identity behind the long-run coverage bound. It can only add over-coverage, and it is undocumented.

**Reasoning**
- The update is additive in units of y, so the effective learning rate is γ divided by the score scale.
  - At scale 1000, adaptation is 1000 times slower: 0.50 coverage for the 200 steps after a break.
  - At scale 0.001, the quantile oscillates and the intervals are 24 times too wide.
- No single default can work across units. The "recommended in paper" attribution gives users false confidence in 0.1.

**Recommendation:** Issue #55's route 1 is the smaller change and matches the code's quantile update:
- set the step as a fraction of a trailing maximum score (conformal PID);
- re-attribute the method to Angelopoulos, Candès & Tibshirani (2023);
- default to something like 0.01 × the trailing maximum;
- keep the scale-equivariance test from the issue as a regression test.

Route 2 (the α-update) is the true ACI, but it needs a representation for infinite intervals. Either way, fix SPEC §4.2 and mathematical_foundations §4.4.

### STAT-13: `BellmanConformalPredictor` is not Bellman Conformal Inference

**Axis:** Domain methodology · Big-picture coherence
**File(s):** `conformal.py:567-1055`. Claims at `:575-582`. DP at `:760-822`, with predictions never used. Coverage slack `:801,856`. Grid `:740-746`. 50/50 blend `:918-924`. Residual "learning" `:927-931`.
**Severity:** fix-recommended
**Confidence:** high for the code behaviour; medium for the paper comparison, since only the abstract of arXiv 2402.05203 was read
**Evidence:** `A/bellman_check.py` → `bellman_check.out` (abridged)
```
policy target (greedy from current): 1.531 | smallest grid q with cov >= 1-alpha-0.01: 1.531
after 49 updates (history len 50): n_res=101, median=1.094 (was 0.712); ... equals 100 largest of init? True
```
The arXiv abstract says "BCI is able to leverage multi-step ahead forecasts … explicitly optimize the average interval lengths by solving a one-dimensional stochastic control problem … achieves long-term coverage under arbitrary distribution shifts".

**Observation**
- The DP's state is a grid quantile, and its costs are 2q + λ(Δq)² under an empirical-coverage constraint taken from the **calibration** residuals. No forecast enters the DP; `prediction` is used only to compute the error.
- The policy therefore reduces to "the smallest grid quantile with calibration coverage ≥ 1 − α − 0.01", a static split-conformal quantile one percentage point below target.
- Every 50 updates, `self._residual_distribution[-100:]` of a **sorted** array keeps the 100 largest calibration residuals plus one new error. The value function is never re-solved.
- After a variance break, coverage is 0.79 overall and 0.56 in the next 200 steps.

**Reasoning**
- Docstring claims 1 ("Proactive: uses multi-step forecast information") and 2 ("Optimal") are false.
- The `[T1] Yang, Candès & Lei (2024)` tag attaches a coverage theorem to code that does not implement the algorithm.

**Recommendation:**
- Remove the class from `__all__`, or mark it experimental, with the claims and the `[T1]` tag removed, until it is re-implemented from the paper.
- At minimum, fix the `[-100:]` window (use the most recent residuals, unsorted).
- Re-solve the DP after updates, and drop the 0.01 slack.

### STAT-14: Split conformal uses the (k+1)-th order statistic; k>n gives a finite interval

> **Correction, 2026-12-08 (cross-audit pass, [16 §8](16_cross_audit_synthesis.md#8-one-severity-scale), S9, D5).** Severity raised from fix-recommended to blocker under the single scale of 16 §8, because the interval is silently wrong. When k > n it under-covers (10/11 = 90.9% for a 95% target). At moderate n it uses the wrong rank: at n = 50 the code picks rank 50 (50/51 = 98.04%) where the correct rank is 49 (49/51 = 96.08%). The owner default D5 settles k > n: return an unbounded interval, with a warning. Placement: split conformal in 2.3.2; ACI and Bellman with their rewrites in 2.4.0.

**Axis:** Correctness
**File(s):** `conformal.py:316-322` (split), `:477-481` (ACI init), `:752-755` (Bellman init); `mathematical_foundations.md:174-184`
**Severity:** fix-recommended
**Confidence:** high. I verified this before the coordinator's lead arrived. I then re-ran the lead's probe (scores 1..n): n=19, α=0.1 → 19 (textbook 18); n=99, α=0.1 → 91 (90); n=39, α=0.05 → 39 (38). All three agree with the lead.
**Evidence:** `A/split_q.py` → `split_q.out` (abridged)
```
n=100 alpha=0.05: k=96; textbook quantile = 96; temporalcv quantile_ = 97
n= 20 alpha=0.1: k=19; textbook 19; temporalcv 20 -> guaranteed coverage 0.905, temporalcv's 0.952
n= 10 alpha=0.05: k=11; textbook = inf; temporalcv quantile_ = 10 -> 0.909 < 0.95
iid MC n=20, alpha=0.1: realized coverage 0.9506; theory with k-th stat = 0.9048; with (k+1)-th = 0.9524
```

**Observation**
- `np.quantile(scores, k/n, method="higher")` places level k/n at virtual index (n−1)·k/n and rounds it up. That lands on 0-based index k, the (k+1)-th smallest, for every k < n.
- When k > n (α < 1/(n+1)), the code caps the level at 1 and returns max(scores). The correct quantile is +∞, so the ≥1−α guarantee silently fails: 90.9% instead of ≥95% at n = 10, α = 0.05. The 10-sample minimum allows this.

**Reasoning**
- The extra order statistic makes every interval wider than the theory requires: 0.952 against the guaranteed 0.905 at n = 20. It also breaks the upper bound 1 − α + 1/(n+1).
- The cap at q = 1 errs the other way and under-covers silently.
- Both contradict the module's own `[T1]` quantile formula (`:18`).

**Recommendation:**
- Use `np.sort(scores)[k-1]`, or `method="inverted_cdf"` at level k/n.
- Return `np.inf` (or raise) when k > n.
- Fix all three sites.
- Add the order-statistic test above, with scores 1..n.

### STAT-15: Conformal docs promise coverage the methods do not deliver under dependence

**Axis:** Domain methodology · Big-picture coherence
**File(s):** `conformal.py:4,10,15,161,341`; `docs/index.rst:13`; `docs/api/conformal.md:3,5,31,134,331`; `mathematical_foundations.md:160-172`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `A/split_ar.py` → `split_ar.out` (`walk_forward_conformal`, α = 0.1, calibration 30% of 200, forecaster = unconditional mean; abridged)
```
phi=0.0: mean holdout coverage=0.918; P(coverage<0.80)=0.009; 5th pct=0.843
phi=0.9: mean holdout coverage=0.882; P(coverage<0.80)=0.197; 5th pct=0.664
phi=0.98: mean holdout coverage=0.804; P(coverage<0.80)=0.388; 5th pct=0.386
```

**Observation**
- The docs say: "finite-sample coverage guarantees"; `SplitConformalPredictor` is for "Stationary data … coverage guarantee" (`conformal.md:31`); "expect coverage to be within ±5% of nominal for well-behaved series" (`conformal.md:5`).
- To be fair, `conformal.md:5` does say exact coverage needs exchangeability. The problems are the ±5% promise and the "Stationary data" row.
- With stationary but persistent scores, mean coverage is 0.80 against a 0.90 target, and 39% of runs fall below 0.80.
- The class warns about exchangeability at run time (`:259-264`). The API page and the index page contradict that warning.

**Reasoning:** Persistent residuals are the normal case for time-series forecasts. A user who picks `SplitConformalPredictor` for "stationary data", as the API page advises, gets intervals that under-cover materially. The run-time warning is right, but the docs tell the user it does not apply to them.

**Recommendation:**
- Replace "stationary" with "exchangeable".
- Delete the "±5%" claim, or back it with a simulation table that includes AR(1) φ ∈ {0.5, 0.9, 0.98}.
- Cite the dependence results honestly (Barber et al. 2023's coverage-gap bound; Chernozhukov, Wüthrich & Zhu 2018). Neither was re-read for this audit.

### STAT-16: QS kernel truncated at the bandwidth is non-PSD; silent in `long_run_covariance`

**Axis:** Domain methodology
**File(s):** `hac.py:232-250`, `:458-466` (loop over j ≤ bw only, no sign check), `:412-415` (documented), `:498-503` (scalar raise), `:65` ("[T1] … asymptotic optimality of QS")
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `A/qs_psd.py` → `qs_psd.out`
```
long_run_covariance(alternating, QS, bw=1) = [-0.33951492]
2-D counterexample (trial 114): n=10, bw=4, diag=[0.0469 0.4834], eigenvalues=[-0.0182  0.5486] -> returned without error
QS bw=3, n=40, AR(1) phi=-0.7: negative LRV in 11.42% of samples
```

**Observation**
- QS has unbounded support. Andrews (1991) sums k(j/S_T)γ̂_j over all |j| < T.
- The code stops at j = bw. There the weight is still 0.34 at bw = 4, tending to 0.14 as bw grows. A truncated QS window is not of positive type.
- The scalar paths raise on a negative estimate, as designed. `long_run_covariance` returns a non-PSD matrix with positive diagonals silently; this is documented in its docstring.
- The `[T1]` optimality claim belongs to the untruncated estimator.

**Reasoning:** With 1/n autocovariances, the full-support QS sum is PSD: by Poisson summation its spectral window is a periodization of the non-negative QS transform, so the fix is cheap.

**Recommendation:**
- For QS, loop over j = 1..n−1. Keep `bandwidth` as the scale S_T. This removes the non-PSD paths and matches Andrews.
- Raise (or warn) on negative eigenvalues in `long_run_covariance`, as the scalar path does.

### STAT-17: Two HAC implementations with different divisors, bandwidth rules and floors

**Axis:** Big-picture coherence · Correctness
**File(s):** `statistical_tests.py:488-506` (1/(n−j) via `np.mean` at `:498`; `max(1, floor(4(n/100)^(2/9)))`); `hac.py:354-355,454-471` (1/n; `floor(n^(1/3))`; floor 0); `mathematical_foundations.md:86` (defines γ_j with 1/n); `SPECIFICATION.md:173` (no divisor stated); `statistical_tests.py:477-482` and `docs/api/hac.md:97` (disclose n−j); `hac.py:66-69`, `docs/api/hac.md:82-83`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `A/hac_check.py` → `hac_check.out`, `A/qs_psd.py` → `qs_psd.out` (paraphrased from the tables)
```
(a4) bw=3: compute_hac_variance/newey_west_se.variance = 1.002830
(b) n=1000: 4(n/100)^(2/9) -> 6 ; floor(n^(1/3)) -> 9 ; n=5000: 9 vs 17
(b2) AR(1) phi=.6 z-test size: n=500 stat_tests auto 0.106, hac.py auto 0.091
Bartlett, n=30: compute_hac_variance negative in 1 of 20000; hac.long_run_covariance negative in 0
```

**Observation**
- The DM path divides autocovariances by n − j, which breaks Newey–West's PSD guarantee (one adversarial case in 20,000). `compute_hac_variance`'s docstring and `docs/api/hac.md:97` disclose this. `mathematical_foundations.md:86` defines γ_j with 1/n.
- The two automatic bandwidths diverge from n = 216 upward (4 vs 5; at n = 5000, 9 vs 17).
- The DM-path floor of 1 versus the `hac.py` floor of 0 is undocumented.
- `compute_hac_variance` defends the split as "changing dm_test's variance estimator would silently shift test statistics". DM always passes an explicit bandwidth, so only RC/SPA at h = 1 and direct callers use the 4(n/100)^(2/9) rule.

**Reasoning:** The same loss differential gets a different standard error depending on the entry point: DM/RC/SPA versus `newey_west_se`. Users cannot reconcile the results, and only the `hac.py` path keeps the PSD guarantee.

**Recommendation:**
- Make `compute_hac_variance` a thin wrapper over `hac.newey_west_se(…).variance`, so there is one divisor and one documented automatic rule. Record the result change in the CHANGELOG: about 0.3–0.4% in the variance at bandwidths 3–6, roughly half that in DM statistics at h > 1.
- Fix the docs to describe whichever divisor survives.

### STAT-18: #52 on main: a constant series yields finite garbage ICs and lag 5

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S4).** The title's "finite garbage ICs and lag 5" is one outcome among several, and all of them are floating-point noise (`evidence/resolve/r1_lag52_cw_shape.py`):
> - `zeros(100)` gives −inf at every lag and selects lag 1;
> - `ones(100)` and `full(100, 5.0)` give a mix of finite and −inf criteria and select lag 3;
> - a constant plus 1e-12 noise gives finite criteria and selects lag 3.
>
> The fix stands, in this order: reject near-zero variance first, then guard against non-finite criteria.

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E14).** The docstrings that promise p = 0 are false (`lag_selection.py:190`, `:282`), and the code comment's reason for skipping lag 0, an "inconsistent IC calculation", does not hold with statsmodels 0.15's `hold_back`. A prototype that adds an intercept-only fit recovers lag 0 on white noise in 95–98% of runs with BIC (0% today), and leaves the gap unchanged on AR(1)–AR(3) data in at least 99.95% of runs. Both remedies are adopted: the docstrings in 2.3.1, and lag 0 in the code in 2.3.2, because it changes `suggest_cv_gap` on white noise in 1.8–4.4% of series with BIC and 10–11% with AIC at h = 1 (`evidence/gates/e14_lag_zero.py`).

**Axis:** Correctness · Security+safe defaults (silent failure)
**File(s):** `lag_selection.py:243-266,337-354` (AIC/BIC), `:166-174` (PACF), `:103` vs `:166-174` (docstring "last lag where PACF is significant" vs code "stop at first insignificant"), `:190,282` vs `:237-238,331-332` (docstrings say p = 0..max; code starts at 1)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `A/lag52.py` → `lag52.out`; `A/lag52b.py` → `lag52b.out` (dev313) and `lag52b_pypi230.out` (`venvs/pypi230/bin/python`). Abridged and merged:
```
dev313 (55b87d9, statsmodels 0.15): constant select_lag_aic: lag=5 finite=17/20 min=-5419.05 (SingularMatrixWarning)
                                    constant+1e-12 noise: lag=9 finite=20/20
                                    constant select_lag_pacf: optimal_lag=0 (values [1.0, 0.0, 0.0, 0.0])
pypi230 (2.3.0, statsmodels 0.15):  constant / white noise: lag=1 finite=0/20   <- the #54 bug, every input
AR(5) example (suggest_cv_gap docstring): pacf optimal_lag=1; significant PACF lags=[1, 16]; bic=1; aic=6
```

**Observation**
- The issue describes all-non-finite ICs leading to lag 1. On main with statsmodels 0.15, a constant series instead gives **finite** but meaningless ICs (residual variance near 0 on a singular design), and lag 5 is selected. Only a statsmodels `SingularMatrixWarning` is emitted.
- The issue's proposed guard (raise when all ICs are non-finite) would not fire here.
- On the released 2.3.0, every input (white noise included) yields 0/20 finite ICs and lag 1. That is PR #54's bug, and #52's guard **would** have caught it.
- PACF returns 0 for a constant series.
- The PACF rule stops at the first insignificant lag, contrary to its own docstring.

**Reasoning**
- The selected lag feeds `suggest_cv_gap`, so a meaningless lag becomes a CV gap (5 for a constant series) with no error raised. The project's "never fail silently" rule forbids exactly this.
- A guard keyed only to non-finite values covers one of the two failure modes observed.

**Recommendation:**
- Validate the input up front: raise on `np.ptp(arr) == 0`, or on variance ≤ eps·(1 + mean²).
- Add #52's all-non-finite guard as a second line of defence (it would have caught #54).
- Treat `SingularMatrixWarning` as a failed fit.
- Fix both docstrings.

### STAT-19: #56 is real: no fixed-b or EWC; automatic-bandwidth HAC is oversized

**Axis:** Domain methodology
**File(s):** `hac.py:312-382` (only floor(n^(1/3)) and Andrews); `statistical_tests.py` (no bandwidth control; no fixed-b anywhere). Confirmed by grep: no `cosine`, `fixed_b`, `Kiefer` or `Vogelsang` in `src/`.
**Severity:** fix-recommended
**Confidence:** medium. The issue's table was not re-run; my own numbers come from a different design.
**Evidence:** `hac_check.out` (b2): with AR(1) φ = 0.6 and a z-test using automatic HAC, size is 0.150 / 0.106 / 0.093 at n = 100 / 500 / 1000 with the stat_tests rule, and 0.136 / 0.091 / 0.081 with the `hac.py` rule. STAT-07 shows DM at h = 1 with AR errors at 11.5–67%.

**Observation:** The issue's diagnosis holds: small-bandwidth, normal-critical-value HAC under-covers under persistence, and the library offers no HAR alternative.

**Reasoning:** Persistent loss differentials are the norm in forecast comparison. Users have no way to get size-controlled HAC inference, and the only bandwidth-free option (SN) is broken (STAT-01).

**Recommendation:** As #56 proposes:
- an EWC long-run variance returning ν, with t_ν critical values;
- Bartlett fixed-b critical values sourced from Kiefer & Vogelsang (2005) tables, not recalled.
- Then offer EWC as a DM `variance_method`. It would also replace the broken self-normalized option (STAT-01) as the "bandwidth-robust" choice.
- No default change without a major version.

### STAT-20: `pp_test` is Dickey–Fuller with zero lags, not Phillips–Perron

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S17, Q2, Q4).** The owner chose delegation (Q2), and `pp_test` is one of the five methods to repair and replicate (Q4). It becomes a wrapper over `arch.unitroot.PhillipsPerron` in 2.4.0, accepted on parity with arch. Gemini proposed an in-house rewrite; that is not adopted, and its own probe shows why the size caveat matters (S17). The severity is raised from fix-recommended to blocker under the single scale of 16 §8: a test named Phillips–Perron silently computes Dickey–Fuller with zero lags.

**Axis:** Correctness · Domain methodology
**File(s):** `stationarity.py:11,287-293` (claims Newey–West correction), `:323-328` (comment admits approximation), `:314` ([T1] PP 1988)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `A/pp_check.py` → `pp_check.out`, `A/pp_check2.py` → `pp_check2.out` (abridged; size at 5%, n=200, R=2000)
```
one random walk n=200: temporalcv pp stat=-1.3030 p=0.6278 | arch PP Z_tau=-1.3396 p=0.6155 lags=15
H0, Delta y AR(1) phi=+0.8: temporalcv pp_test=0.091  arch PP=0.025  adf_test=0.059
H0, Delta y AR(1) phi=-0.5: temporalcv pp_test=0.383  arch PP=0.330  adf_test=0.054
```

**Observation:** The code is `adfuller(arr, maxlag=0, autolag=None)`, with no long-run variance correction. The public docstring says it "uses Newey-West standard errors".

**Reasoning:** Under serially correlated Δy, the case Phillips–Perron exists for, DF(0) is mis-sized. A user reading "PP" thinks they have an autocorrelation-robust second opinion to ADF, but has neither ADF's lag augmentation nor PP's correction. Real PP is also badly sized at φ=−0.5 with n=200 (0.33), so the honest fix is delegation plus a size caveat.

**Recommendation:** Delegate to `arch.unitroot.PhillipsPerron` behind an optional import, or remove `pp_test`. Do not keep a mislabelled DF(0) test.

### STAT-21: The n^(1/3) block rule is called "[T1] optimal"; MBB CI covers 62% at φ=0.9

**Axis:** Domain methodology
**File(s):** `inference/block_bootstrap_ci.py:10,105-110` ("[T1] Optimal block length n^(1/3) (Politis & Romano 1994)", "asymptotically optimal"); `bagging/strategies/block_bootstrap.py:47-48`; `SPECIFICATION.md:448,454,515-521`
**Severity:** fix-recommended
**Confidence:** medium. Optimal-rate claims are from Hall, Horowitz & Jing (1995) as I recall them (n^(1/3) for variance, n^(1/4) and n^(1/5) for distribution functions); I did not re-read the paper.
**Evidence:** `A/mbb_cov.py` → `mbb_cov.out` (R=500, B=300 per CI). The block-length comparison is an inline `python -c` using `arch.bootstrap.optimal_block_length` (Politis–White 2004 / PPW 2009) on one AR(1) draw per row.
```
AR(1) phi=0.5, n=200, auto block=5: 95% MBB percentile CI coverage = 0.874
AR(1) phi=0.9, n=200, auto block=5: 95% MBB percentile CI coverage = 0.622
phi=0.9 n=500: temporalcv rule=7; Politis-White stationary=18.7 circular=21.5
```

**Observation**
- n^(1/3) is a **rate**. The constant (here 1) depends on the dependence structure.
- Politis & Romano (1994) introduced the stationary bootstrap; they did not establish this rule.
- For percentile CIs (distribution estimation) the optimal rate differs from the rate for variance estimation.

**Reasoning:** Under strong persistence the fixed block (5 at n = 200) is far below the data-driven choice: Politis–White gives 11.6 at φ = 0.9, n = 100, and 18.7 at n = 500, for the stationary bootstrap. The percentile CI then covers 62% at a nominal 95%. The "[T1] optimal" tag discourages users from overriding the default.

**Recommendation:**
- Downgrade the tag to [T2] or [T3].
- Offer `block_length="politis_white"`, via arch or a local implementation, as the recommended automatic choice.
- Document the coverage table.

### STAT-22: 4(T/100)^(2/9) is labelled "Andrews (1991) rule" and "NW 1994's rule of thumb"

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), P1).** Confirmed from the paper. Newey and West (1994), p. 634, eq. (2.2), use n = [4(T/100)^(2/9)] as the lag for estimating ŝ⁽⁰⁾ and ŝ⁽¹⁾; the final lag is m = [γ̂T^(1/3)]. Table II (p. 641) lists the 2/9 rule as the pilot and Schwert's 4(T/100)^(1/4) as a fixed-bandwidth rule. The relabel ships in 2.3.1; the full plug-in is not scheduled.

**Axis:** Style+consistency (citations)
**File(s):** `statistical_tests.py:22,488`; `SPECIFICATION.md:145`; `mathematical_foundations.md:89-94,99`; `hac.py:66-69,327-329`; `docs/api/hac.md:82-83`
**Severity:** minor-observation
**Confidence:** high
**Evidence:** R `sandwich::bwNeweyWest` (Zeileis' implementation of NW 1994, body printed): `m <- floor(ifelse(prewhite > 0, 3, 4) * (n/100)^mrate)` (mrate = 2/9 for Bartlett) sets the **number of autocovariances in the plug-in**. The bandwidth is then `1.1447 * ((s1/s0)^2)^(1/3) * n^(1/3)`.

**Observation:** In NW (1994), 4(T/100)^(2/9) is step 1 of the automatic procedure: the pre-bandwidth for estimating s⁽⁰⁾ and s⁽¹⁾. Andrews (1991) has no such rule. Using it directly as a bandwidth is a common software convention (EViews-style "fixed NW bandwidth"), not NW's own rule. The seed's claim is confirmed.

**Reasoning:** The label sends readers to the wrong paper and suggests the rule is data-optimal. It also hides that both automatic rules in the library (STAT-17) are heuristics.

**Recommendation:** Relabel the rule "a fixed rule of thumb (the NW 1994 pre-bandwidth)", or implement the full NW (1994) plug-in.

### STAT-23: Clark–West details: two-sided default, absolute loss, "CW = DM" claim

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S5).** The severity of the absolute-loss part is raised from minor-observation to blocker: it is a silently wrong number. With `loss="absolute"`, the statistic depends on the units of y: −11.84, −12.87 and −3.21 at scales 1, 100 and 0.01. Under squared loss it is −8.667 at every scale (`evidence/resolve/r1_lag52_cw_shape.py`). Reject `loss="absolute"` in 2.3.2.

**Axis:** Domain methodology
**File(s):** `statistical_tests.py:1265` (default two-sided), `:1331-1332,1434-1455` (absolute loss minus squared adjustment), `:1342` ("CW test equals DM test"), `:1497` (Harvey only if h>1), `:1504-1514` (always normal)
**Severity:** minor-observation
**Confidence:** medium. CW (2007) one-sidedness is from memory of the paper; the arithmetic is verified.
**Evidence:** an inline `python -c` (seed 0, n=40, `cw_test(eu, er, pu, pu)` vs `dm_test(eu, er)`) printed `identical predictions (adjustment=0): DM stat=-0.4926 p=0.6251 | CW stat=-0.4989 p=0.6179`.

**Observation**
- CW is a one-sided test (the unrestricted model is better).
- The adjustment (ŷ_r − ŷ_u)² is derived for MSPE, so subtracting it from an absolute-loss differential mixes units.
- With identical predictions, CW ≠ DM at the defaults, because DM applies the h = 1 HLN factor and t(n−1) while CW applies neither.

**Reasoning**
- A two-sided default throws away power against the one alternative CW is designed for.
- Absolute-loss CW has no theory behind it.
- "CW equals DM" invites users to treat two tests with different critical values as interchangeable.

**Recommendation:**
- Default `alternative="less"`, in the unrestricted-better direction.
- Reject `loss="absolute"`.
- Align or document the Harvey/critical-value policy between DM and CW.
- Fix the docstring.

### STAT-24: PT: n checked before zero filtering; "3-class unpublished" is false

**Axis:** Correctness · Style+consistency
**File(s):** `statistical_tests.py:1637-1640` (n ≥ 30 checked on raw n), `:1690-1691` (n_effective after dropping zero actuals), `:24` ("n >= 20 for PT", but the code says 30), `:25` and `:1594-1597` ("3-class … not published"); `SPECIFICATION.md:222`
**Severity:** minor-observation
**Confidence:** high
**Evidence:** an inline `python -c` (`pt_test` on 30 points, 25 of them zero actuals) printed `n=30 with 25 zero actuals: 5 effective obs, z=1.519 p=0.0644`. No warning was raised, and `result.n == 5`. research-kb PT (1992) chunk `8dcb0144`: "Section 2 generalizes the test to the m x m case … a trichotomous version of the test to the demand data … INSEE". The coordinator's lead is confirmed: still true at 55b87d9. The old codex record (`docs/audits/codex-audit.md:39`) said "n >= 20"; the threshold is now 30, but it is still checked before filtering.

**Observation:** The n ≥ 30 check runs on the raw length; zero actuals are dropped afterwards. The tier line says 20, the code says 30. The 3-class mode is labelled unpublished, while PT (1992) §2 covers the m×m case.

**Reasoning:** A five-observation PT test passes a gate documented as requiring 30. The "[T3] not published" label also steers users away from a published m×m test, in favour of the code's ad-hoc variance.

**Recommendation:**
- Apply the minimum after filtering, or warn.
- Make the module docstring agree with the code.
- Replace the ad-hoc 3-class variance (the "×4" at `:1686`) with PT (1992) §2's m×m statistic, and drop the "[T3] unpublished" label.

### STAT-25: `BootstrapUncertainty`: iid residual percentile intervals, noisy per-point widths

**Axis:** Domain methodology · Code quality
**File(s):** `conformal.py:1057-1201` (legacy `np.random.RandomState` at `:1177`; per-column resampling at `:1183-1193`)
**Severity:** minor-observation
**Confidence:** medium (read, not simulated)

**Observation**
- Each test point gets its own `n_bootstrap` draws from the residuals. With the default of 100, the 2.5% and 97.5% percentiles are estimated from 100 values, so interval width varies randomly from point to point.
- The method ignores dependence, and has no finite-sample correction.
- It is the only module here still on `RandomState`.

**Reasoning:** Random per-point widths look like heteroskedasticity information but are sampling noise. With dependent residuals, the intervals have no coverage property.

**Recommendation:** Use the empirical residual quantiles directly; they are deterministic and equivalent in expectation. Switch to `default_rng`. Label the method "iid residual, no dependence".

### STAT-26: `hac.py` equals statsmodels HAC (mean, sandwich, matrix) to ~1e-15

**Axis:** Correctness
**File(s):** `hac.py:390-471,537-765`
**Severity:** accepted-as-design
**Confidence:** high
**Evidence:** `hac_check.out`
```
(a1) bw=12: hac.newey_west_se=0.137103713623  statsmodels=0.137103713623  rel.diff=1.1e-15
(a2) bw=8: max|cov diff|/max|cov| = 1.3e-15
(a3) long_run_covariance vs S_hac_simple: ratio = [0.00333333 ...]  (= 1/n, by design: Omega vs S)
```

**Observation and reasoning:**
- The Bartlett mean-mode, sandwich and matrix paths agree with statsmodels `cov_hac` (`use_correction=False`) to round-off.
- The Andrews (1991) AR(1) plug-ins (`:366-379`) match the formulas as I recall them, though I did not re-read the paper: α(1) = 4ρ²/(1−ρ²)² with 1.1447, and α(2) = 4ρ²/(1−ρ)⁴ with 2.6614 (Parzen) and 1.3221 (QS).
- The fail-loud deviations from dml_ts (`:16-58`) are well reasoned.
- Remaining issues are the QS truncation (STAT-16) and the labels (STAT-22).

### STAT-27: `dm_test` at h=1 equals R `forecast::dm.test` exactly on identical data

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E13).** The 1e-10 tolerance is right for the statistic: on identical inputs the agreement at h = 1 is 7.1e-15. It does not carry over to the p-values, which `dm_test` forms as `1 − cdf` (`statistical_tests.py:936,940`): a true p-value of 1.7e-18 becomes 0. Compare p-values with an absolute tolerance, and compute them with `stats.t.sf` in 2.3.2 (`evidence/tooling/e13_dm_vs_r.py`).

**Axis:** Correctness
**File(s):** `statistical_tests.py:657-962`; `tests/cross_validation/test_dm_vs_r_forecast.py:52-88` (numpy data regeneration), `:355-412` (sign check; 10% decision, ≤1 disagreement allowed); `tests/cross_validation/r_reference/dm_reference.csv` (2-decimal values); `tests/known_answer/test_dm_paper_values.py:389-396` (skipped placeholders)
**Severity:** accepted-as-design
**Confidence:** high
**Evidence:** `A/gen_dm_data.py` → `data/dm_cases.csv`; `A/r_dm.R` (forecast 9.0.2, installed into `A/rlib`) → `data/r_dm_out.csv`; `A/cmp_dm_r.py` → `cmp_dm_r.out`
```
h==1: max |stat diff| = 3.8e-15  max |p diff| = 5.6e-16   (3 cases x 2 losses x 3 alternatives)
h>1 vs R varestimator=acf (R default): max |stat diff| = 1.487, max |p diff| = 0.043
h>1 vs R varestimator=bartlett:        max |stat diff| = 0.036, max |p diff| = 0.0008  (1/(n-j) vs 1/n)
```

**Observation**
- At h = 1, temporalcv reproduces R exactly for squared and absolute loss and all three alternatives.
- At h > 1 it matches neither of R's estimators exactly (STAT-07, STAT-17).
- The repository's R test cannot show any of this. It regenerates data with numpy's `default_rng` while R used `set.seed`/`rnorm`, compares only sign and the 10% decision with one disagreement tolerated, and the reference CSV is rounded to two decimals. The two "R placeholder" tests are unconditional skips.

**Reasoning:** This is the one path verified to round-off, yet the repository test would not catch a regression in it. A sign check plus a 10%-level decision with one miss allowed passes for many wrong implementations.

**Recommendation:** Commit the R-generated data (CSV) alongside R's outputs, and assert `|Δstat| < 1e-10` at h = 1. At h > 1, assert agreement with whichever R estimator the STAT-07 decision adopts. Delete the skipped placeholders.

---

## Coherence hunt: undocumented load-bearing decisions

These are choices that move results but whose rationale cannot be reconstructed from SPEC, the docstrings or mathematical_foundations. "Doc says" quotes what exists.

| # | Decision | Where | What the docs say | Why it matters |
|---|---|---|---|---|
| 1 | DM variance = **Bartlett** weights at bandwidth h−1 (not DM/HLN rectangular) | `statistical_tests.py:882,500-504` | "h-1 (theoretically motivated for MA(h-1))" `:737` | The motivation is for the rectangular window; Bartlett at fixed h−1 is inconsistent (STAT-07) |
| 2 | One flag couples the HLN factor **and** t(n−1); with `harvey_correction=False`, normal critical values | `:926-950` | "use t-distribution (Harvey et al. 1997)" | HLN evaluate the two separately; the coupling is invisible |
| 3 | CW: Harvey factor only if h>1, always normal | `:1497,1506-1514` | none | DM ≠ CW at identical inputs (STAT-23) |
| 4 | Autocovariance divisor 1/(n−j) in the DM path | `:498` | "sum/(n-j)" only in "See Also" `:479`; SPEC and foundations say 1/n | Breaks the NW PSD guarantee; 0.3–0.4% shift |
| 5 | Automatic DM-path bandwidth floored at **1**; `hac.py` floors at 0 | `:490` vs `hac.py:355` | none | Even white noise gets a lag |
| 6 | RC/SPA studentize with the **automatic** bandwidth at h=1, DM with 0 | `:3171,3196,3325` | none | Different variance for the same d at the same h |
| 7 | SE floor 1e-10 when variance ≤ 0 (RC/SPA) | `:3172,3197,3326` | none | Silent infinite statistics |
| 8 | Bootstrap block length: floor (inference, RC/SPA), int (bagging), **round** (`gates.py:546`), float (stationary bagging) | listed in STAT-10 | "n^(1/3) (Politis & Romano 1994)" | Four conventions for one rule; the rule itself is dependence-blind (STAT-21) |
| 9 | Stationary-bootstrap mean block = integer n^(1/3) in RC/SPA | `:3181,3335` | "Default: n^(1/3)" | The integer cast is needless for a geometric mean |
| 10 | Wild bootstrap: Webb below 13 folds, Rademacher otherwise | `wild_bootstrap.py:278` | "[T3] empirical heuristic" | Fine as T3; the Webb values themselves are wrong (STAT-06) |
| 11 | ACI step in y-units, γ=0.1, clamp at 0 | `conformal.py:521-526` | "[T3] … recommended in paper" `:20` | Misattributed; scale dependence (STAT-12) |
| 12 | Bellman: `n_grid=50`, `horizon=5`, `lambda_reg=0.01`, 0.01 coverage slack, 50/50 blend with ACI, grid [½·q₅, max(2·q₉₉, 5·sd)], refresh every 50 steps from the 100 largest residuals | `conformal.py:651-746,801,918-931` | only n_grid is tagged [T3] | None traceable to Yang–Candès–Lei (STAT-13) |
| 13 | Split conformal: `method="higher"`, cap at q=1, minimum 10 calibration points | `conformal.py:287,319-322` | "method='higher' ensures conservative coverage" | Off by one order statistic; the cap voids the guarantee (STAT-14) |
| 14 | `calibration_fraction=0.3` | `conformal.py:1318` | "[T3]" | Documented as T3; fine |
| 15 | GW: τ ≤ 10, n ≥ 10τ, n_eff ≥ 50; one-sided = p/2 | `statistical_tests.py:1112-1135,1232,1236` | "[T2]" for the minimums | p/2 for a χ² test is not justified anywhere |
| 16 | Minimum n: DM/CW 30, PT 30 (docstring says 20), SPEC 50 "recommended" | `:24,804,1426,1639`; `SPECIFICATION.md:404` | "[T2]" | Internal disagreement (STAT-24) |
| 17 | Lag selection: max lag min(10·log10 n, n/4); AR(0) excluded from AIC/BIC; PACF stops at the first insignificant lag | `lag_selection.py:92-94,238,166-174` | "AR(0) … inconsistent IC calculation" | White noise can never get lag 0 from AIC/BIC; the PACF rule contradicts its docstring (STAT-18) |
| 18 | `hac.py` clips ρ and φ to ±0.99 | `hac.py:365,528` | not in the public docstring | Caps the Andrews bandwidth and the prewhitening recolouring at 1/(0.01)² |
| 19 | Self-normalized critical values "[T2] simulation-derived" | `statistical_tests.py:514-525` | no seed, no script, no replication count | Wrong (STAT-01); nobody could have re-run them |

## Guarantee audit by module (do the docs promise what the method can deliver?)
- **statistical_tests.py**
  - DM at h=1: yes (STAT-27).
  - DM at h>1: the asymptotic N(0,1)/t claim is not delivered (STAT-07).
  - SN: the "more robust size control" claim is false (STAT-01).
  - PT, GW, SPA, encompassing: the `[T1]` claims are not delivered (STAT-02 to 05).
  - RC: the p-value is plausible; the statistic as reported is not White's (STAT-09).
  - compare_horizons: "predictability horizon" is not delivered (STAT-08).
  - No finding:
    - `compute_self_normalized_variance` (`:528-587`) is the correct D_n; the error is in its callers (STAT-01).
    - `_stationary_bootstrap_indices` (`:3015-3056`) implements Politis–Romano's geometric-block resampling correctly.
    - `compare_multiple_models` (`:1882-2019`) applies a plain Bonferroni bound to DM p-values. That is valid if conservative, and documented.
      **Correction, 2026-12-08 ([16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S1):** this is wrong. The code orders each pair by sample loss and then tests one-sided (`:1990-2003`), so the family-wise error exceeds the nominal 5%: 0.113 ± 0.007 with two models and 0.072 ± 0.006 with five (2,000 reps). Two-sided tests with Holm give 0.050 and 0.036 (`evidence/resolve/r7_compare_multiple.py`). The Gemini audit found this.
- **hac.py**
  - Bartlett/Parzen PSD: delivered.
  - QS "asymptotic optimality (Andrews)": not, because the kernel is truncated (STAT-16).
  - The floor(n^(1/3)) "Bartlett-optimal rate": the rate is right, the constant arbitrary; documented as a heuristic.
- **inference/**
  - MBB "[T1] optimal block length": overstated (STAT-21).
  - Wild bootstrap: the docs claim a CI and SE for the statistic; it delivers a null distribution (STAT-06).
  - The fold-independence caveat at `wild_bootstrap.py:210-219` is honest.
  - No finding: `_create_block_indices` (`block_bootstrap_ci.py:135-178`) builds overlapping MBB blocks correctly. The broad excepts that return NaN (`:329,345`) are out of my methodology scope; I flag them for the code-quality audit.
- **bagging/strategies**: no coverage claims; the bootstrap math is standard apart from #59 (STAT-10). The residual bootstrap keeps X fixed while resampling y (`residual_bootstrap.py:236-238`); not assessed further.
- **conformal.py**
  - Split: the guarantee holds under exchangeability only, off by one order statistic, and is voided when k>n (STAT-14). The API docs extend it to "stationary" data, which is false (STAT-15).
  - ACI: no finite-sample guarantee is claimed (honest). The method is misattributed and unit-dependent (STAT-12).
  - Bellman: claims optimality and proactivity it does not have (STAT-13).
  - No finding:
    - `evaluate_interval_quality` (`:1204-1312`) computes the Gneiting–Raftery interval score correctly.
    - `walk_forward_conformal` (`:1315-1413`) and `compute_coverage_diagnostics` (`:1463-1606`) are bookkeeping around the predictors above, and inherit their issues.
- **lag_selection.py**: docstrings promise p = 0..max and "last significant PACF lag"; neither is delivered (STAT-18).
- **stationarity.py**
  - ADF and KPSS are faithful statsmodels wrappers.
  - The "PP" claim of a Newey–West correction is false (STAT-20).
  - The joint table labels "both reject" as `DIFFERENCE_STATIONARY`. This follows the statsmodels example notebook, but contradicts ADF's rejection of a unit root; I treat it as contested and file no finding.

## Open questions
1. STAT-07 changes DM results at h>1. Does the owner prefer R parity (rectangular, falling back to Bartlett) or keeping Bartlett with a documented deviation? Either needs a CHANGELOG "Changed" entry and probably a minor-version bump.
2. Should the six blockers ship as one 2.4.0 "statistical corrections" release with a prominent notice? Users who relied on PT/GW/SN/SPA results under 2.x got systematically conservative answers.
3. Should `BellmanConformalPredictor` be withdrawn rather than repaired?
4. `compare_horizons`: what input shape does the owner want for per-horizon errors?

## What I didn't look at
- **Not read in full:**
  - DM (1995), CW (2007), White (2000), Hansen (2005), HHJ (1995), Kiefer–Vogelsang (2005), and Yang–Candès–Lei (2024); for the last, only the abstract.
  - Claims that rest on them are marked medium, or rely on reference implementations: R, arch, statsmodels, rugarch.
  - research-kb formula chunks for PT and HLN came back with formulas "not decoded". PT was therefore verified through two independent implementations, and HLN through its prose.
  - GW was checked against the April 2003 working paper (Corollary 2), not the published 2006 Econometrica text, whose numbering may differ.
  - HLN (1998)'s MHLN form (STAT-05) and the Andrews (1991) plug-in constants (STAT-26) are from memory.
  - Quaedvlieg (2021), Barber et al. (2023), and Chernozhukov–Wüthrich–Zhu (2018) are cited as pointers only.
- **Environments:** I did not run the repository's own pytest suite. `dev313` imports temporalcv from `src/` at 55b87d9, confirmed via `temporalcv.__file__`; `pypi230` is the released 2.3.0 wheel.
- **Not reviewed:** `bagging/strategies/feature_bagging.py`, the bagging aggregator, and whether the residual bootstrap's fixed-X design is valid for lagged features.
- **stationarity.py:** I checked only `pp_test` numerically. I did not simulate ADF/KPSS defaults (autolag AIC; KPSS's p-value is truncated to [0.01, 0.1]).
- **`difference_until_stationary`:** read, not tested.
- **#56:** I did not re-run the issue's DML coverage table; my supporting numbers come from a simpler mean-test design.
- **#59/PR #60:** I did not run the PR branch's test suite, and did not check it out (rule 1). I exercised the PR's helper by copying its body from `gh pr diff`.
- **Tool failures:**
  - The `low310` venv failed to import statsmodels 0.13.1 (`ImportError: cannot import name 'NumericIndex' from 'pandas'`), so #52 behaviour on the lowest dependency floor is unknown. Flagged for C2.
  - WebFetch of Webb's QED working paper returned HTTP 403. The Webb values are verified through the Stata manual instead.
- **Monte Carlo precision:** replication counts are modest (R = 200–4000). Rates near 5% carry roughly ±0.7–1.5 pp sampling error. The headline effects (0.0% vs 5%, 1% vs 5%, 0% power) are far outside that.
