# Independent refutation attempt: temporalcv audit claims (repo at 55b87d9)

Method: every claim was tested by a script in this directory, run as
`cd $S/refuter && <venv>/bin/python -I <script>`.
`dev313` = editable install of 55b87d9 (numpy 2.5.5, statsmodels 0.15.0, scipy 1.18.1, arch 9.0.0);
`pypi230` = temporalcv 2.3.0 from PyPI with statsmodels 0.15.0. R 4.5.2 with forecast 9.0.2.
Monte Carlo (MC) standard errors are given as `±`. I did not read `docs/audits/`.
Primary-source access is listed per claim and summarised in the last section.

---

## Claim 1: PyPI 2.3.0 lag selection always returns 1 under statsmodels 0.15

**Verdict: PARTLY CONFIRMED.** The mechanism and the effect on `select_lag_aic`, `select_lag_bic` and
`auto_select_lag` (with method `aic` or `bic`, the default being `bic`) are confirmed. "For any series"
is too broad for two of the four functions:
- `auto_select_lag(method="pacf")` does not use AutoReg and still works.
- `suggest_cv_gap` returns `max(horizon, 1)`. That is the horizon, not 1, when `horizon > 1`, and it
  is correct when `method="pacf"`.

**Evidence:** `c1_lag.py`, output in `c1_pypi.out` and `c1_dev.out`:
```
pypi230: AutoReg(old_names=False) raises: TypeError ... unexpected keyword argument 'old_names'
AR(2) .5,.3        aic=1 bic=1 auto(bic)=1 auto(aic)=1 auto(pacf)=2 gap(h=1)=1 gap(h=3)=3 gap(pacf)=2 crit_finite=False
AR(5) .3,0,0,0,.4  aic=1 bic=1 auto(bic)=1 auto(aic)=1 auto(pacf)=1 gap(h=1)=1 gap(h=3)=3 gap(pacf)=1 crit_finite=False
AR(8)              aic=1 bic=1 auto(bic)=1 ... auto(pacf)=8 gap(h=1)=1 gap(pacf)=8 crit_finite=False
warnings raised: 0
dev313 (55b87d9): AR(2) bic=2, AR(5) bic=5, AR(8) bic=8   (fixed at HEAD)
```
In PyPI 2.3.0, `lag_selection.py:245-250` and `:329-334` catch `except Exception`, store `inf` for every
lag, and then `min()` over a dict where every value is `inf` returns the first key, which is 1. The
2.3.0 metadata declares `statsmodels<1.0,>=0.13`, so a fresh install resolves to 0.15 and gets this
behaviour.

**Strongest counter-argument:** the bug needs statsmodels >= 0.15 (`old_names` was removed there).
This does not hold up, because the package's own declared range allows 0.15. The real limits are the
`pacf` method and `suggest_cv_gap` with `horizon > 1`, listed above.

**Severity:** as stated for the default `bic` path. The failure is silent: no warning, and the
criterion values are all `inf`.

---

## Claim 2: self-normalised DM test is mis-scaled and uses the wrong critical values

**Verdict: CONFIRMED.**

**Evidence:** `c2_sn.py`, with the limit simulated from a 2000-step Brownian motion and 20,000 draws.
```
Lobato U quantiles 90/95/99 (simulated): 29.08 46.8 101.68   (Lobato's Table 1 NOT accessed; 28.31/45.4/99.76 as commonly quoted agrees within discretisation and MC error)
|t_SN| two-sided 10/5/1% cv: 5.39 6.84 10.08 ; one-sided: 3.96 5.46 8.81
W(1)^2/intW^2 (the limit named in the code comment), sqrt of its quantiles: 2.10 2.37 2.91
code table two-sided: 1.82 2.22 3.24 ; one-sided 1.60 1.95 2.70   -> matches neither limit
n=100  sd(e1)=1.0 (H0): reject(lib)=0.0000±0.0000 | sqrt(n)*stat vs correct cv = 0.0425±0.0045
n=400  sd(e1)=1.0 (H0): reject(lib)=0.0000        | 0.0510±0.0049
n=1600 sd(e1)=1.0 (H0): reject(lib)=0.0000        | 0.0580±0.0052
n=100/400/1600 sd(e1)=1.5: reject(lib)=0.028/0.018/0.0105   | corrected: 0.82/0.9975/1.000
median |lib stat| at sd 1.5: 1.030 / 1.031 / 1.022 (does not grow with n)
```
`dm_stat = d_bar / sqrt(var_d)` (`statistical_tests.py:861`), with `var_d = n^-2 Σ S_k^2`
(`:585`). This is `1/sqrt(n)` times the Shao/Lobato statistic: under H0 it tends to 0, and under H1 it
converges to a non-degenerate random variable, so the test is inconsistent. Multiplying by `sqrt(n)`
and using the simulated critical values gives a test with correct size (4.3-5.8%) and rising power.

**Strongest counter-argument:** `variance_method="self_normalized"` is opt-in, and the default
`"hac"` is unaffected. That limits who is exposed, not whether the claim is true.

**Severity:** for anyone who opts in, the test can essentially never reject. With 2,000 replications
per cell, its power at a large effect is 1-3% and falls as n grows.

---

## Claim 3: `pt_test` adds V(P*) and uses 1/n in its last term

**Verdict: CONFIRMED.**

**Evidence:** `c3_pt.py`, 20,000 replications per cell, with H0 true (independent signs).
```
one draw: lib stat=2.7000  paper(minus, 4/n^2) stat=3.8297  signed sqrt(Pearson chi2, 2x2)=3.8201
n=50   P(a>0)=.50 P(p>0)=.50: size lib=0.0081±0.0006   paper-formula=0.0546±0.0016
n=200  .50/.50:              lib=0.0111±0.0007        paper=0.0534±0.0016
n=1000 .50/.50:              lib=0.0095±0.0007        paper=0.0469±0.0015
n=1000 .69/.79:              lib=0.0014±0.0003        paper=0.0520±0.0016
```
The code is `var_total = var_p_hat + var_p_star` (`:1727`), and `term3` divides by `n_effective`
rather than its square (`:1723`). With balanced margins, `var_total ≈ 2·V(P)`, so the statistic is
the correct one divided by sqrt(2), and the size is `1-Φ(1.645·√2) ≈ 0.010`.

There is also a check that does not depend on the paper. Under H0, PT's S_n is asymptotically the
signed square root of the Pearson chi-square for the 2x2 table. The minus version matches it
(3.83 vs 3.82); the library version does not (2.70).

**Strongest counter-argument:** a conservative test is "safe". The cost is power: the library's
statistic is about 30% smaller, and it falls further below the correct one when margins are unbalanced.

**Severity:** the claim's "~1%" is accurate for balanced margins. With unbalanced margins the size
drops to 0.1-0.6%, which is more conservative still and loses more power. The 3-class branch
(`*4` heuristic, `:1686`) was not part of the claim and was not tested.

---

## Claim 4: `gw_test` demeans before using instruments, so it misses unconditional differences

**Verdict: CONFIRMED.**

**Evidence:** `c4_gw.py`, 2,000 replications per cell, `n_lags=1`.
```
n=200 sd(e1)=1.0 (H0): lib=0.0095±0.0022  paper-GW(no demean)=0.0345±0.0041  dm_test=0.0400
n=200 sd(e1)=1.3:      lib=0.0105±0.0023  paper-GW=0.9145±0.0063             dm_test=0.9550
n=800 sd(e1)=1.15:     lib=0.0115±0.0024  paper-GW=0.9525±0.0048             dm_test=0.9765
n=800 sd(e1)=1.6:      lib=0.0165±0.0028  paper-GW=1.0000                    dm_test=1.0000
conditional-only DGP n=400: lib=0.964  paper-GW=0.970
constant-instrument column after demeaning: beta=0 (no R^2 contribution)
```
After `d_demeaned = d - mean(d)` (`:1163-1168`), the constant instrument's column `Z[:,0]` has
sample mean exactly 0. Regressing 1 on it contributes nothing to R². So the unconditional component
the GW statistic contains (`h_t = 1`) is removed by construction, and the test is also undersized
(about 1% at nominal 5%), because the statistic is still referred to χ²(q). The function's own
docstring states H0: E[d_t | X_{t-1}] = 0, which an unconditional difference violates. It also
says "The DM test is a special case", and its table expects "Sig/Sig" when a model is both
unconditionally and conditionally better.

**Strongest counter-argument:** the library may intend a "conditional beyond the mean" test. The
docstring rules this out, as described above. The test does keep power against purely conditional
alternatives (0.964).

**Severity:** as stated. The GW p-value reports "no difference" even where the DM test rejects with
power near 1.

---

## Claim 5: `spa_test` recentres with the wrong sign, and its labels do not match Hansen

**Verdict: CONFIRMED.**

**Evidence:** `c5_spa.py`, 300 replications per scenario, B=499, compared with `arch.bootstrap.SPA`
from arch 9.0.0 as an independent implementation.
```
scenario                 lib_main  lib_cons  lib_lower | arch_lower arch_cons arch_upper
null_equal               0.000     0.063     0.113     | 0.057      0.050     0.050
null_poor                0.000     0.020     0.000     | 0.040      0.040     0.010
alt_one_better           0.000     0.883     0.650     | 0.913      0.857     0.847
alt_one_better+poor      0.000     0.430     0.000     | 0.613      0.613     0.270
illustrative alt draw: t_spa=75.41 main p=0.508 consistent p=0.000 lower p=0.000
```
- **Main p-value:** the code adds `+max(0, √n d̄_k/ω̂_k)` (`:3363-3364`). Hansen's g_l recentring
  instead gives bootstrap means `d̄*_k − max(d̄_k, 0)`, which push poor models down. With the code's
  sign, whenever the best model has `d̄ > 0` its bootstrap draw is centred on the observed statistic,
  so the p-value is at least about 0.5 (0.508 in the illustrative draw). Power is 0/300 in every
  scenario.
- **"consistent":** this is the un-recentred bootstrap, which is Hansen's g_u, the upper or Reality
  Check (RC) style p-value. There is no `sqrt(2 log log n)` threshold anywhere.
- **"lower":** this subtracts one global `min_k d̄_k`, scaled by each model's own ω̂, from every model.
  That is neither g_l nor g_c. It over-rejects under null_equal (11.3%) and has zero power when poor
  models are present.

**Strongest counter-argument:** none survives. The main p-value cannot fall below about 0.5 whenever
the observed best model beats the benchmark, so no labelling convention rescues it.

**Severity:** larger than "wrong answer by default". The recommended p-value can never reject.
Separately, `individual_statistics` and `statistic` are √n times Hansen's (75.4 = 5.33·√200), because
`compute_hac_variance` already returns Var(d̄) and the code multiplies by √n again. This scale error
cancels inside the p-values but is wrong as a reported number.

---

## Claim 6: `forecast_encompassing_test` with h>1 is not scale-invariant

**Verdict: CONFIRMED.**

**Evidence:** `c6_enc.py`, compared with statsmodels OLS using Newey-West HAC (`maxlags=h-1`).
```
h=1 scale 0.01/1/100: t=15.7453 for all three; statsmodels t=15.7453
h=3 scale=0.01: t=722478.83 p=0      | statsmodels t=14.50
h=3 scale=1:    t=152.77    p=0      | statsmodels t=14.50
h=3 scale=100:  t=0.0150    p=0.988  | statsmodels t=14.50
H0 size at h=3 (MA(2) errors, 2000 reps): scale 1 -> 0.8370±0.0083 ; scale 100 -> 0.0000
```
At `:2778`, `meat[i,j]` is the long-run variance of the product series `(u x_i)(u x_j)`. That is a
fourth-moment quantity, not the long-run covariance of the vector `u_t x_t`. Line `:2777` is a no-op
expression.

**Strongest counter-argument:** h=1 is correct and scale-invariant. That is true, but the claim is
only about h>1.

**Severity:** larger than stated. At unit scale the test rejects a true null 84% of the time, and at
scale 100 it never rejects. Its answer depends on the units of y.

---

## Claim 7: `wild_cluster_bootstrap` centres the CI at 0 and Webb weights have variance 7/6

**Verdict: CONFIRMED.**

**Evidence:** `c7_wild.py`
```
fold stats mean 1.0 (8 folds): webb CI=[-0.753, 0.744], mean(boot)=0.0009 ; rademacher CI=[-0.738, 0.738]
library Webb weights: support [-1.5 -1 -0.5 0.5 1 1.5], var=1.1659 (7/6=1.1667); sqrt(1/2),1,sqrt(3/2) support: var=1.0
CI coverage of true mean (K=8, 2000 reps): mu=0 -> 1.000 ; mu=0.3 -> 0.868±0.008 ; mu=1.0 -> 0.074±0.006
p-value: reject at 5% when mu=0 -> 0.029 (valid, conservative)
```
The bootstrap draws are `mean(w_k x_k)`, built from the raw statistics rather than from
`x_k − x̄` added to an estimate. That is a null-imposed distribution, symmetric about 0, and the
reported "CI" is its percentile range. It does not cover its own estimate (1.0 lies outside
[−0.75, 0.74]). Webb's points are ±√(1/2), ±1, ±√(3/2) (variance 1); the code uses ±0.5, ±1, ±1.5.

**Strongest counter-argument:** the p-value, which also uses the null-imposed draws, has reasonable
size (2.9%). So "inference is broken" applies to the CI and SE, not to the p-value. The SE is also
inflated: it uses the uncentred second moment of x, and the Webb weights add a factor of √(7/6).

**Severity:** as stated for the CI, which is useless as an interval for the estimate. The p-value is
roughly usable.

---

## Claim 8: `compute_crps` returns mean sqrt(2·CRPS), which is improper

**Verdict: CONFIRMED.**

**Evidence:** `c8_crps.py`
```
y=0.7, forecast N(0,1): compute_crps=0.9163 ; closed-form CRPS=0.4216 ; sqrt(2*CRPS)=0.9182
Y~N(0,1), forecast N(0,s^2), exact expectation by quadrature: argmin_s E[CRPS]=1.00 ; argmin_s E[sqrt(2CRPS)]=0.75
library itself, n=4000 obs, 500 samples: s=0.6 -> 1.0043, s=0.7 -> 1.0004, s=0.8 -> 1.0006, s=1.0 (truth) -> 1.0085
```
`scipy.stats.energy_distance(u, v)` equals `sqrt(2E|X−Y| − E|X−X'| − E|Y−Y'|)`, which is
`sqrt(2·CRPS)` when v is a point mass. The library's own score ranks a forecast with 70% of the true
standard deviation ahead of the true distribution.

**Strongest counter-argument:** a monotone transform preserves rankings for a single observation.
It does not preserve them in expectation, which is what properness concerns. The quadrature result is
exact, not Monte Carlo.

**Severity:** as stated. Reported values are also on the wrong scale: about 2.2x the CRPS at this
point.

---

## Claim 9: `run_gates_stratified(regimes="auto")` HALTs the true AR(1) conditional mean

**Verdict: CONFIRMED.**

**Evidence:** `c9_strat.py`, 300 replications. The forecast is the true conditional mean `φ·y_{t−1}`,
and `overall_gates=[]`, so only the per-regime gates can HALT.
```
n=500: phi=0.0 1.000 | 0.3 0.883±0.019 | 0.5 0.577±0.029 | 0.7 0.967±0.010 | 0.9 1.000 | 0.95 1.000 | 0.99 1.000
n=200: phi=0.0 0.997 | 0.3 0.870 | 0.5 0.757 | 0.7 0.880 | 0.9 0.993 | 0.95 1.000 | 0.99 1.000
same data, suspicious-improvement on the contiguous full sample: HALT 0.000 for phi>=0.5
```
Two mechanisms are at work:
1. `np.diff(regime_actuals)` (`gates.py:1786`) differences points that are not adjacent in time, so
   the "persistence" baseline is far too poor.
2. `gate_theoretical_bounds` estimates φ from that same non-contiguous subset, so φ is biased toward
   0, σ_innov and the bound are inflated, and the optimal forecast "beats the impossible bound". This
   is what triggers 100% of HALTs for φ >= 0.9.

**Strongest counter-argument:** at φ near 0, persistence really is a poor baseline, and the
unstratified gate also HALTs there. That case is a property of the 20% heuristic, not of
stratification. It does not explain φ >= 0.5, where the contiguous gate never HALTs and the
stratified one does in 58-100% of runs.

**Severity:** as stated. The optimal forecast is flagged as leakage in the majority of runs.

---

## Claim 10: `gate_signal_verification` HALTs legitimate models, yet docs call it a leakage detector

**Verdict: CONFIRMED**, with one qualification about the README.

**Evidence:** `c10_sig.py`, output in `c10_sig.out`. Defaults: permutation, block permutation, 100
shuffles. 60 replications, n=300, Ridge on the correct lag.
```
phi=0.0: P(HALT legit)=0.017 ; phi=0.2: 0.167±0.048 ; phi=0.5/0.7/0.9: 1.000 ; leaky feature: 1.000 for every phi
```
Docs that present it as a leakage detector:
- `docs/tutorials/leakage_detection.md:27-29, 53, 65` says "the **definitive** leakage detector", "If
  your model beats a shuffled target, features contain temporal information that shouldn't exist",
  and prints `LEAKAGE DETECTED!`.
- `docs/tutorials/feature_engineering_safety.md:211-213` says "The gold standard. If your model beats
  a shuffled target, you have leakage."
- `README.md:6, 32` says "with leakage detection" and "Validate your model for temporal leakage in 4
  lines".

**Strongest counter-argument:** the function docstring (`gates.py:324-330, 398-409`) and the README
status table (`README.md:42-46`) say plainly that HALT means signal, which may be legitimate or
leakage. So the code is honest, the README is mixed (leakage framing in the headline, honest in the
table), and the tutorials are wrong. "Essentially any model" holds for moderate or strong signal; at
φ=0.2 (weak signal) HALT occurs only 17% of the time.

**Severity:** the consequence is in the documentation. The gate cannot separate leakage from signal:
both HALT at 100% here.

---

## Claim 11: `ValidationReport.status` reports PASS for all-SKIP and returns a str

**Verdict: CONFIRMED.**

**Evidence:** `c11_status.py`
```
all-SKIP report.status = 'PASS' ; empty report.status = 'PASS'
HALT report: status='HALT' type=str; status==GateStatus.HALT -> False; GateResult.status=='HALT' -> False
GateStatus MRO: (GateStatus, Enum, object)   # plain Enum, not a str-Enum
```
The documentation trips over the same str/Enum split in both directions:
- `docs/testing_strategy.md:199` has `assert report.status == GateStatus.PASS`, which is always False.
- These compare a `GateResult.status` (an Enum) to the string `"HALT"`, which is never True:
  - `docs/model_cards/gate_signal_verification.md:188`
  - `docs/tutorials/failure_cases.md:69`
  - `docs/tutorials/guardrails.md:103`
  - `docs/tutorials/feature_engineering_safety.md:227`

**Strongest counter-argument:** both behaviours are documented. The docstring says the property
returns a `str` and "else PASS". Comparing it to the Enum is therefore a contract violation by the
user. That holds for the type, but the project's own docs make the same mistake. And "PASS" when no
gate ran is a misleading summary, documented or not.

**Severity:** larger than the claim states. The opposite mismatch (Enum compared to `"HALT"`) appears
in at least four user-facing docs, where the leakage check silently never fires.

---

## Claim 12: `dm_reference.csv` is not the output of `generate_reference.R`

**Verdict: CONFIRMED.**

**Evidence:** I ran `r12/generate_reference.R`, a copy of the script, in a scratch directory with
R 4.5.2 and forecast 9.0.2 (`r12/alt.R` re-seeds each case and tries both `varestimator` options).
```
case               committed stat / p     script output stat / p
iid_equal          0.23 / 0.82            1.4845 / 0.1409
model1_better     -4.21 / 0.0001         -6.8051 / 7.8e-10
h4_horizon        -1.87 / 0.064           1.1429 / 0.2558   (sign differs)
one_sided_greater -2.15 / 0.983          -2.7875 / 0.9968
small_sample      -1.92 / 0.065          -2.1213 / 0.0426   (5% decision differs)
mae_power1        -1.58 / 0.117          -2.8122 / 0.0059   (5% decision differs)
varestimator="bartlett": identical except h4 (1.147)
```
The committed CSV also has a `description` column, which the script never writes. Its values are
rounded to 2-3 significant figures, which looks hand-entered. Both files arrived in one commit
(`dcf5840`).

**Strongest counter-argument:** an older R or forecast version might differ. It would not explain
this: `rnorm` (Mersenne-Twister with inversion) has been stable since well before R 3.6, a formula
change cannot flip the sign of case 3, and a version change cannot add a column.

**Severity:** smaller than an inferential error, but it undermines a validation claim.
`tests/cross_validation/test_dm_vs_r_forecast.py` regenerates errors with numpy, a different RNG from
R. It then checks only the sign for one case, and agreement on reject/accept at α=0.10 with at most
one mismatch allowed. So the "cross-validation against R" does not compare like with like.

---

## Claim 13: README `mase` snippet raises, and the quick start prints HALT for a plain AR(1) Ridge

**Verdict: CONFIRMED** (both parts, on 55b87d9 and on PyPI 2.3.0).

**Evidence:** `c13_readme.py`
```
README quick start -> HALT
README mase line raises: ValueError - The truth value of an array with more than one element is ambiguous.
```
`mase = compute_mase(predictions, actuals, naive_mae: float)` (`metrics/core.py:330`). Passing
`y_train`, an array, reaches `if naive_mae <= 0` and raises.

**Strongest counter-argument:** HALT on a legitimate model is the documented meaning in the README
table ("Signal detected — investigate"). It is "wrong" only against the headline "Validate your model
for temporal leakage". The `mase` failure has no counter-argument.

**Severity:** documentation. A user who copies the README hits an exception.

---

## Claim 14: `docs/quickstart.md` Step 2 raises, and the "persistence" baseline is zeros

**Verdict: CONFIRMED.**

**Evidence:** `c14_quickstart_steps.py`, built from the page's code blocks verbatim.
```
[HALT] signal_verification: Permutation test: p=0.0099 < α=0.05 (model has signal)
STEP 2 RAISED: Signal detected — investigate (legitimate or leakage?)
Step 4 as written (zeros "persistence"): DM stat=-5.436 p=0.0000 Significant=True
persistence_preds unique values: [0.]
DM vs the real persistence forecast y_{t-1}=X[150:,0]: stat=1.224 p=0.2270
```
Step 2's raise is the snippet's own `raise ValueError`, triggered by HALT on its own φ=0.95 data. The
page's expected-output comment says `GateResult(name='shuffled_target', status=PASS, ...)`, which is
wrong in both name and status. Step 4 comments "Persistence predicts 0 change", but y is a level
series, so zeros is the unconditional-mean forecast. Against true persistence, the page's conclusion
reverses: p goes from <1e-4 to 0.23, and the statistic changes sign.

**Strongest counter-argument:** "raises" comes from the doc's deliberate `raise`, not a library
exception. That is true, but a reader running the page still stops at Step 2.

**Severity:** Step 4 teaches a wrong benchmark and shows a spurious significant result.

---

## Claim 15: `n_shuffles=5` and `n_shuffles=19` can never HALT at alpha=0.05

**Verdict: CONFIRMED** for the default `method="permutation"`, which is what the leakage tutorial
uses.

**Evidence:** `c15_nshuf.py`. The feature is almost the target (blatant leakage); 20 seeds each.
```
1/(1+19) < 0.05 -> False
n_shuffles=5:                     PASS 20/20, min p=0.1667
n_shuffles=5, threshold=0.05:     PASS 20/20     (the tutorial's call: threshold is ignored in permutation mode)
n_shuffles=19:                    PASS 20/20, min p=0.0500
n_shuffles=20:                    HALT 20/20, min p=0.0476
n_shuffles=5, method="effect_size": HALT 20/20
```
The rule is `p = (1+count)/(1+n_shuffles)` with HALT only when `p < alpha` (`gates.py:623, 668`).
The docstring (`:348`) and the warning (`:533`) both say "use n >= 19 for p < 0.05", which is off by
one.

**Strongest counter-argument:** with `method="effect_size"`, `n_shuffles=5` can HALT, and the
tutorial's "How It Works" section describes the effect-size rule. But the tutorial's code does not
pass `method`, so it runs the permutation test (it only warns about n<19). The text and the code
disagree.

**Severity:** as stated. In the leakage tutorial the leakage detector can never fire.

---

## Claim 16: `SplitConformalPredictor` uses the (k+1)-th order statistic and is finite when k>n

**Verdict: CONFIRMED.** The consequence differs by regime: conservative when k<n, under-covering
when k>n.

**Evidence:** `c16_split.py`. Scores equal to their ranks identify the order statistic chosen; the
coverage experiment uses 200,000 replications.
```
n=100 a=.10: k=91 -> picks #92 | n=50 a=.05: k=49 -> #50 | n=200 a=.10: k=181 -> #182
n=19 a=.05: k=19 -> #19 (correct) | n=10 a=.10: k=10 -> #10 (correct) | n=10 a=.05: k=11>n -> #10 (should be +inf)
coverage n=20 a=.10: lib 0.9527±0.0005 (k-th: 0.9050)  -> over-covers by 1/(n+1)
coverage n=10 a=.05: lib 0.9090±0.0006 (target >= 0.95) ; n=15 a=.05: lib 0.9380±0.0005
```
numpy's `method="higher"` takes `ceil(q·(n−1))` as a 0-based index. With q=k/n that is index k, the
(k+1)-th order statistic, whenever k<n.

**Strongest counter-argument:** for k<n the error is conservative: coverage is (k+1)/(n+1) ≥ 1−α, so
the marginal guarantee still holds and the intervals are only wider. That holds. The validity failure
is confined to k>n, which with the library's n≥10 floor means n in [10, 18] at α=0.05. There the
n<30 warning says "Coverage guarantee holds", which is false.

**Severity:** smaller than an "inferential error" for typical n (slight extra width). The guarantee
is violated for small calibration sets.

---

## Claim 17: `AdaptiveConformalPredictor` steps in units of y, so coverage depends on scale

**Verdict: PARTLY CONFIRMED.** Scale dependence is real and material under distribution shift, the
case ACI exists for. Under exchangeable data, rescaling barely changes coverage.

**Evidence:** `c17_aci.py`. α=0.1, γ=0.1, T=500, 200 replications. The comparison is a Gibbs-Candès
style α_t update (rank-based, γ=0.005).
```
iid:               scale 0.01 -> 0.900 ; scale 1 -> 0.901 ; scale 100 -> 0.909±0.002 ; G-C: 0.900 / 0.900
shift x3 at t=100: scale 0.01 -> 0.899 ; scale 1 -> 0.837 ; scale 100 -> 0.541±0.002 ; G-C: 0.883 / 0.884
```
The update at `conformal.py:519-526` is `q ← q + γ(err − α)` with γ in y units. This is the
"quantile tracking" update of Angelopoulos, Candès & Tibshirani (2023), not Gibbs & Candès'
α_{t+1} = α_t + γ(α − err_t). Its finite-T coverage gap scales with (score range)/γ.

**Strongest counter-argument:** under exchangeable data, a static split-conformal quantile is already
valid, so rescaling does not matter (0.900 vs 0.909). That is true, but ACI's purpose is
non-exchangeable data, and there coverage swings from 0.90 to 0.54 with the units alone. The class
docstring cites Gibbs & Candès (2021) but implements a different, scale-dependent update with a
unitless-looking default γ=0.1.

**Severity:** as stated for the shift setting. Negligible for iid data.

---

## Primary sources

A sub-agent fetched these with WebFetch and WebSearch. Copies are in
`$S/refuter/sources/`. Text came from `pdftotext`, so some
radical and absolute-value bars were lost; they were checked against the context.

- **Pesaran & Timmermann (1992): original NOT accessed** (paywalled).
  - Secondary source by the same authors: Pesaran & Timmermann (2006), Cambridge WP 0648 (JASA 2009),
    eq. (1)-(4). It gives `PT = (P̂−P̂*)/[V̂(P̂) − V̂(P̂*)]^{1/2}`, with last term `4T^-2 ȳx̄(1−ȳ)(1−x̄)`.
  - CRAN `rugarch::DACTest` code uses the same minus and `n^2`.
  - statsmodels drops the n⁻² term, which is immaterial asymptotically.
  - Independent of all these, the Pearson 2x2 chi-square equivalence in `c3_pt.py` gives the same
    answer.
- **Shao (2010): arXiv:1005.2137, full text.** It states `n(X̄_n − θ)²/W_n → U_1`, with
  `W_n = n^-2 Σ_t {Σ_{j≤t}(X_j − X̄_n)}²` and `U_1 = W(1)²/∫(W(r) − rW(1))²`. Lobato (2001) Table 1
  was NOT accessed; the critical values were simulated instead (`c2_sn.py`).
- **Giacomini & White:** 2003 working paper (BC WP 572), full text. The published 2006 Econometrica
  article was NOT accessed, only its abstract.
  - Eq. (4): `Z_{t+1} = h_t ΔL_{t+1}`, not demeaned.
  - Ω̂ is the uncentred `n^-1 Σ ZZ'`.
  - nR² comes from regressing 1 on `h_t ΔL_{t+1}`, with uncentred R².
  - "The standard unconditional approach … corresponds to … h_t = 1."
- **Hansen (2005): published postprint (UNC repository), full text.** It defines `g_l(x) = max(0, x)`,
  `g_c(x) = x·1{x ≥ −√((ω̂²/n)·2 log log n)}` and `g_u(x) = x`, with
  `Z*_{k,b,t} = d*_{k,b,t} − g_i(d̄_k)` and `T^SPA = max[max_k √n d̄_k/ω̂_k, 0]`. "c" is the
  consistent version, "l" the lower and "u" the upper (LFC).
- **Webb (2014): QED WP 1315, full text** (AgEcon mirror). Six points ±√(1/2), ±√(2/2), ±√(3/2),
  each with probability 1/6. The paper says "the fourth moment … is 7/6", which implies a variance of
  1. The library's ±0.5, ±1, ±1.5 instead has variance 7/6.
- **Gibbs & Candès (2021): arXiv:2106.00170v3, full text.** The update is
  `α_{t+1} = α_t + γ(α − err_t)`, and the experiments use γ = 0.005.
- **Angelopoulos, Candès & Tibshirani (2023): arXiv:2307.16895, full text.** Quantile tracking is
  `q_{t+1} = q_t + η(err_t − α)`, with bound `|avg err − α| ≤ (b+η)/(ηT)` for scores in [−b, b].
- **scipy `energy_distance` docs (v1.18):** `D(u,v) = (2E|X−Y| − E|X−X'| − E|Y−Y'|)^{1/2}`.
- **Gneiting & Raftery (2007): JASA reprint, full text.** `CRPS*(F,x) = E|X−x| − ½E|X−X'|`.
- **numpy 2.5 source:** `'higher'` uses virtual index `ceil((n−1)q)`. This was confirmed empirically
  in `c16_split.py`.
- **Harvey, Leybourne & Newbold (1998): original NOT accessed.**
  - Secondary sources: Harvey (1997) thesis ch. 3, and Clements & Harvey (2006) WP 774.
  - For h>1 they favour the DM/MDM-type variance (autocovariances up to lag h−1, t_{n−1}) over a
    regression t-statistic.
  - Claim 6 does not depend on this, because a scale-dependent t-statistic is wrong under any
    variance convention.
