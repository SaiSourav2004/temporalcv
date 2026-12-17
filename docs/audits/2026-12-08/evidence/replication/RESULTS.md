# R1: Replication map

**Scope.** One replication target per public statistical method in temporalcv at `55b87d9`.
Every number below is printed by a script in this folder (the `.out` file is named) or quoted from
a source with its table/page. "Not accessed" marks anything I could not open.

`<stg>` below is this folder. Python is `$PY`. R calls use an `R_LIBS` that holds forecast 9.0.2,
sandwich 3.1-3 and urca 1.3-4, plus forecastdom 0.1.1, which the agent installed into a local
`rlib/` that is not kept (`cw_parity.py` needs it). All `.out` files were regenerated after the
coordinator's 14:00–14:06 `sed -i` passes and checked complete. The downloaded papers under
`<stg>/web/` and `recheck/` are not kept; each is cited by table and page.

## Question

Which public temporalcv methods have (a) a published number an example can reproduce, (b) only an
independent implementation to agree with, or (c) neither; and which targets should the 2.4.0
replication suite implement first?

## Positions

- **C (Claude).** The existing "known-answer" tests do not check the library: the self-normalized
  and PT tests copy the library's own constants and formula, and the golden fixture holds
  hand-typed ranges (C06:7, C06:19, C06:222-239). Delegate where arch/statsmodels are correct and
  check parity (C14:17); statsmodels 0.15 DM as test oracle (C11:13); a statsmodels oracle for PT
  (C11:180-181); an arch parity test for SPA (C14:135).
- **X (Codex).** DM/HAC got independent R-vector checks; "the GW, PT and encompassing alternatives
  and the full family of SPA null designs did not receive independent replication. Extend
  same-input reference cases before advertising general parity" (X03:133). Build a new estimator
  only after writing the reference case (X08:36).
- **G (Gemini).** Phase 3E "True Verification Oracles": goldens from R `forecast::dm.test`,
  R `conformalForecast` (scp/acp/pid/acmcp), R `scoringutils`, `arch.bootstrap` (SPA/RC/MCS) and
  statsmodels `diebold_mariano_test`, with the generation scripts committed (G09:64); arch only as
  a parity oracle (G07:91).
- All three stop at same-input parity. None proposes reproducing a *published* table.

## Method

| Script | Output | What it settles |
|---|---|---|
| `inventory.py` | `inventory.out` | file:line and docstring citation of every public object |
| `m4_naive2.py` | `m4_naive2.out` | M4 Naive2 sMAPE/MASE from the official submission file |
| `kpss_nporg.R`, `kpss_nporg.py` | `kpss_nporg_R.out`, `kpss_nporg.out` | KPSS on the 14 Nelson–Plosser series, l = 0..8, vs urca and vs KPSS's printed table |
| `r_parity.py` (+`r_parity.R`) | `r_parity.out` | DM h=1/4, HAC kernels, bandwidths, ADF, PP vs R / statsmodels / arch |
| `pt_parity.py` | `pt_parity.out` | PT vs statsmodels and the Pearson χ² identity |
| `cw_parity.py` | `cw_parity.out` | Clark–West h=1 vs forecastdom |
| `lb_lag_parity.py` | `lb_lag_parity.out` | Ljung–Box (residual gate) and AIC/BIC lag choice vs statsmodels |
| `parity_probes.py` | `parity_probes.out` | pinball, Brier, PR-AUC, Huber, CRPS, AR bounds, CPCV, WalkForwardCV, split conformal, PELT |
| `bootstrap_variance.py` | `bootstrap_variance.out` | MBB and SB bootstrap variance of the mean vs exact formulas |
| `hansen_table2.py` | `hansen_table2.out` | Hansen (2005) Table 2 cells with arch and temporalcv |
| `gr_table2.py` | `gr_table2.out` | Gneiting & Raftery (2007) Table 2 interval scores with `compute_interval_score` |

Command for each: `cd <stg> && $PY -I <script>.py > <script>.out 2>&1` (R scripts:
`Rscript kpss_nporg.R > kpss_nporg_R.out`). Paper and package checks: the cached sources in
`$S/refuter/sources/`, new downloads in `<stg>/web/`
(`papers/`, `papers2/`, `pkgs/`, `leak/`, `hl2005/`), CRAN/PyPI pages, and imports in dev313.
Three sub-agents did the web reading; each quoted page/table numbers, and I re-checked the KPSS,
M4, Hansen, GW, Coroneo–Iacone and Kaufman numbers against the texts or by computation.

## Result

### Step 1. Inventory

`inventory.out` lists all 189 names in `temporalcv.__all__` plus the public `__all__` of
`temporalcv.inference`, `.metrics`, `.metrics.event`, `.statistical_tests` and `.bagging`, with
file:line and the docstring's References. The table below keeps the objects that implement a
method from the literature. File paths are relative to `src/temporalcv/`; line numbers are the
`def`/`class` line at `55b87d9`. Plain utilities left out are listed after the table.

### Step 2. Replication map

Status key: **now** = replicable now (a published or analytic number exists and the current code
should already match; where I ran it, it does); **repair** = after repair (a target exists, but
an audit found a defect); **parity** = parity only (no published number; an independent
implementation exists); **none** = no target found. "Parity (fails)" means the parity check exists
but the current code would not pass it.

#### Forecast comparison

| # | Method (file:line) | Paper (docstring cites) | Target | Data public? | Author code | Independent implementation | Status |
|---|---|---|---|---|---|---|---|
| 1 | `dm_test`, HAC path (`statistical_tests.py:657`); `compute_hac_variance` (:445); `compare_horizons` (:2346); `compare_models_horizons` (:2481); `compute_dm_influence` (`diagnostics/influence.py:83`) | Diebold, F.X. & Mariano, R.S. (1995), Comparing predictive accuracy, *JBES* 13(3), 253–263; Harvey, D., Leybourne, S. & Newbold, P. (1997), Testing the equality of prediction mean squared errors, *IJF* 13(2), 281–291 | Coroneo & Iacone (2020), *JAE* 35(4), 391–409, **Table 1** (p. 9): SPF vs random walk, real output growth, DM with rectangular window of lag = horizon ("WCE-DM"), 1987Q1–2016Q4, T=120: **4.85, 2.78, 1.84, 1.46, 2.13** at horizons 0–4 (read in `refuter/sources/ci/ci.txt`). Also HLN (1997) **Table 1** (p. 285): percentage of rejections of nominal 10% two-sided tests, iid N(0,1) errors, squared loss, 10,000 reps. At h = 2 the modified test gives 16.4 / 14.2 / 12.2 / 11.2 / 10.8 / 10.5 / 10.3 at n = 8 / 16 / 32 / 64 / 128 / 256 / 512, and the original DM test 30.0 / 20.3 / 15.1 / 12.4 / 11.5 / 10.9 / 10.5 (`web/papers/recheck/harvey_dm_adjustment_1997.txt`, not kept). The modified test uses the rectangular window, so this targets the repaired `dm_test` (16 E1) | Yes: Philadelphia Fed SPF and real-time data set | Coroneo & Iacone: data in the JAE data archive (`qed.econ.queensu.ca/jae/datasets/coroneo002/`, Open Data Badge); code not checked. HLN (1997): none (GAUSS, p. 284) | R `forecast` 9.0.2 `dm.test(varestimator="acf"/"bartlett")`; statsmodels 0.15.0 `diebold_mariano_test`; R `forecastdom` 0.1.1 `dm_test`; R `multDM` | **now at h=1, repair at h>1.** `r_parity.out`: h=1 temporalcv −1.835086 = R acf = R bartlett = statsmodels. h=4: temporalcv −1.403655, R acf −1.360860, R bartlett and statsmodels −1.405716 (three conventions, none equal to temporalcv) |
| 2 | `dm_test(variance_method="self_normalized")`; `compute_self_normalized_variance` (`statistical_tests.py:528`, in that module's `__all__`); SN path of `cw_test`, `compare_horizons` | Shao, X. (2010), A self-normalized approach to confidence interval construction in time series, *JRSSB* 72(3), 343–366; Lobato, I.N. (2001), Testing that a dependent process is uncorrelated, *JASA* 96(455), 1066–1076 | Lobato (2001) **Table 1**: K = 1 critical values of the squared statistic, 28.31 / 45.40 / 99.76 at 10 / 5 / 1%, located through two secondary sources (the *JASA* page was not accessed; P7 in `sources/RESULTS.md`). A simulation reproduces them (`sources/p7_lobato_sim.out`; 16 S8). The size of the repaired test is then a Monte Carlo target | n/a (distributional) | none | none found as a package | **repair** (blocker in C04:91-97, X03:11-36, G04:96). The existing `tests/known_answer/test_sn_critical_values.py:44-67` asserts a dict of 2.22/1.95… against itself; the same constants sit at `statistical_tests.py:517-525` |
| 3 | `gw_test` (`statistical_tests.py:970`) | Giacomini, R. & White, H. (2006), Tests of conditional predictive ability, *Econometrica* 74(6), 1545–1578 | Size table: working paper (April 2003, BC WP 572) **Table 1**, "Empirical size of nominal .1 tests", 10,000 reps, h_t=(1, ΔL_t): σ²=.1 → .098 .097 .097 .088 .093 for m=36, 60, 120, 240, 360; σ²=1 → .089 .093 .094 .093 .095 (`refuter/sources/gw/gw.txt:1454-1460`). DGP built on monthly CPI 1959:1–1998:12 (second log difference). The published 2006 text was not reached (16 P2), so its tables are unchecked | Yes (CPI, FRED/BLS) | `CPAtest.m` ("Raffaella Giacomini, 2003"), read in two third-party GitHub copies that cite runmycode.org companion 88 (not accessed). Licence unknown; not redistributed. At τ > 1 it applies Bartlett weights to demeaned instruments (`multistep/RESULTS.md`, E3) | R `forecastdom` 0.1.1 `gw_test` — **not a faithful oracle**: it demeans and uses Newey–West lags ⌊1.2n^{1/3}⌋ (`forecastdom:::covnw`), not GW's uncentred Ω̂; R `RCtest` 1.2; `afmtools::gw.test` archived 2013 | **repair** (C04:155-159, G04:108; refuter `c4_gw.py`: size 0.0095 ± 0.0022 at nominal 5%, n=200) |
| 4 | `cw_test` (`statistical_tests.py:1258`) | Clark, T.E. & West, K.D. (2007), Approximately normal tests for equal predictive accuracy in nested models, *J. Econometrics* 138(1), 291–311 | Clark & West, Kansas City Fed RWP 05-05 (November 2005; the working-paper version, the 2007 article was not read), **Table 1**: share of 10,000 simulations above 1.282 (one-sided 10%), one-step forecasts. DGP 1, R = 120, rolling: MSPE-adjusted .072 / .073 / .074 / .091 and MSPE-normal .012 / .003 / .001 / .000 at P = 120 / 240 / 360 / 720 (`web/papers/cw_kc.txt:1750-1790`, not kept). Empirical: **Table 7**, S&P 500 excess returns (R = 120, P = 492) and GDP growth (R = 67, P = 80) | Tables 1–2: DGP (§6, eq. 6.5). Table 7: partly proprietary (FAME, Global Insight); the Chicago Fed index and the Fama/French rate are public | none found | R `forecastdom` 0.1.1 `cw_test` (h=1, OLS t with iid SE) | **repair** for `loss="absolute"` (squared adjustment on an absolute loss: C04:699-703, X03:83, G04:126); **parity** for squared loss, after fixing the sign and divisor convention: `cw_parity.out`: temporalcv −2.6251731 vs forecastdom +2.6164079 — opposite sign convention, and |ratio| = 1.003350 = √(n/(n−1)) (variance divisor n vs n−1); `harvey_correction` had no effect at h=1 |
| 5 | `pt_test`, 2-class (`statistical_tests.py:1541`); 3-class mode is tagged [T3] ad hoc (:25) | Pesaran, M.H. & Timmermann, A. (1992), A simple nonparametric test of predictive performance, *JBES* 10(4), 461–465 | PT (1992) §3, p. 464, two applications. (i) CBI price expectations, 1959(1)–1985(4): S_n = 5.44 from printed summary proportions. The OCR'd inputs with the printed variances give 5.50, not 5.44, so the page scan must be read before this becomes a test; with the same inputs the current code's formula (adding V(P*)) gives 4.22. (ii) INSEE demand expectations, 3 × 3: **Table 1** prints the January 1985 counts, and **Table 2** gives s_n² = 285.6 / 194.6 / 182.8 / 175.6 for January / March / June / October 1985 (5% value of χ²₁: 3.84), against goodness-of-fit χ² 410.7 / 254.1 / 276.1 / 294.5. This is the target for the 3-class repair (16 Q4). Exact identity: PT² equals the 2×2 Pearson χ² (`pt_parity.out`: statsmodels PT 3.6020 = √χ² 3.6020 at n=60; 9.0748 = 9.0748 at n=500) | CBI: summary proportions only. INSEE: the January 1985 counts are printed in Table 1 (lost in the OCR; the firm-level data were private) | none | statsmodels 0.15.0 `stats.diagnostic.pesaran_timmermann`; R `rugarch` 1.5-6 `DACTest(test="PT")`; R `tstests` 1.0.2 `dac_test` | **repair**: `pt_parity.out` temporalcv 2.4835 vs 3.6020 (n=60), 6.4055 vs 9.0748 (n=500). The existing `tests/known_answer/test_pt_paper_values.py:79` encodes `var_total = var_p_hat + var_p_star`, the defect |
| 6 | `compare_multiple_models` (`statistical_tests.py:1882`) | none of its own (pairwise DM + Bonferroni; cites HLN 1997) | none published | n/a | n/a | pairwise two-sided `forecast::dm.test` or statsmodels DM + `p.adjust`; for an MCS alternative R `MCS` 0.2.1 `MCSprocedure`, `arch.bootstrap.MCS` | **parity (fails)**: orders each pair by sample loss then tests one-sided (code at :1990-2003, cmp_stats §12); G measured FWER 9.8% (G04:127) |
| 7 | `forecast_encompassing_test` (`statistical_tests.py:2671`); `forecast_encompassing_bidirectional` (:2808) | Harvey, D.I., Leybourne, S.J. & Newbold, P. (1998), Tests for forecast encompassing, *JBES* 16(2), 254–259 | HLN (1998) was not read. Its precursor, Harvey's 1997 PhD thesis, **Table 3.4** (p. 115; h = 2, normal errors, θ = 0.9, one-sided 5%), gives sizes of 5.37 / 5.38 / 5.47 / 5.43% for the modified test at n = 64 / 128 / 256 / 512 (`multistep/RESULTS.md`, E4) | DGP | none | No CRAN package implements the HLN (1998) test (sub-agent search of CRAN metadata); `forecastdom::enc_new` is Clark–McCracken ENC-NEW, a different statistic | **repair**: implement MHLN for h ≥ 1 (16 E4); at h > 1 the current statistic depends on the units of y (h>1 blocker: C04:216, G04:118) |
| 8 | `reality_check_test` (`statistical_tests.py:3059`) | White, H. (2000), A reality check for data snooping, *Econometrica* 68(5), 1097–1126 | Hansen (2005) **Table 2**, column RC^u (= White's RC), p. 373; e.g. (Λ0,Λ1)=(0,0): .053 at 5%, .101 at 10%. White's own application was not read (only p. 1102; 16 P5) | DGP fully specified | none obtained: Hansen's simulations used Ox 3.30 (p. 372), and a download of his SPA manual returned an HTML page | `arch` 9.0.0 `bootstrap.SPA(studentize=False)` (lower/consistent/upper) | **repair** (C04:190, X03:111, G04:113). `hansen_table2.out` (1,000 reps, B = 1,000; s.e. ≈ 0.007 at 5%): arch's RC^u gives .055 / .002 / .484 at 5% for (Λ0, Λ1) = (0, 0) / (2, 0) / (0, −3), against the published .053 / .002 / .470. temporalcv's `reality_check_test` gives .058 / .013 / .708. It matches the size at (0, 0) but rejects far more often in the other two cells, so it is not White's RC (16 E5) |
| 9 | `spa_test` (`statistical_tests.py:3217`) | Hansen, P.R. (2005), A test for superior predictive ability, *JBES* 23(4), 365–380 | **Table 2** (m=100, n=200) and **Table 3** (n=1,000): rejection rates of RC^{l,c,u} and SPA^{l,c,u} over 10,000 samples, DGP in §4 (p. 372-373); e.g. SPA^c at 5%: .060 (Λ0=Λ1=0), .012 (Λ0=2), .764 (Λ1=−3). Empirical: **Table 6** (p. 377), US inflation, m=3,304, n=160, SPA^c p = .741 / .048 / .100 for the three universes. Second empirical target: Hansen & Lunde (2001 WP No. 84, **Table 4**, IBM, 330 models vs GARCH(1,1)): MSE2 p-values DS^l .0970, DS^c .0975, DS^u .1415 (`<stg>/web/hl2005/hl.txt`; the 2005 *JAE* version not accessed) | Table 2/3: DGP. Table 6: FRED series, but 2004-vintage revisions differ. Hansen–Lunde: JAE archive, bundled as `forecastdom::hl2005` (MIT) | none obtained: Hansen's simulations used Ox 3.30 (p. 372), and a download of his SPA manual returned an HTML page | `arch` 9.0.0 `bootstrap.SPA` (p-values lower/consistent/upper); R `forecastdom` 0.1.1 `spa_test` | **repair**. `hansen_table2.out`: every arch cell, RC^{l,c,u} and SPA^{l,c,u} at 5% and 10% in all three designs, is within 1.6 s.e. of Table 2; e.g. SPA^c .057 / .012 / .753 at 5% against .060 / .012 / .764. temporalcv's main p-value rejects in 0 of 1,000 runs in every cell. Its `pvalue_consistent` gives .063 / .016 / .734 (near SPA^c, but it is Hansen's upper p-value, 16 E5), and `pvalue_lower` gives .025 / .000 / .224 against SPA^l .062 / .018 / .848 |

#### HAC and bandwidth

| # | Method | Paper | Target | Data | Author code | Independent implementation | Status |
|---|---|---|---|---|---|---|---|
| 10 | `bartlett_kernel` (`hac.py:201`), `parzen_kernel` (:218), `long_run_covariance` (:390), `newey_west_se` (:537), `newey_west_covariance` (:633) | Newey, W.K. & West, K.D. (1987), *Econometrica* 55(3), 703–708; Andrews, D.W.K. (1991), *Econometrica* 59(3), 817–858; Andrews & Monahan (1992), *Econometrica* 60(4), 953–966 | no printed worked example in these papers that the library's inputs reproduce | n/a | none | R `sandwich` 3.1-3 `lrvar`, `kernHAC`, `NeweyWest`; `arch.covariance.kernel`; statsmodels `cov_hac` | **parity**, passes: `r_parity.out` Bartlett L=4 2.1676501885 = sandwich `lrvar(bw=5)·n`; Parzen 2.0911339840 = 2.0911339840 (temporalcv lag L ↔ sandwich bw = L+1) |
| 11 | `quadratic_spectral_kernel` (`hac.py:232`) | Andrews (1991) | as #10 | n/a | none | `sandwich::lrvar(kernel="Quadratic Spectral")` | **parity (fails)**: 2.3943597144 vs 2.4051446655 (`r_parity.out`); the sum stops at lag L (C04:543-545) |
| 12 | `optimal_bandwidth` (`hac.py:312`) | Andrews (1991) AR(1) plug-in; Newey & West (1994), *REStud* 61(4), 631–653 | none printed; "newey_west" here is ⌊T^{1/3}⌋, not the NW (1994) selector (hac.py module docstring) | n/a | none | `sandwich::bwAndrews`, `bwNeweyWest`; arch `bandwidth_method` | **parity** for "andrews" (temporalcv 7 vs bwAndrews 7.6552 in bw units — the integer rounding convention must be pinned first); **none** for "newey_west": it is ⌊T^{1/3}⌋, a rate heuristic (docstring `hac.py:325-329`); the separate 4(T/100)^{2/9} default in `statistical_tests.py:488-506` is mislabelled as Andrews/NW94 (STAT-22, C04:49) |

#### Stationarity

| # | Method | Paper | Target | Data | Author code | Independent implementation | Status |
|---|---|---|---|---|---|---|---|
| 13 | `kpss_test` (`stationarity.py:198`); used by `check_stationarity` (:346) | Kwiatkowski, Phillips, Schmidt & Shin (1992), *J. Econometrics* 54, 159–178 | Cowles DP 979 (1991) **Table 2** (PDF p. 27): η_μ, η_τ for the 14 Nelson–Plosser series, l = 0..8; Table 1 critical values .347/.463/.574/.739 (level), .119/.146/.176/.216 (trend) | Yes: `urca::nporg` (original data, to 1970). `tseries::NelPlo` is the extended set and does not fit | none | `urca::ur.kpss`, `tseries::kpss.test`, `arch.unitroot.KPSS`, statsmodels `kpss` | **now — verified.** `kpss_nporg.out`: real GNP η_τ 0.6299/0.1370 at l=0/8 vs printed .630/.137; CPI 1.8535/0.2463 vs 1.85/.246; unemployment 0.2161/0.0605 vs .216/.061; all 14 × 2 × 9 values identical to urca to 3 dp |
| 14 | `adf_test` (`stationarity.py:120`; wraps statsmodels `adfuller`) | Dickey, D.A. & Fuller, W.A. (1979), *JASA* 74(366), 427–431 | Nelson & Plosser (1982) Table 5 (τ statistics on the same data) — **not accessed**, value unverified | Yes (`urca::nporg`) | none | `urca::ur.df`, `arch.unitroot.ADF`, `tseries::adf.test` | **parity**, passes: log real GNP, trend, k=2: −2.935427 in temporalcv, urca and arch (`r_parity.out`). Becomes "now" once NP (1982) Table 5 is read |
| 15 | `pp_test` (`stationarity.py:282`) | Phillips, P.C.B. & Perron, P. (1988), *Biometrika* 75(2), 335–346 | PP (1987 Cowles DP 795-R) **Table 1**: Monte Carlo size of Z(t_α), T=100, 2,000 reps, MA(1) errors; e.g. θ=0, l=2 → .063. No Nelson–Plosser Z_t values found | DGP | none | `arch.unitroot.PhillipsPerron`, `urca::ur.pp`, `tseries::pp.test` | **repair**: temporalcv −2.026151 equals plain DF with 0 lags; arch PP −1.892804, urca −2.426196 (`r_parity.out`; arch and urca differ by bandwidth rule) |

#### Lag selection

| # | Method | Paper | Target | Data | Author code | Independent implementation | Status |
|---|---|---|---|---|---|---|---|
| 16 | `select_lag_aic` (`lag_selection.py:184`), `select_lag_bic` (:276), `auto_select_lag` (:364) | Akaike, H. (1974), *IEEE TAC* 19(6), 716–723; Schwarz, G. (1978), *Ann. Stat.* 6(2), 461–464 | none printed | n/a | n/a | statsmodels `ar_select_order(ic=…)`; R `ar(method="ols", aic=TRUE)` | **parity**, passes on AR(2), n=300: both pick lag 2 (`lb_lag_parity.out`). Constant-input defect is separate (cmp_stats §11) |
| 17 | `select_lag_pacf` (`lag_selection.py:97`) | Box, Jenkins, Reinsel & Ljung (2015), *Time Series Analysis*, ch. 3 | none printed | n/a | n/a | statsmodels `pacf` with ±1.96/√n band | **parity** (not run here; G notes an early-break defect, G01:87) |

#### Conformal prediction

| # | Method | Paper | Target | Data | Author code | Independent implementation | Status |
|---|---|---|---|---|---|---|---|
| 18 | `SplitConformalPredictor` (`conformal.py:154`); `walk_forward_conformal` (:1315) | Docstrings cite Romano et al. (2019) CQR, with inconsistent author lists (`conformal.py:14` "Romano, Patterson & Candès"; :190 and :1350 "Romano, Sesia, Candes") and Vovk, Gammerman & Shafer (2005); G04:86 flags the same misattribution. The method is split conformal (Papadopoulos et al. 2002; Vovk et al. 2005; Lei et al. 2018, *JASA* 113(523)) | Analytic: half-width = k-th smallest score, k = ⌈(n+1)(1−α)⌉; marginal coverage k/(n+1) | n/a | n/a | MAPIE 1.6.0 `SplitConformalRegressor(prefit=True)`; crepes 0.9.1; puncc 0.9.3 `SplitCP`; R `conformalForecast` 0.2.1 `scp` | **repair**: n=50, α=.05 gives k=49 (coverage .9608); temporalcv returns the 50th score (coverage .9804) (`parity_probes.out`; code `conformal.py:319-322`) |
| 19 | `AdaptiveConformalPredictor` (`conformal.py:365`) | Gibbs, I. & Candès, E. (2021), Adaptive conformal inference under distribution shift, *NeurIPS* 34, arXiv:2106.00170 | Eq. (2) update α_{t+1} = α_t + γ(α − err_t), γ = 0.005 (cached `2106.txt`). Results are figures only (Figs. 1–3, 9): local coverage on Nvidia, AMD, BlackBerry, Fannie Mae; no numeric table | WSJ daily prices (not redistributed); 2020 county election data | github.com/isgibbs/AdaptiveConformal (R, **no licence**, two functions, no data) | MAPIE 1.6.0 `TimeSeriesRegressor(method="aci")` / `adapt_conformal_inference`; R `conformalForecast` 0.2.1 `acp` (cites GC 2021, γ default 0.005); aangelopoulos/conformal-time-series `aci` (MIT) | **repair**: the class moves the quantile by −γα / +γ(1−α) in score units (`conformal.py:517-525`), not α_t |
| 20 | `BellmanConformalPredictor` (`conformal.py:567`) | Yang, Candès & Lei (2024), Bellman conformal inference, arXiv:2402.05203 (v1 7 Feb 2024; v3 14 Oct 2026 adds Y.M. Huang). Docstring gives "Yang, R."; the author repo is ZitongYang/… | v1 **Table 1**, Return-AMD: miscoverage BCI 9.81% vs ACI 9.99%, length 0.1 vs 0.11, infinite intervals 0.0% vs 2.40%; v3 Table 1: BCI 9.95 ± 0.256 | WSJ prices (AMZN, AMD, NVDA), Google Trends; the repo ships `data/` | github.com/ZitongYang/bellman-conformal-inference (Python notebooks, **no licence**) | none | **repair** (C04:462-465 experimental; X03:79; G04:61 deprecate). The no-licence repo can be run as an oracle but not copied |
| 21 | `BootstrapUncertainty` (`conformal.py:1057`) | Efron & Tibshirani (1993), generic | none | — | — | — | **none** (see list below) |

#### Bootstraps and bagging

| # | Method | Paper | Target | Data | Author code | Independent implementation | Status |
|---|---|---|---|---|---|---|---|
| 22 | `MovingBlockBootstrap` (`bagging/strategies/block_bootstrap.py:36`); `inference.moving_block_bootstrap` (`inference/block_bootstrap_ci.py:181`), `bootstrap_ci_mean` (:391), `bootstrap_ci_mae` (:431); `create_block_bagger` (`bagging/__init__.py:63`) | Künsch, H.R. (1989), *Ann. Stat.* 17(3), 1217–1241 | Analytic: bootstrap variance of the resample mean = (1/k)·mean of squared deviations of the n−b+1 block means (n = kb) | n/a | n/a | `arch.bootstrap.MovingBlockBootstrap` (distributional parity) | **now — verified**: MC 9.818e-3 ± 6.9e-5 vs exact 9.865e-3, z = −0.67 (40,000 draws; `bootstrap_variance.out`) |
| 23 | `StationaryBootstrap` (`…/stationary_bootstrap.py:73`); `create_stationary_bagger` (`bagging/__init__.py:119`) | Politis, D.N. & Romano, J.P. (1994), *JASA* 89(428), 1303–1313 | Analytic (PR 1994, as quoted by Hansen 2005 p. 372): n·Var* = γ̂₀ + 2Σκ(n,i)γ̂_i, κ = (1−i/n)(1−q)^i + (i/n)(1−q)^{n−i} | n/a | n/a | `arch.bootstrap.StationaryBootstrap` | **now — verified**: MC 8.253e-3 ± 5.8e-5 vs exact 8.273e-3, z = −0.33 |
| 24 | `compute_block_length` (`inference/block_bootstrap_ci.py:103`) | cites Künsch (1989), Politis & Romano (1994) | The published *selector* is Politis & White (2004) with the Patton, Politis & White (2009) correction; PPW Table 1: theoretical optimal SB length 11.47 (φ=.7, N=200), 18.20 (N=800). temporalcv's n^{1/3} is a rate, not that selector | DGP | `ppw.R` (Patton; no licence stated) | `arch.bootstrap.optimal_block_length` | **none** for the n^{1/3} rule (target exists only for a selector temporalcv lacks; C04:662-669 and G04:146 propose adding it) |
| 25 | `ResidualBootstrap` (`…/residual_bootstrap.py:43`); `create_residual_bagger` (:250) | Bergmeir, C., Hyndman, R.J. & Benítez, J.M. (2016), Bagging exponential smoothing methods using STL decomposition and Box–Cox transformation, *IJF* 32(2), 303–312 | Monash WP 11/14: M3 yearly BaggedETS sMAPE 17.492, MASE 2.973 (Table 1) — needs ETS + Box–Cox + 30 bootstraps, so it tests a pipeline, not this class | M3 public | none | R `forecast::bld.mbb.bootstrap` (distributional) | **parity** (distributional only; G04:177: applies to exogenous X only) |
| 26 | `TimeSeriesBagger` (`bagging/base.py:146`); `FeatureBagging` (`…/feature_bagging.py:33`) | Bergmeir et al. (2016); Ho, T.K. (1998), *IEEE TPAMI* 20(8), 832–844 | none for a model-agnostic wrapper | — | — | `forecast::baggedETS` covers only the ETS case | **none** |
| 27 | `wild_cluster_bootstrap` (`inference/wild_bootstrap.py:149`) | Cameron, Gelbach & Miller (2008), *REStat* 90(3), 414–427; Webb, M.D. (2023), *Canadian J. Econ.* (QED WP 1315, 2014) | Analytic: Webb six-point weights ±√(1/2), ±1, ±√(3/2), each 1/6 (E w² = 1). CGM **Table 2** (p. 419): G=5/10, 1,000 reps, wild cluster bootstrap-t rejects .054/.062; Webb WP **Table 2** (G=5, 50,000 reps): six-point .070, two-point .037. Their design is a regression with a cluster-level regressor, which this function (a mean of fold statistics) cannot take directly | DGP | none | `wildboottest` 0.3.2 (MIT, `weights_type="webb"`); `fwildclusterboot` (archived on CRAN 2024-05-29; GitHub, GPL-3); `sandwich::vcovBS(type="webb")` | **repair**: weights are ±0.5, ±1, ±1.5 (`wild_bootstrap.py:122`; variance 7/6), CI not centred (C04:244-248, X03:55, G04:145) |

#### Scoring metrics

| # | Method | Paper | Target | Data | Author code | Independent implementation | Status |
|---|---|---|---|---|---|---|---|
| 28 | `compute_smape` (`metrics/core.py:217`) | Armstrong (1985); used as in M4 | M4 (Makridakis, Spiliotis & Assimakopoulos 2020, *IJF* 36(1), 54–74), `Evaluation and Ranks.xlsx`: Naive2 sMAPE **13.564** | Yes: M4 data and `submission-Naive2` (cached under `~/.cache/datasetsforecast/m4/`) | Mcompetitions/M4-methods (R, no licence) | `datasetsforecast` 1.1.0 `M4Evaluation`; `utilsforecast.losses.smape` (fraction scale) | **now — verified**: 13.564 overall; Y 16.342, Q 11.012, M 14.427, W 9.161, D 3.045, H 18.383 (`m4_naive2.out`) |
| 29 | `compute_mase` (`metrics/core.py:330`); `compute_naive_error` (:286) | Hyndman, R.J. & Koehler, A.B. (2006), Another look at measures of forecast accuracy, *IJF* 22(4), 679–688 | M4 Naive2 MASE **1.912**; also HK (2006) Table 1 (M3 series N0472: out-of-sample MASE Mean 17.23, RW 3.42, SES 3.44, Holt 2.69) | Yes for M4; M3 source not checked | as #28 | `utilsforecast.losses.mase(seasonality=)`; `sktime` `MeanAbsoluteScaledError`; R `forecast::accuracy` | **now — verified** when the caller passes the seasonal scale: total 1.912; Y 3.974, Q 1.371, M 1.063, W 2.777, D 3.278, H 2.395. `compute_naive_error` has no period m, so its lag-1 scale gives Q 2.846, M 3.254, H 1.543 (`m4_naive2.out`) |
| 30 | `compute_crps` (`metrics/quantile.py:142`) | Gneiting, T. & Raftery, A.E. (2007), Strictly proper scoring rules, prediction, and estimation, *JASA* 102(477), 359–378 | Closed form for the Gaussian (unnumbered display after eq. 21, p. 367; positive orientation in the paper): CRPS(N(0,1), 0) = 2φ(0) − 1/√π = 0.2336949773 | n/a | n/a | R `scoringRules` 1.1.3 `crps_sample`, `crps_norm`; Python `scoringrules` 0.12.0 `crps_ensemble`; `properscoring` 0.1 | **repair**: 0.6843 vs 0.2337 with 20,000 N(0,1) samples (`parity_probes.out`) — √(2·0.2337) = 0.684, C05:63-64 |
| 31 | `compute_pinball_loss` (`metrics/quantile.py:58`) | Koenker, R. & Bassett, G. (1978), *Econometrica* 46(1), 33–50 | none printed | n/a | n/a | scikit-learn 1.9.1 `mean_pinball_loss` | **parity**, passes: |diff| = 0 at τ = .1, .5, .9 |
| 32 | `compute_interval_score` (`metrics/quantile.py:266`); `compute_winkler_score` (:439) | Gneiting & Raftery (2007) eq. (43), p. 370; Winkler, R.L. (1972), *JASA* 67(337), 187–191 | G&R **Table 2** (p. 371): 100,000 one-step 95% intervals for a bilinear process (eq. 44): scores 4.77 / 8.04 / 5.32 for intervals I / J / K — reproducible within MC error from the stated DGP | DGP | none | Python `scoringrules` `interval_score`; R `scoringutils` 2.3.0 (`interval_score` internal, `wis` exported); R `conformalForecast` `winkler_score` | **now — verified**: temporalcv equals eq. (43) exactly on every path. Over 200 paths: I 4.770 ± 0.002, J 7.948 ± 0.008, K 5.253 ± 0.005, against the printed 4.77 / 8.04 / 5.32 from one path; the single-path s.d. is 0.029 / 0.119 / 0.070, so J and K lie within one path s.d. Coverages and widths match (`gr_table2.out`) |
| 33 | `compute_direction_brier` (`metrics/event.py:278`); `compute_calibrated_direction_brier` (:574) | Brier, G.W. (1950), *Mon. Weather Rev.* 78(1), 1–3; Murphy, A.H. (1973), *J. Appl. Meteor.* 12, 595–600 | none checked | n/a | n/a | scikit-learn `brier_score_loss` (binary) | **parity**, passes for 2 classes: 0.1853969461 both |
| 34 | `compute_pr_auc` (`metrics/event.py:434`) | Davis, J. & Goadrich, M. (2006), ICML | none | n/a | n/a | scikit-learn `average_precision_score` differs by design (anchored trapezoid, documented at `event.py:469-477`): 0.79837 vs 0.79990 | **none** (no reference computes the same anchored trapezoid) |
| 35 | `compute_huber_loss` (`metrics/asymmetric.py:443`) | Huber, P.J. (1964), *Ann. Math. Stat.* 35(1), 73–101 | none | n/a | n/a | `scipy.special.huber` | **parity**, passes (|diff| = 0) |

#### Changepoint detection

| # | Method | Paper | Target | Data | Author code | Independent implementation | Status |
|---|---|---|---|---|---|---|---|
| 36 | `detect_changepoints_pelt` (`changepoint.py:227`); dispatcher `detect_changepoints` (:355) | Killick, R., Fearnhead, P. & Eckley, I.A. (2012), Optimal detection of changepoints with a linear computational cost, *JASA* 107(500), 1590–1598 | KFE (2012, arXiv 1101.1438v3) wave-height example: PELT finds 17 changepoints vs 6 for binary segmentation (locations only in Fig. 4) — a variance-change model, which this l2 wrapper does not fit | Yes: `changepoint::wave.c44137` | R `changepoint` 2.3 (maintainer Killick, GPL) | R `changepoint::cpt.mean(method="PELT")`; `ruptures` 1.1.10 `Pelt(jump=1)` | **parity (fails)**, two defects: (a) new here — `rpt.Pelt(model="l2", min_size=…)` at `changepoint.py:300` keeps ruptures' default `jump=5`, so breakpoints lie on a 5-grid: a shift at 53 is reported as [50, 55], exact PELT gives [53] (`parity_probes.out`); (b) the log(n) penalty is not scaled by σ² (G04:36, B-18) |

#### Cross-validation splitters

| # | Method | Paper | Target | Data | Author code | Independent implementation | Status |
|---|---|---|---|---|---|---|---|
| 37 | `WalkForwardCV` (`cv.py:603`); `walk_forward_evaluate` (:1815) | Tashman, L.J. (2000), *IJF* 16(4), 437–450; Bergmeir, C. & Benítez, J.M. (2012), *Inf. Sci.* 191, 192–213 | none printed (index sets) | n/a | n/a | scikit-learn `TimeSeriesSplit(max_train_size, test_size, gap)` | **parity**, passes: sliding, h=3, w=40 identical to `TimeSeriesSplit(gap=3)` (not gap=2) (`parity_probes.out`) |
| 38 | `TimeSeriesCrossValidator` (`cv.py:984`) | none cited | none | n/a | n/a | `TimeSeriesSplit(max_train_size=…)` | **parity (fails)** for `expanding=False` (not a sliding window, C05:172-190) — not re-run here |
| 39 | `PurgedKFold` (`cv_financial.py:260`); `PurgedSplit` (:56); `compute_label_overlap` (:83) | López de Prado, M. (2018), *Advances in Financial Machine Learning*, Wiley, ch. 7 (Snippets 7.2–7.3) | The book's Snippet 7.3 code is itself the reference implementation (book **not accessed**; a third-party transcription puts the embargo after the test set only) | synthetic t1 | in the book (copyright) | `skfolio` has no PurgedKFold; `purgedcv` (PyPI) | **repair** if C's embargo reading holds (CVG-12, C05:341-367; G04:178 calls it sound) |
| 40 | `CombinatorialPurgedCV` (`cv_financial.py:465`) | AFML ch. 12 (docstring cites "Chapter 7.4", `cv_financial.py:496`) | Worked example N=6, k=2: 15 splits, φ = k/N·C(N,k) = 5 paths (via purgedcv docs and a TowardsAI article; book not accessed) | n/a | n/a | `skfolio` 1.15.10 `CombinatorialPurgedCV` (`n_splits`, `n_test_paths`) | **now** for the split count: 15 = C(6,2) (`parity_probes.out`). Docstring "C(5,2) = 10 paths" (`cv_financial.py:488`) calls splits paths (true value 4); no path assembly exists (C05:371-393, X07:60-64) |
| 41 | `CrossFitCV` (`cv.py:1366`); `cross_fit_residualize` (:1692) | Chernozhukov, V. et al. (2018), Double/debiased machine learning, *Econometrics J.* 21(1), C1–C68 | none for a forward-only temporal variant | — | — | `DoubleML` 0.11.5 (PyPI, BSD-3; external sample splitting not checked) | **parity** (residuals vs DoubleML on the same folds; separate `test_size` defect CVG-04, C05:146-162) |

#### Gates and theoretical bounds

| # | Method | Paper | Target | Data | Author code | Independent implementation | Status |
|---|---|---|---|---|---|---|---|
| 42 | `gate_signal_verification` (`gates.py:302`) | Phipson, B. & Smyth, G.K. (2010), *SAGMB* 9(1), Art. 39; Künsch (1989); Politis & Romano (1994) | (i) Analytic: permutation p = (b+1)/(m+1). (ii) Documented real leakage: INFORMS 2010 Data Mining Challenge — stock-direction task where ~30 teams exceeded 0.9 AUC and the best 0.99 by using future data of co-moving stocks (Kaufman, Rosset & Perlich 2011, KDD, §1; `<stg>/web/leak/kaufman2011.txt:151-181`). Kaggle page `informs2010` exists; data access behind login, not verified. Kapoor & Narayanan (2023), *Patterns* 4(9) 100804, civil-war prediction: leaks are joint imputation and target proxies, not temporal; code/data DOI 10.24433/CO.4899453.v1 resolves to CodeOcean capsule 6282482 (contents 403 to my fetch) | partly | n/a | none | **repair**: the gate tests association, so it HALTs legitimate and leaky models alike (CVG-03, C05:91-142); a leakage-case example would fail until the redesign (#39) |
| 43 | `gate_residual_diagnostics` (`gates.py:1143`) | Ljung, G.M. & Box, G.E.P. (1978), *Biometrika* 65(2), 297–303; Jarque, C.M. & Bera, A.K. (1987), *ISR* 55(2), 163–172 | none printed | n/a | n/a | statsmodels `acorr_ljungbox`; `scipy.stats.jarque_bera` (already used); R `Box.test` | **parity**, passes: LB(10) 21.7629218010, p 0.0163589850 in both (`lb_lag_parity.out`) |
| 44 | `theoretical_ar1_mse_bound` (`validators/theoretical.py:61`), `theoretical_ar1_mae_bound` (:126), `theoretical_ar2_mse_bound` (:166); used by `gate_theoretical_bounds` (`gates.py:1358`) and `gate_synthetic_ar1` (:718) | Hamilton, J.D. (1994), *Time Series Analysis*, ch. 4 | Analytic: h-step MSE σ²(1−φ^{2h})/(1−φ²); AR(2) via ψ-weights | n/a | n/a | statsmodels `ArmaProcess.arma2ma` | **now** for the bound functions — verified at (φ,h) = (.9,1), (.9,4), (.5,3): |diff| = 0 (`parity_probes.out`). The gates built on them are **repair**: the "any predictor" bound is false (CVG-08, C05:246-265); no horizon in `gate_synthetic_ar1` (G04:166) |

#### Methods with no target, and why

| Method (file:line) | Reason |
|---|---|
| `BootstrapUncertainty` (`conformal.py:1057`) | Cites Efron & Tibshirani (1993) only generically; the residual-bootstrap interval has no paper-specific number. C04:743-760 (STAT-25) recommends empirical residual quantiles; G04:86 measures 92.34% ± 0.16% coverage on iid N(0,1). |
| `compute_block_length` (`inference/block_bootstrap_ci.py:103`) | n^{1/3} is an asymptotic rate, not a published rule with constants. The published selector (Politis–White / PPW 2009) is a different estimator, which temporalcv does not have. |
| `TimeSeriesBagger`, `FeatureBagging`, `create_feature_bagger` | Model-agnostic wrappers. Bergmeir et al. (2016) numbers need the full ETS + Box–Cox + STL + MBB pipeline; Ho (1998) prints nothing for time series. |
| `compute_pr_auc` (`metrics/event.py:434`) | Deliberately an anchored trapezoid; no reference computes the same quantity (sklearn's AP differs by 1.5e-3 on the probe). |
| `compute_theils_u` (`core.py:424`), `compute_mrae` (:376) | Definitions vary across sources (Theil U1/U2); no reference implementation was checked. |
| `compute_linex_loss`, `compute_asymmetric_mape`, `compute_directional_loss`, `compute_squared_log_error` (`metrics/asymmetric.py`) | Formula-only losses with no literature number; no independent implementation searched (sklearn `mean_squared_log_error` could serve SLE). |
| `detect_changepoints_variance` (`changepoint.py:108`) | Ad hoc rolling-variance threshold; no literature cited. |
| `compute_move_conditional_metrics`, `compute_move_threshold`, `mc_skill_score` and the rest of `persistence.py` | Project-original method: the module tags MC-SS and the 70th-percentile threshold as [T2] from "myga-forecasting-v2" (`persistence.py:17-18`). |
| Volatility-weighted metrics (`metrics/volatility_weighted.py`), regimes (`regimes.py`) | Ad hoc stratification and weighting; no literature cited. |
| `gate_suspicious_improvement` (`gates.py:897`), `check_suspicious_improvement` (`guardrails.py:124`) | A 20% threshold heuristic. A documented leak (INFORMS 2010) can illustrate it but cannot calibrate it. |
| `gate_temporal_boundary` (`gates.py:988`), `run_gates`, `run_gates_stratified` | Index arithmetic and aggregation; property tests are the right check. |
| `NestedWalkForwardCV` (`cv.py:1999`) | Varma & Simon (2006) report a Monte Carlo bias study, not a per-procedure number; small-fold defect CVG-07 (C05:226). |
| `BlockedTimeSeriesCV` (`cv.py:1200`) | No citation in the docstring; no published index example. |
| `PurgedWalkForward` (`cv_financial.py:633`) | Cites AFML ch. 7, which (per the secondary sources read) has no walk-forward purging snippet; book not accessed. |
| `estimate_purge_gap` (`cv_financial.py:138`), `suggest_cv_gap` (`lag_selection.py:413`) | Heuristics. |
| `check_residual_autocorrelation` (`guardrails.py:433`) and the other `check_*` guardrails | Warning-only thresholds (e.g. |ACF| > 0.2), not tests. |

#### Plain utilities left out of the map

Result dataclasses and enums; protocols, tags and the conformance suite (`check_temporal_splitter`
etc.); `check_stationarity` and `difference_until_stationary` (compositions of #13–#14);
`compute_mae/mse/rmse/mape/bias/r_squared/forecast_correlation`; `compute_quantile_coverage`,
`evaluate_interval_quality`, `compute_coverage_diagnostics`; the financial metrics (Sharpe,
drawdown, Calmar, profit factor, hit rate, information ratio, cumulative return);
`RollingVolatility`/`EWMAVolatility`; `simulate_ar/arma`, `generate_ar1/ar2_series`; the numeric
guards (`finite_se`, `psd`, `ci_ordered`, `coverage_in_unit`); `gap_sensitivity_analysis`;
`create_regime_indicators`, `classify_regimes_from_changepoints`, `get_segment_boundaries`.

## Verdict

The map covers 44 rows, each one method or one family of functions:

| Status | Rows | Count |
|---|---|---:|
| **now**: a published or analytic number, which the current code already matches where it was run | 13, 22, 23, 28, 29, 32, 40, 44 (the bound functions) | 8 |
| **repair**: a target exists, but an audit found a defect | 1 (h > 1), 2, 3, 4, 5, 7, 8, 9, 15, 18, 19, 20, 27, 30, 39, 42 | 16 |
| **parity, passes** | 10, 14, 16, 31, 33, 35, 37, 43 | 8 |
| **parity, not run** | 17, 25, 41 | 3 |
| **parity, fails** | 6, 11, 36, 38 | 4 |
| **none** | 21, 24, 26, 34 | 4 |
| mixed (parity for `"andrews"`, none for `"newey_west"`) | 12 | 1 |

- **All three audits stopped at same-input parity.** A published number exists for every forecast-comparison test except `compare_multiple_models`: HLN (1997) Table 1 and Coroneo–Iacone Table 1 for DM; Lobato's Table 1 for the self-normalized variant; GW's Table 1; Clark–West's Table 1; PT (1992) §3; Harvey's thesis Table 3.4 for encompassing; Hansen's Table 2 for SPA and RC.
- **The two independent checks run here both pass.** arch reproduces Hansen's Table 2 in all 36 cells within 1.6 s.e., so the arch wrapper of 14 §2 inherits a published replication. `compute_interval_score` reproduces Gneiting and Raftery's Table 2.
- **Four targets were verified for the first time in this pass:** KPSS against KPSS (1992) Table 2 on all 14 Nelson–Plosser series; sMAPE and MASE against the official M4 Naive2 scores; the moving-block and stationary bootstrap variances against their exact formulas; and the interval score.
- **One defect was found here that no audit reported:** PELT keeps ruptures' default `jump=5`, so every breakpoint lies on a grid of 5 (row 36). A second limitation is known in part: `compute_naive_error` has no seasonal period, so MASE uses a lag-1 scale on seasonal data unless the caller passes its own scale (row 29). X07:123 advises giving the period, and C05:623 limits MASE to the non-seasonal case.

**Ranked targets for the 2.4.0 replication suite.** The order is exposure (16 S23), then severity, then the cost of the target:

1. **The "now" rows, committed as examples at once:** KPSS (#13), M4 sMAPE and MASE (#28–29), the interval score (#32), the bootstrap variances (#22–23), the AR bounds (#44), and the passing parity checks (#10, #14, #16, #31, #33, #35, #37, #43). Each script already exists in this folder.
2. **HAC (#10–12).** double_ml_time_series imports `newey_west_se` and `optimal_bandwidth`. Bartlett and Parzen pass against `sandwich`; QS fails until the kernel sum is not truncated; the bandwidth rounding convention must be pinned.
3. **`dm_test` at h > 1 (#1).** HLN (1997) Table 1 is a DGP target for the repaired test, R `dm.test(varestimator="acf")` is its same-data oracle, and Coroneo–Iacone's Table 1 is an empirical target on public SPF data.
4. **SPA and Reality Check (#8–9),** through the arch wrapper: Hansen's Table 2, already reproduced by arch here.
5. **GW (#3):** the working paper's Table 1, with a DGP built on public CPI data.
6. **CW (#4):** Clark and West's Table 1, DGP 1, after the sign and divisor conventions are fixed against `forecastdom`.
7. **PT (#5):** statsmodels parity for 2 classes now; PT (1992) Table 2 for 3 classes once the scan is read.
8. **Encompassing (#7):** MHLN against the thesis's Table 3.4.
9. **The self-normalized variant (#2):** Lobato's critical values, then a size simulation.
10. **Conformal (#18–20):** the analytic rank for split conformal; MAPIE and `conformalForecast` parity for ACI (Gibbs and Candès print no table); BCI v1 Table 1 with the authors' data for Bellman. The BCI code has no licence, so it can be run as an oracle but not copied.
11. **The rest:** CRPS against its closed form (#30); the Webb weights and `wildboottest` parity (#27); PELT against ruptures with `jump=1` (#36); `pp_test` through the arch wrapper (#15).

The four rows with no target (#21, #24, #26, #34) and the methods listed under "Methods with no target" fall under the replication rule of 16 §5: each needs a target or a consumer before 3.0.0, or it leaves the public API.

## Still open

- **Sources not read:** the published texts of GW (2006), HLN (1998) and Clark and West (2007); Nelson and Plosser (1982) Table 5, which would make ADF a "now" row; AFML (the book returned HTTP 403).
- **PT (1992):** the CBI inputs and the INSEE counts must be read from the scan; the OCR'd values do not reproduce 5.44.
- **Run in this folder at 1,000 reps, against published values from 10,000:** Hansen's Table 2. The published numbers were matched within 1.6 s.e. at that precision only.
- **Not run:** the HLN (1997), GW, Clark–West and thesis tables against the current or the repaired code. They are targets, not results.
- **Not kept:** the downloaded papers (`web/`, `recheck/`) and the R library with `forecastdom` (`rlib/`). Each source is cited above by table and page.
