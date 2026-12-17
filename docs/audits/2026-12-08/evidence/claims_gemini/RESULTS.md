# E9a: re-running the Gemini-only defect claims (G1–G18)

The repo is temporalcv at `55b87d9`. I ran each script from this folder with
`cd evidence/claims_gemini && $PY -I -B <script>.py > <script>.out 2>&1`,
where `$PY` is the dev313 venv (Python 3.13.17, numpy 2.5.5, statsmodels 0.15.0, pandas 2.3.3, ruptures 1.1.10, statsforecast 2.1.1).

- **Why `-B`:** it stops Python from writing `__pycache__` into the repo. Git status after all runs shows only the pre-existing untracked `docs/audits/2026-12-08/`.
- **The exception, G12:** it runs in a staging venv, `venv_dsf`. Details are in that section.
- **The coordinator's `sed` window:** every script whose run overlapped 14:00–14:06 was re-run afterwards. Every `.out` quoted here ends with its script's last line.

**Citation key**
- G = `<gemini-audit>/`. `G04:36` means `04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md` line 36; G01, G02, G03 and G08 are the other numbered files.
- C and X are in `<repo>/docs/audits/2026-12-08/`. C files have underscore names (`05_methodology…`); X files have hyphenated names (`04-tests-and-benchmarks.md`).
- Repo code is cited as `src/temporalcv/…:line`.

## Summary

| ID | Claim (Gemini) | Verdict | Script |
|---|---|---|---|
| G1 | PELT `penalty="bic"` uses an unscaled `log(n)`; 38 false changepoints at scale 100 | **reproduced** (38.30 ± 0.06 false changepoints at scale 100; 0 detections of a 3σ shift at scale 0.01) | `g01_g02_changepoint.py` |
| G2 | Regime thresholds invert for negative means (Gemini wrote 0.85/1.15) | **reproduced** (the inversion). The multipliers are 0.5/1.5, so Gemini's numbers are wrong | `g01_g02_changepoint.py` |
| G3 | `compute_hit_rate` counts a zero prediction as a hit; documented as "conservative" | **reproduced**. It is documented, as "(conservative)", but the effect inflates the rate, so the label is wrong | `g03_g04_financial.py` |
| G4 | `max_drawdown` misses a loss in period 0 | **reproduced** | `g03_g04_financial.py` |
| G5 | `ResidualBootstrap` halves the AR slope (0.762→0.378); applies to exogenous X only | **partly reproduced**: the slope attenuation holds (mean ratio 0.611). The "exogenous X only" scope does not hold: i.i.d. exogenous X attenuates more (0.325) | `g05_residual_bootstrap.py` |
| G6 | `BootstrapUncertainty` covers 92.3% for a 95% target | **reproduced** (92.45% ± 0.08%) | `g06_bootstrap_uncertainty.py` |
| G7 | `NestedCVResult.to_dict` crashes `json.dumps` on np.int64 `best_idx` | **reproduced** | `g07_nested_cv_json.py` |
| G8 | NaN gives PASS in `gate_theoretical_bounds` and 3 siblings; inf passes `gate_residual_diagnostics` | **reproduced**, and the problem is wider than claimed: `gate_temporal_boundary` also PASSes on NaN | `g08_g09_gates_nonfinite.py` |
| G9 | `check_against_ar1_bounds` WARNs on an exact oracle | **reproduced** (WARN in 97.0% ± 0.4% of oracle runs) | `g08_g09_gates_nonfinite.py` |
| G10 | Bagging spawns child seeds but never uses them | **partly reproduced**: the dead code is confirmed. It changes results only for a stochastic base model with `random_state=None` | `g10_bagging_seeds.py` |
| G11 | `fred.py:158` returns a transposed array | **reproduced** (mocked fredapi). Two series raise `ValueError`; with more series than observations the split silently runs along the series axis | `g11_fred_mock.py` |
| G12 | `monash.py:128` passes a lowercase M3 group, unlike M4 | **reproduced** against datasetsforecast 1.1.0: every `load_m3` subset raises `Unknown group` | `g12_monash_case.py` |
| G13 | Doctests fail when statsforecast is absent (5 failures) | **reproduced** (5 failed / 195 passed / 1 skipped). CI installs `[compare]` first and gets 200 passed / 1 skipped | `g13_doctests.py` |
| G14 | Bellman: late coverage 0.50 after a 3× break; 0/40 paths recover | **reproduced** (0.518 ± 0.004; 0/200) | `g14_bellman.py` |
| G15 | `demo.ipynb` cell 16 off by one | **reproduced** (that gate HALTs: "Gap 11 < required 12"). It follows the gate's own docstring rule, and per C CVG-24 it is not a leak | `g15_demo_cell16.py` |
| G16 | Every code block in `api/lag_selection.md` and `api/stationarity.md` raises ImportError | **partly reproduced**: 5 of 6 blocks raise ImportError. The 6th is a dataclass listing that raises NameError | `g16_g17_docs.py` |
| G17 | README Mermaid routes PASS to deployment | **reproduced** | `g16_g17_docs.py` |
| G18 | `import temporalcv` eagerly loads statsmodels and pandas (`__init__.py:189,282`) | **partly reproduced**: statsmodels, pandas, patsy and dateutil load, but tzdata does not. The first loader is `bagging/strategies/residual_bootstrap.py:35`, not lines 189/282 | `g18_import_footprint.py` |

---

## G1: unscaled PELT penalty

**Question.** `detect_changepoints_pelt(penalty="bic")` uses `pen_value = float(np.log(n))` (`src/temporalcv/changepoint.py:315`) with ruptures' L2 cost, which scales with σ². Does the count of changepoints depend on the units of the series?

**Positions.**
- **G:** at scale 0.01 a 3σ shift gets 0 changepoints; at scale 100, white noise with n=200 gets 38 false ones (G04:36 B-18, G04:176, G02:94, G03:61).
- **C:** did not exercise PELT (C `05_methodology_cv_gates_metrics.md:800`).
- **X:** no position.

**Method.** `g01_g02_changepoint.py`, seed 20261208, 200 replications per cell.
- **Series:** white noise N(0,1) and a mean shift 0→3 at t=100, both with n=200, multiplied by scale ∈ {0.01, 1, 10, 100}.
- **min_size:** 2 (the default) and 5 (Gemini's value).
- **Contrast:** a scale-equivariant penalty σ̂²·log n, passed through the public float `penalty=` argument, with σ̂ = MAD(diff)/0.6745/√2.

**Result** (mean number of changepoints ± MC SE, 200 reps; min_size=2 and min_size=5 give identical numbers):

| scale | WN, bic | shift, bic | WN, scaled penalty | shift, scaled penalty |
|---|---|---|---|---|
| 0.01 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.57 ± 0.07 | 1.74 ± 0.07 |
| 1 | 0.59 ± 0.07 | 1.66 ± 0.07 | 0.57 ± 0.07 | 1.74 ± 0.07 |
| 10 | 31.92 ± 0.17 | 32.02 ± 0.17 | 0.57 ± 0.07 | 1.74 ± 0.07 |
| 100 | 38.30 ± 0.06 | 38.27 ± 0.06 | 0.57 ± 0.07 | 1.74 ± 0.07 |

- **Single path** (seed 1, min_size=5, white noise): 0 / 0 / 29 / 37 changepoints at the four scales.
- **The ceiling is 39.** ruptures' `Pelt` defaults to `jump=5`, so breaks can fall only on multiples of 5. That is why min_size 2 and 5 give the same counts, and why 38 is near the maximum possible.

**Verdict: reproduced.** The `bic` penalty is not scale-invariant: at scale 0.01 it never detects a 3σ shift, and at scale 100 it saturates near the 39-break ceiling. A σ̂²-scaled penalty gives identical counts at every scale.

**Still open.** The scaled penalty above is my own robust σ̂ choice, not a recommendation checked against Killick et al.

## G2: threshold inversion in `classify_regimes_from_changepoints`

**Question.** With fewer than three segments and no `thresholds`, the function uses `low = mean·0.5` and `high = mean·1.5` (`src/temporalcv/changepoint.py:501-503`). When the mean of the segment values is negative, low > high. What labels does that produce?

**Positions.**
- **G:** the thresholds invert when `overall_val < 0` (G02:94, G01:98). G02:184 (Hunt 2) gives the multipliers as "0.85/1.15".
- **C and X:** no position found.

**Method.** `g01_g02_changepoint.py`, `run_g2`, on deterministic level series with supplied `Changepoint` objects.

**Result** (method `level`):

| Segments | low / high | Inverted | Labels |
|---|---|---|---|
| one segment at +10 | 5.0 / 15.0 | no | MEDIUM |
| one segment at −10 | −5.0 / −15.0 | yes | LOW |
| (+8, +12) | 5.0 / 15.0 | no | MEDIUM, MEDIUM |
| (−8, −12) | −5.0 / −15.0 | yes | LOW, LOW |
| (+4, +16) | 5.0 / 15.0 | no | LOW, HIGH |
| (−4, −16) | −5.0 / −15.0 | yes | HIGH, LOW |

With method `trend`, a single segment with slope +1 is labelled MEDIUM and one with slope −1 is labelled LOW. The printed source lines 502-503 are `overall_val * 0.5` and `overall_val * 1.5`.

**Verdict: reproduced** (the inversion). With a negative mean the MEDIUM band cannot be reached, and a series and its mirror image get different labels. Gemini's "0.85/1.15" multipliers are wrong; the code uses 0.5/1.5.

**Still open.** None. The `volatility` method cannot invert, because a standard deviation is ≥ 0.

## G3: `compute_hit_rate` counts zeros as hits

**Question.** `hits = (pred_sign == actual_sign) | (pred_sign == 0) | (actual_sign == 0)` (`src/temporalcv/metrics/financial.py:441`). Is this documented, and is it "conservative"?

**Positions.**
- **G:** a constant-zero predictor gets a 100% hit rate (G04:37 B-19, G04:175).
- **C:** reports a different defect on the same function: NaN predictions give a hit rate of 0.5 (C `03_code_quality_and_api.md:176-192`, CODE-05).
- **X:** no position.

**Method.** `g03_g04_financial.py`, `run_g3`. Actual changes are N(0,1) with n=1000, seed 20261208.

**Result.**

| Predictor | `compute_hit_rate` | Strict sign match |
|---|---|---|
| all zeros | 1.000 | 0.000 |
| coin-flip signs | 0.468 | 0.468 |
| coin-flip, 30% of entries set to 0 | 0.632 | 0.325 |

- `compute_hit_rate([0,0,0], [1,-1,2])` returns 1.0.
- The docstring (`financial.py:405-407`) shows the formula `mean( sign(pred) == sign(actual) )`, then says "where sign(0) = 0 is treated as matching any sign (conservative)".
- `docs/api/metrics.md:927` states only "fraction where sign(pred) == sign(actual)", without the zero rule.

**Verdict: reproduced.** The rule is documented in the docstring, but "conservative" mislabels it: every zero, in a prediction or in an actual, raises the hit rate. A predictor that abstains everywhere scores 100%.

**Still open.** None.

## G4: `compute_max_drawdown` drops a period-0 loss

**Question.** With `returns=`, the curve is `np.cumprod(1 + returns)` (`src/temporalcv/metrics/financial.py:210`), so the initial wealth of 1.0 is never on the curve. Is a first-period loss missed?

**Positions.**
- **G:** returns `[-0.20, 0, 0]` give 0.0% where the answer is 20% (G04:38 B-20, G04:175).
- **C:** did not check max drawdown (C `05_methodology_cv_gates_metrics.md:798`).
- **X:** no position.

**Method.** `g03_g04_financial.py`, `run_g4`. The reference computes the drawdown of the wealth path `[1, cumprod(1+r)]`.

**Result.**

| Returns | Library | Reference |
|---|---|---|
| [−0.20, 0, 0] | 0.0000 | 0.2000 |
| [0, −0.20, 0] | 0.2000 | 0.2000 |
| [−0.50, +0.10] | 0.0000 | 0.5000 |
| [−0.10, −0.10] | 0.1000 | 0.1900 |

Passing `cumulative_returns=[1.0, 0.8, 0.8]` gives 0.2000, because the user supplies the starting 1.0.

**Verdict: reproduced.** Any loss in the first period is left out of the drawdown.

**Still open.** None.

## G5: `ResidualBootstrap` slope attenuation, and the "exogenous X only" scope

**Question.** `ResidualBootstrap` runs STL on y alone, block-resamples the STL residual and returns X unchanged (`src/temporalcv/bagging/strategies/residual_bootstrap.py:228-237`). Does the X→y slope in the bootstrap samples collapse? Is "exogenous X" the condition under which the method is safe?

**Positions.**
- **G:** with X = y_{t−1}, AR(1) φ=0.8, the slope falls from 0.762 to 0.378 on one path (CSV row `bagging_spot_check`). Gemini says to "document explicitly that it applies to exogenous X only" (G04:177, G04:38, G03:40).
- **C:** notes that X is kept fixed while y is resampled, "not assessed further" (C `04_methodology_statistical_core.md:850`).
- **X:** no position.

**Method.** `g05_residual_bootstrap.py`, seed 20261208.
- **Design:** n=200, 100 paths × 50 bootstrap samples, `ResidualBootstrap(seasonal_period=12, block_length=6)` as in Gemini's probe.
- **Measure:** the OLS slope with intercept. `MovingBlockBootstrap`, which resamples (X, y) rows together, is the reference.
- **Case A:** X = y_{t−1} from an AR(1) with φ=0.8.
- **Case B:** exogenous i.i.d. x, with y = 0.8x + ε.
- **Case C:** exogenous smooth x = sin(2πt/12) + t/100, with y = 0.8x + ε.

**Result.**

| Case | Original slope | ResidualBootstrap (ratio) | Per-path ratio, 10th–90th pct | MovingBlockBootstrap (ratio) |
|---|---|---|---|---|
| A: lagged y | 0.790 ± 0.004 | 0.484 ± 0.008 (0.611) | 0.497–0.728 | 0.782 ± 0.004 (0.989) |
| B: i.i.d. exogenous | 0.791 ± 0.007 | 0.257 ± 0.006 (0.325) | 0.228–0.412 | 0.792 ± 0.007 (1.001) |
| C: smooth exogenous | 0.796 ± 0.008 | 0.798 ± 0.010 (1.003) | 0.932–1.082 | 0.798 ± 0.008 (1.003) |

**Verdict: partly reproduced.**
- **The attenuation holds with lagged y:** the slope falls by 39% on average. Gemini's single path (ratio 0.496) sits in the lower tail of my per-path distribution.
- **The proposed scope does not hold:** exogenous X with high-frequency variation is attenuated more (ratio 0.325). The method preserves the X→y relation only when STL assigns X's effect to trend + seasonal (case C). The correct caveat is "valid only when y depends on X through smooth/seasonal components", not "exogenous X".

**Still open.** I measured the effect on each bootstrap sample's slope, as Gemini did, not on the bagged forecast's error.

## G6: `BootstrapUncertainty` under-covers

**Question.** For α=0.05, `n_cal=100` and the default `n_bootstrap=100`, is coverage about 92.3%? How much of the shortfall is due to B=100?

**Positions.**
- **G:** 92.34% ± 0.16% coverage, with a 9.68% width CV across identical points (G04:38, G04:86; `conformal_summary.csv` row `bootstrap_uncertainty_iid`).
- **C:** STAT-25 says the per-point widths are noisy and there is no finite-sample correction; "read, not simulated" (C `04_methodology_statistical_core.md:743-758`).
- **X:** no position.

**Method.** `g06_bootstrap_uncertainty.py`, seed 20261208.
- **Data:** i.i.d. N(0,1) calibration and test errors, 100 of each per replication.
- **Arms:** B=100 (2,000 reps); B=1,000 (500 reps, for runtime); the B→∞ limit, which is the inverted-CDF 2.5%/97.5% quantiles of the same residuals (2,000 reps); and `SplitConformalPredictor` on the same draws.

**Result** (mean coverage ± MC SE):

| Arm | Coverage | Reps |
|---|---|---|
| B=100 | 0.9245 ± 0.0008 | 2,000 |
| B=1,000 | 0.9393 ± 0.0015 | 500 |
| B→∞ limit | 0.9414 ± 0.0007 | 2,000 |
| split conformal | 0.9608 ± 0.0006 | 2,000 |

At B=100, the width CV across 100 identical test points is 0.0952.

**Verdict: reproduced.** Coverage is 92.45% against Gemini's 92.34%. About 1.7 of the 2.55-point shortfall comes from estimating each point's percentiles from only 100 draws. The remaining ~0.9 points come from using plain empirical quantiles with no (n+1) correction.

**Still open.** None for i.i.d. data. Dependent residuals were not tested.

## G7: `NestedCVResult.to_dict()` and np.int64

**Question.** `best_idx = np.argmax(...)` (`src/temporalcv/cv.py:2341`) is stored as `"best_idx": best_idx` (`:2346`). `to_dict()` (`:594`) returns `inner_cv_results` unconverted. Does `json.dumps` fail on a real fit?

**Positions.**
- **G:** `TypeError: Object of type int64 is not JSON serializable` (G02:77, C-04).
- **C:** lists the fix in the roadmap (C `14_roadmap.md:74`).
- **X:** no position.

**Method.** `g07_nested_cv_json.py`. It fits the class docstring's example for real (Ridge, `alpha` ∈ {0.1, 1.0}, 200 rows, seed 0), then walks the dict to find the values the json encoder rejects.

**Result.** `json.dumps` raised `TypeError: Object of type int64 is not JSON serializable`. The offending values are `$.inner_cv_results[0..2].best_idx`, of type `numpy.int64`; nothing else is rejected.

**Verdict: reproduced.**

**Still open.** None.

## G8: non-finite inputs to the gates

**Question.** Do NaN or ±inf inputs turn a gate's result into PASS? This was tested for every public `gate_*` function (6 of them; `gates.py:302, 718, 897, 988, 1143, 1358`) and the two named non-gate siblings.

**Positions.**
- **G:** `gate_theoretical_bounds(0.0, y_with_nan)` PASSes (`gates.py:1488`). So do `gate_suspicious_improvement`, `guardrails.check_suspicious_improvement` and `validators.check_against_ar1_bounds`. `gate_residual_diagnostics` checks `isnan` only (`gates.py:1222`), so inf passes (G02:105-107, C-06; G02:18).
- **C:** no gate-level NaN finding. CODE-05 covers missing input validation in the metrics (C `03_code_quality_and_api.md:176`). The synthesis places the fix in 2.3.1 (C `16_cross_audit_synthesis.md:233`).
- **X:** no position.

**Method.** `g08_g09_gates_nonfinite.py`, seed 20261208, run single-threaded.
- For each function, a finite baseline call chosen to HALT where possible is made first.
- Each numeric input is then replaced in turn by NaN, +inf or −inf. For array inputs, one element (index 10) is replaced.

**Result** (baseline → NaN | +inf | −inf):

| Function | Input | Baseline | NaN | +inf | −inf |
|---|---|---|---|---|---|
| `gate_theoretical_bounds` | `model_mae` | HALT | **PASS** | PASS | HALT |
| | `y_train` | HALT | **PASS** | **PASS** | **PASS** |
| `gate_suspicious_improvement` | `model_metric` | HALT | **PASS** | PASS | HALT |
| | `baseline_metric` | HALT | **PASS** | HALT | SKIP |
| `gate_residual_diagnostics` (residual mean 0.5) | `residuals` | HALT | ValueError | **PASS** | **PASS** |
| `gate_temporal_boundary` (100, 101, h=1) | `train_end_idx` | HALT | **PASS** | HALT | **PASS** |
| | `test_start_idx` | HALT | **PASS** | **PASS** | HALT |
| | `horizon` | HALT | **PASS** | HALT | **PASS** |
| `gate_signal_verification` (Ridge, 99 shuffles) | `X` | HALT | ValueError | ValueError | ValueError |
| | `y` | HALT | ValueError | ValueError | ValueError |
| `gate_signal_verification` (HistGradientBoosting) | `X` | HALT | ValueError | HALT | HALT |
| | `y` | HALT | ValueError | ValueError | ValueError |
| `gate_synthetic_ar1` (Ridge) | `phi` | PASS | ValueError | ValueError | ValueError |
| | `sigma` | PASS | ValueError | ValueError | ValueError |
| | `tolerance` | PASS | PASS | PASS | PASS |
| `guardrails.check_suspicious_improvement` | `model_metric` | passed=False | **passed=True** | passed=True | passed=False |
| | `baseline_metric` | passed=False | **passed=True** | passed=True | passed=True |
| `validators.check_against_ar1_bounds` | `model_mse` | HALT | **PASS** | PASS | HALT |
| | `phi` | HALT | **PASS** | SKIP | SKIP |
| | `sigma_sq` | HALT | **PASS** | HALT | SKIP |

**Verdict: reproduced, and wider than stated.**
- **Named by Gemini:** all four named functions turn HALT into PASS on a NaN, and `gate_residual_diagnostics` turns HALT into PASS on ±inf.
- **Not named by Gemini:** `gate_temporal_boundary` PASSes whenever any of its three indices is NaN. Of the 6 public gates, 3 fail open on NaN: `theoretical_bounds`, `suspicious_improvement` and `temporal_boundary`.
- **Fail closed on NaN:** `gate_signal_verification`, through its own NaN check. Its handling of inf depends on the model; I found no fail-open there.
- **Rejected inputs:** `gate_synthetic_ar1` rejects non-finite `phi`/`sigma`. It silently accepts a NaN `tolerance`, but its baseline cannot be made to HALT from outside, so no flip could be shown.

**Still open.** I did not determine whether the +inf→PASS cases with `model_mae`/`model_metric` (an infinitely bad model) should count as defects; that is a policy choice.

## G9: `check_against_ar1_bounds` WARNs on the oracle

**Question.** `ratio < 1.2` → WARN (`src/temporalcv/validators/theoretical.py:328`). Does a model that exactly attains the AR(1) bound get WARN?

**Positions.**
- **G:** it WARNs on an exact zero-leakage oracle (G02:107, G02:178, G03:58, G03:114).
- **C and X:** no position.

**Method.** `g08_g09_gates_nonfinite.py`, `run_g9`.
- **(a) Exact oracle:** `model_mse` set equal to the bound.
- **(b) Monte Carlo:** AR(1) with φ=0.9, σ=1; the oracle forecast is 0.9·y_{t−1} on 200 test points; 2,000 reps, seed 20261217. The bound comes from the true (φ, σ²) and, separately, from (φ, σ²) estimated on 500 training points.

**Result.**

| Setting | PASS | WARN | HALT |
|---|---|---|---|
| (a) exact oracle, φ ∈ {0, 0.5, 0.9} (ratio 1.000) | — | always | — |
| (b) bound from true parameters | 0.029 ± 0.004 | 0.970 ± 0.004 | 0.001 |
| (b) bound from estimated parameters | 0.058 ± 0.005 | 0.943 ± 0.005 | 0.000 |

**Verdict: reproduced.** The WARN band [1/1.5, 1.2) contains the optimal forecaster about 95–97% of the time, so WARN is the expected status for a correct, leak-free optimal model.

**Still open.** None.

## G10: unused child seeds in `TimeSeriesBagger`

**Question.** `fit` spawns `n_estimators + 1` seeds (`src/temporalcv/bagging/base.py:263-264`). It uses `child_seeds[0]` for the bootstrap indices (`:267`) and never references the rest. The docstring says `random_state` is "For reproducibility. None for non-deterministic behavior." Does the unused seed change results?

**Positions.**
- **G:** the spawned seeds are never passed, "making `RandomForestRegressor`/`MLPRegressor` non-deterministic even when `random_state` is set" (G02:125, G03:40).
- **C and X:** no position.

**Method.** `g10_bagging_seeds.py`.
- **Data:** X ~ N(0,1) (200×3), seed 20261208.
- **Procedure:** two independent fits with `TimeSeriesBagger(..., MovingBlockBootstrap(10), n_estimators=10, random_state=42)`.
- **Base models:** Ridge, `RandomForestRegressor(random_state=None)` and `RandomForestRegressor(random_state=0)`.

**Result.**

| Base model | Identical predictions | Per-estimator `random_state` |
|---|---|---|
| Ridge | yes | — |
| RF(random_state=None) | no: max abs diff 3.388e-02 (the size varies from run to run, since the outcome is random by construction) | `None` |
| RF(random_state=0) | yes | all 10 estimators share `0` |

**Verdict: partly reproduced.**
- **The code is dead:** `child_seeds[1:]` is never referenced (read at `base.py:262-275`).
- **The effect depends on the base model:** with a deterministic base model it changes nothing. With a stochastic base model whose own `random_state` is None, the bagger's `random_state=42` does not make results reproducible, against its docstring.
- **Gemini's wording needs qualifying:** "non-deterministic even when random_state is set" holds for the bagger's `random_state`, not for the base model's. A seeded base model is reproducible, but every estimator then shares one seed.

**Still open.** None.

## G11: FRED multi-series loader transposes the array

**Question.** `np.column_stack(all_data)` (`src/temporalcv/benchmarks/fred.py:158`) gives (n_obs, n_series). `TimeSeriesDataset` documents and slices (n_series, n_obs) (`benchmarks/base.py:211-212, 250, 288`).

**Positions.**
- **G:** the transpose corrupts the train/test split axis (G02:127, G01:59, G01:98).
- **X:** BENCH-04 found the same with two injected 20-day series: `ValueError: train_end_idx (16) leaves only -14` (X `04-tests-and-benchmarks.md:71-75`). So this claim is not Gemini-only.
- **C:** no position.

**Method.** `g11_fred_mock.py`, with a fake `fredapi` in `sys.modules` returning seeded daily pandas Series. There is no network access and no API key.

**Result.**

| Case | `values.shape` | Train / test shape | Other |
|---|---|---|---|
| 1 series, weekly | (301,) | (240,) / (61,) | correct |
| 2 series, weekly | — | — | raises `ValueError: train_end_idx (240) leaves only -238 test observations…` |
| 60 series, monthly | (40, 60) | (40, 32) / (40, 28) | `ds.n_obs=60`, `total_observations=40` |

**Verdict: reproduced.** Usually the loader fails loudly. When there are more series than about n_obs·0.8 + h, the split silently runs along the series axis instead.

**Still open.** I did not test unequal date coverage across series (X raises this point too).

## G12: lowercase M3 group name

**Question.** `load_m3` calls `M3.load(..., group=subset)` with the lowercase literal (`src/temporalcv/benchmarks/monash.py:128`). `load_m4` passes `subset.title()` (`:216`). Does the upstream loader accept the lowercase name?

**Positions.**
- **G:** the casing mismatch (G02:127, G01:98).
- **C:** reviews `monash.py:128,216` for security only, and notes that no upstream loader is installed in any audit venv (C `03_code_quality_and_api.md:548-560`).
- **X:** no position.

**Method.** `g12_monash_case.py`, run with
`cd evidence/claims_gemini && venv_dsf/bin/python -I -B g12_monash_case.py > g12_monash_case.out 2>&1`.
- **The venv:** `venv_dsf` is a staging venv (Python 3.13.17). It holds datasetsforecast **1.1.0**, installed `--offline --no-deps` from the local uv cache, plus cached deps (pandas 3.1.2, numpy 2.5.5, utilsforecast 0.2.17, statsmodels 0.15.0).
- **temporalcv:** imported from the repo's `src/` on sys.path; it is not installed.
- **aiohttp stub:** aiohttp for cp313 is not in the offline cache, so an empty stub replaces it. It is imported by `datasetsforecast.utils` but never called on these paths.
- **No network, no real cache:** `socket.connect` and the upstream download functions raise, and `XDG_CACHE_HOME` points at staging.
- **Group names** were read from upstream code: `m3.py:54` builds `M3Info` from classes named `Yearly`, `Quarterly`, `Monthly` and `Other`, and `utils.py:428-432` does a case-sensitive `if group not in self.groups`.

**Result.**

| Call | Group passed upstream | Outcome |
|---|---|---|
| `load_m3('monthly')` | `'monthly'` | raises `Exception: Unknown group monthly` before any download |
| `load_m3('yearly')` | `'yearly'` | raises `Unknown group yearly` |
| `load_m4('monthly')` | `'Monthly'` | group accepted; reached the (blocked) download |
| `M3Info.get_group('Monthly')` | — | `Monthly` |

Upstream M3 accepts `('Yearly', 'Quarterly', 'Monthly', 'Other')`.

**Verdict: reproduced** for datasetsforecast 1.1.0. Every value of `load_m3`'s `subset` Literal is lowercase, so `load_m3` cannot load any M3 subset.

**Still open.**
- The extra allows `datasetsforecast>=0.0.8` (`pyproject.toml`, `monash = [...]`). Only 1.1.0 was available offline, so I could not check whether an older release accepted lowercase.
- `load_m3` has no test (no `load_m3`/`M3.load` in `tests/`).

## G13: doctests without statsforecast

**Question.** Do the package doctests fail when statsforecast is absent?

**Positions.**
- **G:** `pytest --doctest-modules src/temporalcv -o addopts=""` without `[compare]` gives 195 passed / 5 failed / 1 skipped. All 5 failures are StatsforecastAdapter examples (G01:38, G03:63).
- **C:** 200 passed / 1 skipped, with statsforecast installed (C `01_baseline_evidence.md:12,50`).
- **X:** no position.

**Method.** `g13_doctests.py` runs the CI command (`.github/workflows/ci.yml:59-71`: `pip install -e ".[compare]"`, then `pytest --doctest-modules src/temporalcv/ --override-ini="addopts=" -q`, with `MPLBACKEND=Agg`) twice in `$PY`, which has statsforecast 2.1.1:
1. as CI runs it;
2. with `sys.modules["statsforecast"] = None` set before pytest starts, so every import of it raises ImportError.

Both runs used `-p no:cacheprovider` and `-B`.

**Result.**

| Run | Exit code | Summary |
|---|---|---|
| (1) as CI | 0 | 200 passed, 1 skipped |
| (2) statsforecast blocked | 1 | 5 failed, 195 passed, 1 skipped |

The five failures in run (2):
- `compare/adapters/__init__.py::temporalcv.compare.adapters`
- `compare/adapters/multi_series.py::…MultiSeriesAdapter`
- `compare/adapters/statsforecast_adapter.py::…statsforecast_adapter`
- `compare/adapters/statsforecast_adapter.py::…StatsforecastAdapter`
- `compare/runner.py::temporalcv.compare.runner`

**Verdict: reproduced**, with exactly Gemini's counts. CI is not affected, because it installs `[compare]` before the doctest step. The failures hit a developer who runs the doctests without that extra.

**Still open.** I simulated absence with a sys.modules block, not a venv without the package.

## G14: Bellman conformal after a 3× variance break

**Question.** After the error s.d. triples, does `BellmanConformalPredictor` stay near 50% late coverage and never widen to the post-break oracle?

**Positions.**
- **G:** at scale 1, late-100 coverage is 0.505 ± 0.009 and 0/40 paths recover (q_t ≥ 0.9 × the post-break oracle within 250 steps). Late width / oracle is 0.36× (G04:19 B-01, G04:44-51).
- **C:** under a break at scale 1, coverage 0.792 with first-200-after-break 0.559, in a different design (C `04_methodology_statistical_core.md:423`, STAT-12/13).
- **X:** gives the Bellman history-update reasoning (X `03-statistical-validity.md:75-79`, STAT-04).

**Method.** `g14_bellman.py`, seed 20261209, a different seed from Gemini's, so this is a replication.
- **Design:** 200 paths; Gemini's design otherwise (α=0.05, 100 calibration points, 150 pre + 250 post steps, constructor defaults).
- **Per step:** `predict_interval`, then `update`.
- **Control:** a stationary run with no break.

**Result.**

| Scenario | Pre-break coverage | Late-100 coverage | Late half-width / oracle | Paths recovering |
|---|---|---|---|---|
| 3× break | 0.941 ± 0.002 | 0.518 ± 0.004 | 0.356 | 0/200 |
| stationary control | 0.937 ± 0.002 | 0.941 ± 0.002 | 0.973 | 183/200 (not meaningful without a break: it only counts q_t ≥ 0.9 × the unchanged oracle) |

For reference, an interval frozen at the pre-break 95% level would cover P(|Z| < 1.96/3) = 0.486.

**Verdict: reproduced.** After the break the predictor covers barely more than a frozen interval, and no path widens to 90% of the oracle within 250 steps.

**Still open.** None.

## G15: `demo.ipynb` cell 16

**Question.** Cell 16 (the code cell at `notebooks/demo.ipynb:466`) calls `gate_temporal_boundary(train_end_idx=350, test_start_idx=362, horizon=12, extra_gap=0)` on the "clean features" demo. Does that call HALT?

**Positions.**
- **G:** actual_gap = 11 < 12, so it HALTs; it needs 363 (G08:29, G08:73).
- **C:** CVG-24 says the gap convention (h excluded rows) is "conservative by one": h−1 rows suffice to avoid leakage (C `05_methodology_cv_gates_metrics.md:649-661`). C also flags the notebook's wording (C `08_docs_accuracy.md:163`).
- **X:** gate examples elsewhere omit indices or pass `gap` (X `05-documentation-and-examples.md:77`).

**Method.** `g15_demo_cell16.py` executes code cells 0–16 in order (Agg backend; the notebook is stored unexecuted). It then prints each gate in cell 16's report. It also checks the call with 363, what `WalkForwardCV(horizon=12)` produces, and the gate's docstring rule.

**Result.**
- **The report** has `status = HALT`, from two gates:
  - `signal_verification` HALTs: "p=0.0099 < α=0.05 (model has signal)".
  - `temporal_boundary` HALTs: "Gap 11 < required 12 for h=12".
- **With `test_start_idx=363`** the gate PASSes ("Gap 12 >= required 12").
- **`WalkForwardCV(horizon=12)`** produces gap = 12 (for example train_end 446 → test_start 459), and the gate PASSes those splits.
- **The rules disagree:** the docstring says `test_start_idx >= train_end_idx + horizon + extra_gap` (`gates.py:1020`), which 362 satisfies. The code requires `test_start_idx - train_end_idx - 1 >= horizon + extra_gap` (`gates.py:1027`).

**Verdict: reproduced.** The cell's temporal-boundary gate HALTs; 363 is needed.
- **Why the cell uses 362:** it follows the gate's docstring rule, which is off by one from the code and from `WalkForwardCV`.
- **Not a leak:** per C CVG-24, a gap of 11 = h−1 does not leak. So this is a doc/code inconsistency, not leakage.
- **The demo HALTs anyway:** under v2.3 semantics the `signal_verification` gate HALTs on these clean features.

**Still open.** Whether to fix the docstring or the code is the CVG-24 decision.

## G16: API-page code blocks

**Question.** Does every code block in `docs/api/lag_selection.md` and `docs/api/stationarity.md` raise ImportError?

**Positions.**
- **G:** 100% of the code blocks fail with ImportError (G08:17, G08:91).
- **C:** found the same names (`select_lag_order`; `run_adf_test`, `run_kpss_test`, `joint_stationarity_test`) and wrote "Every usage example on these two API pages fails" (C `08_docs_accuracy.md:330-331`). So this claim is not Gemini-only.
- **X:** no position.

**Method.** `g16_g17_docs.py`, `run_g16`. Each ```python block runs alone in a fresh namespace, with `series` pre-bound to a random walk (seed 42).

**Result.**

| Block | Outcome |
|---|---|
| `lag_selection.md:16` (a `@dataclass` listing of `LagSelectionResult`) | `NameError: name 'dataclass' is not defined` |
| `lag_selection.md:27, :51, :83` | `ImportError: cannot import name 'select_lag_order'` |
| `stationarity.md:30, :50` | `ImportError: cannot import name 'run_adf_test'` |

The modules actually define:
- `lag_selection`: `auto_select_lag`, `select_lag_aic`, `select_lag_bic`, `select_lag_pacf`, `suggest_cv_gap`, `LagSelectionResult`;
- `stationarity`: `adf_test`, `kpss_test`, `pp_test`, `check_stationarity`, `difference_until_stationary`, plus the result types.

**Verdict: partly reproduced.** 5 of 6 blocks raise ImportError, which is every usage example. The sixth is a schema listing that is not meant to run; it raises NameError.

**Still open.** None.

## G17: README Mermaid routing

**Question.** Does the README's Mermaid diagram send PASS toward deployment, while the README's own table defines PASS as "No signal"?

**Positions.**
- **G:** the diagram routes `PASS → Walk-Forward CV` and `HALT → Stop`, so useless models go to deployment (G08:31).
- **C:** no position; C did not review the mermaid diagrams (C `09_docs_clarity.md:416`).
- **X:** notes only that PyPI renders the Mermaid source (`codex_inventory.md:32`).

**Method.** `g16_g17_docs.py`, `run_g17`.
- It parses the ```mermaid block at `README.md:134`, follows each branch and prints the status table.
- It then runs `gate_signal_verification` (Ridge, 99 shuffles) on two models, 5 seeds each: a leak-free AR(1) (φ=0.9) with 5 lag features, which has genuine skill, and pure-noise features, which have none.

**Result.**

| Branch | Path in the diagram | README table entry |
|---|---|---|
| PASS | Walk-Forward CV → Statistical Tests → Deploy | `README.md:48`: "No signal — model has no detectable predictive power" |
| HALT | Stop & Investigate | `README.md:46`: "Signal detected — investigate (legitimate temporal pattern or leakage?)" |
| WARN | Proceed with Caution | — |

The gate gives HALT on all 5 seeds for the leak-free AR(1) model and PASS on all 5 for pure noise.

**Verdict: reproduced.** Only the PASS branch leads toward Deploy, and PASS from the gate the quick start uses means the model has no detectable skill. A genuinely skilful, leak-free model is routed to "Stop & Investigate".

**Still open.** The "Validation Gates" node could be read as the whole gate suite, in which PASS from other gates (e.g. `suspicious_improvement`) means something different. The diagram does not distinguish them.

## G18: import footprint of `import temporalcv`

**Question.** Does a bare `import temporalcv` load statsmodels, pandas, patsy, tzdata and dateutil? Is the cause `__init__.py:189` (lag_selection) and `:282` (stationarity)?

**Positions.**
- **G:** the import eagerly loads all five because of those two imports, which makes the optional `pandas` extra "an illusion" (G03:76, G03:60). Matplotlib is not loaded (G03:72).
- **C:** keeps statsmodels core (C `14_roadmap.md:109`).
- **X:** no position.

**Method.** `g18_import_footprint.py`, using a fresh interpreter.
- **Run 1:** a meta-path hook records the innermost `src/temporalcv` frame at the first import of each watched package; the script then checks `sys.modules` after the import.
- **Run 2:** statsmodels is made unimportable, to see where the import breaks.

**Result** (Python 3.13.17, pandas 2.3.3):

| Package | In `sys.modules` | First imported from |
|---|---|---|
| statsmodels | yes | `bagging/strategies/residual_bootstrap.py:35` |
| pandas | yes | `bagging/strategies/residual_bootstrap.py:35` |
| patsy | yes | `lag_selection.py:37` |
| dateutil | yes | `bagging/strategies/residual_bootstrap.py:35` |
| scipy | yes | `bagging/strategies/residual_bootstrap.py:35` (through statsmodels) |
| sklearn | yes | `cv.py:60` |
| numpy | yes | `bagging/base.py:38` |
| tzdata | no | — |
| matplotlib | no | — |

With statsmodels blocked, the import fails with `ImportError` at `lag_selection.py:37` (`from statsmodels.tsa.ar_model import AutoReg`).

**Verdict: partly reproduced.**
- **What holds:** statsmodels, pandas, patsy and dateutil are loaded eagerly, and matplotlib is not.
- **What does not hold:** tzdata is not loaded in this environment.
- **The cause is not where Gemini puts it:** the first loader is the guarded `try: from statsmodels.tsa.seasonal import STL` in `residual_bootstrap.py:35`, reached through `__init__.py:66` (`from temporalcv.bagging import …`). Lines 189/282 are the unguarded imports, the ones that make statsmodels a hard requirement.
- **Consequence:** removing lines 189/282 alone would not stop statsmodels and pandas from loading while bagging is imported eagerly.
- **Context:** statsmodels is a declared core dependency (`pyproject.toml:38`), and pandas loads because statsmodels requires it.

**Still open.** tzdata may load with other pandas versions (for example pandas 3.x); I checked only `$PY`.

---

## Files
All in `evidence/claims_gemini/`:

| Claims | Script | Output |
|---|---|---|
| G1, G2 | `g01_g02_changepoint.py` | `g01_g02_changepoint.out` |
| G3, G4 | `g03_g04_financial.py` | `g03_g04_financial.out` |
| G5 | `g05_residual_bootstrap.py` | `g05_residual_bootstrap.out` |
| G6 | `g06_bootstrap_uncertainty.py` | `g06_bootstrap_uncertainty.out` |
| G7 | `g07_nested_cv_json.py` | `g07_nested_cv_json.out` |
| G8, G9 | `g08_g09_gates_nonfinite.py` | `g08_g09_gates_nonfinite.out` |
| G10 | `g10_bagging_seeds.py` | `g10_bagging_seeds.out` |
| G11 | `g11_fred_mock.py` | `g11_fred_mock.out` |
| G12 | `g12_monash_case.py` | `g12_monash_case.out` |
| G13 | `g13_doctests.py` | `g13_doctests.out` |
| G14 | `g14_bellman.py` | `g14_bellman.out` |
| G15 | `g15_demo_cell16.py` | `g15_demo_cell16.out` |
| G16, G17 | `g16_g17_docs.py` | `g16_g17_docs.out` |
| G18 | `g18_import_footprint.py` | `g18_import_footprint.out` |

The staging venv for G12 is `venv_dsf/`, and `xdg_cache/` is its empty download cache.
