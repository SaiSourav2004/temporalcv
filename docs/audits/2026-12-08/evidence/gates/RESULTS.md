# Gates, MC-SS and lag 0: E6, E7, E8, E14

All runs: temporalcv editable install at `55b87d9`, `PY=$PY` (Python 3.13.17, numpy 2.5.5, statsmodels 0.15.0, scikit-learn 1.9.1). Scripts and `.out` files are in `evidence/gates/`; the JSON files the scripts write are not kept. Every number below is copied from a `.out` file named in its section. Every script was run as `cd evidence/gates && $PY -I -u <script>.py > <script>.out 2>&1`.

---

## E6

### Question
Is the shuffled-target gate `gate_signal_verification` (`src/temporalcv/gates.py:302`) calibrated when the target is unrelated to the features? Is Gemini's circular-shift permutation better calibrated than the iid and block schemes? How often does the gate HALT a legitimate model, and how often does it HALT a model with planted leakage?

### What the code does (read, `gates.py`)
- The default scheme is `permutation="block"` (`:309`), **not iid**. The brief labels iid as "current", but iid is only an option. Block size is `round(n^(1/3))` (`:543-546`), which is 6 at n = 200.
- The gate permutes **y** and holds X fixed (`:591`). Each copy is scored by expanding-window walk-forward MAE (`:584`, `:597`), with `n_cv_splits=3` and no horizon or gap argument.
- `n_shuffles=None` resolves to 100 under `method="permutation"` (`:516-521`). The p-value is `(1 + #{shuffled MAE <= real MAE}) / (1 + B)` (`:622-623`). The gate HALTs when `p < alpha` (`:668`). Under exchangeability the exact HALT rate is therefore 5/101 = 0.0495 for B = 100 and 4/100 = 0.040 for B = 99.
- The docstring already reads a HALT as "Model has signal → investigate source (leakage vs legitimate)" (`:324-331`, `:398-409`). README.md:46 says "Signal detected — investigate (legitimate temporal pattern or leakage?)". Commit `930c86a` ("a shuffled-target HALT is a signal to investigate, not a leakage diagnosis") brought `examples/01_leakage_detection.py` into line with the README: it replaced "a definitive leakage signal" with "it is not, by itself, a leakage diagnosis".

### Positions
- **G** (`temporalcv_audit_2026-12/04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:152-163`, table row B-16 at `:34`; roadmap `09-…:63`):
  - Add `permutation="circular_shift"`, expose horizon/extra_gap, and move signal confirmation to WARN/informational.
  - G says circular shift "restores calibration" (mean p 0.534 under a spurious AR(1) null).
  - G's own CSV (`probes/gates_cv_summary.csv:2-4`; n = 200, B = 49, 100 reps, exact level 0.04) shows a white-noise-null HALT rate of 0.04 for iid, 0.08 for block and **0.11 ± 0.031** for circular shift.
- **C** (`docs/audits/2026-12-08/05_methodology_cv_gates_metrics.md:91-142`, CVG-03 blocker; `:717-746`, CVG-27): the gate tests "X informative", not leakage. HALT is expected for every useful model. The permutation is conservative under persistence, and a circular shift of **X** "would be closer to exact" (`:127`).
- **X** (`03-statistical-validity.md:119`, STAT-09; `05-documentation-and-examples.md:69`, DOC-02): no horizon, and a null that depends on the construction. At 19 shuffles the minimum p is exactly .05. A wording fix: "HALT means the observed score beat the shuffled-reference scores".

### Method
`e6_signal_gate_calibration.py`, Monte Carlo with fixed seeds. The DGP and settings are in the script's docstring:
- n = 200 and `Ridge(alpha=1.0)`; y is AR(1) with φ ∈ {0, 0.5, 0.9, 0.95}; 1,000 replicates per cell.
- All schemes see the same data in each replicate.
- **Scenarios:**
  - `null_wn`: 3 iid N(0,1) features.
  - `null_ar`: 3 independent AR(1)(φ) features (the spurious-regression null; at φ = 0.95 it is G's case).
  - `legit`: X = [y_{t-1}, y_{t-2}, y_{t-3}], legitimate lags. At φ = 0 this is also a null.
  - `leak_yt`: X = y_t + 3·sd(y)·noise, a contemporaneous leak with corr ≈ 0.32.
  - `leak_fwd`: X = (y_{t-1}+y_t+y_{t+1})/3, a centred rolling mean that contains y_t and y_{t+1}.
- **Schemes:**
  - `iid` and `block` call the library function itself.
  - `circ_y` is G's prototype (`np.roll(y, s)` with s ~ U{15..185}, copied from `probes/probe_gates_and_cv.py:156-175`).
  - `circ_x` applies the same shifts to the rows of X and keeps y in time order (C's suggestion).
- The circular schemes run through a harness that uses the library's `_compute_cv_mae` and its p-value formula. A parity check asserts that this harness reproduces the library's p-value bit-for-bit for iid and block: "parity check: harness p-values equal the library's for iid and block (8/8 cases)".
- B ∈ {None → 100, 99}.
- Command: `$PY -I -u e6_signal_gate_calibration.py 1000 > e6_signal_gate_calibration.out 2>&1`.

### Result (`e6_signal_gate_calibration.out`, n_shuffles = default → 100; exact level 0.0495; 1,000 reps; SE ≈ 0.004–0.009)

**Under the null** (HALT rate, then mean p in brackets; ± is the Monte Carlo SE):

| scenario | φ | iid | block (default) | circ_y (G) | circ_x |
|---|---|---|---|---|---|
| null_wn | 0 | 0.053±0.007 (0.513) | 0.058±0.007 (0.510) | **0.082±0.009** (0.510) | 0.049±0.007 (0.520) |
| null_wn | 0.5 | 0.042±0.006 (0.606) | 0.043±0.006 (0.526) | **0.074±0.008** (0.498) | 0.047±0.007 (0.488) |
| null_wn | 0.9 | 0.040±0.006 (0.866) | 0.033±0.006 (0.769) | **0.084±0.009** (0.525) | 0.059±0.007 (0.525) |
| null_wn | 0.95 | 0.027±0.005 (0.916) | 0.015±0.004 (0.853) | **0.079±0.009** (0.537) | 0.056±0.007 (0.523) |
| null_ar | 0 | 0.053±0.007 (0.497) | 0.050±0.007 (0.500) | 0.069±0.008 (0.501) | 0.052±0.007 (0.501) |
| null_ar | 0.5 | 0.037±0.006 (0.669) | 0.039±0.006 (0.548) | **0.078±0.008** (0.508) | 0.054±0.007 (0.519) |
| null_ar | 0.9 | 0.045±0.007 (0.894) | 0.046±0.007 (0.713) | 0.068±0.008 (0.517) | **0.077±0.008** (0.507) |
| null_ar | 0.95 | 0.037±0.006 (0.889) | 0.045±0.007 (0.696) | **0.075±0.008** (0.516) | **0.074±0.008** (0.505) |
| legit (φ=0 is a null) | 0 | 0.046±0.007 (0.493) | 0.050±0.007 (0.495) | **0.082±0.009** (0.496) | 0.048±0.007 (0.509) |

- With **n_shuffles = 99** (exact level 0.040) the pattern is the same. Mean p values agree to 0.001.
  - iid: 0.026–0.045.
  - block: 0.013–0.047.
  - circ_y: 0.059–0.075 in every null cell.
  - circ_x: 0.040–0.068.
- **Mean improvement ratio under null_ar at φ = 0.95:** iid −0.260, block −0.114, circ_y −0.009, circ_x −0.006. The iid and block shuffles make the shuffled copies *easier* to fit than the real series, which is why their p-values pile up near 1.

**Legitimate signal (no leakage):**
- φ = 0.5: HALT 0.920 (iid), 0.921 (block), 0.915 (circ_y), 0.993 (circ_x).
- φ ≥ 0.9: HALT 1.000 for every scheme.

**Planted leakage (HALT rate = power):**

| scenario | φ | iid | block (default) | circ_y | circ_x |
|---|---|---|---|---|---|
| leak_yt | 0 | 0.474 | 0.465 | 0.530 | 0.879 |
| leak_yt | 0.5 | 0.350 | 0.341 | 0.416 | 0.881 |
| leak_yt | 0.9 | 0.100 | 0.067 | 0.197 | 0.846 |
| leak_yt | 0.95 | 0.050 | **0.035** | 0.168 | 0.746 |
| leak_fwd | 0–0.95 | ≥0.994 | ≥0.996 | ≥0.992 | 1.000 |

SE ≤ 0.016.

**Cross-checks against the audits' numbers:**
- G's spurious AR(1) null at ρ = 0.95 (CSV `:5-7`): iid 4% with mean p 0.916; block 4%, 0.782; circular 6%, 0.534. Ours (null_ar, φ = 0.95): iid 3.7%, 0.889; block 4.5%, 0.696; circ_y 7.5%, 0.516. These agree.
- G's white-noise row (CSV `:2-4`, B = 49): G's 11% for circular shift is confirmed in direction. With B = 99 (same exact level 0.04) we get 0.071 ± 0.008. G's 8% for block is not confirmed: we get 0.047 ± 0.007.
- C's null_iid at φ = 0.95, block, B = 99: C has 1.7%; we have 1.3% ± 0.4% (null_wn, B = 99).

**E6b: is the circular shift's excess caused by its minimum shift?** (`e6b_circular_min_shift.py`, run in the cross-audit pass; E6's seeds, so the `min_shift=15` rows repeat E6's `circ_y` cells exactly; B = 100, exact level 0.0495, 1,000 reps)

| null | φ | HALT, shifts 15..185 (G's prototype) | HALT, shifts 1..199 |
|---|---|---|---|
| null_wn | 0 | 0.082 ± 0.009 | 0.060 ± 0.008 |
| null_wn | 0.95 | 0.079 ± 0.009 | 0.045 ± 0.007 |
| null_ar | 0.95 | 0.075 ± 0.008 | 0.047 ± 0.007 |

Drawing the shift from the whole cyclic group except 0 brings every cell within 1.3 s.e. of the exact level. The mean p-value is unchanged (0.510–0.540). So the excess comes from excluding shifts near 0: the real ordering is then less like the shifted copies than they are like each other, which breaks the exchangeability the p-value formula assumes. Power against `leak_yt` with the full group was not measured.

### Verdict
- **Calibration of the current gate.**
  - The iid scheme and the default block scheme are **valid but conservative** tests of "no association".
  - No null cell exceeds its exact level by more than 1.3 SE: the largest are 0.058 ± 0.007 (block) and 0.053 ± 0.007 (iid) against 0.0495.
  - When y is persistent they are strongly conservative, with mean p 0.70–0.92 and HALT as low as 1.5%.
  - This agrees with C (05:125-126). It refutes the docstring's claim that iid shuffling "may produce false positives on persistent series" (`gates.py:359-360`, `:423-424`).
- **Circular shift (G, B-16) is better centred but not better calibrated.**
  - Its mean p stays at 0.50–0.54 at every φ, where iid and block drift to 0.70–0.92 at φ ≥ 0.9. In that sense it removes the conservatism.
  - But at α = 0.05 it HALTs 6.8–8.4% of the time in every null cell, white noise included, against an exact level of 4.95%. That is 1.4–1.7 times nominal and 2–4 SE above it.
  - So the HALT decision would be *anti-conservative*. G's own CSV (11% ± 3.1% on white noise) already pointed this way. "Restores calibration" (G04:163) is not supported.
  - E6b locates the cause: G's minimum shift of 15. With shifts drawn from 1..n−1 the HALT rate is 0.045–0.060, within 1.3 s.e. of 0.0495.
  - A circular shift of X (C's suggestion) is exact when X is iid (0.047–0.059). It is still oversized, at 0.074–0.077, when X and y are both persistent (φ ≥ 0.9).
- **Association, not leakage (C's position).**
  - No scheme separates leakage from legitimate signal. Legitimate lag features HALT 91.5–100% for φ ≥ 0.5.
  - The default block scheme HALTs a contemporaneous leak (corr ≈ 0.32) only **3.5%** of the time at φ = 0.95: the null's conservatism swallows the leak.
  - With highly persistent data the default gate therefore HALTs the honest model almost always and passes this leaky model about 96% of the time.
  - This supports C's CVG-03 (and X's DOC-02 wording), the README's "Signal detected — investigate" (README.md:46) and commit 930c86a's "not, by itself, a leakage diagnosis".
  - G's recommendation to demote signal to WARN is compatible with this. G's circular-shift remedy is not.
- **n_shuffles default vs 99.** No material difference. The HALT rate moves only by the change in exact level (0.0495 → 0.040).

### Still open
- Results are for n = 200, Ridge, `n_cv_splits=3` and Gaussian AR(1) only. Other n, models, horizons (the gate has no horizon) and non-Gaussian errors were not run.
- A circular shift of X with a larger minimum offset, or a stationary-bootstrap null, might fix the oversize at high persistence. Neither was tested.
- The power of circ_x against `leak_yt` (75–88%) is far above the other schemes. This deserves a separate look before anyone proposes it, because it is still a test of association.

---

## E7

### Question
- (a) Does `gate_theoretical_bounds` (`gates.py:1358`) HALT an oracle predictor (the true conditional mean) 56–100% of the time, as C reports?
- (b) Does `gate_synthetic_ar1` lack a horizon? Are G's h-step MAE ratios at φ = 0.95 (1.38×, 1.86×, 2.40×) correct, and at which horizons? Is the gate sound (C) or does it have a blind spot for h > 1 (G)?

### What the code does (read)
- **`gate_theoretical_bounds`:**
  - The docstring promises "the theoretical minimum MAE achievable by any predictor" (`gates.py:1366-1367`).
  - The bound is σ̂·√(2/π), with σ̂ the s.d. of the AR(1) residuals at φ̂ = ACF(1) (`:1443-1456`).
  - It HALTs if model MAE < 0.9·bound (`:1459`, `:1488`).
  - The Ljung–Box "AR(1) assumption" flag is only stored in `details`; it never stops a HALT (`:1461-1473`).
- **`gate_synthetic_ar1`:**
  - It is in `gates.py:718` itself, not in another module. The closed-form helpers `theoretical_ar1_mse_bound` / `theoretical_ar1_mae_bound` live in `validators/theoretical.py:61/126`.
  - The gate builds its own Gaussian AR(1), the lag matrix y_{t-1..t-5} and the target y_t (`:812-823`). It compares walk-forward MAE with σ√(2/π) (`:834`) and HALTs when the ratio is below 1/1.5 (`:871`).

### Positions
- **C:**
  - `05_methodology_cv_gates_metrics.md:246-265` (CVG-08): the "any predictor" bound is false; oracle HALT 56–100%. C's evidence table (`:251-257`, from `$S/B/probe_gates.py:45-70`, n = 1000, 200 seeds) reads: AR(1) normal 0.00, Laplace 0.56, t(3) 0.80; AR(2) (.5,.3) 0.11, (1.2,−.5) 0.74; exogenous 1.00.
  - `05:663-679` (CVG-25): `gate_synthetic_ar1` is sound as a narrow estimator/pipeline check (PeekNextRow ratio 0.011).
- **G:**
  - `04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:166` (§3.2) and B-20 (`:38`): "lacks a `horizon` parameter — for φ=0.95, true h-step optimal MAE is 1.38× (h=2), 1.86× (h=4), 2.40× (h=8) … leaving a massive blind spot for h>1 leakage".
  - G reports 0% false HALTs at h = 1 (CSV `:23-25`).
  - G takes no position on oracle calibration in `gate_theoretical_bounds`; it reports only the NaN→PASS issue (G09:32).
- **X:** no finding on either gate.

### Method
- (a) `e7a_theoretical_bounds_oracle.py`:
  - The oracle's out-of-sample errors are the true innovations on the second half; `y_train` is the first half.
  - AR(1) with φ ∈ {0, .5, .7, .9, .95} and unit-variance normal, Laplace or t(3) innovations, at n ∈ {200, 1000, 4000}.
  - C's AR(2) and exogenous cases at n = 1000.
  - 2,000 reps per cell.
- (b) `e7b_synthetic_ar1_horizon.py`, in four parts:
  1. The closed form σ_h/σ = √((1−φ^{2h})/(1−φ²)) against the library helper.
  2. A simulation: one AR(1) path of 2,000,000 points, oracle φ^h·y_{t−h}, batch-means SE.
  3. The gate's signature, plus the library gate on Ridge and on `PeekAhead(1)` (a transductive estimator that also regresses on the next row of its batch), 500 reps.
  4. A horizon-aware prototype: lags h..h+4, bound σ_h√(2/π), `extra_gap = h−1`, the same tolerance 1.5. A parity assert checks that it equals the library at h = 1: "library ratio 0.983181 == prototype 0.983181".
  5. The library's 1-step gate on `PeekAhead(k)` for k ∈ {2, 4, 8}, 300 reps.

### Result
**(a)** `e7a_theoretical_bounds_oracle.out`: oracle HALT rate ± SE (2,000 reps). The mean ratio of oracle MAE to the gate's theoretical MAE is in parentheses.
- **Gaussian AR(1):**
  - n = 200: 0.133–0.150 (ratio ≈ 1.013).
  - n = 1000: 0.006–0.014.
  - n = 4000: 0.000 for every φ.
- **Laplace AR(1)** (exact ratio 0.886): 0.471–0.514 at n = 200; 0.563–0.586 at n = 1000; 0.653–0.670 at n = 4000.
- **t(3) AR(1)** (exact ratio 0.798): 0.548–0.568 at n = 200; 0.737–0.751 at n = 1000; 0.927–0.942 at n = 4000.
- **n = 1000, other cases:**
  - AR(2) (0.5, 0.3): HALT 0.115 ± 0.007 (Ljung–Box warning raised in 100% of runs, HALT anyway).
  - AR(2) (1.2, −0.5): 0.765 ± 0.009 (warning 100%).
  - Exogenous: 1.000 (warning 2.9%).
- φ has no visible effect on any row.

**(b)** `e7b_synthetic_ar1_horizon.out`:
- **Closed form (φ = 0.95):** h = 2: 1.3793; h = 4: 1.8580; h = 8: 2.3963. These are exactly G's 1.38/1.86/2.40, and they equal the library helper's ratios. So G's horizons are **h = 2, 4, 8**.
  - G's probe computes these numbers with that helper (`probes/probe_gates_and_cv.py:314-325`, loop `for h in [1, 2, 4, 8]`). Its JSON (`gates_cv_details.json`, `ar1_h_step_bounds_phi095`) stores 1.3793, 1.858 and 2.3963.
  - G's ratios are therefore closed-form values, not simulations.
- **Simulation** (2,000,000 points): h = 2: 1.3797 ± 0.0009; h = 4: 1.8596 ± 0.0016; h = 8: 2.4016 ± 0.0029. These agree with the closed form within 1–2 SE.
- **The library gate has no horizon argument.** Its parameters are `model, phi, sigma, n_samples, n_lags, tolerance, n_cv_splits, random_state, bootstrap_*`.
  - Honest Ridge: HALT 0.000 at φ ∈ {0, 0.5, 0.95} (mean ratio 1.013–1.021; 500 reps).
  - `PeekAhead(1)`: HALT 1.000 (ratio 0.016–0.019).
- **Horizon-aware prototype** (φ = 0.95; 300 reps; HALT rate, mean ratio in brackets):

| h | Ridge | PeekAhead(1) | PeekAhead(h) |
|---|---|---|---|
| 1 | 0.000 (1.022) | 1.000 (0.016) | 1.000 (0.016) |
| 2 | 0.000 (1.037) | **0.000 (0.746)** | 1.000 (0.024) |
| 4 | 0.000 (1.064) | **0.000 (0.937)** | 1.000 (0.051) |
| 8 | 0.000 (1.101) | **0.000 (1.051)** | 1.000 (0.110) |

  The ratio expected if `PeekAhead(1)` recovers the (h−1)-step forecast is 0.725, 0.887 and 0.957; all are above the 0.667 cut.
- **Library 1-step gate on longer peeks** (φ = 0.95, 300 reps):
  - k = 2: HALT 1.000 (ratio 0.034).
  - k = 4: HALT 1.000 (ratio 0.081).
  - k = 8: **HALT 0.000** (ratio 0.912). With `n_lags=5`, a row 8 places ahead no longer contains y_t.

### Verdict
- **(a) C's numbers reproduce. C's headline needs its qualifier.**
  - The "56–100%" range is the oracle HALT rate for non-Gaussian innovations, higher-order dynamics or exogenous information, at n = 1000:
    - Laplace 0.56–0.59 (C 0.56);
    - t(3) 0.74–0.75 (C 0.80 from 200 seeds);
    - AR(2) (1.2, −0.5) 0.765 (C 0.74);
    - exogenous 1.00 (C 1.00).
  - For the Gaussian AR(1) the gate is built for, the oracle HALT rate is about 1% at n = 1000 and 0 at n = 4000 (C: 0.00).
  - New: at n = 200 even the Gaussian AR(1) oracle HALTs **13–15%** of the time, because the 10% tolerance ignores the sampling error of both σ̂ and the test MAE.
  - The docstring's "any predictor" claim is false. The Ljung–Box flag does not prevent the HALT. C's CVG-08 diagnosis stands; the range should be cited with its DGPs.
- **(b) G's arithmetic is right; "massive blind spot" is not shown. C's CVG-25 stands.**
  - The ratios are the closed form at h = 2, 4, 8, and simulation confirms them.
  - The gate indeed has no horizon. But it generates its own 1-step data, and the σ√(2/π) bound is exact for that data (0% false HALT).
  - It detects an estimator that peeks one row ahead (100% HALT, ratio ≈ 0.02).
  - A horizon-aware version with the same tolerance would **miss** that same one-row peek at every h ≥ 2 (0% HALT, ratio 0.75–1.05). It catches a leak that reaches h rows ahead (100%).
  - The 1-step gate catches such reaches only while they stay within `n_lags`: 2 and 4 rows, but not 8 (0% HALT).
  - So a horizon parameter would add coverage for long-reach leaks. It is not a correction of a wrong bound: the h = 1 bound is exact for the data the gate builds. The same coverage for long reaches is partly available now by raising `n_lags`, which was not run.
  - "Massive blind spot" overstates the gap: for short-reach estimator leaks, the current 1-step gate is the more sensitive design.

### Still open
- (a) It is untested whether C's remedy (an empirical E|ε̂| and an AR(p) fit by AIC) brings the oracle HALT rate under about 5% across these DGPs. The n = 200 Gaussian false-HALT rate also needs a sampling-based margin.
- (b) No estimator was constructed whose leak shows up only on h-step data. If such pipelines matter to users, the prototype needs a looser or horizon-scaled tolerance, which was not explored.

---

## E8

### Question
Does the move-conditional skill score rise when a reasonable forecast is inflated by c ∈ {1, 1.5, 2, 3}? Where is the move threshold computed, and does it use test data?

### What the code does (read)
- `compute_move_conditional_metrics(predictions, actuals, threshold=None, …)` (`persistence.py:326`) classifies points by the **actuals** (`:447`). Its score is MC-SS = 1 − MAE(moves)/mean|actual|(moves) (`:497-511`).
- If `threshold is None`, it calls `compute_move_threshold(actuals, …)` on the **same evaluation actuals** (`:443-444`). Its docstring calls this "NOT recommended for walk-forward" (`:347-349`).
- The wrapper `mc_skill_score(actuals, predictions, *, threshold=None, …)` (`metrics/__init__.py:115-162`) passes `threshold=None` by default. Its argument order is the reverse of the core function's.
- README.md:122 calls `mc_skill_score(actual, predicted)` with the default. The quickstart passes a training threshold (`docs/quickstart.md:189-201`).

### Positions
- **C** (`05_methodology_cv_gates_metrics.md:316-337`, CVG-11):
  - MC-SS rewards inflated forecasts (the forecaster's dilemma, Lerch et al. 2017). C's probe at φ = 0.3: MC-SS 0.0886 → 0.1698 → 0.2066 for c = 1, 2, 3, while overall MAE gets worse.
  - The default threshold comes from the evaluation actuals. "Strictly, it is not leakage into the model" (`:332`).
- **G:**
  - `04-…:178` lists `persistence.py` as "Verified Mathematically Sound (MC-SS scale-invariant to 1.1e-16)".
  - `08-DOCUMENTATION-AND-UX-OVERHAUL.md:28` (and `:14`): README.md:119-122 "passes `threshold=None` (auto-computing threshold on **test data**…)", which G calls "threshold leakage".
- **X:**
  - `03-statistical-validity.md:120` (STAT-10): the default threshold is computed on the supplied actuals; it is a descriptive label.
  - `07-literature-and-public-tools.md:123`: freeze thresholds on training data.

### Method
`e8_mcss_inflation.py`:
- 7 change-series DGPs: AR(1) with φ = 0.1, 0.3 or 0.6; AR(1) φ = 0.3 with t(3) innovations; an exogenous regressor with R² = 0.1 or 0.5; and AR(1) φ = 0.3 whose innovation s.d. doubles on the test half.
- 20 replicates × 100,000 points, split train/test 50/50. The forecast is fitted by OLS on the train half, then scaled by c.
- MC-SS is computed with a train-half threshold (`compute_move_threshold(a_train)`) and with `mc_skill_score`'s default.
- The script asserts that the default threshold equals the 70th percentile of |test actuals|.

### Result (`e8_mcss_inflation.out`; mean over 20 replicates; SE ≤ 0.0025)

| DGP | MC-SS(train thr) at c = 1 / 1.5 / 2 / 3 | overall skill vs persistence at c = 1 / 2 / 3 | argmax MC-SS | argmin MAE |
|---|---|---|---|---|
| ar1_0.1 | 0.0101 / 0.0152 / 0.0203 / 0.0304 | +0.0051 / 0.0000 / −0.0148 | 3 | 1 |
| ar1_0.3 | 0.0896 / 0.1337 / 0.1720 / 0.2098 | +0.0457 / −0.0007 / −0.1281 | 3 | 1 |
| ar1_0.6 | 0.3516 / 0.4532 / 0.4526 / 0.2556 | +0.1984 / −0.0032 / −0.4468 | 1.5 | 1 |
| ar1_0.3_t3 | 0.1047 / 0.1321 / 0.1385 / 0.1078 | +0.0719 / +0.0001 / −0.1608 | 2 | 1 |
| exog_r2_0.1 | 0.1007 / 0.1497 / 0.1907 / 0.2261 | +0.0515 / −0.0002 / −0.1412 | 3 | 1 |
| exog_r2_0.5 | 0.4767 / 0.5608 / 0.4874 / 0.1236 | +0.2931 / +0.0018 / −0.5784 | 1.5 | 1 |
| ar1_0.3_break | 0.0887 / 0.1220 / 0.1373 / 0.1107 | +0.0459 / −0.0006 / −0.1283 | 2 | 1 |

**Threshold:**
- The default threshold equalled the 70th percentile of |test actuals| in 100% of calls.
- With stationary data, MC-SS(default) and MC-SS(train) differ by at most 0.0007.
- Under the variance break, the train threshold counts 60.5% of test points as moves and the default counts 30.0%. MC-SS(default) at c = 1 / 2 / 3 is 0.0903 / 0.1731 / 0.2111, against 0.0887 / 0.1373 / 0.1107 with the train threshold.

### Verdict
- **C is right.**
  - In all 7 DGPs MC-SS is maximised at c > 1 (c = 1.5, 2 or 3), while overall MAE is always minimised at c = 1.
  - A forecast inflated to c = 2 is no better than persistence overall (skill −0.003 to +0.002), yet it scores **1.3–2.0 times** the MC-SS of the fitted forecast in 6 of 7 DGPs. The exception is exog_r2_0.5, at 1.02 times.
  - In the three weak-signal DGPs (ar1_0.1, ar1_0.3, exog_r2_0.1), a c = 3 forecast that is worse than persistence overall (skill −0.015, −0.128, −0.141) gets 2.2–3.0 times the MC-SS of the fitted forecast.
  - C's φ = 0.3 numbers reproduce (0.0896 / 0.1720 / 0.2098 against C's 0.0886 / 0.1698 / 0.2066).
- **G 04:178 ("sound") is correct only in the narrow sense it tested.** MC-SS is scale-invariant. It is not a consistent scoring rule, so it can rank an inflated forecast above the MAE-optimal one.
- **G 08:28 is factually right about the threshold.**
  - The README call computes the threshold from the test actuals (`persistence.py:443-444`).
  - Calling it "leakage" overstates it. The threshold uses no predictions and no model sees it, so it cannot favour one model over another on the same test set.
  - Its effect is fold-dependence: the move set is always 30% of the window. Under nonstationarity it changes the score (break DGP above) and can amplify the inflation reward. This matches C (05:332) and X (STAT-10).

### Still open
- Not tested: a forecast-side conditioning variant (C's option B), or threshold-weighted proper scores as replacements.
- Not tested: finite test windows (e.g. 50–200 points), where the default threshold also adds sampling noise.

---

## E14

### Question
`select_lag_aic`, `select_lag_bic` and `auto_select_lag` (`lag_selection.py:184/276/364`) never consider lag 0. Does adding lag 0, as an intercept-only fit on the same common sample, change any `suggest_cv_gap` output, or only the reported lag? What do the docstrings claim?

### What the code and docstrings say (read)
- The docstrings of `select_lag_aic` and `select_lag_bic` say "Fits AR(p) models for p = 0, 1, ..., max_lag" (`:190`, `:282`).
- The code uses `all_lags = list(range(1, max_lag_to_test + 1))`. The comment reads "Start from lag 1 (AR(0) is trivial and has inconsistent IC calculation)" (`:237-238`, `:331-332`).
- `select_lag_pacf` can return 0 (`:168`).
- `suggest_cv_gap` calls `auto_select_lag(series, method)` with the **default** `max_lag` (`:454`). It returns `max(horizon, optimal_lag)` (`:455`), and its docstring states the rule `gap = max(horizon, optimal_lag)` (`:450`).
- A grep of `docs/` (excluding the audits and `_build`) for "p = 0, 1", "AR(0)" and "lag 0" finds no lag-0 claim. The claim lives only in the two docstrings.

### Positions
- **G** (`04-…:171` §3.3, B-17 at `:35`; `01-REPO-HEALTH…:87`; roadmap `09-…:32`):
  - "`range(1, max_lag+1)` gives **0% AR(0) recovery** (contradicting docstring `p = 0, 1, ...`)". G's CSV gives AIC/BIC AR(0) recovery 0.0 against 0.91 for PACF (`probes/gates_cv_summary.csv:26-28`; n = 300, max_lag = 8, 100 reps).
  - Remedy: add lag 0 in code (v2.3.1).
- **C** (`04_methodology_statistical_core.md:573-603`, STAT-18; `:803`, `:836`): the docstrings promise p = 0..max but the code starts at 1. Remedy: fix both docstrings, plus the constant-series guards.
- **X** (`02-code-and-release-quality.md:28`, ENG-01): only the `old_names`/#52 failure path; no position on lag 0.

### Method
`e14_lag_zero.py`:
- Gaussian AR(0), AR(1) (0.5), AR(2) (0.5, 0.3) and AR(3) sparse (0.5, 0, 0.3); n ∈ {100, 300}; 2,000 reps per cell; horizons {1, 3}; methods aic and bic.
- The prototype adds `AutoReg(y, lags=0, hold_back=max_lag)`'s AIC/BIC to the library's `criterion_values` and takes the argmin over {0..max_lag}. Its gap is `max(h, lag)`.
- The script asserts that the library's `suggest_cv_gap` equals `max(h, library lag)` on every replicate.
- **Parity block:** lag 0 is fitted on the same sample (nobs 276 for lags 0–3 at n = 300, max_lag 24). statsmodels' IC differences IC(p) − IC(0) match a hand computation to 1.14e-13.

### Result (`e14_lag_zero.out`)
- **AR(0), lag recovery (current → prototype):**
  - BIC: 0.000 → 0.954 (n = 100) and 0.000 → 0.977 (n = 300).
  - AIC: 0.000 → 0.698 and 0.000 → 0.719.
- **AR(0), share of `suggest_cv_gap` outputs that change** (± SE). The largest reduction is in brackets.

| | h = 1, aic | h = 1, bic (default) | h = 3, aic | h = 3, bic |
|---|---|---|---|---|
| n = 100 | 0.1025 ± 0.0068 (18) | 0.0435 ± 0.0046 (4) | 0.0270 ± 0.0036 (16) | 0.0005 ± 0.0005 (2) |
| n = 300 | 0.1140 ± 0.0071 (22) | 0.0175 ± 0.0029 (3) | 0.0410 ± 0.0044 (20) | 0.0005 ± 0.0005 (1) |

  The mean gap at h = 1 falls from 2.032 to 1.770 (aic, n = 100) and from 1.063 to 1.010 (bic, n = 100).
- **AR(1)–AR(3):**
  - The gap changes in 0.0000–0.0005 of replicates; the largest reduction is 2.
  - The reported lag changes in 0.000–0.013 of replicates. The cost of the change: AR(1) BIC recovery at n = 100 drops from 0.952 to 0.940, because lag 0 wins 1.3% of the time.
- **Side note** (G01:87 / G04:171, "`np.ones(100)` … `optimal_lag=4` (`suggest_cv_gap=3`)"):
  - `select_lag_bic(max_lag=5)` → 4; default max_lag 20 → 3; `suggest_cv_gap(h=1)` → 3.
  - The pair is possible because `suggest_cv_gap` uses the default `max_lag`, not 5. The cross-audit pass's working inventory of G's claims (a scratch file, not kept) called the pair impossible; that remark was wrong (16 §10).

### Verdict
- **The docstrings are false** (`:190`, `:282`), and the code comment's reason does not hold for statsmodels 0.15: with `hold_back` the AR(0) IC is computed on the same sample, and its differences match the hand computation.
- **Adding lag 0 changes more than the reported lag.** Whenever the current code is forced to pick a lag above the horizon on white noise, `suggest_cv_gap` changes:
  - with the default `method="bic"`, in 1.8–4.4% of white-noise series at h = 1 and in 0.05% at h = 3;
  - with `method="aic"`, in 10–11% at h = 1 and 3–4% at h = 3, with gaps up to 16–22 rows too large.
- On AR(1)–AR(3) data, `suggest_cv_gap` is unchanged in at least 99.95% of replicates.
- **Both remedies are defensible.**
  - C's docstring fix is necessary in any case.
  - G's code change additionally removes over-sized gaps on white-noise-like series (rarely under BIC, often under AIC), at the cost of occasionally choosing lag 0 for weak AR(1) at small n (1.3% here).
  - If the code is changed, `select_lag_*` results change for AR(0) inputs (a behaviour change), while `suggest_cv_gap` changes only in the minority of cases above.

### Still open
- **Tests (read, not run against the prototype).** `tests/test_lag_selection.py:145,154,200` assert `optimal_lag >= 1` for AIC/BIC; lines 68 and 78 do the same for PACF.
  - All of these use AR(1) or AR(2) data with coefficients ≥ 0.5, where lag 0 practically never wins (it is picked in 0.000 of our AR(1)/AR(2) replicates at n = 300 and in at most 0.013 at n = 100).
  - The white-noise BIC test (`:213-222`) asserts `<= 2`, which lag 0 satisfies. Its comment reads "(We start from lag 1, not 0)" (`:221`).
  - No test was found that requires lag ≥ 1 on white noise. The test suite was not run with the prototype.
- The LOW environment's statsmodels 0.13.1 does not import with its pandas 2.0.3 (`ImportError: cannot import name 'Int64Index'`, seen while checking `AutoReg(lags=0)` there), so lag 0 was not checked on the lowest declared versions.
