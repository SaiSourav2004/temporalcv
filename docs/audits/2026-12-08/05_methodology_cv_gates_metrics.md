# Domain methodology: splitters, gates and metrics — temporalcv audit 2026-12-08
> Scope: `cv.py`, `cv_financial.py`, `conformance.py`, `gates.py`, `guardrails.py`, `persistence.py`, `regimes.py`, `changepoint.py`, `validators/`, `diagnostics/`, `metrics/`, and the matching SPECIFICATION.md sections · Commit: 55b87d9 (every in-scope `src/` file is byte-identical to PyPI 2.3.0 except two comment-only lines in `cv.py`; `git diff v2.3.0 55b87d9 --stat -- src/`) · Auditor: Claude (subagent B) · Method: code reading; property probes over 1,235 splitter configurations; a Monte Carlo of `gate_signal_verification` (20,000 gate calls); oracle-forecast false-HALT probes; closed-form checks of CRPS; a comparison with AFML Snippet 7.3; the AFML table of contents from Wiley. Scripts and outputs are in `$S/B/`.

## Summary
Three findings change results that users see. (1) `compute_crps` returns the mean of √(2·CRPS), not CRPS. The score is improper: it prefers an under-dispersed forecast to the true distribution. (2) `run_gates_stratified(regimes="auto")` HALTs the *oracle* forecast of an AR(1) in 72–100% of seeds. Its per-regime persistence baseline applies `np.diff` to non-contiguous rows. (3) `gate_signal_verification` is a valid test, with size ≤ 5% under the null in a 1,000-replication Monte Carlo, of the wrong question. It tests "X carries information aligned with y". So it HALTs 100% of legitimate lag models and 100% of contemporaneous leaks, and it PASSes 90% of a label-overlap leak that a gap-sensitivity curve catches. `ValidationReport` then labels every competent model "HALT — critical failure". The splitters enforce `gap = horizon + extra_gap` exactly, with zero violations in 1,235 configurations. Beside that sit four splitter bugs: `CrossFitCV(test_size=…)` yields indices past `n`; `TimeSeriesCrossValidator(expanding=False)` is not a sliding window; `WalkForwardCV` silently drops folds and ignores the expanding `window_size`; `NestedWalkForwardCV` scores on 1-point folds. The #38 embargo is labelled "canonical De Prado" but differs from AFML Snippet 7.3: it overlaps the purge band instead of following it. The 2.2.0 Migration note also omits that the *default* `PurgedKFold` changed. I also checked four old open audit records:
- negative `extra_gap`: fixed in the splitters, still open in `gate_temporal_boundary`, which PASSes a negative horizon (CVG-26);
- `horizon=None`: still open (CVG-26);
- "defaults cannot reach significance": fixed for the defaults, but the gate's own warning tells users 19 shuffles suffice, and 19 can never HALT (CVG-27);
- MC-SS threshold computed from test data: still open, with no warning (CVG-11).

## Findings index
| ID | Severity | Confidence | One-line summary |
|---|---|---|---|
| CVG-01 | blocker | high | `compute_crps` returns mean √(2·CRPS); improper, rewards under-dispersion |
| CVG-02 | blocker | high | `run_gates_stratified("auto")` HALTs the oracle forecast (diff over masked rows) |
| CVG-03 | blocker | high | Signal gate tests "X informative", not leakage; HALT for every useful model |
| CVG-04 | fix-recommended | high | `CrossFitCV(test_size=…)` yields out-of-range indices; silently drops folds |
| CVG-05 | fix-recommended | high | `TimeSeriesCrossValidator(expanding=False)` is not sliding; test pins the bug |
| CVG-06 | fix-recommended | high | `WalkForwardCV` silently yields fewer folds, ignores expanding `window_size` |
| CVG-07 | fix-recommended | high | `test_size=1` defaults: NaN R² in sklearn; nested CV scores on 3 points |
| CVG-08 | fix-recommended | high | `gate_theoretical_bounds` "any predictor" bound false; oracle HALT 56–100% |
| CVG-09 | fix-recommended | high | 20% improvement threshold: MYGA-only calibration; oracle HALT for φ<0.28 |
| CVG-10 | fix-recommended | high | `gate_residual_diagnostics` HALTs unconditionally on an iid t-test |
| CVG-11 | fix-recommended | high | MC-SS rewards inflated forecasts (forecaster's dilemma); wrapper pitfalls |
| CVG-12 | fix-recommended | high | Embargo overlaps purge band (not AFML's additive band); ceil artefacts |
| CVG-13 | fix-recommended | high | CPCV yields splits only; calls C(N,k) "paths"; cites ch. 7.4 not 12.4 |
| CVG-14 | fix-recommended | high | Changepoint regime features use future data, with no warning |
| CVG-15 | fix-recommended | high | #58: CrossFitCV/cross_fit_residualize overclaim debiasing; wording proposed |
| CVG-16 | fix-recommended | medium | #57: add a separate buffered cross-fitting contract (Option 1) |
| CVG-17 | minor-observation | high | Conformance checks are `assert`s; `python -O` passes a lookahead splitter |
| CVG-18 | minor-observation | high | Volatility estimators use future data; `EWMAVolatility.adjust` is dead |
| CVG-19 | minor-observation | high | Horizon-consistency guardrail fails the random-walk oracle (fixed ratio 2) |
| CVG-20 | minor-observation | high | Blocked/TSCV: trailing rows never tested; `min_train_size` not enforced |
| CVG-21 | minor-observation | high | SPEC drift: WFCV default window, no purge/embargo section, stale amendments |
| CVG-22 | minor-observation | high | Metric edge cases: silent 0.0/NaN, doc-vs-code sign, PR-AUC interpolation |
| CVG-23 | minor-observation | medium | Clone fallback reuses the model (state carry-over); ValueErrors → NaN |
| CVG-24 | accepted-as-design | high | Gap = h + extra_gap is exact and conservative by one; sklearn interop sound |
| CVG-25 | accepted-as-design | high | `gate_synthetic_ar1` / `gate_temporal_boundary` are sound for narrow uses |
| CVG-26 | fix-recommended | high | `gate_temporal_boundary` PASSes negative/zero h and extra_gap; doc signature wrong |
| CVG-27 | fix-recommended | high | Signal gate: n_shuffles=19 can never HALT (warning says it can); inputs unchecked |

---

### CVG-01: `compute_crps` returns mean √(2·CRPS); improper, rewards under-dispersion

**Axis:** Correctness
**File(s):** `src/temporalcv/metrics/quantile.py:172-186,221-235`; `docs/api/metrics.md:661-664`; `tests/test_metrics_quantile.py:167-243`
**Severity:** blocker
**Confidence:** high
**Evidence:** `probe` (inline, dev313). For N(0,1) samples (200,000) versus the closed-form Gaussian CRPS:
```
y=0.0: library=0.6843  exact CRPS=0.2337  empirical CRPS=0.2341  sqrt(2*CRPS)=0.6837
y=1.0: library=1.0971  exact CRPS=0.6024  empirical CRPS=0.6018  sqrt(2*CRPS)=1.0977
y=3.0: library=2.2072  exact CRPS=2.4366  empirical CRPS=2.4359  sqrt(2*CRPS)=2.2075
scale 1.0 -> 1.0068 ; scale 4.0 -> 2.0993     (CRPS is linear in scale; this is ~sqrt)
```
Propriety check: Y~N(0,1), forecast N(0,s). The mean of what `compute_crps` returns is 1.0044 / **1.0008** / 1.0036 / 1.0089 / 1.0300 at s = 0.6 / **0.8** / 0.9 / 1.0 / 1.25, so the minimum is at s≈0.8. True CRPS is minimised at s = 1.0 (0.5629). The bug reproduces on PyPI 2.3.0 (`venvs/pypi230`: 0.684 at y=0).

**Observation**: When `scipy.stats.energy_distance` exists, which is always since scipy is a hard dependency, the function returns `mean_i energy_distance(samples_i, [y_i])` (`quantile.py:226-233`). SciPy's `energy_distance` is the *square root* of 2·E|X−Y| − E|X−X'| − E|Y−Y'|. For a point mass at y this is √(2·CRPS). The fallback at `:237-263` is the correct V-statistic CRPS but is unreachable. The docstring (`:172-186`) and `docs/api/metrics.md:661` promise CRPS "in the same units as the observations". The tests are only ordinal: perfect forecast = 0, narrow < wide, unbiased < biased. They have no known-answer value.

**Reasoning**: Users comparing probabilistic forecasters get a number that is not CRPS, scales like √units, and can rank an over-confident forecaster above the true distribution. The whole point of CRPS is to be a proper score, so this is a wrong result on an exported headline metric (`temporalcv.__all__` contains `compute_crps`).

**Options**: A. Compute the V-statistic directly, i.e. delete the SciPy branch. Optionally offer the unbiased U-statistic ("fair CRPS", which divides E|X−X'| by m(m−1)). B. Keep SciPy but return `0.5 * ed**2`. This is correct but obscure. C. Status quo, which is wrong.
**Recommendation**: A. Add known-answer tests against the Gaussian closed form (as above, tolerance about 1e-2 with 10⁵ samples), and a propriety test that the score is minimised at the true σ. Record it in the CHANGELOG as a numerical change.

---

### CVG-02: `run_gates_stratified("auto")` HALTs the oracle forecast (diff over masked rows)

**Axis:** Correctness
**File(s):** `src/temporalcv/gates.py:1779-1829` (persistence baseline `:1785-1786`; theoretical bounds on the masked subset `:1811-1817`); `src/temporalcv/regimes.py:146-185`
**Severity:** blocker
**Confidence:** high
**Evidence:** `probe_gates.py` plus an inline loop (100 seeds, n=600). The forecast is the **true conditional mean** φ·y_{t−1}:
```
phi=0.5 : run_gates_stratified(auto) HALT rate=0.72; unstratified suspicious_improvement HALT=0.00
phi=0.9 : HALT rate=1.00 ; phi=0.95: 1.00 ; phi=0.99: 1.00
seed 0, phi=0.95, LOW regime: library baseline=1.006  true persistence MAE on those rows=0.605
         model MAE=0.601 -> "improvement 40.2%" HALT (true 0.6%); phi_est on masked rows=0.800 (true 0.95) -> HALT
```

**Observation**: For each regime the function takes `regime_actuals = actuals[mask]` and sets the baseline to `np.mean(np.abs(np.diff(regime_actuals)))` (`:1781-1786`). `mask` selects scattered rows, so `np.diff` differences values that are many periods apart. It does not compute the one-step persistence error y_t − y_{t−1}. Then `gate_theoretical_bounds(y_train=regime_actuals)` (`:1813-1816`) estimates AR(1) φ and σ from the concatenated, non-contiguous subsequence. φ is biased toward 0 and σ is inflated, so the oracle "beats the impossible bound". The model MAE uses n rows and the baseline n−1.

**Reasoning**: The function exists to expose "issues hidden by aggregate metrics" (`:1717-1721`). Instead it manufactures HALTs, most strongly in the LOW-volatility regime and for persistent series (the library's target domain). A report whose `status` is HALT for the optimal forecast is a wrong result.

**Options**: A. Accept (or compute) the full-length persistence forecast `y_{t-1}` aligned to `actuals`, and stratify *errors*: `np.abs(actuals - prev)[mask]`. Pass the contiguous training series, not the regime subset, to the AR(1) estimate. B. Drop `gate_theoretical_bounds` from the per-regime loop, since an AR(1) fit on a regime subset is meaningless. C. Status quo.
**Recommendation**: A+B. Also note that `classify_volatility_regime` labels row t with a window that *includes* Δy_t (`regimes.py:158-162`). Regimes are therefore selected on the persistence error itself, so per-regime improvement ratios are conditional on the outcome and need careful wording even after the fix. Add an oracle-forecast regression test: it must not HALT for φ ∈ {0.5, 0.95}.

---

### CVG-03: Signal gate tests "X informative", not leakage; HALT for every useful model

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E6, D6).** The finding stands; one suggestion in its reasoning does not. A circular shift of X relative to y "would be closer to exact" (`:127`) only for iid features. With X and y both persistent (φ ≥ 0.9) it HALTs 7.4–7.7% of the time under the null, against an exact level of 4.95%. The library's iid and block schemes are conservative under persistence, as stated here (HALT as low as 1.5%), and legitimate lags HALT 91.5–100% at φ ≥ 0.5 under every scheme (`evidence/gates/e6_signal_gate_calibration.py`). Option A's new outcome vocabulary is not adopted for 2.x: the owner default D6 keeps HALT, with the wording of commit `930c86a`, and the rename (#39) waits for 3.0.0. The docstring's warning that iid shuffling "may produce false positives on persistent series" (`gates.py:359-360`, `:423-424`) is corrected in 2.3.2.

**Axis:** Domain methodology
**File(s):** `src/temporalcv/gates.py:90-96` (GateStatus), `:160-174` (report status), `:302-331` (signature and "WARN" text), `:554-623` (permutation and p-value), `:664-715` (decision), `:18-25` (tiers); `SPECIFICATION.md:29-68`
**Severity:** blocker
**Confidence:** high
**Evidence:** Monte Carlo `mc_signal_gate.py` (n=200, Ridge, n_shuffles=99, α=0.05; 1,000 reps per null cell, 250 per alternative cell, same data for block and iid; output in `mc_signal_gate_n200.json`). Selected rows:
```
scenario       phi   perm   HALT   MCSE
null_iid      0.00  block  0.048  0.007   (X iid noise, independent of y)
null_iid      0.95  block  0.017  0.004
null_iid      0.95  iid    0.037  0.006
null_persist  0.95  block  0.022  0.005   (X independent AR(1) 0.95: spurious-regression setting)
legit_lag     0.50  block  0.912  0.018   (X = y_{t-1})
legit_lag     0.90  block  1.000  0.000
leak_contemp  0.00..0.95 both 1.000      (X = y_t + noise: contemporaneous leak)
```
`probe_leak_vs_signal.py` (20 seeds, n=400):
```
legit    signal-gate HALT 1.00 | own walk-forward MAE @ gap 0,5,10,20 = [0.787,0.788,0.788,0.789]
overlap  signal-gate HALT 0.10 | MAE @ gap 0,5,10,20 = [2.993,3.101,3.345,3.560] (+19%)   (10-step forward-sum label, kNN on a time-smooth feature)
contemp  signal-gate HALT 1.00 | MAE flat in gap = [0.391,0.392,0.392,0.393]
library gap_sensitivity_analysis sensitivity_score: legit 0.007, overlap 0.502, contemp 0.006
```

**Observation**:
- The gate holds X fixed and block-permutes (or iid-permutes) y. It then compares walk-forward MAE on the real y against the shuffled copies (`:584-599`).
- The p-value is `(1+#{shuffled ≤ real})/(1+B)` (`:622-623`), which is the correct Phipson–Smyth form. With B=99 and `p < α` the exact size under exchangeability is 4/100 = 4%; at the default B=100 it is 5/101.
- It returns only HALT or PASS (`:664-715`), although `:331` documents a WARN.
- `GateStatus.HALT` is commented "Critical failure" and PASS "Validation passed" (`:93-95`), and `ValidationReport.status` is HALT if any gate HALTs (`:170-171`). Yet the gate's own docstring says HALT is *expected* for legitimate AR models and PASS is "concerning" (`:328-331,404-409`).
- The gate exposes no `horizon`/`extra_gap`: `_compute_cv_mae` takes `extra_gap` (`:241`) but the gate never passes it. So for an h-step target its internal CV breaks the library's own gap rule.

**Reasoning**:
- *Null actually tested.* H0: "the model's out-of-sample loss using X is exchangeable with its loss when y's alignment to X is destroyed (up to blocks)". In words, X carries no information aligned with y. Any useful forecasting feature, legitimate lags included, violates H0. So power against *legitimate* signal is the gate's main property: HALT 91% at φ=0.5 and 100% at φ ≥ 0.9.
- *Exchangeability.* Neither scheme is exactly exchangeable when y is autocorrelated. Permuting y also destroys y's own low-frequency dependence, which walk-forward MAE penalises (level drift between train and test). The MC shows the effect is **conservative**, not anti-conservative: block 1.7–2.2% and iid 2.9–3.7% at φ ≥ 0.9.
  - That refutes the docstring's motivation that iid shuffling "may produce false positives on persistent series" (`:423-424`). Under a true null, iid was never oversized here. Block permutation changes nothing about the gate's behaviour on legitimate lags (100% either way).
  - A permutation that preserves both series' dependence, e.g. random circular shifts of X relative to y with a minimum offset, would be closer to exact. Even then it would test association, not leakage.
- *Can it separate leakage from signal?* No. Within-row leakage (a feature that secretly contains y_t) has the same joint law as a legitimately available informative feature. No test on (X, y) alone can tell them apart: leakage is a property of the **information set** (when each value became known), not of the distribution.
  - Worse, the one leakage type with a statistical signature, train/test boundary contamination (overlapping labels, centred windows), is *missed*: HALT 10% in the overlap scenario. Block-shuffled y keeps local label overlap, and only about 10 of 100 test rows per fold benefit.
  - `gap_sensitivity_analysis` separates it cleanly: sensitivity 0.50 vs 0.007.
- *Consequence.* `run_gates([...signal gate...]).status` is "HALT" for every competent model and "PASS" for useless ones. A user who gates CI on `report.status != "HALT"` blocks good models and ships useless ones. The docs that call HALT "leakage detected" are auditor D's, but the *status semantics* are a library-design defect.

**Options**:
- A. Reframe as a signal test: rename (e.g. `gate_has_signal`), and give it its own outcome vocabulary or map "has signal" to PASS and "no signal" to WARN. Make `ValidationReport.status` not treat it as a failure.
- B. Keep the name but change the mapping: significant signal becomes WARN ("investigate source") and no signal becomes WARN ("model learned nothing"). Never HALT.
- C. Add genuine leakage gates and route HALT there:
  1. An availability audit: per-feature `available_at` timestamps checked against `origin − h` (the only check that catches within-row leakage).
  2. A gap-sensitivity gate: MAE at gap 0 vs gap ≥ max(window, h), with a bootstrap band. This catches boundary contamination.
  3. Bound gates for known DGPs, already present: `gate_synthetic_ar1`.
- D. Status quo.

**Recommendation**: A + C. Also add `horizon`/`extra_gap` parameters (forwarded to `_compute_cv_mae`), delete the WARN line at `:331`, and fix the tier header: it says "[T3] 20% improvement threshold for effect-size heuristic" (`:25`) while the code default is 0.05 (`:307`, SPEC:55). The n^(1/3) "Künsch (1989)" attribution (`:18,364,545`) is a block-bootstrap rate, not a permutation-test result. Treat it as T3 (low confidence on the exact source; I did not read Künsch).

---

### CVG-04: `CrossFitCV(test_size=…)` yields out-of-range indices; silently drops folds

**Axis:** Correctness
**File(s):** `src/temporalcv/cv.py:1460-1483,1520-1533,1565-1575`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `probe_splitters.py` §4 (also reproduced on PyPI 2.3.0):
```
n=100 n_splits=5 test_size=30: test ranges=[(30,59,30),(60,89,30),(90,119,30)] max index=119 (n-1=99)
    fit_predict raised IndexError: index 100 is out of bounds for axis 0 with size 100
n=100 n_splits=5 test_size=10: test ranges=[(10,19),(20,29),(30,39),(40,99,60)]   # last fold 60 rows
n=100 n_splits=5 extra_gap=25: folds yielded=3, get_n_splits()=4, get_n_splits(X)=3   # no warning
```

**Observation**:
- `_calculate_fold_indices` sets `end=(k+1)*fold_size` for every non-final fold without clipping to `n` (`:1478`), and drops a fold only if `start >= n` (`:1480`). So a non-final fold can run past the end of the data.
- The final fold absorbs every remaining row (`:1474-1476`), so `test_size` is not honoured.
- `split` silently `continue`s when `train_end <= 0` (`:1527-1528`).

**Reasoning**: With pandas `.iloc` the bug raises. With NumPy fancy indexing it raises in `fit_predict`. With a downstream `np.take(mode="wrap")` or a consumer that clips, it would silently wrap. The silent fold drop contradicts the hardening the 2.0.x–2.1.0 releases applied to every other splitter ("fail loud").

**Options**: A. Validate `n_splits * test_size <= n` (or clip and raise on overflow); make the last fold exactly `test_size` and leave the tail uncovered (NaN) or raise; raise on folds emptied by `extra_gap`. B. Only clip `end` to `n`. C. Status quo.
**Recommendation**: A, with a property test: every yielded index is in `[0, n)` and every fold has length `test_size`.

---

### CVG-05: `TimeSeriesCrossValidator(expanding=False)` is not sliding; test pins the bug

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S25, E15).** Severity raised to blocker (16 §8). Placement moved forward from 2.4.0: a warning in 2.3.1, the fixed window in 2.3.2 (filed as [#62](https://github.com/brandon-behring/temporalcv/issues/62)). Two facts were missed here. First, `min_train_size` is not enforced either: at n = 120, `min_train_size=30` gives a 20-row first fold with no warning. Second, double_ml_time_series exposes this mode as "sliding" (`create_time_series_cv`, filed as double_ml_time_series#119); no estimator path or stored result there uses it (16 S25). A grid of 1,858 configurations finds no case where the start moves (`evidence/resolve/r6b_sliding_grid.out`).

**Axis:** Correctness
**File(s):** `src/temporalcv/cv.py:1004-1007,1114-1121`; `tests/test_cv_splitters_ported.py:315-335`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `probe_splitters.py` §2 and an inline check (n=120):
```
{'n_splits': 5}: expanding==sliding folds identical: True   sliding (start,len): [(0,20),(0,40),(0,60),(0,80),(0,100)]
{'n_splits': 5, 'min_train_size': 20, 'test_size': 10}: sliding (start,len): [(50,20),(50,30),(50,40),(50,50),(50,60)]
tests/test_cv_splitters_ported.py:335  assert slid_lens == [10, 30, 50, 70, 90]  # rolling window grows by test_size per fold
```

**Observation**: The non-expanding branch sets `window_size = min_train_size + fold_idx * test_size` (`:1117`). Because `train_end` also advances by `test_size` per fold, `train_start` is constant. "Sliding" is an expanding window anchored at a later start. With default parameters it is identical to expanding. The docstring says "Expanding (True) vs sliding (False) training window" (`:1004-1005`). The golden-parity test pins the growing window and comments that this is intended ("rolling window grows").

**Reasoning**: Users who choose sliding to discount stale regimes get an expanding window. It is ported from dml_ts, so the dml_ts original likely shares the bug (not checked; see Open questions).

**Options**: A. Make the window fixed: `window_size = min_train_size` (or a new `train_size` parameter), and regenerate the parity digests with a CHANGELOG behaviour-change note. B. Rename the mode to `anchored_expanding` and document it. C. Status quo.
**Recommendation**: A. A fixed window is what "sliding" means everywhere else in the package (`WalkForwardCV(window_type="sliding")`, `PurgedWalkForward(train_size=…)`).

---

### CVG-06: `WalkForwardCV` silently yields fewer folds, ignores expanding `window_size`

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E15).** Confirmed on a larger grid of 13,230 configurations. Fewer folds than `n_splits` occur in 828 of 5,390 that yield folds; the expanding minimum is ignored in 293 of 2,080. `get_n_splits(X)` is correct; only `get_n_splits()` without data reports `n_splits` (`evidence/splitters/e15_walkforward.out`). No test checks the fold count, and the test aimed at the minimum (`tests/test_cv.py:362-374`) cannot fail. Placement: a warning in 2.3.1; option A, which raises, in 2.3.2.

**Axis:** Correctness
**File(s):** `src/temporalcv/cv.py:615-626,749-805,968-976`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `probe_splitters.py` §1:
```
configs checked=1235, gap/order violations=0
fewer-folds: 194 configs (e.g. n=7,k=2,ts=4 -> 1 fold; get_n_splits()=2, get_n_splits(X)=1)
expanding-min-train-violated: 61 configs
1b WalkForwardCV(n_splits=5, window_size=80, test_size=10), n=100: train sizes [50,60,70,80,90]
1c WalkForwardCV(n_splits=10, sliding, window_size=50, test_size=10), n=100: yielded 5; warnings=[]
```

**Observation**:
- The up-front check covers one fold only (`:767-774`). The loop `break`s when a fold does not fit (`:799-805`), so fewer than `n_splits` folds come out with no warning.
- For `window_type="expanding"` the docstring says `window_size` is the "minimum initial training size" (`:625`), but no fold enforces it; the first fold above trains on 50 < 80.
- The `horizon` docstring says it "validates that gap >= horizon" (`:616-618`), but the code only adds it to the gap.
- `__repr__` omits `horizon` (`:968-976`).

**Reasoning**: The flagship splitter is the only forward-only splitter that still degrades silently. #7 (TSCV/Blocked) and #32/#35/#36 (purged family) changed the others to raise. `get_n_splits()` without X disagrees with `split`. sklearn passes X, so `GridSearchCV` is consistent, but a user's own loop sized by `get_n_splits()` is not.

**Options**: A. Raise `ValueError` when fewer than `n_splits` folds fit, matching TSCV/Blocked; enforce the expanding minimum per fold or reword the parameter. B. Warn instead of raising. C. Status quo.
**Recommendation**: A, as a documented behaviour change. Fix the `horizon` docstring and the repr.

---

### CVG-07: `test_size=1` defaults: NaN R² in sklearn; nested CV scores on 3 points

**Axis:** Domain methodology
**File(s):** `src/temporalcv/cv.py:690` (default), `:2286-2293,2387-2394` (hard-coded in NestedWalkForwardCV), `:2044,2146,2197` (`n_jobs` stored, never used); `src/temporalcv/diagnostics/sensitivity.py:177-183`; `SPECIFICATION.md:386-390,408-420`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
```
cross_val_score(Ridge(), X, y, cv=WalkForwardCV()) -> [nan nan nan nan nan]
  UndefinedMetricWarning: R^2 score is not well-defined with less than two samples.
NestedWalkForwardCV(Ridge(), {'alpha':[0.01,1,100,1e4]}, scoring='neg_mean_absolute_error'), n=500, y = X@[1,.5,0]+e:
  seed 0 outer_scores [-1.79 -0.953 -0.352]  best per fold [{'alpha':100},{'alpha':0.01},{'alpha':100}]
  seed 2 outer_scores [-0.42 -0.489 -1.573]  best per fold [{'alpha':1e4},{'alpha':100},{'alpha':1e4}]
```

**Observation**: `WalkForwardCV()` defaults to five 1-row test folds. `NestedWalkForwardCV` hard-codes `test_size=1` in both loops. With the defaults (3 outer, 5 inner), its "unbiased performance estimate" (SPEC:414) rests on **3 observations**, and each hyperparameter choice on 5. In the run above, a strong linear signal gets α=10⁴ (near-constant predictions) chosen by vote.

**Reasoning**: Single-point folds make R²-type scorers undefined. They also make model selection noise-driven: the inner score is a mean of 5 absolute errors. The library's own README pattern (`cross_val_score(…, cv=WalkForwardCV(…))`) silently produces NaN under the defaults.

**Options**: A. Default `test_size=None` → `n // (n_splits + 1)` as in sklearn's `TimeSeriesSplit` and this library's `TimeSeriesCrossValidator`, and add `outer_test_size`/`inner_test_size` to NestedWalkForwardCV. B. Keep 1 but warn when the total number of test points is below some floor. C. Status quo.
**Recommendation**: A, a behaviour change for the defaults. Remove or implement `n_jobs`.

---

### CVG-08: `gate_theoretical_bounds` "any predictor" bound false; oracle HALT 56–100%

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E7).** The finding stands, with one addition. Its 56–100% applies to the non-Gaussian, higher-order and exogenous designs at n = 1,000 (Laplace 47–67%, t(3) 55–94%, AR(2) 76.5%, exogenous 100% in the re-run). Even for the Gaussian AR(1) that the gate assumes, the oracle HALTs 13–15% of the time at n = 200, because the 10% tolerance ignores the sampling error of σ̂ and of the test MAE. The Ljung–Box flag, raised in every AR(2) run, never stops a HALT (`evidence/gates/e7a_theoretical_bounds_oracle.py`). Placement: the docstring in 2.3.2; a sampling-based margin in 2.4.0. Whether the empirical E|ε̂| and an AR(p) fit bring the oracle rate under 5% was not tested.

**Axis:** Domain methodology
**File(s):** `src/temporalcv/gates.py:1358-1519` (claim at `:1364-1369`, bound at `:1443-1459`)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `probe_gates.py`. The oracle MAE uses the true innovations on the test half; `y_train` is the first half (200 seeds each):
```
AR(1) phi=.7 normal  : oracle HALT rate 0.00
AR(1) phi=.7 laplace : 0.56      AR(1) phi=.7 t(3): 0.80
AR(2) .5,.3 normal   : 0.11      AR(2) 1.2,-.5 normal: 0.74
exogenous y=0.8x+0.6e, oracle uses x_t: 1.00
```

**Observation**: The docstring says the gate "computes the theoretical minimum MAE achievable by any predictor" (`:1366-1367`). The bound is σ̂_AR(1)·√(2/π) (`:1455-1456`). That value is the minimum only for (i) the univariate AR(1) information set, (ii) Gaussian innovations, and (iii) a linear predictor. For Laplace innovations E|ε| = σ/√2 ≈ 0.707σ < 0.798σ, a gap of more than the 10% tolerance. The Ljung–Box "AR(1) assumption warning" (`:1461-1473`) is recorded in `details` but does not stop the HALT.

**Reasoning**: Heavy tails (finance), higher-order dynamics and exogenous predictors are the normal case. The gate then HALTs the *best possible* model and recommends investigating leakage.

**Options**: A. Reword it as "a bound for univariate AR(1) forecasts under Gaussian innovations". Return WARN, or SKIP, when the Ljung–Box warning fires or when the model uses exogenous features. Use the empirical E|ε̂| instead of σ̂√(2/π). B. Estimate AR(p) by AIC and use the empirical mean absolute innovation. C. Status quo.
**Recommendation**: A+B. The empirical E|ε̂| removes the Gaussian assumption at no cost. Keep HALT only for a margin justified by a sampling distribution (e.g. a bootstrap of the innovation MAE).

---

### CVG-09: 20% improvement threshold: MYGA-only calibration; oracle HALT for φ<0.28

**Axis:** Domain methodology
**File(s):** `src/temporalcv/gates.py:897-985`; `src/temporalcv/guardrails.py:124-210` (WARN rule `:198-208`); `SPECIFICATION.md:12-27`; provenance `~/Claude/lever_of_archimedes/Archive/myga_portable_20251220/docs/reference/v4/v4_validation_IMPLEMENTATION.md:490-537`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `probe_gates.py`. Oracle 1-step forecast vs persistence, n=2000:
```
phi=0.00: improvement=27.8% (theory 1-sqrt((1+phi)/2)=29.3%) -> HALT
phi=0.20: 21.3% -> HALT ; phi=0.30: 18.3% -> WARN ; phi=0.50: 12.6% -> WARN ; phi=0.90: 3.0% PASS
```
The archived source says: "On MYGA rate changes (near-random-walk with ACF(1) ≈ 0.9986) … Calibration (T2 empirical from v2): >20% improvement: Almost certainly leakage". There `max_improvement: float = 1.20` is defined as persistence_mae/model_mae.

**Observation**:
- For a stationary AR(1), the optimal forecast's RMSE relative to persistence is √((1+φ)/2). The oracle therefore beats persistence by more than 20% whenever φ < 0.28, and the gate HALTs it.
- The threshold was calibrated on a single near-unit-root dataset.
- The port changed the definition from b/m > 1.20 (16.7% in 1 − m/b terms) to 1 − m/b > 0.20 (b/m > 1.25).
- `guardrails.check_suspicious_improvement` implements the same check with a different WARN rule: more than 0.75·threshold = 15%, versus the gate's 10%.

**Reasoning**: The threshold is not a property of forecasting in general. On anything but highly persistent series (seasonal data, mean-reverting spreads, differenced targets) a correct model trips HALT. The 'myga' provenance points to an archive outside the package. There are 11 such mentions in `src/` (not ~160 as the seed note suggested; there are 44 `[T2]` tags in total).

**Options**: A. Make the threshold persistence-aware, e.g. compare to the AR(1) oracle's expected improvement 1 − √((1+φ̂)/2) plus a margin. B. Keep 20% but document it as calibrated for ACF(1) ≳ 0.95 and SKIP below that. C. Status quo.
**Recommendation**: A, with B's documentation. Unify the guardrail and gate WARN rules, and restore the original ratio definition, or state the change.

---

### CVG-10: `gate_residual_diagnostics` HALTs unconditionally on an iid t-test

**Axis:** Domain methodology
**File(s):** `src/temporalcv/gates.py:1186-1189` (contract), `:1274-1284` (iid t-test), `:1304-1313` (bias always HALTs)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `probe_gates.py`. Zero-mean AR(1) residuals, n=200, 500 seeds, default flags (`halt_on_autocorr=False`, `halt_on_normality=False`):
```
rho=0.0: HALT 0.054 WARN 0.078 PASS 0.868
rho=0.3: HALT 0.148   rho=0.6: HALT 0.340   rho=0.9: HALT 0.668
```

**Observation**: The docstring says HALT happens only when tests "fail and [are] configured to HALT" (`:1189`). But `mean_zero` failures always add "bias" to `halt_reasons` (`:1310-1312`). The mean test is `scipy.stats.ttest_1samp`, which assumes iid errors. Residuals from h-step forecasts are at least MA(h−1), and residuals of persistent series are autocorrelated, so the test is oversized: 34% HALT at ρ=0.6 when the true mean is 0. Three tests at 0.05 with no multiplicity control give a 13% WARN-or-HALT rate even under pure white noise. Ljung–Box uses df = m and does not subtract fitted ARMA orders. That is acceptable for generic models but worth stating.

**Reasoning**: The default configuration HALTs zero-bias models whose residuals are merely autocorrelated, which is precisely the multi-step case the library targets.

**Options**: A. Use a HAC (Newey–West) standard error for the mean test; the library already has `compute_hac_variance`. Honour a `halt_on_bias` flag defaulting to False. B. Keep iid but WARN only. C. Status quo.
**Recommendation**: A. Document the family-wise rate, or apply Holm.

---

### CVG-11: MC-SS rewards inflated forecasts (forecaster's dilemma); wrapper pitfalls

> **Note, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E8).** Confirmed on seven change-series designs. MC-SS is largest for an inflated forecast (scale c > 1) in all seven, while MAE is smallest at c = 1. At c = 2, a forecast no better than persistence gets 1.3–2.0 times the fitted forecast's MC-SS in six of seven. The default threshold, the 70th percentile of the test actuals, moves MC-SS by at most 0.0007 on stationary data. Under a variance break it halves the share of points counted as moves and nearly doubles MC-SS at c = 3 (0.111 → 0.211). That is dependence on the test window, not leakage: no model sees the threshold (`evidence/gates/e8_mcss_inflation.py`). Placement: 2.3.2 (docs).

**Axis:** Domain methodology
**File(s):** `src/temporalcv/persistence.py:326-540` (MC-SS at `:496-511`); `src/temporalcv/metrics/__init__.py:115-176` (`mc_skill_score`)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** Inline probe. Changes follow an AR(1) with φ=0.3, n=200k, and the threshold comes from the training half:
```
pred = 0.0 x optimal: overall MAE=0.8369  MC-SS=+0.0000
pred = 1.0 x optimal: overall MAE=0.7999  MC-SS=+0.0886   <- the optimal forecast
pred = 2.0 x optimal: overall MAE=0.8406  MC-SS=+0.1698
pred = 3.0 x optimal: overall MAE=0.9481  MC-SS=+0.2066   <- worse than persistence overall
mc_skill_score(actuals, preds)=0.501 ; swapped (preds, actuals)=0.4152  (no error)
```
Primary source: Lerch, Thorarinsdottir, Ravazzolo & Gneiting (2017), "Forecaster's Dilemma: Extreme Events and Forecast Evaluation", *Statistical Science* 32(1):106–127, doi:10.1214/16-STS588 (DOI and venue checked; argument summarised from the abstract).

**Observation**: MC-SS scores only the rows where |actual| exceeds a threshold (`:497-511`), i.e. it selects on the realised outcome. In the probe it rises monotonically as forecasts are inflated: a forecaster that is worse than persistence overall scores 2.3× the optimal forecaster's MC-SS. `mc_skill_score` takes `(actuals, predictions)`, the reverse of `compute_move_conditional_metrics(predictions, actuals)` and of `metrics.core`. It also defaults `threshold=None`, i.e. a threshold computed from the *evaluation* actuals, which the core function's own docstring calls "NOT recommended" (`persistence.py:347-349`). The default path emits no warning (checked: `compute_move_conditional_metrics(p, a)` and `mc_skill_score(a, p)` with `threshold=None` raise zero warnings), and the README's headline example uses it (`README.md:122`, `mc_skill_score(actual, predicted)`). The quickstart and tutorials pass a training threshold (`docs/quickstart.md:198-202`, `docs/tutorials/high_persistence.md:75-79`). This closes the question in the old record "threshold from full actuals" (`docs/audits/codex-audit.md:38`): the record is **still open**. Strictly, it is not leakage into the model, because predictions do not change. It is outcome-defined evaluation: by construction about 30% of every test window counts as "moves", whether that window is calm or volatile. So MC-SS is not comparable across folds or periods, and it compounds the selection effect above.

**Reasoning**: Conditioning evaluation on observed extremes is the forecaster's dilemma: it rewards over-prediction of extremes. As the "persistence-aware" headline skill score, MC-SS can rank models wrongly. It needs to travel with an unconditional proper score.

**Options**: A. Always report MC-SS beside the overall skill and the FLAT-regime MAE, document the dilemma, and recommend a threshold-weighted proper score (e.g. threshold-weighted CRPS, or quantile-weighted pinball) for tail-focused evaluation. B. Add a "move-conditional" variant that conditions on *forecast*-side information (predicted moves), which does not select on outcomes. C. Status quo.
**Recommendation**: A. In `mc_skill_score`, make `threshold` required or warn when it is None, and make the argument order keyword-only for both arrays.

---

### CVG-12: Embargo overlaps purge band (not AFML's additive band); ceil artefacts

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), P4).** The diagnosis now rests on the author's own paper as well as on the transcribed snippets. The embargo is applied "before purging", and Exhibit 6 draws it after the purge band, so the two are additive. At n = 200, `PurgedKFold` removes max(purge_gap, embargo) = 5 rows after the test fold, where the additive rule removes 7 or 9 (`evidence/sources/p4_embargo.out`). Gemini's "verified sound" (G04:178) is not adopted; G05:35 agrees with this finding. One addition: in `PurgedWalkForward` the embargo removes nothing, because no training row follows a test fold. The parameter is inert there, not a leak; 2.3.2 documents it, or rejects a nonzero value.

**Axis:** Domain methodology
**File(s):** `src/temporalcv/cv_financial.py:10-12,182-257` (purge `:219-225`, embargo `:236-246`), `:271-275,288,307`; `CHANGELOG.md:68-69,83-85,92-95`
**Severity:** fix-recommended
**Confidence:** high (on code behaviour); medium on AFML. I compared against the widely reproduced transcription of AFML Snippets 7.1–7.3 (`fernandodelacalle/adv-financial-ml-marcos-exercises:src/snippets/ch7.py`, which matches five other public transcriptions found via `gh search code maxT1Idx`). I did not read the book's text.
**Evidence:** `probe_purged.py`. The reference implements Snippet 7.3 with t1_i = i + h:
```
n=1000 n_splits=5 h=5 embargo_pct=0.01 purge_gap=5
  fold 1: test [200,399] excluded-before: tcv=5 ldp=4  excluded-after: tcv=10 ldp=14  in tcv-train but not ldp-train=4
n=1000 embargo_pct=0.0 purge_gap=5: excluded-before tcv=5 ldp=4, after tcv=5 ldp=4
n=200, purge_gap=5: train sizes identical for embargo_pct 0.0, 0.01, 0.02 -> [155,150,150,150,155]
ceil(embargo_pct*n), n=100: 0.07 -> 8 rows, 0.14 -> 15, 0.28 -> 29 (float 7.000000000000001 etc.)
```
Snippet 7.3 (transcribed): `mbrg=int(X.shape[0]*self.pctEmbargo)` … `maxT1Idx=self.t1.index.searchsorted(self.t1[test_indices].max())` … `train_indices=np.concatenate((train_indices,indices[maxT1Idx+mbrg:]))`.

**Observation**:
1. **Band origin.** AFML starts the embargo at the end of the *test labels* (`maxT1Idx`), *after* the purged overlap band, so post-test exclusion is about h + embargo. temporalcv starts both purge and embargo at `test_end+1` and takes their union (`:220-246`), so post-test exclusion is max(purge_gap, embargo). Whenever `ceil(embargo_pct·n) ≤ purge_gap` the embargo removes nothing. The parity test docstring calls such configs "purge-masked" (`tests/test_purged_base_class_parity.py:16-19`).
2. **Rounding.** AFML floors; #38 changed this to `ceil` deliberately (CHANGELOG:84-85). Floating-point products then over-shoot: 0.07·100 → 8 rows.
3. **Purging.** AFML purges on label end times t1 (variable-length labels such as triple-barrier). temporalcv purges a symmetric scalar band (`:221-225`). For fixed horizon h the two agree up to the off-by-one in CVG-24: temporalcv removes `purge_gap` rows before the test block where AFML removes h−1. There is no t1 interface, so variable-horizon labels must over-purge with max h.
4. **Default.** `PurgedKFold()` has `purge_gap=0` (`:307`): no purging unless the user supplies it.
5. **Citations.** "Chapter 7.3" (`:288`) is "Why K-Fold CV Fails in Finance"; purged k-fold is §7.4 (Wiley table of contents, `catalogimages.wiley.com/images/db/pdf/9781119482086.toc.pdf`, read with pdftotext).

**Reasoning**: The CHANGELOG calls the embargo "canonical De Prado" (`:69`), and the docstring calls it the "De Prado one-sided embargo" (`cv_financial.py:203`). One-sidedness is canonical; the band origin and rounding are not. Users who set both `purge_gap=h` and `embargo_pct` believe they get h + embargo of post-test separation. On n ≤ 500 with a 1% embargo and h ≥ 5 they get **no embargo at all**.

**Options**: A. Make the embargo start after the purge band (`end + purge_gap + 1`), i.e. additive as in AFML; compute `n_embargo = math.ceil(round(embargo_pct * n, 9))` to kill float artefacts; add an optional `t1` (label end index/time) for true AFML purging. B. Keep the overlap semantics but stop calling them canonical, and document `max(purge_gap, embargo)`. C. Status quo.
**Recommendation**: A for the embargo origin and the float fix (a behaviour change; dml_ts uses `embargo_pct=0` and is unaffected). Add `t1` support as a feature. Make `purge_gap` keyword-required or default it from a `horizon` argument. At minimum, warn when `embargo_pct>0` and `purge_gap>0` with `ceil(e·n) ≤ purge_gap`.

---

### CVG-13: CPCV yields splits only; calls C(N,k) "paths"; cites ch. 7.4 not 12.4

**Axis:** Domain methodology
**File(s):** `src/temporalcv/cv_financial.py:466-498,616-630`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `probe_purged.py`:
```
CPCV N=6 k=2: get_n_splits=15 yielded=15  LdP backtest paths phi=k/N*C(N,k)=5 (=C(N-1,k-1)=5)
public attrs/methods mentioning 'path': []
```
Wiley table of contents: §12.4 "The Combinatorial Purged Cross-Validation Method", with 12.4.1 "Combinatorial Splits" and 12.4.2 "The CPCV Backtesting Algorithm". §7.4 is "A Solution: Purged K-Fold CV".

**Observation**:
- The docstring says "The number of paths is C(n_splits, n_test_splits)" (`:497-498`), and `get_n_splits` "Return number of combinatorial paths" (`:622`) returns C(N,k). Both count *splits*.
- The class docstring says each sample is tested in C(N−1,k−1) "of the paths" (`:469-471`). That is the number of *backtest paths* φ[N,k], so the docstring uses "paths" for both quantities.
- There is no assembly of the φ[N,k] backtest paths (§12.4.2), the feature that makes CPCV a backtest method yielding a *distribution* of performance.
- The citation is "Chapter 7.4" (`:496`).

**Reasoning**: Users get the C(N,k) train/test pairs. That is correct for cross-validated scoring but not for CPCV's purpose (a distribution of Sharpe ratios and similar). The terminology error will mislead anyone who sizes a study by "paths".

**Options**: A. Add `n_paths` (φ = C(N−1,k−1)) and a `paths(predictions_per_split)` or `backtest_paths(X)` helper that assembles each path from group-level test predictions. Fix the wording and the citation. B. Fix the wording and citation only, and state that path assembly is out of scope. C. Status quo.
**Recommendation**: B now, A as a tracked feature.

---

### CVG-14: Changepoint regime features use future data, with no warning

**Axis:** Domain methodology
**File(s):** `src/temporalcv/changepoint.py:3-8` (use cases), `:191-192` (right window), `:474-489` (segment-wide statistics), `:522-600` (`create_regime_indicators`)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** Inline probe (a level shift at t=60, default window=8):
```
changepoints on full series: [60]
is_regime_change[60..64] = [0, 1, 1, 1, 1]
known at t=61: []   t=64: []   t=68: [60]   t=72: [60]
```

**Observation**: Detection compares `mean(arr[i-w:i])` with `mean(arr[i:i+w])` (`:191-192`). A change at i is knowable only at i+w. `create_regime_indicators` nevertheless sets `is_regime_change=1` at i+1…i+4. `regime_labels` and the one-hot columns come from whole-segment statistics (`:474-489`), i.e. from future rows. The module docstring advertises "Creating regime indicators as features" and "Training models on post-changepoint data only" (`:5-6`). Neither leakage-related word appears anywhere in the module (`grep -n -i "lookahead\|future\|leak"` hits only "offline" in a reference title).

**Reasoning**: A leakage-prevention library ships a feature constructor that leaks by construction. Models using these features will look better in backtests than live.

**Options**: A. Add an online mode: detection at t uses data ≤ t; features at t use only changepoints detected by t (a detection lag of w); labels come from trailing statistics. B. Keep the offline mode but rename it (`*_offline`), warn in the docstrings, and remove "as features" from the use cases. C. Status quo.
**Recommendation**: B immediately, A as a feature.

---

### CVG-15: #58: CrossFitCV/cross_fit_residualize overclaim debiasing; wording proposed

**Axis:** Domain methodology
**File(s):** `src/temporalcv/cv.py:1368,1374-1379` (CrossFitCV); `:1704-1707,1747-1748` (cross_fit_residualize, the same overclaim, not named in #58)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** arXiv:1608.00060 (Chernozhukov, Chetverikov, Demirer, Duflo, Hansen, Newey & Robins), abstract, read today: "this regularization bias can be removed by solving auxiliary prediction problems via ML tools. Specifically, we can form an orthogonal score … In order to avoid overfitting, our construction also makes use of the K-fold sample splitting, which we call cross-fitting." Issue #58 cites a forest PLR fit with bias +0.746 on a true effect of 2 in the consumer repository. I did not re-run that.

**Observation**:
- `CrossFitCV` claims "This eliminates regularization bias by ensuring predictions are NEVER made on training data" (`:1374-1375`), under a [T1] tag.
- `cross_fit_residualize` claims "the nuisance estimation bias cross-fitted away" (`:1706-1707`).
- The class one-liner says "debiased out-of-sample predictions" (`:1368`).

**Reasoning**:
- Cross-fitting removes own-observation (overfitting) bias.
- Neyman orthogonality removes the *first-order* effect of nuisance error, i.e. regularization bias, given rate conditions.
- Neither guarantee is established for *forward-only* folds on dependent data. Chernozhukov et al. analyse random K-fold splits of iid samples. So the [T1] tag overstates; the temporal adaptation should be [T2].

**Options**: A. Adopt the wording below in both places. B. Adopt #58's shorter proposal. C. Status quo.
**Recommendation**: A. Proposed docstring for `cv.py:1368-1379`:

> Temporal cross-fitting for out-of-fold predictions.
>
> For each fold k, a model trained only on data before fold k (minus `extra_gap`) predicts fold k, so no observation is ever predicted by a model that saw it. This removes the own-observation (overfitting) bias of in-sample nuisance predictions. Cross-fitting does **not** remove regularization bias: in Double ML that is handled by a Neyman-orthogonal score, together with sufficiently fast nuisance convergence rates (Chernozhukov et al. 2018). Unlike the random K-fold cross-fitting analysed there, every fold here is trained on earlier data only, so fold 0 receives no prediction.
>
> Knowledge Tier: [T1] Cross-fitting removes own-observation overfitting bias (Chernozhukov et al. 2018). [T2] The forward-only temporal adaptation: the DML guarantees are proved for random K-fold splits of i.i.d. data and are not established for forward-only folds on dependent data.

For `cv.py:1704-1707`: "…regressing `A_resid` on `B_resid` is the partialling-out (Neyman-orthogonal) estimator. Out-of-fold residuals remove own-observation overfitting bias; orthogonality makes the estimate insensitive to first-order nuisance error, which still requires adequate nuisance convergence rates." Change the tier at `:1747-1748` to "[T1] partialling-out (Robinson 1988); [T2] forward-only cross-fitting".

---

### CVG-16: #57: add a separate buffered cross-fitting contract (Option 1)

**Axis:** API design
**File(s):** `src/temporalcv/conformance.py:41-163`; `src/temporalcv/cv_financial.py:182-257,260-462`; `tests/test_conformance_all.py:1-20,66-72,115-126`
**Severity:** fix-recommended
**Confidence:** medium
**Evidence:**
- `probe_purged.py`: `PurgedKFold(n_splits=5, purge_gap=5, embargo_pct=0.0)`, n=1000, excludes exactly 5 rows before and 5 after every test block, and each row is tested exactly once. That is the neighbours-left-out geometry.
- arXiv:1712.09988 (Semenova, Goldman, Chernozhukov & Taddy), abstract: a "cross-fitting method we design for weakly dependent time series and panel data … 'leaves out the neighbors' when fitting nuisance components".
- arXiv:2411.10009 (Ballinari & Wehrli): the abstract extends DML "from an i.i.d. to a time series setting" but does not state the splitting scheme. I did not read the body.
- Gonçalves et al., Dallas Fed WP 2616: **not verified**.

**Observation**: The forward-only contract asserts `max(train) < min(test)` (`conformance.py:104-107`). The test suite asserts that `PurgedKFold`/CPCV fail it "by design" (`test_conformance_all.py:115-126`). No contract checks what the purged K-fold *does* promise.

**Reasoning**: The two contracts suit different estimands.
- *Forecast evaluation*: the estimand is the loss of a model deployed at origin t. That needs forward-only.
- *Nuisance estimation for an orthogonal score under weak dependence (β-mixing)*: future data is not leakage, provided dependence has decayed across the buffer. That needs disjointness, a partition, and a two-sided buffer.

Folding both into one checker with a mode (Option 2) blurs a crisp contract. Leaving it (Option 3) leaves the purged family with only negative conformance.

**Options**:
- A (Option 1). Add `check_buffered_cross_fitter(splitter, *, buffer)` asserting:
  - test folds partition the rows (each tested exactly once);
  - disjointness;
  - no training row within `buffer` of any test row on either side;
  - determinism;
  - `get_n_splits` consistency.

  Add a `two_sided_buffer` field to `TemporalTags`, and document which problems each contract suits, with the mixing and buffer-growth caveat.
- B (Option 2). A mode on `check_temporal_splitter`.
- C (Option 3). Leave it.

**Recommendation**: A. Caveats:
- `PurgedKFold`'s default `embargo_pct=0.01` makes the buffer asymmetric, and CVG-12 changes how the embargo composes. The contract should therefore check `min(before, after) >= buffer`, not equality.
- `CombinatorialPurgedCV` tests each row C(N−1,k−1) times, so it does not satisfy the partition clause and needs its own clause.

---

### CVG-17: Conformance checks are `assert`s; `python -O` passes a lookahead splitter

**Axis:** Security+safe defaults
**File(s):** `src/temporalcv/conformance.py:76-163,179-196,229-257` (every invariant is an `assert`)
**Severity:** minor-observation
**Confidence:** high
**Evidence:** `conf_O.py` uses a splitter that trains on rows 30–59 and tests on 0–29:
```
python conf_O.py     -> AssertionError: Lookahead fold 0: lookahead — max(train)=59 >= min(test)=0.
python -O conf_O.py  -> check_temporal_splitter PASSED a lookahead splitter
```

**Observation**: The module calls itself "the contract", and downstream dml_ts gates on it (`:3-7`). Under `-O`/`PYTHONOPTIMIZE` every check vanishes and returns `None`, which means "conforms".

**Reasoning**: sklearn's `check_estimator` has the same property, so this is common practice. But a CI job run with `-O` would silently certify broken splitters.

**Options**: A. Replace `assert cond, msg` with a `_require(cond, msg)` helper that raises `AssertionError`. B. Document it. C. Status quo.
**Recommendation**: A. It is a mechanical change with no API change.

---

### CVG-18: Volatility estimators use future data; `EWMAVolatility.adjust` is dead

**Axis:** Domain methodology
**File(s):** `src/temporalcv/metrics/volatility_weighted.py:132-135` (back-fill), `:150-158,169-171` (`adjust` unused; full-sample mean), `:227-238` (in-sample GARCH; warnings silenced within `catch_warnings`)
**Severity:** minor-observation
**Confidence:** high
**Evidence:** Code reading. `volatility[: first_valid[0]] = volatility[first_valid[0]]` is commented "Forward-fill" but back-fills. `mean_val = np.mean(values)` is the whole-series mean. `self.adjust` is never read.

**Observation**:
- The first window//2 rolling estimates borrow a later value.
- EWMA centres on the full-sample mean.
- GARCH parameters are fitted on the whole series, and convergence warnings are suppressed. That suppression is scoped (`:233-235`), not the blanket filter the seed note described.

**Reasoning**: As *evaluation weights* the lookahead is mild. It still matters if users feed these into features, and the dead `adjust` parameter misleads.

**Options**: A. Use trailing-only estimators: an expanding mean for EWMA centring and NaN or SKIP for the warm-up. Implement or remove `adjust`. Surface GARCH non-convergence as a warning. B. Document. C. Status quo.
**Recommendation**: A.

---

### CVG-19: Horizon-consistency guardrail fails the random-walk oracle (fixed ratio 2)

**Axis:** Domain methodology
**File(s):** `src/temporalcv/guardrails.py:352-430`
**Severity:** minor-observation
**Confidence:** high
**Evidence:**
```
random-walk ORACLE MAE_h ~ sqrt(h): h=1..4 passed=True (1.72); h=1..8 passed=False (2.19); h=1..12 passed=False (2.57)
AR(1) phi=0.9 ORACLE h=1..12: passed=True avg_ratio=1.92
```

**Observation**: The check fails if mean(MAE_h/MAE_1) > 2, with no reference to how error should grow with h (σ_h² = σ²Σφ^{2j}; √h for a random walk).

**Reasoning**: It flags optimal forecasts on persistent series at longer horizons, the library's core use case.

**Options**: A. Compare against the AR(1)-implied growth from `validators.theoretical_ar1_mse_bound`, or report the ratio without failing. B. Scale `max_ratio` with the number of horizons. C. Status quo.
**Recommendation**: A.

---

### CVG-20: Blocked/TSCV: trailing rows never tested; `min_train_size` not enforced

**Axis:** Correctness
**File(s):** `src/temporalcv/cv.py:1297,1327-1333` (BlockedTimeSeriesCV); `:1082-1095,1120-1121` (TimeSeriesCrossValidator)
**Severity:** minor-observation
**Confidence:** high
**Evidence:**
```
BlockedTimeSeriesCV(n_splits=3, block_size=20), n=119: last tested index=99; rows 100..118 tested? False
TimeSeriesCrossValidator(n_splits=5, gap=10, min_train_size=16), n=100: train sizes [10, 26, 42, 58, 74]
```

**Observation**: `n_blocks = n // block_size` silently discards the *most recent* `n mod block_size` rows. TSCV's up-front check (`:1088`) ignores `n_splits·test_size`, and the per-fold fix-up (`:1120-1121`) cannot raise train size above `train_end`. So the first fold trains on 10 < 16 rows.

**Reasoning**: In forecasting the newest data matter most. A silently undersized first fold biases fold-averaged scores.

**Options**: A. Anchor blocks at the end (drop the oldest remainder), and raise when a fold's train size is below `min_train_size`. B. Document. C. Status quo.
**Recommendation**: A.

---

### CVG-21: SPEC drift: WFCV default window, no purge/embargo section, stale amendments

**Axis:** Big-picture coherence
**File(s):** `SPECIFICATION.md:3-6,386-390,474-479,583-589`; `src/temporalcv/cv.py:687`; `src/temporalcv/regimes.py:180-185`
**Severity:** minor-observation
**Confidence:** high
**Evidence:**
- SPEC:388 lists the `window_type` default as "sliding" with "Sliding window for stationarity"; the code default is `"expanding"` (`cv.py:687`).
- SPEC:476-478 has "HIGH: rolling_vol >= percentile_67"; the code uses `vol <= vol_high → MED` (`regimes.py:182-185`).
- `grep -n -i "purg\|embargo\|CPCV" SPECIFICATION.md` hits nothing.
- The amendment history ends 2025-12-23/31 (`:585-589`).

**Observation**: The SPEC claims to "freeze all parameters, thresholds, and mathematical definitions" (`:6`). It has no section for cv_financial (purge, embargo, CPCV), CrossFitCV, `gate_residual_diagnostics`, `gate_theoretical_bounds` or `run_gates_stratified`. 2.2.0 changed the embargo semantics with no amendment. The Amendment Process points to `AI_CONTEXT.md`, which is not in the repo.

**Reasoning**: The authoritative document no longer governs the behaviour it claims to freeze.

**Options**: A. Add §5.4 Purged CV (purge band, embargo origin and rounding, CPCV split/path counts), §1.5–1.7 for the residual, theoretical-bounds and stratified gates, and fix §5.1. B. Downgrade the SPEC's status line. C. Status quo.
**Recommendation**: A.

---

### CVG-22: Metric edge cases: silent 0.0/NaN, doc-vs-code sign, PR-AUC interpolation

**Axis:** Correctness
**File(s):** `src/temporalcv/metrics/asymmetric.py:290,354-358`; `src/temporalcv/metrics/core.py:369-373,212-214`; `src/temporalcv/persistence.py:617-618,633-634`; `src/temporalcv/metrics/event.py:536-551`
**Severity:** minor-observation
**Confidence:** high (items 1–3); medium (item 4)
**Evidence:**
```
compute_directional_loss(pred=0, actual=+1) -> 1.0     (doc: "either is zero incur zero loss")
compute_mase(..., naive_mae=nan) -> nan                 (guard `naive_mae <= 0` is False for NaN)
compute_direction_accuracy(empty) -> 0.0 ; all-zero actuals -> 0.0
```

**Observation**:
1. The directional loss docstring contradicts the code. The code (`pred_sign <= 0`) is the sensible one.
2. A NaN `naive_mae` propagates silently; `compute_mape`'s ε=1e-8 turns a zero actual into a percentage error of order 1e10.
3. `compute_direction_accuracy` returns 0.0, not NaN, for undefined inputs.
4. PR-AUC uses trapezoidal interpolation from an artificial (0, baseline) point (`event.py:536-547`). Linear interpolation in PR space is known to be optimistic (Davis & Goadrich 2006, ICML; not re-read). Ties in scores are broken by `argsort` order.

Checked and **correct**:
- pinball loss (`quantile.py:132-139`);
- interval/Winkler score (G&R 2007 eq. 43, `:350-364`);
- coverage;
- LinEx (Varian/Zellner form with e = actual − pred; a>0 makes under-prediction exponential, as documented);
- Sharpe;
- MASE for the one-step non-seasonal case;
- `coverage_gap` sign: empirical − target everywhere (`conformal.py:1258,1586`).

**Reasoning**: Each issue is small. Together they are silent-failure patterns in a library whose principle is "never fail silently".

**Options**: A. Fix the docstring in item 1; raise on non-finite `naive_mae`; return NaN with a warning in item 3; switch to step-wise average precision in item 4. B. Document. C. Status quo.
**Recommendation**: A.

---

### CVG-23: Clone fallback reuses the model (state carry-over); ValueErrors → NaN

**Axis:** Code quality
**File(s):** `src/temporalcv/gates.py:221-233`; `src/temporalcv/cv.py:1943-1947,2319-2322,2428-2431,2469-2472` vs `:1611-1616,1797-1803` (deepcopy); `src/temporalcv/diagnostics/sensitivity.py:196-200,220-222`
**Severity:** minor-observation
**Confidence:** medium (code reading; no stateful-model probe run)
**Evidence:** `_clone_model` returns `model` itself on `TypeError`. `walk_forward_evaluate`, `NestedWalkForwardCV` and `gap_sensitivity_analysis` do the same. `CrossFitCV.fit_predict` and `cross_fit_residualize` deep-copy instead. `gap_sensitivity_analysis` turns *any* `ValueError`, including one from the user's model, into a NaN metric.

**Observation**: There are two cloning policies in one package.

**Reasoning**: For a non-clonable stateful learner, `gate_signal_verification` reuses one object across the real-target run and all shuffles. Memory of the real y leaks into the shuffled fits, which biases the p-value.

**Options**: A. One helper: clone, then deepcopy, then raise. Narrow the `except` in `gap_sensitivity_analysis` to the splitter's own error. B. Document. C. Status quo.
**Recommendation**: A.

---

### CVG-24: Gap = h + extra_gap is exact and conservative by one; sklearn interop sound

**Axis:** Domain methodology
**File(s):** `src/temporalcv/cv.py:767-810`; `src/temporalcv/gates.py:1026-1038`; `src/temporalcv/cv_financial.py:83-179`; `SPECIFICATION.md:87-112,392-398`
**Severity:** accepted-as-design
**Confidence:** high
**Evidence:**
- `probe_splitters.py` §1: 1,235 valid `WalkForwardCV` configurations (n ∈ {7,20,53,100}, k ≤ 8, h ∈ {None,1,3}, extra_gap ∈ {0,2}, test_size ∈ {1,4,9}, both window types) gave **0** violations of `test[0] − train[-1] − 1 == horizon + extra_gap`, contiguity and order.
- TSCV excludes exactly `gap + purge_length` rows.
- §5: `cross_val_score` and `GridSearchCV` work for all seven splitters. `clone(splitter)` raises `TypeError` exactly as it does for sklearn's own `KFold`/`TimeSeriesSplit` (checked), so that is not a defect.

**Observation**: A training target y_i realised at i+h is known at origin t when i ≤ t−h. So h−1 excluded rows suffice; the library excludes h. `gate_temporal_boundary`, `estimate_purge_gap` (h for an overlap |i−j|<h) and SPEC use the same convention.

**Reasoning**: The convention is conservative by one row and consistent across modules. That is a defensible choice.
**Options**: A. Keep it, and say "conservative by one" in SPEC §1.4 instead of "minimum safe". B. Switch to h−1, which breaks every fold geometry.
**Recommendation**: A.

---

### CVG-25: `gate_synthetic_ar1` / `gate_temporal_boundary` are sound for narrow uses

> **Note, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), E7).** Confirmed. The Gemini audit objected that `gate_synthetic_ar1` has no horizon and so misses h-step leaks (G04:166). Its ratios are the exact values (1.3793, 1.8580, 2.3963 at h = 2, 4, 8). But a horizon-aware version with the same tolerance misses the one-row peek that this gate HALTs in 100% of runs. The current gate catches peeks of 2 and 4 rows, not 8, which lies beyond `n_lags=5` (`evidence/gates/e7b_synthetic_ar1_horizon.py`). No change.

**Axis:** Domain methodology
**File(s):** `src/temporalcv/gates.py:718-889,988-1056`
**Severity:** accepted-as-design
**Confidence:** high
**Evidence:**
```
Ridge          gate_synthetic_ar1: PASS ratio 1.041
PeekNextRow    gate_synthetic_ar1: HALT ratio 0.011   (predict() reads the next row of its batch)
```

**Observation**: The gate generates its own Gaussian AR(1) and lag matrix. The σ√(2/π) bound is therefore exact for the oracle. The only way to beat it is lookahead *inside the estimator or pipeline*, such as centred smoothing or batch-transductive predict. The 1.5 tolerance is very loose but keeps false HALTs at essentially 0. `gate_temporal_boundary` is pure arithmetic, and its gap convention is consistent with CVG-24 for valid inputs. Its missing input validation is CVG-26. Note: SPEC §1.3 justifies φ=0.95 as "typical of financial data", which is irrelevant to what the gate tests.

**Reasoning**: These are sound, narrow pipeline checks. They are the right shape for "leakage" gates because they compare against a known bound.
**Options**: A. Keep; document that `gate_synthetic_ar1` tests the *estimator/pipeline*, not the user's data. B. Remove.
**Recommendation**: A.

---

### CVG-26: `gate_temporal_boundary` PASSes negative/zero h and extra_gap; doc signature wrong

**Axis:** Security+safe defaults
**File(s):** `src/temporalcv/gates.py:988-1056` (no `raise` in the body); `docs/api/gates.md:265-285`; old records `docs/audits/codex-audit-claude-sonnet-2026-01-05.md:1130,1206`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** Inline probe (dev313):
```
train_end=99 test_start=100 horizon=5 extra_gap=-5  -> PASS | Gap 0 >= required 0      (adjacent folds, h=5)
train_end=99 test_start=100 horizon=0               -> PASS | Gap 0 >= required 0
train_end=99 test_start=100 horizon=-3              -> PASS | Gap 0 >= required -3
train_end=99 test_start=50  horizon=-100            -> PASS | Gap -50 >= required -100  (test starts INSIDE train)
horizon=None                                        -> TypeError: unsupported operand type(s) for +: 'NoneType' and 'int'
gate_temporal_boundary(99, 110, horizon=5, gap=2)   -> TypeError: unexpected keyword argument 'gap'   (the documented kwarg)
gate_temporal_boundary(99, 104, 5)                  -> HALT "Gap 4 < required 5"  (doc rule 104 >= 99+5 says OK)
```
The splitters, by contrast, validate: `WalkForwardCV(extra_gap=-3)` → "extra_gap must be >= 0"; `horizon=0` → "horizon must be >= 1"; `CrossFitCV(extra_gap=-3)` and `TimeSeriesCrossValidator(gap=-3)` also raise.

**Observation**:
- The function computes `required_gap = horizon + extra_gap` and `actual_gap = test_start_idx - train_end_idx - 1`, and compares them (`:1026-1055`). It validates nothing.
- A negative `extra_gap` cancels the horizon, and a non-positive `horizon` is accepted, so a test block that overlaps training can PASS.
- `horizon=None` fails with a bare arithmetic TypeError, not a ValueError naming the parameter.
- Old record 6.2 ("negative extra_gap") is **resolved for the splitters but still open for this gate**. Old record 6.3 ("horizon=None unchecked") is **still open**: it fails loudly, but without a diagnostic.
- `docs/api/gates.md:265-285` documents the fourth parameter (`:270`) as `gap`; the real name is `extra_gap` (`gates.py:992`).
- Both the API page (`:285`) and the docstring (`gates.py:1020`) state the rule `test_start_idx >= train_end_idx + horizon + extra_gap`, but the code requires one more row. The code's rule matches WalkForwardCV and CVG-24 (a `WalkForwardCV(horizon=5)` fold passes the gate). The prose is lax by one, so a user who follows it gets an unexpected HALT, not a leak.
- No test covers invalid inputs (`grep` of `tests/test_edge_cases.py:279-289`, `tests/test_cv.py:538-544`).

**Reasoning**: This is the library's explicit boundary check. Silently PASSing a contradictory configuration ("h=5 with extra_gap=-5", or a negative horizon) violates the package's own "fail loudly" principle, at exactly the point where a user asks "is my split safe?".

**Options**: A. Validate at entry: all four values must be integers; `horizon >= 1`; `extra_gap >= 0`; `test_start_idx > train_end_idx`. Raise `ValueError` naming the parameter, matching the splitters' messages. Fix the docstring and API-page rule to `test_start_idx >= train_end_idx + horizon + extra_gap + 1` (equivalently `actual_gap = test_start − train_end − 1 >= horizon + extra_gap`), and rename `gap` to `extra_gap` in `docs/api/gates.md`. B. Return HALT instead of raising on invalid inputs. C. Status quo.
**Recommendation**: A, plus invalid-input tests.

---

### CVG-27: Signal gate: n_shuffles=19 can never HALT (warning says it can); inputs unchecked

**Axis:** Correctness
**File(s):** `src/temporalcv/gates.py:515-536` (defaults and warning), `:540-551` (block size), `:622-623` (p-value), `:666-668` (`pvalue < alpha`); old record `docs/audits/gemini-critique-declarative-dancing-quiche.md:20`
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** Inline probes (dev313; Ridge on AR(1) with φ=0.95, X = y_{t−1}):
```
n=300 strong signal n_shuffles=19: PASS p=0.0500   (no warning emitted)
n=300 strong signal n_shuffles=20: HALT p=0.0476
n_shuffles=0  -> PASS (RuntimeWarning: Mean of empty slice)      n_shuffles=-5 -> HALT (p = 1/(1-5) = -0.25)
alpha=1.5     -> HALT                                             alpha=0.0     -> PASS
defaults, block perm: n=8 PASS p=0.545 (block 2, 4 blocks, 24 distinct orders); n=12 PASS; n=16 PASS p=0.129;
                      n=20 PASS p=0.149; n=30 HALT p=0.0099; n=50 HALT p=0.0099
```

**Observation**: The old record ("defaults … make it mathematically impossible to achieve significance at α=0.05") is **resolved for the current defaults**:
- `method="permutation"` with `n_shuffles=None` resolves to 100 (`:516-520`), so the minimum p is 1/101 ≈ 0.0099 < 0.05;
- `strict=True` raises it to 199 (min p 0.005);
- `method="effect_size"` still defaults to 5 shuffles, but it compares a ratio to a threshold and reports no p-value.

Three residual defects remain:
1. **Off-by-one in the power warning.** HALT requires `pvalue < alpha` (strict, `:668`). The warning fires only when `n_shuffles < 19` (`:527`), and it advises "Use n_shuffles >= 19 for p < 0.05, or n_shuffles >= 99 for p < 0.01" (`:533`). With 19 shuffles the minimum p is exactly 0.05, so the gate can **never** HALT at α=0.05, and it does so silently: a strong-signal model PASSes with p=0.0500. With 99 shuffles the same holds at α=0.01. The bounds should read ≥ 20 and ≥ 100. In general, significance is reachable only when `1/(n_shuffles + 1) < alpha`, and the warning should test that condition instead of a hard-coded 19.
2. **No validation.** `n_shuffles <= 0` produces an empty-mean PASS or a negative p-value HALT. `alpha` outside (0, 1) is accepted and produces an always-HALT or never-HALT gate.
3. **Small n.** No minimum-n guard exists. With n=8, block size round(8^(1/3)) = 2 gives 4 blocks and only 24 distinct block orders. 100 draws with replacement include the identity order about 4 times, and each identity draw counts as "at least as good", so in expectation p ≥ (1+100/24)/101 ≈ 0.051. HALT is reachable only if no identity order is drawn, which has probability (23/24)^100 ≈ 1.4%. Phipson & Smyth's exact correction for few distinct permutations is not applied. In the probe, n ≤ 20 never HALTed on strong signal, and n ≥ 30 did.

**Reasoning**: The defaults now work, but the library's own guidance (the warning text) tells users that a 19-shuffle run is adequate when it cannot reject. Invalid inputs silently flip the verdict. Under CVG-03 the verdict is itself mis-labelled, but the mechanics should still be right.

**Options**: A. Validate `n_shuffles >= 1` and `0 < alpha < 1`. Warn, or raise under `strict`, when `1/(n_shuffles + 1) >= alpha`, i.e. when significance is unreachable; this replaces the hard-coded 19. Return SKIP when the number of distinct block orders is below about 1/alpha, or enumerate all orders (exact test). B. Fix the warning text only. C. Status quo.
**Recommendation**: A.

---

## Coherence hunt: end-to-end trace of the #38 embargo

I traced the #38 change (commit `0eefea3`, release 2.2.0) through the code, tests, docs, examples, CHANGELOG and SPEC. Seams, in pipeline order:

1. **Code vs. its own claim of canonicity.** `_apply_purge_and_embargo` (`cv_financial.py:227-246`) starts the embargo at `test_end+1` and unions it with the purge band. The docstring calls it the "De Prado one-sided embargo" (`:203`), and the CHANGELOG calls it "canonical De Prado" (`:69`). AFML Snippet 7.3 starts the embargo after the test labels' end (`maxT1Idx`), *additive* to purging, and floors the count (CVG-12). With `purge_gap=5`, n=200 and `embargo_pct ∈ {0.01, 0.02}` the embargo is a no-op (train sizes identical).
2. **Tests encode the non-canonical semantics.** Every embargo unit test uses `purge_gap=0` (`tests/test_cv_financial.py:196-201,446,698-699,718-719`). The property invariant checks the band `[end+1, end+n_embargo]` (`tests/property/test_financial_cv_invariants.py:437-449`), i.e. the overlapping definition. The parity docstring knowingly calls configs with `n_embargo <= purge_gap` "purge-masked" (`tests/test_purged_base_class_parity.py:16-19`). No test compares against an AFML reference.
3. **Migration notes omit the default configuration.** CHANGELOG 2.2.0 Migration (`:114-119`) lists only CPCV, `PurgedKFold(shuffle=True)` and `PurgedWalkForward` as changed. But the *default* `PurgedKFold(n_splits=5)` (embargo 0.01, unshuffled) changed too, because the pre-test half of the old symmetric embargo was removed and int became ceil. I ran the pre-#38 implementation (`git show 0eefea3^:src/temporalcv/cv_financial.py`) side by side:
   ```
   {'n_splits': 5}                                  identical: False  old [790,780,780,780,790] new [790,790,790,790,800]
   {'n_splits': 5, 'purge_gap': 5}                  identical: False  old [790,780,780,780,790] new [790,785,785,785,795]
   {'n_splits': 5, 'purge_gap': 5, 'embargo_pct': 0.015} identical: False
   {'n_splits': 5, 'embargo_pct': 0.0}              identical: True
   ```
   The parity file regenerated exactly this digest (`("PurgedKFold(n_splits=5)", 120, …)` at `tests/test_purged_base_class_parity.py:40-41`), so the change was known but not reported to users.
4. **Floating-point ceil.** The CHANGELOG (`:84-85`) motivates `ceil` with `0.009·100`. Its side effect is unmentioned: `0.07·100 = 7.000000000000001 → 8` rows (`cv_financial.py:236`).
5. **Rendered docs never received the corrected docstrings.** `docs/index.rst:75` includes `api/cv_financial`, which is a hand-written page with no autodoc.
   - It describes the embargo as "Additional percentage of samples removed after test set" (`docs/api/cv_financial.md:14`), with no per-run, ceil or purge-masking semantics.
   - Its examples call `cv.split(X, y, times=timestamps)` (`:32,91`); the signature is `split(X, y=None, groups=None)`, so this is a TypeError.
   - Its PurgedWalkForward example sets `embargo_pct=0.01` (`:57-61`), which #38 made a documented no-op.
   - References are "Chapter 7" only (`:99`). CPCV is ch. 12.
6. **Guide and example use parameters that do not exist.**
   - `docs/guide/algorithm_decision_tree.md:82-86` builds `PurgedKFold(n_splits=5, embargo_days=5, pct_embargo=0.01)` (TypeError), and its table at `:54` lists `embargo`, `pct_embargo`.
   - `examples/06_financial_cv.py:326-328` advises "embargo_days: At least equal to your prediction horizon", which conflates the embargo with the purge gap and names a non-existent parameter.
   - Doc breakage in general is auditor D's; these are the #38-specific instances.
7. **Docstring citations.** `PurgedKFold` cites "Chapter 7.3" (`cv_financial.py:288`; §7.3 is "Why K-Fold CV Fails"), and CPCV cites "Chapter 7.4" (`:496`; CPCV is §12.4). The module reference list (`:23-26`) includes López de Prado & Lewis (2019) on false-strategy detection, which does not concern CV.
8. **SPEC is silent.** SPECIFICATION.md has no purge, embargo or CPCV section, and its amendment history stops at 2025-12-31 (CVG-21). The 2.2.0 semantic change to a "frozen" behaviour therefore has no spec record.
9. **Conformance.** `tests/test_conformance_all.py:63-66` correctly documents the PurgedWalkForward embargo as a structural no-op. This seam is coherent.

Net: the code change fixed a real interior-boundary leak. The *story* around it ("canonical", "configs with embargo_pct=0 byte-identical; these three classes changed") is incomplete in three places: the embargo origin, the default `PurgedKFold`, and the rendered docs.

## Coverage notes (parts of scope without a separate finding)
- `regimes.py`: `classify_volatility_regime` is trailing and documented; its outcome-selection caveat is in CVG-02. `classify_direction_regime` is correct.
- `validators/theoretical.py`: the AR(1)/AR(2) MSE bounds and the Gaussian MAE conversion match the formulas (`:61-163`). The Gaussian assumption is documented there (the misuse is in CVG-08).
- `validators/numeric.py`: read only via signatures; see "What I didn't look at".
- `guardrails.py`: covered by CVG-09 and CVG-19. `check_minimum_sample_size` and `check_stratified_sample_size` are plain heuristics tagged [T3], which is fine.
- `walk_forward_evaluate` and `cross_fit_residualize`: correct fold mechanics; claims are in CVG-15 and cloning in CVG-23.
- `PurgedWalkForward`: geometry and fail-loud behaviour verified by reading; the embargo no-op is documented.

## Open questions
1. Does dml_ts's original `TimeSeriesCrossValidator` also grow its "sliding" window (CVG-05)? If it does, dml_ts results that used `expanding=False` were expanding-window results.
2. Was the overlapping embargo (CVG-12) a deliberate design ("embargo measured from the test end"), or an unnoticed departure? The parity docstring's "purge-masked" wording suggests the former. If so, the "canonical" claim must go.
3. Should `gate_signal_verification` keep its name and enum for backward compatibility, with a new leakage gate added beside it, or be renamed in 3.0 (which #39 already targets)?
4. Gonçalves et al. (Dallas Fed WP 2616) is cited in #57; I could not verify it.

## What I didn't look at
- `metrics/event.py`: the Brier decomposition was not verified numerically (BS = REL − RES + UNC is exact only when forecasts within a bin are equal; Stephenson et al. 2008, not checked). Calibration helpers were not read.
- `metrics/financial.py`: only Sharpe was read. Max drawdown, Calmar, profit factor and information ratio were not checked.
- `diagnostics/influence.py` (DM influence) was not read. `validators/numeric.py` was not read beyond signatures.
- `changepoint.detect_changepoints_pelt` (ruptures path) and `get_segment_boundaries` were not exercised.
- `NestedWalkForwardCV`'s randomized-search path (`param_distributions`) and its `extra_gap=None` handling were not exercised. `regimes.compute_stratified_metrics` was not read.
- AFML purge and embargo semantics were checked against public transcriptions of the snippets and the Wiley table of contents, not the book's text. Künsch (1989) was not read (CVG-03 citation note). I did not re-run the consumer simulations behind #57 and #58.
- The Monte Carlo used one model (Ridge), n=200, and one feature. It did not cover non-linear models, multi-feature designs or n_cv_splits ≠ 3. HALT rates for legitimate signal depend on these. The null-size conclusion (≤ 5%) is robust within the tested φ grid only.
- Test-suite runs: I ran no repository tests (the main thread does). All claims rest on probes in `$S/B/` and code reading.
