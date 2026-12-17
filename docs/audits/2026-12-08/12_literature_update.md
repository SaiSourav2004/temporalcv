# Literature update — temporalcv audit 2026-12-08
> Scope: the primary literature behind each statistical method temporalcv implements or cites, with weight on 2018–2026 and especially 2023–2026. The nine areas are online/time-series conformal, HAC/HAR, forecast comparison, time-series CV, purged CV and backtest overfitting, leakage, block bootstrap, time-series DML/cross-fitting, and forecast metrics. Also covers citation hygiene in `src/temporalcv`, `docs/knowledge`, `docs/api`, `SPECIFICATION.md`, README and tutorials. · Commit: 55b87d9 · Auditor: Claude (subagent F) · Method: about 120 references resolved against Crossref (DOI) or the arXiv API by a script, 2026-12-08. Primary text read for 11 of them (PDF→text or research-kb chunks) and abstracts for about 15 more; 11 research-kb queries. Code claims were checked by reading at this commit. 8 targeted simulations ran in the `dev313` venv. Scripts are in the scratch directory `$S/F/` (written `F/` below; ephemeral).

## Summary
**Headline:** four methods that cite a paper compute something that paper does not:
- the self-normalized DM/CW test;
- the Giacomini–White test;
- the CRPS;
- the wild-cluster-bootstrap interval.

The literature gives a concrete repair for each (LIT-01). The "adaptive conformal" class goes further: it runs the unscaled quantile tracker of Angelopoulos, Candès & Tibshirani (2023) under Gibbs & Candès's name, so its coverage depends on the units of y (LIT-02).

Since 2023 the literature has moved on four fronts:
- conformal: past fixed-step ACI, to scaled quantile tracking, decaying steps and parameter-free methods;
- t-tests: past truncated-kernel HAC, to fixed-b and EWC (Lazarus et al. 2018, 2021);
- bootstrap: past n^(1/3) block lengths, to Politis–White plug-ins;
- time-series DML: to buffered "neighbours-left-out" cross-fitting.

temporalcv implements none of these, and the literature supports issues #55–#58. It contradicts the library's central framing: label-permutation tests detect dependence, not leakage, and detecting leakage needs domain knowledge (Ojala & Garriga 2010; Kaufman et al. 2012). Yet the README and the tutorial sell the shuffled-target gate as "leakage detection" and "the definitive leakage detector" (LIT-05).

Citation hygiene is weak:
- 14 citations are wrong or misattributed; two name the wrong authors or the wrong journal.
- 3 of about 208 author–year lines in `src/` carry a DOI or arXiv id, and `SPECIFICATION.md` and `mathematical_foundations.md` carry none.
- 11 `[T2]` tags cite an internal project (myga-forecasting) that no reader can inspect.

Most correctness defects here were also found independently by the STAT (04) and CVG (05) auditors. This file adds the primary-source basis and the 2023–2026 options for each.

## Findings index
| ID | Severity | Confidence | One-line summary |
|---|---|---|---|
| LIT-01 | blocker | high | Four methods compute something other than the paper they cite (SN DM/CW, GW, CRPS, wild CI) |
| LIT-02 | blocker | high | "Adaptive conformal" is the unscaled quantile tracker; adopt α-space ACI or scaled tracking (#55) |
| LIT-03 | fix-recommended | high | `BellmanConformalPredictor` shares only BCI's name; [T1] tier and guarantee do not transfer |
| LIT-04 | fix-recommended | high | No fixed-b/EWC (#56); DM at h>1 uses Bartlett at h−1, not DM's window; size 7–10% |
| LIT-05 | blocker | high | Gates are sold as leakage detection; the literature says permutation tests detect signal |
| LIT-06 | fix-recommended | high | n^(1/3) block length is a rate cited as an optimal rule; Politis–White is 2–5× larger |
| LIT-07 | fix-recommended | high | MC-SS selects cases by realized outcome (forecaster's dilemma); use proper weighted scores |
| LIT-08 | fix-recommended | medium | #57/#58: literature uses two-sided NLO cross-fitting with a block-length buffer |
| LIT-09 | fix-recommended | medium | Many-model inference stops at Bonferroni-DM; MCS, StepM, multi-horizon SPA, PBO absent |
| LIT-10 | fix-recommended | high | 14 wrong or misattributed citations; 3 DOIs in ~208 source references |
| LIT-11 | fix-recommended | high | 11 [T2] tags rest on non-public myga-forecasting; planned citation matrix never built |
| LIT-12 | accepted-as-design | high | Walk-forward gap ≥ h, Andrews constants, HLN correction, interval score match sources |
| LIT-13 | minor-observation | medium | Tutorials say "k-fold CV shuffles … WRONG"; BHK 2018 shows k-fold valid for pure AR |

Counts: 3 blocker · 8 fix-recommended · 1 minor-observation · 1 accepted-as-design.

---

## Findings

### LIT-01: Four methods compute something other than the paper they cite

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S8).** The self-normalized critical values below (5.25 at 10%, 9.80 at 1%) are wrong. A recorded simulation (400,000 draws, n = 2,000) gives two-sided 5.316 / 6.728 / 9.997 at 10% / 5% / 1%, and Lobato's table gives 5.321 / 6.738 / 9.988 (`evidence/resolve/r3_sn_critical_values.py`). Only the 5% value, 6.74, was right.

**Axis:** Correctness
**File(s):**
- self-normalized DM/CW: `src/temporalcv/statistical_tests.py:514-525`, `:528-587`, `:835-876` (the statistic is at `:861`), `:1463-1517`;
- GW: `src/temporalcv/statistical_tests.py:1027`, `:1159-1166`;
- CRPS: `src/temporalcv/metrics/quantile.py:182`, `:221-233`;
- wild cluster bootstrap: `src/temporalcv/inference/wild_bootstrap.py:307-320`;
- spec: `SPECIFICATION.md:193-200`, `:256`, `:262-270`; `docs/api/metrics.md:664`.

**Severity:** blocker
**Confidence:** high (simulations). The GW and wild-bootstrap source statements are medium: abstract only, or DOI only (see the table).
**Evidence:** `F/sn_check.py` and `F/lit_evidence.py`, run with the dev313 venv:
```
Limit |W(1)|/sqrt(int B^2): q90=5.25 q95=6.74 q99=9.80   => squared (Lobato U): q95=45.4
n=50/200/1000: SN dm_test rejection at 5% under H0 = 0.0005 / 0.0000 / 0.0000
n=50/200/1000: SN dm_test power (sd ratio 1.5)      = 0.038 / 0.013 / 0.016
GW vs DM, iid errors, sd ratio 1.5, n=300, 300 reps: GW rejects 0.03, DM rejects 1.00
compute_crps(y=0.7, N(0,1) samples) = 0.9145 ; closed-form CRPS = 0.4216 ; ed**2/2 = 0.4182
mean compute_crps, truth sd=1: forecast sd 0.75 -> 0.9930 < forecast sd 1.00 -> 1.0014
fold stats + 5.0: estimate=5.124 CI=(-4.629, 4.637)
```

**Observation**:

| Method | Source it cites, or should | What the source specifies | What the code does | Sibling ID |
|---|---|---|---|---|
| Self-normalized DM/CW | Shao (2010) JRSSB; Lobato (2001) JASA (spec says "simulation") | Statistic √n·d̄/√V with V = n⁻²Σ S_k² (S_k the partial sums of d − d̄). Limit W(1)/√∫B², where B is a Brownian bridge. Lobato's U = t² has 95% critical value 45.4, so the two-sided 5% |t| value is 6.74 (reproduced by simulation above). | `dm_stat = d_bar / np.sqrt(var_d)` with no √n (`:861`). Critical values 2.22/3.24/1.82 (`:514-525`) have no source. The comment states the limit as W(1)²/∫W², a Brownian motion, not a bridge (`:515`; `SPECIFICATION.md:200`). | STAT-01 |
| `gw_test` | Giacomini & White (2006) Econometrica | The test function includes a constant, so H0 E[d_{t+1} \| F_t] = 0 nests the unconditional DM null (abstract: the framework "nests" unconditional tests). | Demeans d before forming Z = d·X (`:1162-1166`). The constant instrument then carries no information, so a pure mean difference is invisible. `SPECIFICATION.md:262-270` builds a "DM significant, GW not" interpretation row on this. | STAT-03 |
| `compute_crps` | Gneiting & Raftery (2007) JASA, energy form (quoted at `docs/api/metrics.md:664`) | CRPS(F, y) = E\|X − y\| − ½E\|X − X′\| | Returns `scipy.stats.energy_distance(samples, [y])`. That is √D² with D² = 2E\|X−y\| − E\|X−X′\| for a point mass, i.e. √(2·CRPS). The correct fallback after `:233` never runs. | CVG-01 |
| `wild_cluster_bootstrap` | Cameron, Gelbach & Miller (2008); MacKinnon & Webb (2017); Webb (2023) | A wild (cluster) bootstrap re-signs centred quantities, either to impose a null for a test or to centre at the estimate for an interval. Any interval must move with the estimate. | The CI is the percentiles of `mean(weights * fold_statistics)` (`:307-314`), a band around 0. Shifting all fold statistics by +5 leaves the "CI" at (−4.6, 4.6) while the estimate is 5.12. | STAT-06 |

**Reasoning**:
- **Self-normalized test.** With critical values a factor of three too small and a statistic that lacks √n, the two errors partly cancel at n≈50 and diverge as n grows. The test never rejects a true null, and its power falls with n. A user who picks `variance_method="self_normalized"` for its advertised robustness gets a test that cannot detect anything.
- **GW.** The test answers a narrower question than its docstring's H0.
- **CRPS.** √(2·CRPS) is not proper: the true distribution does not minimise it (sd 0.75 beats sd 1.0 above), so it rewards under-dispersed forecasts.
- **Wild bootstrap.** The "CI" is a null band, not an interval for the estimate.

All four are on the library's inference surface and are exported at top level.

**Options**:
- **A.** Fix each to its source:
  - SN: multiply by √n and use 6.74/5.25/9.80 (two-sided 5/10/1%), or Lobato's tabulated U values for the squared form.
  - GW: drop the demeaning and keep T·R² from regressing 1 on h_t·d_t.
  - CRPS: use E|X−y| − ½E|X−X′|, or `ed**2/2`.
  - Wild bootstrap: centre at the estimate (percentile-t or bootstrap-SE interval) or invert the test.
  
  Add a regression test per item against a closed form or an independent oracle (statsmodels, `properscoring`/`scoringrules`, arch).
- **B.** Remove the SN option and the wild-bootstrap CI until fixed; keep GW, but document it as a "pure conditional component" test.
- **C.** Status quo: the four methods keep producing wrong numbers.

**Recommendation**: A. For the SN option, also consider replacing it with Coroneo & Iacone (2020) fixed-smoothing DM (see LIT-04). It has better power than SN at similar size robustness, and it is what the post-2020 forecasting literature uses. Caveat: I read the GW abstract, not the full text (the PDF could not be retrieved), and the wild-bootstrap papers were verified by DOI only. The demeaning and interval defects are shown by simulation, not by quotation.

---

### LIT-02: "Adaptive conformal" is the unscaled quantile tracker (#55)

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), S16 and Q5).** This finding and 04 STAT-12 recommended different fixes. The owner chose α-space ACI (Gibbs and Candès 2021) for `AdaptiveConformalPredictor`, with default step 0.005 and unbounded intervals allowed; the replication target is the cited paper. The "Answer to #55" below, which proposes a scaled tracker as the default, is superseded. Scaled quantile tracking moves to the backlog.

**Axis:** Domain methodology
**File(s):**
- `src/temporalcv/conformal.py:20`, `:365-564` (update at `:514-527`; constraint 0<γ<1 at `:440`);
- `SPECIFICATION.md:366-378`;
- `docs/knowledge/mathematical_foundations.md:204-213`;
- `docs/api/conformal.md:5`, `:16-17`, `:32`.

**Severity:** blocker
**Confidence:** high
**Evidence:** The code (`conformal.py:514-527`) updates the threshold in score units:
```python
covered = error <= self._current_quantile
update = -self.gamma * self.alpha if covered else self.gamma * (1 - self.alpha)
self._current_quantile = max(0.0, self._current_quantile + update)
```
The primary texts were read, under `F/dl/`:
- **Gibbs & Candès 2021** (arXiv 2106.00170). The update is on the level: "α_{t+1} = α_t + γ(α − err_t)". The paper reports "In our experiments we will take γ = 0.005".
- **Angelopoulos, Candès & Tibshirani 2023** (arXiv 2307.16895). It defines quantile tracking, q_{t+1} = q_t + η(err_t − α). It notes that ACI is the special case acting on α_t, and that "we typically set η … as some fraction of the highest score over a trailing window B̂_t … η = 0.1B̂_t". It also notes ACI "can sometimes output infinite or null prediction sets".

`F/aci_compare.py` and `F/aci_width.py` use the setup of #55: AR(1), ρ = 0.9, oracle forecast, α = 0.05, 200 initialisation + 2000 online points, sd ×3 at the midpoint, 20 seeds.
```
scale   | temporalcv (γ=0.1)            | α-ACI (γ=0.005)  | quantile tracker η=0.1·B̂_t
0.001   | cov 0.950, post-break 0.950,  | 0.947 / 0.911    | 0.946 / 0.914
        |   half-width 24.3× oracle     |                  |
1       | cov 0.931, post-break 0.805   | 0.947 / 0.911    | 0.946 / 0.914
1000    | cov 0.729, post-break 0.498   | 0.947 / 0.911    | 0.946 / 0.914
```

**Observation**:
- The implemented rule is the quantile tracker of ACT (2023) with a fixed η = γ in the units of y.
- The docs credit it to Gibbs & Candès (2021) and call γ = 0.1 "recommended in paper"; the paper uses γ = 0.005 on α.
- Both literature rules give the same coverage at every scale. temporalcv's gives intervals 24× too wide for small-scale y and 50% coverage after a break for large-scale y.

**Reasoning**:
- `docs/api/conformal.md:16-17` and `:32` steer users to this class precisely for drift and regime shifts. That is where the unit dependence fails.
- The literature since 2021 offers four scale-free answers:
  - α-space ACI (GC 2021);
  - quantile tracking with η ∝ a trailing score scale (ACT 2023);
  - decaying step sizes η_t ∝ t^(−1/2−ε), giving both long-run and stationary convergence (Angelopoulos, Barber & Bates 2024, ICML);
  - aggregation or parameter-free variants: DtACI (Gibbs & Candès 2024, JMLR), AgACI (Zaffran et al. 2022), SAOCP (Bhatnagar et al. 2023), betting (Podkopaev, Xu & Lee 2024), UP-OCP (Liu, Dobriban & Orabona 2026, preprint).
- Gui, Barber & Ma (2026, arXiv 2611.21542, preprint) show a phase transition: asking for long-run coverage error faster than T^(−1/2) costs efficiency on i.i.d. data. Docs should promise long-run average coverage, not more.

**Options**:
- **A.** Implement true ACI on α_t with default γ = 0.005, under the current name. It is scale-free and matches the citation. It can return infinite intervals when α_t ≤ 0, which must be surfaced, not clipped silently.
- **B.** Keep the q-space update, but scale η by a trailing score scale (η = 0.1·B̂_t) and rename the class `QuantileTracker` with the ACT (2023) citation. It is scale-free and never infinite.
- **C.** Add decaying or aggregated steps (ABB 2024 / DtACI) as the default. This is the best theory but more code; MAPIE 1.6 already ships α-ACI (EXT-08).
- **D.** Status quo: coverage depends on the units of y.

**Recommendation**:
- A for the class that carries Gibbs & Candès's name.
- B as the recommended default for regime-shift use, since it never returns infinite sets.
- Deprecate the unscaled update.
- Replace "γ = 0.1 recommended in paper" (`conformal.py:20`) with the paper's value and units.

C can follow. This matches the direction of #55; STAT-12 reproduces the bug.

---

### LIT-03: `BellmanConformalPredictor` shares only BCI's name

**Axis:** Domain methodology
**File(s):** `src/temporalcv/conformal.py:567-1055` (claims at `:575-582`, references at `:630-631`, DP at `:760-822`, slack at `:801` and `:856`, update at `:874-933`, 50/50 blend at `:918`)
**Severity:** fix-recommended
**Confidence:** high
**Evidence:** Yang et al. (2024), arXiv 2402.05203, read under `F/dl/bci/`:
- **Inputs:** the multi-step predictive distributions, PIT CDFs and interval-length functions at each time.
- **Planning:** a dynamic programme over the next T steps.
- **Recalibration:** an ACI-type update λ_{t+1} = λ_t − γ(α − err_t), with α_t = 0 forced when λ_t ≥ λ_max and γ = c·λ_max.
- **Guarantee:** Theorem 3.1's long-run coverage needs that recalibration and safeguard.

The code instead:
- runs a DP over a grid of static calibration residuals with cost 2q + λ(Δq)²;
- applies a hard constraint "coverage ≥ 1−α−0.01" (`:801`, `:856`);
- blends 50% DP with 50% of the same score-unit step as LIT-02 (`:918`);
- takes no forecast inputs.

**Observation**: The docstring claims the method is "Proactive: uses multi-step forecast information" (`:579`) and tiers it [T1] (`:575`). The reference lists three authors with the wrong first-author initial (`:630-631`); arXiv 2402.05203 lists four authors, first author Zitong Yang.
**Reasoning**:
- No λ_t recalibration and no λ_max safeguard means no coverage theorem.
- No multi-step inputs means the "proactive" claim is false.
- The class also inherits LIT-02's unit dependence.

The [T1] tier tells users the method is literature-backed when only the name is.

**Options**:
- **A.** Rename the class as a heuristic ("smoothed DP intervals"), tier it [T3], and remove the BCI claims.
- **B.** Implement BCI as published. That needs an API for multi-step predictive CDFs.
- **C.** Deprecate and remove the class.

**Recommendation**: A now, and C at 3.0 unless a user needs B. STAT-13 found the same mismatch.

---

### LIT-04: No fixed-b/EWC (#56); DM at h>1 is oversized

> **Correction, 2026-12-08 (cross-audit pass, [16 §10](16_cross_audit_synthesis.md#10-corrections-to-the-claude-audit), D8).** Option A below makes EWC the default HAR t-test, which contradicts 04 STAT-19 ("no default change without a major version"). The merged roadmap adds EWC and fixed-b as options in 2.4.0 and changes no default in 2.x.

**Axis:** Domain methodology
**File(s):**
- `src/temporalcv/hac.py:66`, `:355`;
- `src/temporalcv/statistical_tests.py:424-442` (Bartlett weight 1 − j/(bw+1)), `:880-894`, `:1461`.

**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
- **Lazarus, Lewis, Stock & Watson (2018, JBES)**, abstract. Recommends Newey–West with S = 1.3·T^(1/2) plus fixed-b critical values, or the equal-weighted cosine (EWC) estimator with ν = 0.4·T^(2/3) degrees of freedom and t_ν critical values.
- **Lazarus, Lewis & Stock (2021, Econometrica)**, abstract. Derives the size-power frontier, attained by QS and equal-weighted periodogram estimators.
- **Diebold & Mariano (1995)**, research-kb chunk (p. 3). "[O]ptimal k-step-ahead forecast errors are at most (k−1)-dependent … This suggests … the uniform, or rectangular, lag window". This is truncation at k−1 with full weight.
- **Coroneo & Iacone (2020, JAE)**, abstract. Fixed-smoothing DM is correctly sized in small samples.
- **Harvey, Leybourne & Whitehouse (2017, IJF)**, abstract. The DM long-run variance can be negative for h>1 in small samples.

My simulation used MA(h−1) forecast errors (θ = 0.9), equal accuracy, 4000 reps:
```
h=2 n=100: null rejection at 5%: harvey=True 0.069 | harvey=False 0.077
h=2 n=500: null rejection at 5%: harvey=True 0.077 | harvey=False 0.079
h=4 n=100: null rejection at 5%: harvey=True 0.087 | harvey=False 0.105
h=4 n=500: null rejection at 5%: harvey=True 0.085 | harvey=False 0.087
```

**Observation**:
- `compute_hac_variance` in DM uses a Bartlett kernel at bandwidth h−1, so lag h−1 gets weight 1/h. DM (1995) prescribe the rectangular window at h−1.
- The general HAC uses floor(n^(1/3)) with normal critical values.
- No fixed-b, EWC or fixed-smoothing option exists anywhere (`rg -i "fixed-b|kiefer|ewc"` finds nothing in `src/`).

**Reasoning**:
- **The DM oversize.** The down-weighted autocovariances bias the variance downwards. The oversize does not shrink with n: it is about 8% at n = 500 for h = 4. STAT-07 finds 8–9% at n = 512.
- **The general HAC t-tests.** These use an MSE-type bandwidth with normal critical values, which the fixed-b literature (Kiefer & Vogelsang 2002, 2005; Sun, Phillips & Jin 2008; Müller 2007) shows over-rejects under moderate to strong persistence. STAT-19 measures 8–15%. That is exactly the setting temporalcv targets: high-persistence series.

**Options**:
- **A.** Implement #56:
  - EWC with ν = ⌊0.4·T^(2/3)⌋ and t_ν critical values as the default HAR t-test;
  - NW with S = 1.3√T plus fixed-b critical values (Kiefer–Vogelsang) as an option;
  - for DM at h>1, the fixed-smoothing (weighted-periodogram/cosine) DM of Coroneo & Iacone (2020) with t critical values.
- **B.** Minimal fix: switch DM at h>1 to DM's rectangular window at h−1. A negative estimate is then possible; handle it as HLW (2017) describe and report it, without silently setting p = 1. Then keep HLN.
- **C.** Status quo: the tests stay oversized.

**Recommendation**: A. It is well specified (all the constants are in the abstracts above) and small: EWC is a cosine transform plus a t table. Use B only as a stop-gap. Cite HLW (2017) rather than "Coroneo & Iacone (2016)" for the negative-variance warning (see LIT-10).

---

### LIT-05: Gates are sold as leakage detection; the literature says permutation tests detect signal

**Axis:** Big-picture coherence
**File(s):**
- `README.md:6`, `:21`, `:57`, `:69`, `:184`;
- `docs/index.rst:8`;
- `docs/tutorials/leakage_detection.md:1`, `:28`, `:55`, `:66`, `:235`;
- `docs/knowledge/assumptions.md:141`;
- `src/temporalcv/gates.py:18-22`.

The careful counter-example is the docstring at `gates.py:410-440`.

**Severity:** blocker
**Confidence:** high
**Evidence:**
- **Kaufman, Rosset, Perlich & Stitelman** (KDD 2011, text read; journal version TKDD 2012, doi 10.1145/2382577.2382579). "A fundamental problem with the methods for leakage detection … they all require some degree of domain knowledge". Surprising performance "merits testing … for legitimacy".
- **Ojala & Garriga (2010, JMLR 11:1833–1863).** Permuting labels assesses "whether the classifier has found a real class structure in the data", that is, any dependence between X and y.
- **Kapoor & Narayanan (2023, Patterns)**, abstract. 8 leakage types across 17 fields and 329 papers. The proposed remedy is documentation (model info sheets), not a statistical test.
- **The tutorial:** "The shuffled target test is the **definitive** leakage detector" (`leakage_detection.md:28`) and "If your model beats a shuffled target, features contain temporal information that shouldn't exist" (`:55`).
- **assumptions.md:141:** "… likely leakage".

**Observation**:
- The README headline, the docs index and the tutorial call the gates leakage detection.
- The tutorial's own example (`:210-235`) builds legitimate lag features y_{t−1..t−3} with the `np.roll` wrap rows removed by `[3:]`. It labels the resulting HALT "leakage detected!".
- The gate docstring (`gates.py:410-440`) and README `:46` say the right thing ("legitimate temporal pattern or leakage?").

**Reasoning**:
- A shuffled-target test has the same null for a good model and a leaky one: "y is independent of X". It rejects for both. The literature is explicit that telling them apart needs knowledge of when each feature becomes available.
- Permutation p-values are exact only when y is exchangeable under the null (Ojala & Garriga 2010; Phipson & Smyth 2010). Autocorrelated y is not, so even the "no signal" reading is approximate.
- The gate is useful as a sanity check, for example a pipeline that cannot beat a shuffled target is broken, but calling it a leakage detector teaches users to discard real signal or to trust a PASS.
- The checks that do target leakage are structural: `gate_temporal_boundary`, splitter conformance, and feature-timing audits. Static code analysis is the research approach that targets leakage itself (Yang et al., ASE 2022).

**Options**:
- **A.** Rename the shuffled-target and improvement gates "signal / sanity gates". Keep "leakage" for the structural checks. Rewrite the tutorial around the gate docstring's correct wording. Fix `assumptions.md:141`.
- **B.** Keep the names but add the caveat at every site listed above.
- **C.** Status quo: the main trust surface stays misleading.

**Recommendation**: A. The answer to the audit question is **no**. A shuffled-target test may be called a signal test or a sanity check; calling it a leakage detector contradicts the primary literature. CVG-03, DOC-01 and DOC-04 reach the same conclusion from the code and the docs.

---

### LIT-06: n^(1/3) block length is a rate cited as an optimal rule

**Axis:** Domain methodology
**File(s):**
- `src/temporalcv/inference/block_bootstrap_ci.py:10`, `:132`;
- `src/temporalcv/gates.py:362-364`, `:389`, `:546`, `:771`;
- `src/temporalcv/statistical_tests.py:3181`, `:3335`;
- `src/temporalcv/bagging/strategies/stationary_bootstrap.py:152`, `residual_bootstrap.py:206`, `block_bootstrap.py:77` and `:115`;
- `src/temporalcv/hac.py:66`, `:355`;
- `SPECIFICATION.md:448`, `:454`.

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** `F/blocklen.py`. AR(1), 50 reps per cell, `arch` 9.0.0 `optimal_block_length` (Politis–White 2004 with the Patton–Politis–White 2009 correction), medians:
```
n=200 : n^(1/3)=5.8   PW-stationary rho=0.90 -> 15.6 ; rho=0.95 -> 18.8
n=500 : n^(1/3)=7.9   PW-stationary rho=0.90 -> 27.0 ; rho=0.95 -> 31.7 ; rho=0 -> 1.4
n=2000: n^(1/3)=12.6  PW-stationary rho=0.90 -> 49.4 ; rho=0.95 -> 67.2
```
Hall, Horowitz & Jing (1995) give MSE-optimal block lengths of order n^(1/3) for bias and variance and n^(1/4) for one-sided distribution functions. I confirmed these rates in Horowitz's review (arXiv 1809.04016); the HHJ text was not read. Lahiri (1999) compares the block schemes.

**Observation**:
- Every bootstrap in the library defaults to a block length of n^(1/3), rounded in three different ways.
- It is cited as "[T1] Optimal block length n^(1/3) (Politis & Romano 1994)" (`block_bootstrap_ci.py:10`) or "per Kunsch (1989)" (`gates.py:364`).
- `hac.py:66` labels the same rule [T2].

**Reasoning**:
- The literature fixes the rate, not the constant. The constant depends on the spectral density and its derivative at zero, so it grows with persistence.
- For ρ = 0.9–0.95, the PW length is 2–5× n^(1/3). That under-covers: STAT-21 finds a moving-block CI covers 62% at φ = 0.9.
- For white noise the PW length is about 1, so n^(1/3) only wastes power.
- The library's target users have high-persistence series, which is the worst case for the default.

**Options**:
- **A.** Default to Politis–White/PPW automatic selection. Either take it from `arch` (already a test-time dependency in the audit venv) or implement the flat-top lag-window estimator (~60 lines). Keep n^(1/3) only as a documented fallback.
- **B.** Keep n^(1/3), but call it a rate heuristic (no [T1], no "optimal") and require or encourage explicit block lengths for persistent data.
- **C.** Status quo: under-coverage on persistent data.

**Recommendation**: A, with B's wording fix immediately. Cite HHJ (1995) for the rate and PW (2004) / PPW (2009) for the constant. EXT-06 reaches the same conclusion from the tooling side.

---

### LIT-07: MC-SS selects cases by realized outcome (the forecaster's dilemma)

**Axis:** Domain methodology
**File(s):**
- `src/temporalcv/persistence.py:17`, `:53`, `:326-520` (moves classified from actuals at `:443-447`; the score at `:502-512`);
- `docs/knowledge/mathematical_foundations.md:217-263` ("isolates genuine forecasting skill" at `:225`; source "myga-forecasting-v2 Phase 11" at `:263`).

**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
- **Lerch, Thorarinsdottir, Ravazzolo & Gneiting (2017, Statistical Science 32(1):106–127)**, abstract: "Conditioning on outcomes is incompatible with the theoretical assumptions of established forecast evaluation methods" (the forecaster's dilemma). The proper alternatives are threshold-weighted scores (Gneiting & Ranjan 2011, JBES) and weighted scoring rules (Holzmann & Klar 2017, AoAS).
- **`F/mcss_dilemma.py`.** y = s + e, with s ~ N(0, 0.5²) known to the forecaster and e ~ N(0, 1). The threshold is the 70th percentile taken from training only; 200 reps:
```
MC-SS optimal forecast s      : 0.1984
MC-SS inflated forecast 2*s   : 0.3261   (inflated wins in 100% of 200 reps)
Unconditional MAE: optimal 0.7986 | inflated 0.8931 | persistence(0) 0.8910
```

**Observation**:
- MC-SS keeps only the periods where the *realized* change exceeds a threshold, then scores the forecast there against persistence.
- A forecast that doubles the true signal beats the optimal forecast on MC-SS every time, while being worse than the zero forecast unconditionally.

**Reasoning**: Selecting evaluation cases by the outcome rewards forecasts that over-predict large moves. This is Lerch et al.'s dilemma in exactly the form they describe. The claim that MC-SS "isolates genuine forecasting skill" (`mathematical_foundations.md:225`) rests only on non-public evidence (LIT-11), and the published literature contradicts it.

**Options**:
- **A.** Condition on information available at the forecast origin, such as the forecast's own predicted move or the lagged move regime. Selection on ex-ante information does not break propriety.
- **B.** For probabilistic forecasts, offer threshold-weighted CRPS (Gneiting & Ranjan 2011) or a weighted scoring rule (Holzmann & Klar 2017) to emphasise large moves properly.
- **C.** Keep MC-SS as a descriptive diagnostic only, with a warning that it must not be used to rank or select models.
- **D.** Status quo.

**Recommendation**: A as the default definition, with B when quantiles or samples are available, and C's warning on the current function. CVG-11 found the same issue.

---

### LIT-08: #57/#58: literature uses two-sided NLO cross-fitting with a block buffer

**Axis:** Domain methodology
**File(s):**
- `src/temporalcv/cv.py:1366-1440` (`CrossFitCV`: forward-only, "eliminates regularization bias …");
- `src/temporalcv/cv_financial.py` (`PurgedKFold` with a fixed `purge_gap`);
- issues #57 and #58.

**Severity:** fix-recommended
**Confidence:** medium. The WP 2616 text was read; Semenova et al. abstract only.
**Evidence:**
- **Chernozhukov et al. (2018)**, arXiv 1608.00060 abstract. Regularization bias "can be removed by … an orthogonal score"; "in order to avoid overfitting, our construction also makes use of the K-fold sample splitting, which we call cross-fitting".
- **Semenova, Goldman, Chernozhukov & Taddy (2023, QE 14(2))**, arXiv abstract. Proposes a cross-fitting method for dependent data that "leaves out the neighbors" (NLO).
- **Gonçalves, Herrera, Kilian, Pesavento & Kelanemer Holban** (Dallas Fed WP 2616, June 2026, text read). Applies NLO with K ≥ 4 blocks, leaving out the evaluation block and its immediate neighbours: "Iℓ and Iℓᶜ are separated by at least Tℓ time periods". This is followed by Bartlett HAC with an Andrews plug-in.
- **Ballinari & Wehrli (2024)** (arXiv 2411.10009) and **Lewis & Syrgkanis (2020)** (arXiv 2002.07285) use DML for dynamic and impulse-response settings.

**Observation**:
- `CrossFitCV` is forward-only (it trains only on the past) and credits cross-fitting with removing regularization bias.
- #57 proposes `PurgedKFold(purge_gap=g, embargo_pct=0)` as the buffered two-sided scheme.
- In NLO the buffer is a whole neighbouring block, length T/K, which grows with T. A fixed g does not.

**Reasoning**:
- **#58 wording.** The primary source assigns the work differently from the docstring: orthogonality removes regularization bias; cross-fitting removes own-observation overfitting bias. The docstring should say so.
- **#57 design.** The dependence between the training and evaluation folds decays with their separation (for example via β-mixing coefficients). The NLO buffer grows with T, so that dependence vanishes asymptotically; a fixed g does not. Two-sided folds are also standard: every source above trains on blocks both before and after the evaluation block. Forward-only folds are valid but discard about half the data and are not what DML theory analyses.

**Options**:
- **A.** Add a separate two-sided "buffered cross-fitting" splitter whose default buffer is one block (NLO), with a user override. Keep it out of `check_temporal_splitter` (#57 option 1). Reword `CrossFitCV` per #58.
- **B.** Document `PurgedKFold(purge_gap=g)` as an approximation and warn that g must grow with T.
- **C.** Status quo.

**Recommendation**: A. It matches the only published time-series DML recipes I found. CVG-15 and CVG-16 make the same call from the code side.

---

### LIT-09: Many-model inference stops at Bonferroni-DM

**Axis:** Domain methodology
**File(s):** `src/temporalcv/statistical_tests.py:1882-1960` (`compare_multiple_models`: pairwise DM with Bonferroni), `:2346` (`compare_horizons`), `:2481` (`compare_models_horizons`), `:3059` and `:3217` (RC/SPA); `src/temporalcv/cv_financial.py:465` (CPCV, with no PBO/DSR).
**Severity:** fix-recommended
**Confidence:** medium
**Evidence:**
- **The library's own docstring** (`:1892-1893`): "Performs all pairwise comparisons and applies Bonferroni correction".
- **The established alternatives** (all verified ✓):
  - Romano & Wolf (2005), StepM;
  - Hansen, Lunde & Nason (2011), the model confidence set;
  - Quaedvlieg (2021, JBES), multi-horizon SPA (uniform and average superiority across horizons);
  - Bailey, Borwein, López de Prado & Zhu (2017), the probability of backtest overfitting;
  - Bailey & López de Prado (2014), the deflated Sharpe ratio.

**Observation**:
- k(k−1)/2 Bonferroni-corrected DM tests are valid for family-wise error but ignore the strong correlation between the comparisons.
- Horizons are compared one at a time; STAT-08 shows `compare_horizons` reports spurious horizons.
- The RC and SPA implementations have zero power (STAT-04, EXT-03).
- CPCV generates splits but no overfitting statistic.

**Reasoning**:
- Choosing the best of many models, horizons or backtests is the use case the data-snooping literature addresses. MCS returns the set of models that cannot be beaten, which is what users want. Multi-horizon SPA answers "better at all horizons" in one test.
- PBO/DSR complete CPCV's purpose. Arian, Norouzi Mobarekeh & Seco (2024, KBS) report CPCV with lower PBO and better DSR than walk-forward in a synthetic study (abstract via an aggregator only).

**Options**:
- **A.** Delegate: wrap `arch.bootstrap.MCS`, `StepM` and `SPA` behind the temporalcv API (EXT-03 shows arch 9.0 is correct).
- **B.** Implement MCS and multi-horizon SPA natively.
- **C.** Keep Bonferroni-DM, but document that it is conservative, and that MCS is the standard.

**Recommendation**: A for MCS, StepM and SPA, and C's documentation now. Implement PBO only if the financial CV module is meant to support strategy selection.

---

### LIT-10: 14 wrong or misattributed citations; 3 DOIs in ~208 source references

**Axis:** Style+consistency
**File(s):** listed in [Citation hygiene](#citation-hygiene) below. This finding summarises that table.
**Severity:** fix-recommended
**Confidence:** high
**Evidence:**
- **Crossref lookups for every row.** For example, Crossref shows J. Forecasting 35(7) runs to pages 592–668 with other papers, so "Coroneo & Iacone (2016) J. Forecasting 35(7) 608-625" does not exist. IJF 39(3):1238–1252 is a paper by Short & Mohler, not Hewamalage et al.
- **DOI counts:**
  - `rg -c "[A-Z][a-z]+.{0,40}\((19|20)[0-9]{2}\)" src/temporalcv` sums to 208 lines;
  - `rg -c -i "doi|arxiv" src/temporalcv` sums to 3;
  - `SPECIFICATION.md` and `docs/knowledge/mathematical_foundations.md` have 0.

**Observation**: Errors fall into five kinds:
- 2 citations with wrong authors and venue (Hewamalage; Coroneo–Iacone);
- 4 misattributions (4(n/100)^(2/9) to Andrews 1991; the q-space ACI rule to Gibbs–Candès; "γ = 0.1 recommended in paper"; gap ≥ h to Bergmeir & Benítez 2012);
- 3 wrong author names or lists (Romano–Sesia–Candès, which also credits split conformal to CQR; the BCI author list; "De Prado");
- 1 wrong page range (Webb 2023);
- 4 unsupported or imprecise attributions (the SN limit; "Bergmeir (2012) min 30 per fold"; n^(1/3) "optimal" to Politis–Romano 1994 or Künsch 1989; block *permutation* to Künsch 1989).

Separately, the dated items are those that cite Diebold (2015) and HLN (1997) without CI (2020) or HLW (2017), and ACI (2021) without any 2023–2026 follow-up. The precise statements are in the hygiene table.
**Reasoning**: The library's value proposition is "rigorous", and the `[T1]` tag tells users a claim is literature-backed. A wrong citation behind a `[T1]` tag is worse than none: it sends a checking reader to a paper that does not contain the claim. Without DOIs, every check is a manual search.
**Options**:
- **A.** Fix the 14 citations. Add DOI/arXiv ids to every `References` block. Build the planned citation matrix with one row per method: file → DOI → claim → caveat (`docs/plans/active/remediation_2026-04-29.md:582-587`).
- **B.** Fix only the wrong citations.
- **C.** Status quo.

**Recommendation**: A. The verified DOIs are all in the tables below and can be pasted in.

---

### LIT-11: 11 [T2] tags rest on non-public myga-forecasting; citation matrix never built

**Axis:** Big-picture coherence
**File(s):**
- `src/temporalcv/gates.py:22`, `:71`, `:1585`, `:1687`;
- `src/temporalcv/persistence.py:17`, `:53`, `:202`;
- `src/temporalcv/regimes.py:16`, `:50`;
- `src/temporalcv/guardrails.py:17`, `:377`;
- `SPECIFICATION.md` (2 lines);
- `docs/knowledge/mathematical_foundations.md:263`;
- `docs/knowledge/leakage_audit_trail.md` (8 lines);
- `docs/knowledge/episodes/episode_0{1,2,3}_*.md`;
- `docs/model_cards/gate_signal_verification.md`.

**Severity:** fix-recommended
**Confidence:** high
**Evidence:** All counts exclude `docs/audits/`:
```
[T2] lines (repo, excl audits): 90 ; in src: 44
[T2] lines naming myga:         11
myga lines: 47 across 17 files (11 lines in 4 src files)
BUG-00x / "Phase 11" refs:      25
```
- `docs/methodology/` does not exist. The plan requires `docs/methodology/citation_matrix.md` with an "Internal references" section (`remediation_2026-04-29.md:582`, acceptance at `:649`).
- No myga-forecasting repository or document is public or linked from the repo.
- The planning seed's "about 160 [T2]" was wrong; the count is 90.

**Observation**:
- The thresholds behind the gate and guardrail defaults rest on an internal project, cited by version and phase: 20% improvement (CVG-09), horizon-consistency ratio 2, volatility-of-changes, MC-SS.
- No reader can inspect that evidence.

**Reasoning**:
- The tier legend treats [T2] as "empirically validated". When the validation is private, the tier cannot be checked.
- In two cases the published literature contradicts the internal claim: the MC-SS claim (LIT-07), and calling signal gates leakage detectors (LIT-05).
- Internal evidence is legitimate for choosing a default. It is not legitimate as support for a methodological claim.

**Options**: Follow this guidance on how to cite non-public evidence:
1. **Label it as internal.** Use a distinct tier tag, for example `[T2-internal]` or `[T3]`, never plain `[T2]`.
2. **Give it a stable identifier, a date and a one-line description of the evidence.** For example: "INT-MYGA-v2-P11 (2025): 1 commodity price series, h=1–4, n≈…; MC-SS vs MAE ranking". Say what was measured and on what data, and why it cannot be published.
3. **Prefer a public reproduction.** A synthetic example or test in `tests/` or `examples/` with the data-generating process and seed shows the property claimed. Cite the test file as the evidence.
4. **Keep it out of `[T1]` claims and out of the README's evidence section.**
5. **Never let internal evidence override a published result that contradicts it.** Say so explicitly where it does (MC-SS).
6. **Build the citation matrix** as planned, with the "Internal references" section.

**Recommendation**: Apply items 1, 2, 5 and 6 now (documentation only), and item 3 for the four defaults that drive gate outcomes. CVG-09 shows the 20% threshold misfires on oracle forecasts, which is the clearest case for replacing internal evidence with a public test.

---

### LIT-12: Choices the literature supports

**Axis:** Domain methodology
**File(s):**
- `src/temporalcv/cv.py:612-618`, `:712-720` (gap = horizon + extra_gap);
- `src/temporalcv/hac.py:29-32`, `:371-379`;
- `src/temporalcv/statistical_tests.py:925-930` (HLN; the adjustment is at `:927`);
- `src/temporalcv/metrics/quantile.py:266` (`compute_interval_score`).

**Severity:** accepted-as-design
**Confidence:** high
**Evidence and observation**:
- **Walk-forward evaluation with separation ≥ h.** This matches rolling-origin evaluation (Tashman 2000, IJF) and current practitioner guidance (Hewamalage, Ackermann & Bergmeir 2023, DMKD). CVG-24 confirms the arithmetic. Only the citation is wrong (LIT-10).
- **Andrews (1991) plug-in constants.** `hac.py:371-379` uses 1.1447 (Bartlett, rate 1/3), 2.6614 (Parzen, rate 1/5) and 1.3221 (QS, rate 1/5), Andrews's values. `hac.py:29-32` implements a simplified Andrews–Monahan (1992) prewhitening, and says so. STAT-16's separate point stands: the QS kernel is truncated, which makes it non-PSD.
- **HLN (1997) small-sample correction.** The code uses √((n+1−2h+h(h−1)/n)/n) with t_{n−1} critical values. This matches the modified test that HLN simulate (research-kb chunk, pp. 4–6).
- **Interval score.** `compute_interval_score` matches the Winkler (1972) / Gneiting & Raftery (2007) interval score. A hand-computed case gives 28.667, the expected value.
- **Purge and embargo, and CPCV, as concepts.** These follow López de Prado (2018, ch. 7). The one comparative study I found, Arian et al. (2024), favours CPCV over walk-forward for false-discovery control. The implementation details are CVG-12, CVG-13 and EXT-07.

**Reasoning**: These are the parts of the library where the code and the cited literature agree.
**Recommendation**: Keep them. Add DOIs, and correct the gap-rule citation.

---

### LIT-13: Tutorials call k-fold CV wrong; BHK 2018 shows it is valid for pure AR

**Axis:** Domain methodology
**File(s):** `docs/tutorials/walk_forward_cv.md:9-17`; `docs/tutorials/index.md:25`, `:110` ("KFold leakage"); `docs/tutorials/feature_engineering_safety.md:120`
**Severity:** minor-observation
**Confidence:** medium. Notebook 01 was not opened.
**Evidence:**
- **Bergmeir, Hyndman & Koo (2018, CSDA 120:70–83)**, abstract via the author page: "in the case of a purely autoregressive model, the use of standard K-fold CV is possible as long as the models considered have uncorrelated errors"; K-fold "performs favourably compared to both OOS evaluation and other time-series-specific techniques".
- **Cerqueira, Torgo & Mozetič (2020, Machine Learning)**, arXiv abstract: CV "can be applied to stationary time series", but under real-world non-stationarity "the most accurate estimates are produced by out-of-sample methods that preserve the temporal order".
- **The tutorial** (`walk_forward_cv.md:9`): "Standard k-fold CV shuffles data, destroying temporal relationships". scikit-learn's `KFold` does not shuffle by default.

**Observation**: The tutorials present k-fold CV as wrong in general for time series.
**Reasoning**:
- **Where the tutorial is wrong.** For lag-feature regressions with white-noise errors, the case BHK study, k-fold is valid and more efficient.
- **Where it is right.** The real dangers are non-stationarity and features that use future information.

Overstating the rule hides the real reason.

**Recommendation**: Reword the tutorials:
- k-fold is fine for stationary pure-AR models with uncorrelated errors (BHK 2018);
- walk-forward is the safe default under non-stationarity (Cerqueira et al. 2020);
- `KFold` does not shuffle unless asked.

---

## Literature by area

Legend:
- **✓**: DOI resolved via Crossref, or id resolved via the arXiv API, on 2026-12-08 (script `F/tools/verify.py`), with metadata matching.
- **(text)**: I read the relevant primary text. **(abs)**: I read the abstract only.
- No mark: metadata only.

### 1. Online and time-series conformal prediction

**State of the art (2026).** Gibbs & Candès (2021) introduced ACI, an online update of the working miscoverage level α_t with long-run coverage for any sequence. Work since then has gone three ways.

- **Step size.** Fixed γ trades adaptivity against volatility.
  - DtACI, AgACI and SAOCP aggregate or adapt over γ.
  - Decaying steps (Angelopoulos, Barber & Bates 2024) give long-run coverage for any sequence plus convergence for stationary ones.
  - Betting and UP-OCP remove the step size altogether.
- **Score-space tracking.** Angelopoulos, Candès & Tibshirani (2023) update the quantile directly, scaled by a trailing score range. This avoids ACI's infinite and empty sets, and is the rule temporalcv implements, minus the scaling (LIT-02).
- **Model-based methods:**
  - ensemble and residual-quantile methods (EnbPI, SPCI);
  - weighted conformal beyond exchangeability (nexCP);
  - multi-step joint coverage (CopulaCPTS, AcMCP);
  - planning over horizons (BCI).

On the theory side, split conformal on β-mixing data keeps coverage up to a small penalty (Oliveira et al. 2024). The penalty grows with persistence, so the "±5%" in `docs/api/conformal.md:5` is not a literature number (see STAT-15). Gui, Barber & Ma (2026) show that long-run coverage faster than T^(−1/2) costs i.i.d. efficiency.

**Answer to #55:** the implemented rule is the quantile tracker. Use α-space ACI for the Gibbs–Candès name, and ACT's scaled tracker (or ABB's decaying steps) as the default.

| Paper | Venue / year | DOI / arXiv (verified ✓) | Key result | Implication for temporalcv |
|---|---|---|---|---|
| Gibbs & Candès, Adaptive conformal inference under distribution shift | NeurIPS 2021 | arXiv 2106.00170 ✓ (text) | α_{t+1}=α_t+γ(α−err_t); long-run coverage for any sequence; experiments use γ=0.005 | Contradicts `conformal.py:514-527` and `:20` (LIT-02) |
| Gibbs & Candès, Conformal inference for online prediction with arbitrary distribution shifts (DtACI) | JMLR 25(162) 2024 | arXiv 2208.08401 ✓ (text) | Expert aggregation over a γ grid; no γ tuning | Candidate default (LIT-02 C) |
| Zaffran, Féron, Goude, Josse & Dieuleveut, Adaptive conformal predictions for time series (AgACI) | ICML 2022, PMLR 162:25834–25866 | arXiv 2202.07282 ✓ | Online aggregation of ACI over γ; γ sensitivity on time series | Same |
| Angelopoulos, Candès & Tibshirani, Conformal PID control for time series prediction | NeurIPS 2023 | arXiv 2307.16895 ✓ (text); doi 10.52202/075280-1000 | Quantile tracking q_{t+1}=q_t+η(err_t−α); η=0.1·B̂_t; ACI as special case; ACI can give infinite sets | Names the implemented rule; supplies the missing scale (LIT-02 B) |
| Bhatnagar, Wang, Xiong & Bai, Improved online conformal prediction via strongly adaptive online learning (SAOCP) | ICML 2023, PMLR 202 | arXiv 2302.07869 ✓ | Strongly adaptive regret on every interval | Alternative |
| Angelopoulos, Barber & Bates, Online conformal prediction with decaying step sizes | ICML 2024, PMLR 235:1616–1630 | arXiv 2402.01139 ✓ (text) | η_t ∝ t^(−1/2−ε): long-run coverage always, convergence when stationary; bounded scores | Fixes "fixed γ never settles" |
| Podkopaev, Xu & Lee, Adaptive conformal inference by betting | ICML 2024, PMLR 235:40886–40907 | arXiv 2412.19318 ✓ | Parameter-free (coin-betting) step | No γ to tune |
| Liu, Dobriban & Orabona (UP-OCP) | preprint 2026 | arXiv 2602.03168 ✓ | Parameter-free online conformal | Preprint; watch |
| Gui, Barber & Ma | preprint 2026 | arXiv 2611.21542 ✓ | Phase transition between long-run-coverage rate and i.i.d. efficiency | Bounds what docs may promise |
| Wu et al., Error-quantified conformal inference (ECI) | ICLR 2025 | arXiv 2502.00818 ✓ | Smooth error feedback in the update | Alternative |
| Angelopoulos, Jordan & Tibshirani, Gradient equilibrium in online learning | preprint 2025 | arXiv 2501.08330 ✓ | Generalises quantile tracking via online gradient descent | Background |
| Xu & Xie, Conformal prediction interval for dynamic time-series (EnbPI) | ICML 2021, PMLR 139:11559–11569; TPAMI 45(10) 2023 | arXiv 2010.09107 ✓; doi 10.1109/TPAMI.2023.3272339 ✓ | Ensemble bootstrap intervals; approximate coverage under mixing | Model-based alternative (in MAPIE/sktime per EXT) |
| Xu & Xie, Sequential predictive conformal inference (SPCI) | ICML 2023, PMLR 202 | arXiv 2212.03463 ✓ | Quantile regression on the residual sequence | Same |
| Barber, Candès, Ramdas & Tibshirani, Conformal prediction beyond exchangeability | Ann. Statist. 51(2):816–845, 2023 | doi 10.1214/23-AOS2276 ✓ (text, research-kb) | Weighted quantiles; coverage gap bounded by TV distance | Option: recency-weighted split CP |
| Oliveira, Orenstein, Ramos & Romano, Split conformal prediction and non-exchangeable data | JMLR 25(225) 2024 | arXiv 2203.15885 ✓ (abs) | Split CP under β-mixing: coverage minus a small penalty | Supports "approximate" wording; not the "±5%" figure |
| Sun & Yu, Copula conformal prediction for multi-step time series forecasting | ICLR 2024 | arXiv 2212.03281 ✓ | Joint multi-step coverage via copulas | Multi-horizon intervals absent |
| Wang & Hyndman, Online conformal inference for multi-step time series forecasting (AcMCP) | preprint 2024, v2 2026 | arXiv 2410.13115 ✓ | ACI for h-step errors using their MA(h−1) structure | Natural h>1 extension |
| Yang et al., Bellman conformal inference | preprint 2024 | arXiv 2402.05203 ✓ (text) | DP over multi-step PIT CDFs plus λ_t recalibration with a λ_max safeguard | LIT-03 |
| Romano, Patterson & Candès, Conformalized quantile regression | NeurIPS 2019 | arXiv 1905.03222 ✓ | CQR | Mis-cited at `conformal.py:190`, `:1350` |
| Lei, G'Sell, Rinaldo, Tibshirani & Wasserman, Distribution-free predictive inference for regression | JASA 113(523):1094–1111, 2018 | doi 10.1080/01621459.2017.1307116 ✓ | Split conformal with absolute residuals | Correct citation for `SplitConformalPredictor` |
| Stankeviciute, Alaa & van der Schaar, Conformal time-series forecasting | NeurIPS 2021 | **unverified** (no id found) | — | Not relied on |

### 2. HAC / HAR inference

**State of the art (2026).** Fixed-b theory (Kiefer, Vogelsang & Bunzel 2000; Kiefer & Vogelsang 2002, 2005) showed why kernel-HAC t-tests with MSE-chosen bandwidths over-reject: the bandwidth is tuned for estimating the variance, not for the test's size. The current practice recipe is Lazarus, Lewis, Stock & Watson (2018):
- NW with S = 1.3√T and fixed-b critical values, or
- EWC with ν = 0.4·T^(2/3) and t_ν critical values.

Lazarus, Lewis & Stock (2021) show that QS and equal-weighted periodogram tests attain the size-power frontier. Self-normalization (Lobato 2001; Shao 2010, 2015) is the b = 1 limit: robust size, lower power. Current research extends HAR to non-stationary data (Casini, Deng & Perron 2026). For DM, fixed-smoothing asymptotics (Coroneo & Iacone 2020) give correct small-sample size.

temporalcv has only truncated-kernel HAC with MSE-type bandwidths, plus a broken SN option (LIT-01), so #56 is well founded (LIT-04).

| Paper | Venue / year | DOI / arXiv (verified ✓) | Key result | Implication for temporalcv |
|---|---|---|---|---|
| Newey & West, A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix | Econometrica 55(3) 1987 | doi 10.2307/1913610 ✓ | Bartlett-weighted PSD HAC | `hac.py` basis (STAT-26: equals statsmodels) |
| Andrews, Heteroskedasticity and autocorrelation consistent covariance matrix estimation | Econometrica 59(3) 1991 | doi 10.2307/2938229 ✓ | Plug-in bandwidths; QS optimality | Constants match `hac.py:371-379` (LIT-12); not the source of 4(n/100)^(2/9) |
| Andrews & Monahan, An improved HAC covariance matrix estimator | Econometrica 60(4) 1992 | doi 10.2307/2951574 ✓ | VAR(1) prewhitening | Simplified version at `hac.py:29-32` |
| Newey & West, Automatic lag selection in covariance matrix estimation | Rev. Econ. Stud. 61(4) 1994 | doi 10.2307/2297912 ✓ | Nonparametric automatic lag; 4(T/100)^(2/9) appears as the Bartlett pilot lag | Correct attribution for `statistical_tests.py:488` (text not read; see Open questions) |
| Kiefer, Vogelsang & Bunzel, Simple robust testing of regression hypotheses | Econometrica 68(3) 2000 | doi 10.1111/1468-0262.00128 ✓ | Pivotal tests with inconsistent variance (b=1) | Fixed-b foundation |
| Kiefer & Vogelsang, HAR standard errors using the Bartlett kernel without truncation | Econometric Theory 18(6) 2002 | doi 10.1017/S026646660218604X ✓ | Bartlett with b=1 | Fixed-b |
| Kiefer & Vogelsang, A new asymptotic theory for HAR tests | Econometric Theory 21(6) 2005 | doi 10.1017/S0266466605050565 ✓ | Fixed-b critical values depend on b and the kernel | Needed for NW option in #56 |
| Müller, A theory of robust long-run variance estimation | J. Econometrics 141(2) 2007 | doi 10.1016/j.jeconom.2007.01.019 ✓ | Consistent LRV estimators are fragile; robustness needs inconsistent ones | Supports #56 |
| Sun, Phillips & Jin, Optimal bandwidth selection in HAR testing | Econometrica 76(1) 2008 | doi 10.1111/j.0012-9682.2008.00822.x ✓ | Test-optimal bandwidth grows faster than MSE-optimal | `hac.py:355` floor(n^(1/3)) is MSE-type |
| Sun, A HAR F test using an orthonormal series variance estimator | Econometrics J. 16(1) 2013 | doi 10.1111/j.1368-423X.2012.00390.x ✓ | Series (EWC-type) LRV with t/F critical values | EWC basis |
| Müller, HAC corrections for strongly autocorrelated time series | JBES 32(3) 2014 | doi 10.1080/07350015.2014.931238 ✓ | Tests valid under strong persistence | Relevant to high-persistence users |
| Lazarus, Lewis, Stock & Watson, HAR inference: recommendations for practice | JBES 36(4):541–559, 2018 | doi 10.1080/07350015.2018.1506926 ✓ (abs) | NW S=1.3√T + fixed-b, or EWC ν=0.4T^(2/3) + t_ν | Recipe for #56 (LIT-04) |
| Lazarus, Lewis & Stock, The size-power tradeoff in HAR inference | Econometrica 89(5):2497–2516, 2021 | doi 10.3982/ECTA15404 ✓ (abs) | Frontier attained by QS and equal-weighted periodogram | Default choice |
| Casini, Deng & Perron | Econometric Theory 42(2):294–335, 2026 | doi 10.1017/S026646662400032X ✓ | HAR inference allowing non-stationarity | Note for regime data |
| Lobato, Testing that a dependent process is uncorrelated | JASA 96(455) 2001 | doi 10.1198/016214501753208726 ✓ | SN U statistic; 5% critical value 45.4 (reproduced by simulation; text not read) | LIT-01 |
| Shao, A self-normalized approach to confidence interval construction in time series | JRSSB 72(3) 2010 (+ corrigendum doi 10.1111/j.1467-9868.2010.00754.x ✓) | doi 10.1111/j.1467-9868.2009.00737.x ✓ | SN for the mean; Brownian-bridge limit | LIT-01 |
| Shao, Self-normalization for time series: a review of recent developments | JASA 110(512) 2015 | doi 10.1080/01621459.2015.1050493 ✓ | SN: robust size, some power loss vs HAC | Documents the trade-off |

### 3. Forecast-comparison tests

**State of the art (2026).** DM (1995) remains the workhorse, and Diebold (2015) restates it as a test of forecasts, not models. Since 2017 the frontier has been finite-sample size at h > 1:
- HLW (2017) document negative long-run variance estimates;
- Coroneo & Iacone (2020) show fixed-smoothing DM is correctly sized where MDM is not.

**Nested models.** These need Clark–McCracken (2001) or Clark–West (2007), and parameter-estimation error matters (West 1996).

**Many models.** The tools are White's RC (2000), Hansen's SPA (2005), Romano–Wolf StepM (2005), the MCS (Hansen, Lunde & Nason 2011) and multi-horizon SPA (Quaedvlieg 2021).

**Loss and stability.** Patton (2020) shows rankings depend on the loss when forecasts are misspecified. GW (2006) conditional tests nest the unconditional null. Giacomini–Rossi (2010) and Rossi–Inoue (2012) handle instability and the choice of estimation window.

**Coverage in temporalcv.** It has DM, HLN, CW, GW, PT, RC, SPA and encompassing. It lacks fixed-smoothing DM, MCS, StepM, multi-horizon tests and window robustness. Several implemented tests diverge from their sources (LIT-01; STAT-02/03/04).

| Paper | Venue / year | DOI / arXiv (verified ✓) | Key result | Implication for temporalcv |
|---|---|---|---|---|
| Diebold & Mariano, Comparing predictive accuracy | JBES 13(3) 1995 | doi 10.1080/07350015.1995.10524599 ✓ (text, research-kb) | DM test; rectangular window at h−1; treat negative variance as 0 and reject | Bartlett at h−1 deviates (LIT-04) |
| Diebold, Comparing predictive accuracy, twenty years later | JBES 33(1) 2015 | doi 10.1080/07350015.2014.983236 ✓ | DM tests forecasts, not models | Cited; fine |
| Harvey, Leybourne & Newbold, Testing the equality of prediction mean squared errors | IJF 13(2) 1997 | doi 10.1016/S0169-2070(96)00719-4 ✓ (text, research-kb) | MDM with t_{n−1} | Matches code (LIT-12) |
| Harvey, Leybourne & Newbold, Tests for forecast encompassing | JBES 16(2) 1998 | doi 10.1080/07350015.1998.10524759 ✓ | Encompassing tests | `forecast_encompassing_test` (see STAT-05) |
| Harvey, Leybourne & Whitehouse, Forecast evaluation tests and negative long-run variance estimates in small samples | IJF 33(4):833–847, 2017 | doi 10.1016/j.ijforecast.2017.05.001 ✓ (abs) | Negative DM LRV for h>1 in small samples | Correct source for the warning at `statistical_tests.py:885` |
| Coroneo & Iacone, Comparing predictive accuracy in small samples using fixed-smoothing asymptotics | JAE 35(4):391–409, 2020 | doi 10.1002/jae.2756 ✓ (abs) | Fixed-smoothing DM correctly sized | Mis-cited as "J. Forecasting 2016"; implement (LIT-04) |
| Clark & McCracken, Tests of equal forecast accuracy and encompassing for nested models | J. Econometrics 105(1) 2001 | doi 10.1016/S0304-4076(01)00071-9 ✓ | Non-standard limits for nested models | Nested-model guidance |
| Clark & West, Approximately normal tests for equal predictive accuracy in nested models | J. Econometrics 138(1) 2007 | doi 10.1016/j.jeconom.2006.05.023 ✓ | Adjusted MSPE, approximately normal | `cw_test` (STAT-23 on details) |
| West, Asymptotic inference about predictive ability | Econometrica 64(5) 1996 | doi 10.2307/2171956 ✓ | Parameter-estimation error enters DM variance | Document when DM ignores it |
| Giacomini & White, Tests of conditional predictive ability | Econometrica 74(6) 2006 | doi 10.1111/j.1468-0262.2006.00718.x ✓ (abs) | Conditional tests that nest unconditional | Demeaning contradicts (LIT-01) |
| Giacomini & Rossi, Forecast comparisons in unstable environments | JAE 25(4) 2010 | doi 10.1002/jae.1177 ✓ | Fluctuation test | Absent; regime-heavy users |
| Rossi & Inoue, Out-of-sample forecast tests robust to the choice of window size | JBES 30(3) 2012 | doi 10.1080/07350015.2012.693850 ✓ | Window-robust tests | Absent |
| White, A reality check for data snooping | Econometrica 68(5) 2000 | doi 10.1111/1468-0262.00152 ✓ | RC | Implemented (STAT-09) |
| Hansen, A test for superior predictive ability | JBES 23(4) 2005 | doi 10.1198/073500105000000063 ✓ | SPA | Implemented with zero power (STAT-04, EXT-03) |
| Romano & Wolf, Stepwise multiple testing as formalized data snooping | Econometrica 73(4) 2005 | doi 10.1111/j.1468-0262.2005.00615.x ✓ | StepM | Absent (LIT-09) |
| Hansen, Lunde & Nason, The model confidence set | Econometrica 79(2) 2011 | doi 10.3982/ECTA5771 ✓ | Set of best models at given confidence | Absent (LIT-09) |
| Quaedvlieg, Multi-horizon forecast comparison | JBES 39(1) 2021 | doi 10.1080/07350015.2019.1620074 ✓ | Uniform/average multi-horizon SPA | Replaces per-horizon loops (LIT-09) |
| Patton, Comparing possibly misspecified forecasts | JBES 38(4) 2020 | doi 10.1080/07350015.2019.1585256 ✓ | Rankings depend on loss under misspecification | Metric-choice docs |
| Pesaran & Timmermann, A simple nonparametric test of predictive performance | JBES 10(4) 1992 | doi 10.1080/07350015.1992.10509922 ✓ | Directional accuracy test | `pt_test` variance wrong (STAT-02, EXT-02) |

### 4. Time-series cross-validation

**State of the art (2026).** Rolling-origin (walk-forward) evaluation with a gap of at least the horizon is the consensus (Tashman 2000; Hewamalage, Ackermann & Bergmeir 2023). Burman, Chow & Nolan (1994) and Racine (2000) give h-block and hv-block CV, which remove a band around each test point. There are three qualifications:
- **When k-fold is fine.** BHK (2018) prove k-fold is valid for pure AR models with uncorrelated errors. Cerqueira, Torgo & Mozetič (2020) find CV fine for stationary series, but order-preserving out-of-sample evaluation best under real non-stationarity.
- **What CV estimates.** Bates, Hastie & Tibshirani (2024) show CV estimates the average error over training sets, not the fitted model's error. Its naive standard error is too small because folds are correlated, and nested CV repairs it.
- **Generalisation.** Roberts et al. (2017) generalise blocking to spatial, temporal and hierarchical structure.

`WalkForwardCV` matches the consensus (LIT-12). Its gap rule is mis-cited (LIT-10), and the tutorials overstate the case against k-fold (LIT-13).

| Paper | Venue / year | DOI / arXiv (verified ✓) | Key result | Implication for temporalcv |
|---|---|---|---|---|
| Tashman, Out-of-sample tests of forecasting accuracy | IJF 16(4) 2000 | doi 10.1016/S0169-2070(00)00065-0 ✓ | Rolling-origin evaluation | Supports `WalkForwardCV` |
| Burman, Chow & Nolan, A cross-validatory method for dependent data | Biometrika 81(2) 1994 | doi 10.1093/biomet/81.2.351 ✓ | h-block CV | Correct cite for removing a band around test points |
| Racine, Consistent cross-validatory model-selection for dependent data: hv-block CV | J. Econometrics 99(1) 2000 | doi 10.1016/S0304-4076(00)00030-0 ✓ | hv-block CV consistent | Same |
| Bergmeir & Benítez, On the use of cross-validation for time series predictor evaluation | Information Sciences 191, 2012 | doi 10.1016/j.ins.2011.12.028 ✓ (text, research-kb) | Recommends blocked CV; "non-dependent CV" drops points within the lag order; no gap ≥ h rule | Mis-cited at `cv.py:618`, `:716` (LIT-10) |
| Bergmeir, Hyndman & Koo, A note on the validity of cross-validation for evaluating autoregressive time series prediction | CSDA 120:70–83, 2018 | doi 10.1016/j.csda.2017.11.003 ✓ (abs) | k-fold valid for pure AR with uncorrelated errors | LIT-13 |
| Cerqueira, Torgo & Mozetič, Evaluating time series forecasting models | Machine Learning 109(11):1997–2028, 2020 | doi 10.1007/s10994-020-05910-7 ✓ (abs) | CV fine if stationary; OOS best under non-stationarity | LIT-13 |
| Hewamalage, Ackermann & Bergmeir, Forecast evaluation for data scientists: common pitfalls and best practices | DMKD 37(2):788–832, 2023 | doi 10.1007/s10618-022-00894-5 ✓ (abs) | Practitioner pitfalls, incl. leakage and benchmarks | Mis-cited at `gates.py:62-64` |
| Bates, Hastie & Tibshirani, Cross-validation: what does it estimate and how well does it do it? | JASA 119(546):1434–1445, 2024 | doi 10.1080/01621459.2023.2197686 ✓ (abs) | CV targets average error; naive CV SE too small; nested CV fix | Any CV-error interval should use it |
| Roberts et al., Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure | Ecography 40(8) 2017 | doi 10.1111/ecog.02881 ✓ | Blocking by structure | Background |
| Varma & Simon, Bias in error estimation when using cross-validation for model selection | BMC Bioinformatics 7:91, 2006 | doi 10.1186/1471-2105-7-91 ✓ | Nested CV needed after tuning | Supports nested CV (`cv.py:515`) |

### 5. Purged CV and backtest overfitting

**State of the art (2026).** López de Prado (2018) introduced three procedures:
- purging: drop training points whose label window overlaps the test window (ch. 7);
- embargo: drop a buffer after each test block (ch. 7);
- CPCV, which creates many backtest paths (ch. 12, per CVG-13; book chapters not checked by me).

Three statistics measure backtest overfitting:
- the probability of backtest overfitting via combinatorially symmetric CV (Bailey, Borwein, López de Prado & Zhu 2017);
- the deflated Sharpe ratio (Bailey & López de Prado 2014);
- the false-strategy theorem (López de Prado & Lewis 2019).

Arian, Norouzi Mobarekeh & Seco (2024) is the only peer-reviewed comparison I found. In a synthetic regime-switching study, CPCV had lower PBO and better DSR than walk-forward; their abstract (read via a third-party aggregator) says walk-forward "exhibits notable shortcomings in false discovery prevention". I found no peer-reviewed critique of CPCV, only blog posts. Witzany (2021) gives a Bayesian alternative to PBO.

temporalcv has `PurgedKFold`, `CombinatorialPurgedCV` and `PurgedWalkForward` with an integer gap. It lacks label-span purging, path reconstruction and PBO/DSR (CVG-12, CVG-13, EXT-07, LIT-09).

| Paper | Venue / year | DOI / arXiv (verified ✓) | Key result | Implication for temporalcv |
|---|---|---|---|---|
| López de Prado, Advances in Financial Machine Learning | Wiley 2018 (book) | ISBN not verified via Crossref | Purging, embargo, CPCV | Cited as "De Prado" (LIT-10) |
| Bailey, Borwein, López de Prado & Zhu, The probability of backtest overfitting | J. Computational Finance 20(4), 2017 | doi 10.21314/JCF.2016.322 ✓ | PBO via CSCV | Absent (LIT-09) |
| Bailey & López de Prado, The deflated Sharpe ratio | J. Portfolio Management 40(5):94–107, 2014 | doi 10.3905/jpm.2014.40.5.094 ✓ | Selection-bias-corrected Sharpe | Absent |
| López de Prado & Lewis, Detection of false investment strategies using unsupervised learning methods | Quantitative Finance 19(9):1555–1565, 2019 | doi 10.1080/14697688.2019.1622311 ✓ | Number of effective trials; false-strategy probability | Cited without venue (LIT-10) |
| Arian, Norouzi Mobarekeh & Seco, Backtest overfitting in the machine learning era | Knowledge-Based Systems 305:112477, 2024 | doi 10.1016/j.knosys.2024.112477 ✓ (abs via aggregator) | CPCV beats walk-forward on PBO/DSR in synthetic data; proposes bagged/adaptive CPCV | Supports offering CPCV (LIT-12) |
| Witzany, A Bayesian approach to backtest overfitting | Risks 9(1):18, 2021 | doi 10.3390/risks9010018 ✓ | Bayesian alternative to PBO | Background |

### 6. Leakage: is a shuffled-target test a leakage detector?

**State of the art (2026).** Kaufman et al. (2011/2012) define leakage as information in training that would not be available at prediction time. They state that leakage detection requires domain knowledge, and treat "too good to be true" performance as a reason to investigate, not as proof.

Kapoor & Narayanan (2023) catalogue 8 leakage types in 329 papers across 17 fields. Their remedy is a documentation protocol (model info sheets).

Label-permutation tests (Ojala & Garriga 2010) assess whether a model has found any real structure, that is, whether X and y are dependent. They are exact only under exchangeability, and Phipson & Smyth (2010) give the exact (b+1)/(m+1) p-value.

Tools that target leakage itself work on the pipeline, not the scores, for example static analysis of notebook code (Yang et al. 2022).

**Answer:** no. A shuffled-target test detects signal, whether legitimate or leaked. It is a sanity check, not a leakage detector (LIT-05).

| Paper | Venue / year | DOI / arXiv (verified ✓) | Key result | Implication for temporalcv |
|---|---|---|---|---|
| Kaufman, Rosset, Perlich & Stitelman, Leakage in data mining: formulation, detection, and avoidance | KDD 2011; ACM TKDD 6(4) 2012 | doi 10.1145/2020408.2020496 ✓ (text); doi 10.1145/2382577.2382579 ✓ | Detection "require[s] some degree of domain knowledge" | Contradicts "definitive leakage detector" (LIT-05) |
| Kapoor & Narayanan, Leakage and the reproducibility crisis in machine-learning-based science | Patterns 4(9):100804, 2023 | doi 10.1016/j.patter.2023.100804 ✓; arXiv 2207.07048 ✓ (abs) | 8-type taxonomy; model info sheets | Leakage checks are structural and documentary |
| Ojala & Garriga, Permutation tests for studying classifier performance | JMLR 11(62):1833–1863, 2010 (ICDM 2009 doi 10.1109/ICDM.2009.108 ✓) | JMLR page ✓ (quoted) | Label permutation tests for real class structure | The gate's null is "no signal" |
| Phipson & Smyth, Permutation p-values should never be zero | Stat. Appl. Genet. Mol. Biol. 9(1), 2010 | doi 10.2202/1544-6115.1585 ✓ | Exact p = (b+1)/(m+1) | Check gate p-values (CVG-27) |
| Yang, Brower-Sinning, Lewis & Kästner, Data leakage in notebooks: static detection and better processes | ASE 2022 | doi 10.1145/3551349.3556918 ✓ | Static data-flow detection of leakage in notebook code | The kind of tool that targets leakage |

### 7. Block bootstrap

**State of the art (2026).** The moving-block (Künsch 1989) and stationary (Politis & Romano 1994) bootstraps are standard. Hall, Horowitz & Jing (1995) give the order of the MSE-optimal block length, n^(1/3) for variance and bias and n^(1/4) for one-sided distribution functions, and Lahiri (1999) compares the schemes. The constant is data-dependent: Politis & White (2004), with the Patton, Politis & White (2009) correction, estimate it by a flat-top lag-window plug-in, and Lahiri, Furukawa & Lee (2007) give a nonparametric plug-in. Nordman (2009) corrects the stationary-bootstrap variance. `arch` implements PW/PPW.

For clustered or few-fold inference:
- the dependent wild bootstrap (Shao 2010);
- the wild cluster bootstrap (Cameron, Gelbach & Miller 2008; MacKinnon & Webb 2017; Webb 2023; MacKinnon, Nielsen & Webb 2023).

temporalcv's n^(1/3) is a rate used as a rule (LIT-06), and its wild-cluster interval is not an interval (LIT-01).

| Paper | Venue / year | DOI / arXiv (verified ✓) | Key result | Implication for temporalcv |
|---|---|---|---|---|
| Künsch, The jackknife and the bootstrap for general stationary observations | Ann. Statist. 17(3) 1989 | doi 10.1214/aos/1176347265 ✓ | Moving-block bootstrap/jackknife | Not a permutation-test source (LIT-10) |
| Politis & Romano, The stationary bootstrap | JASA 89(428) 1994 | doi 10.1080/01621459.1994.10476870 ✓ | Geometric block lengths | Does not set the constant 1·n^(1/3) |
| Hall, Horowitz & Jing, On blocking rules for the bootstrap with dependent data | Biometrika 82(3) 1995 | doi 10.1093/biomet/82.3.561 ✓ | Optimal orders n^(1/3), n^(1/4) (via Horowitz review) | Correct cite for the rate |
| Lahiri, Theoretical comparisons of block bootstrap methods | Ann. Statist. 27(1) 1999 | doi 10.1214/aos/1018031117 ✓ | MBB/CBB beat NBB/SB in MSE | Scheme choice |
| Lahiri, Resampling Methods for Dependent Data | Springer 2003 | doi 10.1007/978-1-4757-3803-2 ✓ | Reference text | Reading |
| Politis & White, Automatic block-length selection for the dependent bootstrap | Econometric Reviews 23(1) 2004 | doi 10.1081/ETC-120028836 ✓ | Plug-in block length | Default (LIT-06) |
| Patton, Politis & White, Correction to "Automatic block-length selection…" | Econometric Reviews 28(4) 2009 | doi 10.1080/07474930802459016 ✓ | Corrects the CBB constant | Use with PW |
| Lahiri, Furukawa & Lee, A nonparametric plug-in rule for selecting optimal block lengths | Statistical Methodology 4(3) 2007 | doi 10.1016/j.stamet.2006.08.002 ✓ | NPPI rule | Alternative |
| Nordman, A note on the stationary bootstrap's variance | Ann. Statist. 37(1) 2009 | doi 10.1214/07-AOS567 ✓ | Corrects SB variance | SB users |
| Horowitz, Bootstrap methods in econometrics (review) | Annual Review of Economics 2019; arXiv | arXiv 1809.04016 ✓ (text) | Block-length orders | Source of the rates used here |
| Shao, The dependent wild bootstrap | JASA 105(489) 2010 | doi 10.1198/jasa.2009.tm08744 ✓ | Wild bootstrap for time series | Alternative to blocks |
| Cameron, Gelbach & Miller, Bootstrap-based improvements for inference with clustered errors | REStat 90(3) 2008 | doi 10.1162/rest.90.3.414 ✓ | Wild cluster bootstrap-t | `wild_bootstrap.py` lineage (LIT-01) |
| MacKinnon & Webb, Wild bootstrap inference for wildly different cluster sizes | JAE 32(2) 2017 | doi 10.1002/jae.2508 ✓ | Few/unequal clusters | Same |
| Webb, Reworking wild bootstrap-based inference for clustered errors | Canadian J. Econ. 56(3):839–858, 2023 | doi 10.1111/caje.12661 ✓ | Six-point weights for few clusters | Page range mis-cited (LIT-10) |
| MacKinnon, Nielsen & Webb, Cluster-robust inference: a guide to empirical practice | J. Econometrics 232(2):272–299, 2023 | doi 10.1016/j.jeconom.2022.04.001 ✓ | Practice guide | Reading for fold-level inference |

### 8. Time-series DML and cross-fitting

**State of the art (2026).** Chernozhukov et al. (2018) separate two devices:
- Neyman-orthogonal scores remove regularization bias;
- cross-fitting removes overfitting bias while still using all the data.

For dependent data the established scheme is neighbours-left-out cross-fitting (Semenova, Goldman, Chernozhukov & Taddy 2023). Time is split into K blocks, and the nuisances for block k are fit on the other blocks except k's neighbours, so the buffer is a whole block whose length grows with T. Gonçalves et al. (2026) apply it with K ≥ 4 to semiparametric local projections, followed by HAC. Ballinari & Wehrli (2024) and Lewis & Syrgkanis (2020) extend DML to impulse responses and dynamic treatments. All use two-sided folds with a buffer; none uses forward-only folds. #58's rewording and #57's buffered two-sided splitter are supported (LIT-08).

| Paper | Venue / year | DOI / arXiv (verified ✓) | Key result | Implication for temporalcv |
|---|---|---|---|---|
| Chernozhukov, Chetverikov, Demirer, Duflo, Hansen, Newey & Robins, Double/debiased machine learning for treatment and structural parameters | Econometrics J. 21(1) 2018 | doi 10.1111/ectj.12097 ✓; arXiv 1608.00060 ✓ (abs) | Orthogonality removes regularization bias; cross-fitting avoids overfitting | #58 wording (LIT-08) |
| Semenova, Goldman, Chernozhukov & Taddy, Inference on heterogeneous treatment effects in high-dimensional dynamic panels under weak dependence | Quantitative Economics 14(2):471–510, 2023 | doi 10.3982/QE1670 ✓; arXiv 1712.09988 ✓ (abs) | NLO cross-fitting for weakly dependent data | #57 design (LIT-08) |
| Gonçalves, Herrera, Kilian, Pesavento & Kelanemer Holban, Semiparametric local projections | Dallas Fed WP 2616, 2026 | doi 10.24149/wp2616 ✓ (text) | NLO with K≥4; folds separated by ≥ one block; Bartlett HAC with Andrews plug-in | Worked time-series recipe |
| Ballinari & Wehrli, Semiparametric inference for impulse response functions using DML | preprint 2024 | arXiv 2411.10009 ✓ | DML for IRFs with dependent data | Same direction |
| Lewis & Syrgkanis, Double/debiased machine learning for dynamic treatment effects | preprint 2020 | arXiv 2002.07285 ✓ | Dynamic-treatment DML | Background |

### 9. Forecast metrics

**State of the art (2026).** The frame is proper scoring rules (Gneiting & Raftery 2007) and consistent scoring functions (Gneiting 2011):
- a point metric should elicit the functional the user wants (MAE the median, MSE the mean);
- a probabilistic score should be proper.

**CRPS and quantile scores.** The CRPS in energy form is E|X−y| − ½E|X−X′|. The interval score and WIS approximate it from quantiles (Bracher et al. 2021).

**Emphasising extremes.** Lerch et al. (2017) show that selecting cases by outcome is improper. Threshold- or region-weighted scores (Gneiting & Ranjan 2011; Holzmann & Klar 2017) are the proper alternative.

**Scaled and relative errors.** MASE (Hyndman & Koehler 2006) scales by the in-sample one-step naive MAE. Davydenko & Fildes (2013) recommend relative MAEs averaged geometrically. Kolassa (2016, 2020) and Koutsandreas et al. (2022) show that the choice of metric changes which forecast is "best". Murphy (1988) and Winkler (1972) are the classic sources for skill and interval scores.

temporalcv's interval score is correct (LIT-12). Its CRPS is improper (LIT-01), MC-SS falls into the forecaster's dilemma (LIT-07), and its MASE wording overstates (LIT-10).

| Paper | Venue / year | DOI / arXiv (verified ✓) | Key result | Implication for temporalcv |
|---|---|---|---|---|
| Gneiting & Raftery, Strictly proper scoring rules, prediction, and estimation | JASA 102(477) 2007 | doi 10.1198/016214506000001437 ✓ | CRPS energy form; interval score | `compute_crps` wrong (LIT-01); interval score right (LIT-12) |
| Gneiting, Making and evaluating point forecasts | JASA 106(494):746–762, 2011 | doi 10.1198/jasa.2011.r10138 ✓ | Consistent scoring functions | Metric-selection docs |
| Lerch, Thorarinsdottir, Ravazzolo & Gneiting, Forecaster's dilemma: extreme events and forecast evaluation | Statistical Science 32(1):106–127, 2017 | doi 10.1214/16-STS588 ✓ (abs) | Outcome-conditioned evaluation is improper | MC-SS (LIT-07) |
| Gneiting & Ranjan, Comparing density forecasts using threshold- and quantile-weighted scoring rules | JBES 29(3):411–422, 2011 | doi 10.1198/jbes.2010.08110 ✓ | Threshold-weighted CRPS | Remedy for LIT-07 |
| Holzmann & Klar, Focusing on regions of interest in forecast evaluation | Ann. Appl. Stat. 11(4):2404–2431, 2017 | doi 10.1214/17-AOAS1088 ✓ | Proper weighted scoring rules | Remedy for LIT-07 |
| Bracher, Ray, Gneiting & Reich, Evaluating epidemic forecasts in an interval format | PLoS Comput. Biol. 17(2):e1008618, 2021 | doi 10.1371/journal.pcbi.1008618 ✓ | Weighted interval score ≈ CRPS | Natural addition to `metrics/quantile.py` |
| Hyndman & Koehler, Another look at measures of forecast accuracy | IJF 22(4) 2006 | doi 10.1016/j.ijforecast.2006.03.001 ✓ | MASE scaled by in-sample one-step naive MAE | `metrics/core.py:363` wording (LIT-10) |
| Kolassa, Evaluating predictive count data distributions in retail sales forecasting | IJF 32(3) 2016 | doi 10.1016/j.ijforecast.2015.12.004 ✓ | Point metrics can favour biased forecasts on counts; use proper scores | Metric docs |
| Kolassa, Why the "best" point forecast depends on the error or accuracy measure | IJF 36(1):208–211, 2020 | doi 10.1016/j.ijforecast.2019.02.017 ✓ | Each metric elicits a different functional | Metric docs |
| Koutsandreas, Spiliotis, Petropoulos & Assimakopoulos, On the selection of forecasting accuracy measures | JORS 73(5):937–954, 2022 | doi 10.1080/01605682.2021.1892464 ✓ | Measure choice affects model selection | Metric docs |
| Davydenko & Fildes, Measuring forecasting accuracy: the case of judgmental adjustments to SKU-level demand forecasts | IJF 29(3):510–522, 2013 | doi 10.1016/j.ijforecast.2012.09.002 ✓ | Geometric-mean relative MAE | Option |
| Murphy, Skill scores based on the mean square error and their relationships to the correlation coefficient | Monthly Weather Review 116(12) 1988 | doi 10.1175/1520-0493(1988)116<2417:SSBOTM>2.0.CO;2 ✓ | MSE skill-score decomposition | Skill-score docs |
| Winkler, A decision-theoretic approach to interval estimation | JASA 67(337) 1972 | doi 10.1080/01621459.1972.10481224 ✓ | Interval score | Matches code (LIT-12) |

---

## Citation hygiene

The checks behind this table were Crossref lookups and, where marked, primary text. "Correct citation" gives the verified replacement.

| # | Site(s) | As cited | Problem | Correct citation (verified ✓) |
|---|---|---|---|---|
| 1 | `src/temporalcv/gates.py:62-64` | "Hewamalage, H., Bergmeir, C. & Bandara, K. (2023). Forecast evaluation for data scientists… IJF 39(3), 1238-1268" | **Wrong authors and venue.** It conflates Hewamalage, Bergmeir & Bandara (2021, IJF, an RNN paper) with the DMKD paper. IJF 39(3):1238–1252 is Short & Mohler. | Hewamalage, Ackermann & Bergmeir (2023), DMKD 37(2):788–832, doi 10.1007/s10618-022-00894-5 ✓ |
| 2 | `src/temporalcv/statistical_tests.py:727`, `:750-751`, `:885`, `:892` | "Coroneo & Iacone (2016). Comparing Predictive Accuracy in Small Samples. J. Forecasting 35(7), 608-625"; used for "large bandwidth can cause negative variance" | **No such article.** J. Forecasting 35(7) holds other papers. The paper is about fixed-smoothing asymptotics; the negative-variance result is HLW (2017). | Coroneo & Iacone (2020), JAE 35(4):391–409, doi 10.1002/jae.2756 ✓; Harvey, Leybourne & Whitehouse (2017), IJF 33(4):833–847, doi 10.1016/j.ijforecast.2017.05.001 ✓ |
| 3 | `src/temporalcv/conformal.py:190`, `:1350` | "Romano, Sesia, Candes (2019). Conformalized Quantile Regression" | **Wrong co-author.** The absolute-residual split method is also not CQR (the same mismatch appears at `:14`, `:49`, `:161`). | CQR: Romano, Patterson & Candès (2019), arXiv 1905.03222 ✓. Split conformal: Lei et al. (2018), JASA 113(523), doi 10.1080/01621459.2017.1307116 ✓ |
| 4 | `src/temporalcv/conformal.py:20` | "[T3] Default gamma=0.1 … (recommended in paper…)" | **False.** GC 2021 use γ=0.005, on α, not on y. | Gibbs & Candès (2021), arXiv 2106.00170 ✓ (text) |
| 5 | `SPECIFICATION.md:366-378`; `docs/knowledge/mathematical_foundations.md:204-213`; `src/temporalcv/conformal.py:16`, `:51`, `:372`, `:410` | q-space update credited to "Gibbs & Candès (2021)" | **Misattribution.** This is quantile tracking. | Angelopoulos, Candès & Tibshirani (2023), arXiv 2307.16895 ✓ |
| 6 | `src/temporalcv/conformal.py:575`, `:630-631` | "Yang, R., Candès, E.J. & Lei, L. (2024)" | **Author list wrong** (first author Zitong Yang; four authors); also preprint, not [T1]. | Yang et al. (2024), Bellman conformal inference, arXiv 2402.05203 ✓ |
| 7 | `src/temporalcv/statistical_tests.py:488`; `SPECIFICATION.md:145-147`; `docs/knowledge/mathematical_foundations.md:89-99` | 4(n/100)^(2/9) as "Andrews (1991) rule" | **Misattribution.** Andrews's plug-in is 1.1447(α̂(1)n)^(1/3). The 4(T/100)^(2/9) rule comes from Newey & West (1994), where (from memory, text not read) it is the Bartlett pilot lag. STAT-22 says it is "neither". | Newey & West (1994), RES 61(4):631–653, doi 10.2307/2297912 ✓ |
| 8 | `src/temporalcv/statistical_tests.py:514-517`; `SPECIFICATION.md:193-200` | SN critical values "[T2]" and limit "W(1)²/∫W(r)²dr" | **Unsourced values and wrong limit** (a Brownian bridge, not a Brownian motion). | Lobato (2001), JASA 96(455), doi 10.1198/016214501753208726 ✓; Shao (2010), JRSSB 72(3), doi 10.1111/j.1467-9868.2009.00737.x ✓ |
| 9 | `src/temporalcv/cv.py:618`, `:716-717`; `docs/api/cv.md:236` | "[T1] Per Bergmeir & Benitez (2012), gap must equal or exceed horizon" | **Not in the paper** (research-kb full text). The paper recommends blocked CV, and its non-dependent CV removes points within the model's lag order. | For gap ≥ h: Tashman (2000), doi 10.1016/S0169-2070(00)00065-0 ✓; h-block: Burman, Chow & Nolan (1994), doi 10.1093/biomet/81.2.351 ✓; or state it as a derived rule (the h-step target overlaps training labels) |
| 10 | `SPECIFICATION.md:420` | "Min samples/inner fold 30 \| Bergmeir (2012) recommendation" | **Not found** in the B&B 2012 text. | Mark as a project heuristic [T3] |
| 11 | `src/temporalcv/inference/block_bootstrap_ci.py:10`; `SPECIFICATION.md:448`, `:454`; `gates.py:362-364`, `:389`, `:545`, `:771`; `bagging/strategies/block_bootstrap.py:77` | "[T1] Optimal block length n^(1/3) (Politis & Romano 1994)"; "n^(1/3) per Kunsch (1989)" | **Imprecise.** The papers give a rate (HHJ 1995), not a rule with constant 1. | HHJ (1995), doi 10.1093/biomet/82.3.561 ✓ (rate); Politis & White (2004), doi 10.1081/ETC-120028836 ✓ + PPW (2009), doi 10.1080/07474930802459016 ✓ (constant) |
| 12 | `src/temporalcv/gates.py:13`, `:18` | "[T1] Block-permutation test preserves temporal dependence (Künsch 1989)" | **Imprecise.** Künsch (1989) is about the block bootstrap and jackknife, not permutation tests. | Cite as an analogy, or cite permutation-test sources (Ojala & Garriga 2010; Phipson & Smyth 2010, doi 10.2202/1544-6115.1585 ✓) and drop [T1] |
| 13 | `src/temporalcv/inference/wild_bootstrap.py:20`, `:143` | Webb (2023) CJE 56(3), "839-867" | **Wrong pages.** | 56(3):839–858, doi 10.1111/caje.12661 ✓ |
| 14 | `src/temporalcv/cv_financial.py:12`, `:23`, `:121`, `:203`, `:227`, `:288`, `:320`, `:496`, `:673`; `docs/api/cv_financial.md:99`; `:25` and `docs/api/cv_financial.md:100` | "De Prado (2018)"; "Lopez de Prado & Lewis (2019)" without venue | **Wrong surname** ("López de Prado"); missing venue. CVG-13 reports that CPCV is ch. 12, not 7.4 (`:496`). | López de Prado (2018), Wiley; López de Prado & Lewis (2019), Quantitative Finance 19(9):1555–1565, doi 10.1080/14697688.2019.1622311 ✓ |
| — | `src/temporalcv/metrics/core.py:363` | "MASE < 1: Model beats naive forecast" | **Imprecise.** It beats the *in-sample one-step* naive MAE, which is not the out-of-sample h-step naive. | Hyndman & Koehler (2006), doi 10.1016/j.ijforecast.2006.03.001 ✓ |
| — | `statistical_tests.py` DM docs; `conformal.py` header | DM cites Diebold (2015) and HLN (1997); ACI cites only GC (2021) | **Dated.** The small-sample DM literature (HLW 2017; CI 2020) and the 2023–2026 online-conformal literature are absent. | See area tables 1 and 3 |
| — | ~208 author–year lines in `src/`, 3 with DOI or arXiv; 0 in `SPECIFICATION.md` and `mathematical_foundations.md` | — | **No DOIs.** | Add DOIs from the tables above |
| — | myga-forecasting `[T2]` tags (11 lines; 47 myga lines in 17 files) | "[T2] … (myga-forecasting-v2 …)" | **Non-public evidence** cited as empirical validation. | See LIT-11 for how to cite it |

Rows 1–14 are the 14 wrong or misattributed citations counted in LIT-10. The rows marked "—" are imprecise, dated or missing citations.

**Guidance on citing non-public evidence:** see LIT-11, Options 1–6. In short:
- give it its own tier tag, a stable identifier, a date and a description of the data and measurement;
- prefer a public synthetic reproduction cited by test file;
- never present it as [T1], or as overriding published results;
- list it in the planned citation matrix's "Internal references" section.

## Prioritized reading list (10)

1. **Angelopoulos, Candès & Tibshirani (2023), Conformal PID control**, NeurIPS, arXiv 2307.16895. It names the rule `AdaptiveConformalPredictor` implements and gives the scale fix for #55. Read with Gibbs & Candès (2021), arXiv 2106.00170.
2. **Angelopoulos, Barber & Bates (2024), Online conformal prediction with decaying step sizes**, ICML, arXiv 2402.01139. The best-founded default step-size policy.
3. **Lazarus, Lewis, Stock & Watson (2018), HAR inference: recommendations for practice**, JBES, doi 10.1080/07350015.2018.1506926. The exact recipe for #56.
4. **Coroneo & Iacone (2020), Comparing predictive accuracy in small samples using fixed-smoothing asymptotics**, JAE, doi 10.1002/jae.2756, with Harvey, Leybourne & Whitehouse (2017), IJF. DM at h > 1, and the correct citations.
5. **Shao (2010), A self-normalized approach…**, JRSSB, doi 10.1111/j.1467-9868.2009.00737.x, with Lobato (2001). Needed to repair the SN option.
6. **Kaufman, Rosset, Perlich & Stitelman (2012), Leakage in data mining**, TKDD, doi 10.1145/2382577.2382579, with Ojala & Garriga (2010). The basis for reframing the gates.
7. **Lerch et al. (2017), Forecaster's dilemma**, Statistical Science, doi 10.1214/16-STS588. MC-SS and any outcome-conditioned metric.
8. **Gneiting & Raftery (2007), Strictly proper scoring rules**, JASA, doi 10.1198/016214506000001437. CRPS and interval score.
9. **Politis & White (2004)**, doi 10.1081/ETC-120028836, **with Patton, Politis & White (2009)**. Block-length selection.
10. **Semenova, Goldman, Chernozhukov & Taddy (2023)**, QE, doi 10.3982/QE1670, with Gonçalves et al. (2026), Dallas Fed WP 2616, as the worked application. NLO cross-fitting for #57.

Next after these: Hansen, Lunde & Nason (2011), the MCS; Quaedvlieg (2021), multi-horizon SPA; Bates, Hastie & Tibshirani (2024), CV variance.

## Open questions
1. **4(T/100)^(2/9).** Is it NW (1994)'s Bartlett pilot lag (my recollection) or a later textbook rule? I did not read NW (1994). STAT-22 says it is "neither". Either way, "Andrews (1991)" is wrong.
2. **#57 default buffer.** Should it be one full block (NLO, which grows with T), or a user-set g with a warning that g must grow with T? The literature I read uses the former only.
3. **Implement or delegate?** Should temporalcv implement PW block lengths, MCS/StepM/SPA and α-ACI, or delegate them to arch and MAPIE (EXT-13 positioning)? The literature does not decide this. It only says which methods are correct.
4. **MC-SS.** Should it be redefined on information known at the forecast origin (LIT-07 A), or kept only as a descriptive diagnostic?
5. **myga evidence.** Can the maintainers publish a redacted description of the myga-forecasting evidence (data type, n, horizon, what was measured)? Without it, the 11 tags can only be demoted.
6. **Bellman.** Should `BellmanConformalPredictor` survive to 3.0 under any name?

## What I didn't look at
- **Giacomini & White (2006), full text.** The working-paper PDF came back as HTML. The LIT-01 GW row rests on the abstract and my simulation, not on the paper's statistic as printed.
- **Hall, Horowitz & Jing (1995), full text.** The n^(1/3) and n^(1/4) rates come from Horowitz's review (arXiv 1809.04016). The n^(1/5) two-sided rate is unverified, so I do not use it.
- **Newey & West (1994), Lobato (2001) and Shao (2010), full texts.** Not read. The 45.4 and 6.74 values are confirmed by my own simulation (20,000 reps), not by reading the tables.
- **Wild-bootstrap papers** (CGM 2008, MW 2017, Webb 2023, MNW 2023). Verified by DOI only. The LIT-01 wild-bootstrap row rests on simulation plus the logical requirement that an interval contain its estimate.
- **López de Prado (2018).** The book's ISBN was not verified via Crossref, and I did not check the chapter numbers (I defer to CVG-13).
- **Arian et al. (2024).** The abstract came from a third-party aggregator, not the publisher page.
- **No peer-reviewed critique of CPCV found.** The search turned up only blog posts.
- **Stankeviciute et al. (2021).** No arXiv id or DOI found; marked unverified and not used.
- **Verified to exist but not read, so not used for any claim:**
  - Cerqueira, Oliveira & Roque, arXiv 2611.08252;
  - Lusompa (2025), KC Fed RWP 25-17, doi 10.18651/rwp2025-17;
  - Ciganovic, D'Amario & Tancioni, arXiv 2603.10999;
  - Fang, arXiv 2611.20905;
  - Srinivas, arXiv 2507.02496;
  - Albelali & Ahmed, arXiv 2512.06932;
  - KOWCPI, arXiv 2405.16828;
  - HopCPT (NeurIPS 2023);
  - MVP, arXiv 2206.01067;
  - Feldman et al., arXiv 2205.09095;
  - Angelopoulos, Barber & Bates book, arXiv 2411.11824.
- **research-kb coverage** was poor for HAC, DML, bootstrap, leakage and metrics. Useful hits were only DM 1995, HLN 1997, Bergmeir & Benítez 2012, Barber et al. 2023 and Romano–Sesia–Candès 2020 chunks (11 queries in all).
- **Notebooks.** I did not open `notebooks/01_why_temporal_cv.ipynb` or any other notebook (LIT-13 confidence is medium for that reason).
- **CW self-normalized branch.** Not simulated separately. It shares the SN code path (`statistical_tests.py:1463-1517`), and STAT-01 tests it.
- **Not re-checked:** `compare_horizons` (I rely on STAT-08) and the RC/SPA code (I rely on STAT-04 and EXT-03).
- **Out of my nine areas:** changepoint, regime and lag-selection literature.
- **Not run:** the full test suite, mypy, ruff and Sphinx, which the main thread runs.
- **Ephemeral scripts.** The scratch scripts (`F/*.py`) will not survive cleanup. The setups needed to reproduce each number are stated in the findings.
