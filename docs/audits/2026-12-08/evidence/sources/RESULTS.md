# Primary-source checks P1–P7 (cross-audit, temporalcv @ 55b87d9)

Path legend: `$EV/` = this staging folder (`evidence/sources/`);
`$S/` = the audit pass's scratch folder; `~/` = the owner's home folder. The papers and downloads the
agent read (`$EV/local/`, `$EV/downloads/`) are not redistributed here (copyright, or no licence); the
sha256 values below identify the copies read.
C and X audit files: `~/Claude/temporalcv/docs/audits/2026-12-08/`; G files: `~/Claude/temporalcv_audit_2026-12/`.
`$PY` = `$S/venvs/dev313/bin/python`. Every script is run as `cd $EV && $PY -I <script>.py > <script>.out 2>&1`.
Math inside quotes was transcribed from rendered page images (the PDFs are scans or two-column
layouts); words are verbatim.

Integrity note: a coordinator `sed -i` pass touched text files here between 14:00:27 and 14:05:41.
All `.out` files were written after 14:05:41 (p4 14:06:00, p5 14:06:37, p7 14:08:40). p4 and p5 were
rerun and `diff` shows identical output. Every `.txt` extraction I quote was regenerated with
`pdftotext` and compared byte for byte (10/10 identical, plus the NW94 OCR concatenation and the cached
`$S/refuter/sources/{gw,hansen,shao,sn_secondary}` texts).

---

## P1 — Newey & West (1994): what is n = [4(T/100)^(2/9)]?

**Question.** Is 4(T/100)^(2/9) a rule for the lag count of the final HAC estimator, or the pilot
truncation used to estimate the optimal bandwidth? And who should it be attributed to?

**Positions**
- Code: `src/temporalcv/statistical_tests.py:488` `# Automatic bandwidth: Andrews (1991) rule`, then
  `bandwidth = max(1, int(np.floor(4 * (n / 100) ** (2 / 9))))` (`:489-490`); module docstring `:22`
  "[T1] Automatic bandwidth selection (Andrews 1991)".
- C (`04_methodology_statistical_core.md:675-679`, STAT-22): "In NW (1994), 4(T/100)^(2/9) is step 1 of
  the automatic procedure: the pre-bandwidth for estimating s⁽⁰⁾ and s⁽¹⁾. Andrews (1991) has no such
  rule." Recommends relabelling it "a fixed rule of thumb (the NW 1994 pre-bandwidth)".
- G (`07-LITERATURE-REVIEW-2023-2026.md:17`, L-04): "`4*(n/100)^(2/9)` is **Newey & West (1994)** …
  not Andrews (1991)"; fix = change the citation only. G04:195 repeats it. (G07:17 cites `:424`; the
  label is at `:488`.)
- X: no position found.

**Access.** NW94: `~/Claude/.backups/double_ml_time_series/literature-2026-12-02/literature_review_2026_12/raw_papers/pdf/newey1994automatic.pdf`
(23-page scan of *RES* 61(4):631–653; sha256 `bfac243b…`), copied to `$EV/local/`, pages rendered at
300 dpi and read (`$EV/local/nw94img/p-04.png`, `p-05.png`, `p-10.png`, `p-11.png`; tesseract OCR in
`$EV/local/newey1994automatic_ocr.txt`). Andrews (1991): research-kb fixture
`~/Claude/research-kb/fixtures/papers/andrews_hac_bandwidth_1991.pdf` (sha256 `737e9da2…`), text in
`$EV/local/andrews1991.txt`. research-kb has no NW94 source (search returned only NW87 and Andrews 1991).

**Result — the paper**
- NW94 p. 634, eq. (2.2), the recommended procedure (Bartlett, prewhitened):
  "n=[4(T/100)^{2/9}], σ̂_j=(T−1)^{−1} Σ_{t=j+2}^T {(w′ĥ†_t)(w′ĥ†_{t−j})}, j=0,…,n,
  ŝ^(1)=2Σ_{j=1}^n jσ̂_j, ŝ^(0)=σ̂_0+2Σ_{j=1}^n σ̂_j, γ̂=1.1447({ŝ^(1)/ŝ^(0)}²)^{1/3}."
- NW94 pp. 634–635: "We estimate the population quantities s^(1) ≡ 2Σ jσ_j and s^(0) ≡ σ_0+2Σ σ_j by
  truncating these infinite sums at a point indexed by the *lag selection parameter n*. For a given
  value of m, the estimate of S is constructed as … We recommend initially setting m=[γ̂T^{1/3}]".
- NW94 p. 641, Table II: Panel A "Feasible estimators, bandwidth not chosen by our procedure", column
  "Formula for bandwidth m", line (1) Bartlett "[4(T/100)^{1/4}]" (Schwert 1987, p. 640). Panel C
  "Feasible Estimators, Bandwidth Chosen By Our Procedure", column "Formula for lag selection
  parameter n", line (6) Bartlett "[4(T/100)^{2/9}]".
- NW94 p. 641: "The “2/9” exponent in line (6), as well as the “4/25” and “2/25” exponents in lines (7)
  and (8), were chosen to let the lag selecton parameter n increase at the maximum rate allowed by the
  theory."
- Andrews (1991, *Econometrica* 59:817–858), p. 830, eq. (5.3): Bartlett "S*_T = 1.1447(α(1)T)^{1/3}";
  p. 832: "The automatic bandwidth parameters considered here are of the plug-in type and use
  parametric estimates." A full-text search of the PDF's text layer finds no "T/100" or "2/9" (the
  layer is an OCR scan, so formula absence is suggestive, not conclusive).

**Result — the libraries** (dev313 site-packages)
- `arch/covariance/kernel.py:811-813`: ":math:`n = \lfloor 4 \left(T / 100\right)^{r} \rfloor`. The
  rate r is 2/9 for the Bartlett kernel, 4/25 for the Parzen kernel and 2/25 for the quadratic-spectral
  kernel, as in [2]_." Context `:796-799`: α̂(q) "is not the parametric (AR(1)) estimate that is
  suggested in [1]_. It is the nonparametric estimate of [2]_" ([2] = NW94, `:869`). The code comment
  `:689-690`: "# The integer part, as in Newey and West (1994, eq. 2-2)", `n = int(4 * ((nobs / 100) ** self.rate))`,
  used only to sum autocovariances for α̂(q), i.e. as the pilot lag.
- `statsmodels/stats/sandwich_covariance.py:73`: "-> added: nlag = floor[4(T/100)^(2/9)]  Reference:
  xtscc paper, Newey-West". It is used as the kernel window itself: `S_hac_simple` docstring `:584-585`
  "highest lag to include in kernel window. If None, then nlags = floor(4(T/100)^(2/9)) is used.",
  code `:607`.

**Still open.** Nothing on the paper. Whether temporalcv should implement NW94's full plug-in
(arch's `bandwidth_method="newey-west"` already does) is a design choice.

**Verdict:** In NW94 the 2/9 rule sets the pilot lag n for estimating ŝ⁽⁰⁾, ŝ⁽¹⁾ (eq. 2.2, p. 634); the
final lag is m = [γ̂T^{1/3}] — so C is right, G is right only that the formula comes from NW94 (not
Andrews), and the code should be labelled "NW (1994) pilot lag, used here as a fixed bandwidth (the
statsmodels/xtscc convention)".

---

## P2 — Giacomini & White (2006): the τ-step conditional predictive ability test

**Question.** For τ > 1: how are the test functions dated relative to the forecast origin, what HAC
truncation lag is prescribed, and what is the statistic and its χ² degrees of freedom?

**Positions**
- C (`04_methodology_statistical_core.md:155-159`): drop the demeaning; remove or document one-sided
  p/2. No multi-step repair.
- G (`04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:108`): "add `h: int = 1` shifting instruments to lags
  h, h+1, … with `hac.long_run_covariance(Z, bandwidth=h-1)` when h>1, and reject invalid one-sided
  `alternative` on omnibus χ²".
- X: no GW finding.

**Access.** Cached `$S/refuter/sources/gw/gw.txt` (from `gw_bc572.pdf`, Boston College WP 572,
"This version: April 2003", sha256 `712ea4b6…`). I also downloaded EconWPA 0308001
(`$EV/downloads/gw/gw_econwpa_0308001.pdf`): byte-identical to the BC file. **The published
*Econometrica* 74(6):1545–1578 text was not reachable** (Wiley paywall; eScholarship copy returns a
CloudFront 403, see `$S/refuter/sources/gw/gw_escholarship.pdf`). Page numbers below are the working
paper's.

**Result**
- Dating (WP §3.3, p. 14): "For a forecast horizon τ > 1, the null hypothesis (3) … implies in
  particular that for all F_t−measurable test functions h_t the sequence {h_t ΔL_{m,t+τ}} is “finitely
  correlated”, so that cov(h_tΔL_{m,t+τ}, h_{t−j}ΔL_{t+τ−j}(β̂_{m,t−j})) = 0 for all j ≥ τ."
  Z_{m,t+τ} ≡ h_t ΔL_{m,t+τ}, with "h_t is a q × 1 F_t−measurable test function". F_t is the
  information at the forecast origin t (H0, eq. 6: E[ΔL_{m,t+τ}|F_t] = 0).
- Example instruments (WP p. 21, empirical section, τ = 1, 6, 12): "The hypothesis test H0i makes use
  of test function: h_t = (1, ΔL^i_t)′". ΔL_t is the loss of the forecast made at t−τ, known at t, so
  relative to the explained ΔL_{t+τ} it is lag τ. G's "lags h, h+1, …" (indexing by the loss date) is
  the same dating.
- HAC (WP p. 14, under eq. 8): "Ω̃_n ≡ n^{−1}Σ_{t=m}^{T−τ} Z_{m,t+τ}Z′_{m,t+τ} + n^{−1}Σ_{j=1}^{τ−1} w_{n,j}
  Σ_{t=m+j}^{T−τ}[Z_{m,t+τ}Z′_{m,t+τ−j} + Z_{m,t+τ−j}Z′_{m,t+τ}], with w_{n,j} a weight function such
  that w_{n,j} → 1 as n → ∞ for each j = 1, ..., τ − 1 (see, e.g., Newey and West, 1987 and Andrews,
  1991)." Truncation lag τ−1; products are not demeaned.
- Statistic (WP p. 14, eq. 8 and Theorem 5): "T^h_{n,m,τ} = n Z̄′_{m,n} Ω̃_n^{−1} Z̄_{m,n}" … "A level α
  test rejects … whenever T^h_{n,m,τ} > χ²_{q,1−α}" … "(a) under H0,τ in (6), T^h_{n,m,τ} →d χ²_q".
  q = dimension of h_t.

**Still open.**
- The published 2006 text (numbering, any change to Ω̃_n) was not read.
- Kernel nuance: temporalcv's Bartlett weight is `1 - |j|/(bandwidth+1)` (`src/temporalcv/hac.py:214`),
  so G's `bandwidth=h-1` gives weights 1 − j/h on lags 1…h−1. These do not tend to 1, as the WP
  requires; a truncated (uniform) window at τ−1 does. Size impact not measured here.

**Verdict:** GW date the test functions at the forecast origin (h_t ∈ F_t, e.g. (1, ΔL_t)′, i.e. lag τ
of the loss being explained), use a HAC with τ−1 lags and weights → 1, and compare n Z̄′Ω̃⁻¹Z̄ with χ²_q
(q = dim h_t) — G's multi-step repair matches the paper's dating and truncation (with a uniform rather
than fixed-Bartlett window), and C's audit simply does not cover h > 1.

---

## P3 — Pesaran & Timmermann (1992) §2 vs PT (2009): the m×m test

**Question.** Which paper gives an m×m (multi-category) directional-accuracy test, in what form, with
what distribution? What is PT 2009?

**Positions**
- C (`04_methodology_statistical_core.md:720`): "Replace the ad-hoc 3-class variance (the “×4” at
  `:1686`) with PT (1992) §2's m×m statistic"; C11:174 keeps it labelled exploratory.
- G04:123: "replace ad-hoc 3-class with exact multinomial delta-method variance (Pesaran & Timmermann
  2009 — already in `research-kb`!)". G09:60 repeats PT 2009.
- G07:76: PT 2009 "Extends directional accuracy testing to serially correlated multi-step and
  multi-category forecasts via canonical correlations / trace statistics."
- X: does not diagnose PT (X03:133).

**Access.** research-kb sources `1e81abbc-598f-451f-a115-fb3ea698573c` (PT 1992) and
`7513b313-1806-4406-a1c3-fec009f9beb5` (PT 2009); their formula chunks are "formula-not-decoded", so I
read the underlying PDFs `~/Claude/research-kb/fixtures/papers/pesaran_timmermann_nonparametric_1992.pdf`
(sha256 `024870a5…`; pages 462–463 rendered, `$EV/local/pt92img/`) and
`…/pesaran_timmermann_dependence_2009.pdf` (sha256 `6ee7b4cc…`; pages 327–328 rendered,
`$EV/local/pt09img/`). The cached `$S/refuter/sources/pt/cwpe0648.pdf` is the 2006 Cambridge WP of PT 2009.

**Result — PT 1992 (*JBES* 10(4):461–465), §2 "A Generalization"**
- p. 462, eq. (7): "The S_n statistic for this general formulation may now be written as
  S_n = P̂ − P̂_* = Σ_{i=1}^m (P̂_ii − P̂_io P̂_oi)". Null: "H*_o: Σ_{i=1}^m (P_ii − P_io P_oi) = 0, and in
  general is far less restrictive than the null hypothesis of independence, H_o: P_ij = P_io P_oj for
  all (i, j)."
- p. 463: "√n(P̂ − P_o) ~a N(0, Ψ_o − P_oP′_o), (9) where P̂ is the ML estimator of P" (multinomial, i.i.d.
  draws), with ∂f(P)/∂P_ij = 1 − P_oi − P_io for i = j, = −P_jo − P_oi for i ≠ j; "In the general case,
  the test of predictive performance can be based on the standardized statistic
  s_n = √n V̂_n^{−1/2} S_n ~a N(0, 1), where V̂_n = (∂f(P)/∂P)′_{P=P̂} (Ψ̂ − P̂P̂′) (∂f(P)/∂P)_{P=P̂}."
  Table 2 (p. 464) reports s_n² against χ²_1 (3.84).
- So PT 1992 §2 *is* the multinomial delta-method m×m test: one statistic, N(0,1) (1 df), i.i.d.

**Result — PT 2009 (*JASA* 104(485):325–337)**
- p. 325 abstract: "This article proposes new tests of independence based on canonical correlations
  from dynamically augmented reduced rank regressions. The tests allow for an arbitrary number of
  categories as well as multiway tables of arbitrary dimension and are robust in the presence of
  serial dependencies that take the form of finite-order Markov processes."
- p. 327, eq. (9) (serially independent case): "T × Trace(S_yy^{−1}S_yx S_xx^{−1}S_xy) ~a χ²_{(m_y−1)(m_x−1)}";
  the Pearson chi-square test "in fact is identical to the trace test based on canonical correlations."
- p. 328, eq. (14) (Theorem 1, two independent ergodic Markov chains): the same trace statistic on
  residuals after filtering by W = (τ, X_{−1}, Y_{−1}) is ~a χ²_{(m_y−1)(m_x−1)}. A maximum canonical
  correlation test (eq. 6) uses simulated critical values (p. 327).
- No "multi-step forecast" framing: the text has no "multi-step" or forecast-horizon passage
  (`grep` over the extraction); serial dependence is handled as finite-order Markov dynamics.

**Side finding.** G04:25, :120, :190 cite "PT (1992) Eq. 8" for Var(P̂−P̂_*) = Var(P̂) − Var(P̂_*) with
the n⁻² third term. In the paper that is eq. (6) and the line under it (p. 462): "var̂(P̂_*) = n⁻¹(2P̂_y −
1)²P̂_x(1 − P̂_x) + n⁻¹(2P̂_x − 1)²P̂_y(1 − P̂_y) + 4n⁻²P̂_yP̂_x(1 − P̂_y)(1 − P̂_x)". Eq. (8) is the χ²
goodness-of-fit test. The substance of G's 2-class fix is right; the equation number is wrong.

**Still open.** Neither paper's test was coded here; for m = 3, the PT 1992 s_n (1 df) and the PT 2009
trace test (χ²_4, broader independence null) can disagree, as PT 1992 p. 463 notes for m > 2.

**Verdict:** The m×m directional-accuracy test is PT 1992 §2 (s_n = √n V̂_n^{−1/2}S_n → N(0,1), multinomial
delta method, i.i.d.); PT 2009 is a different test — canonical-correlation trace/max tests of full
independence, χ²_{(m−1)²}, robust to Markov serial dependence — so G07:76 describes PT 2009 correctly
(bar "multi-step"), G04:123 misattributes the delta-method variance to it, and C04:720's choice of
PT 1992 §2 is the right source for the 3-class fix.

---

## P4 — AFML embargo: additive band after the purge, or max()?

**Question.** Is López de Prado's embargo a band of h ≈ 0.01T placed after the end of each test set *on
top of* the purge? Does temporalcv apply purge and embargo additively or as max()?

**Positions**
- C (`05_methodology_cv_gates_metrics.md:341-367`, CVG-12): "temporalcv starts both purge and embargo
  at `test_end+1` and takes their union (`:220-246`), so post-test exclusion is max(purge_gap,
  embargo)"; AFML is about h + embargo. C read a transcription of Snippet 7.3, not the book.
- G04:178 lists "`cv_financial.py` purging & per-run embargo" under "Verified Mathematically Sound".
- G05:35: "effective post-test removal is `max(purge_gap, n_embargo)`, NOT `purge_gap + n_embargo`".
- X: no position found.

**Access.**
- AFML (Wiley 2018) itself: **not read.** O'Reilly c07 returns HTTP 403
  (`$EV/downloads/afml/oreilly_c07.html`); no local copy; research-kb has no AFML source.
- Author's own text of the same method, read instead: "The 10 Reasons Most Machine Learning Funds Fail"
  (López de Prado, version of 27 Jan 2018, SSRN 3104816), GARP-hosted copy
  `https://www.garp.org/hubfs/Whitepapers/a1Z1W0000054x6lUAA.pdf` →
  `$EV/downloads/afml/garp_10reasons.pdf` (sha256 `98749f57…`), and the slides "The 7 Reasons…"
  (SSRN 3031282) → `$EV/downloads/afml/ssrn3031282_smallake.pdf` (sha256 `30f0be36…`), slides 34–36.
- Code: `src/temporalcv/cv_financial.py` (the embargo is not in `cv.py`, which has no `embargo` hits).

**Result — source**
- 10 Reasons, Solution #8, p. 12: "we should eliminate from the training set observations that
  immediately follow an observation in the testing set. I call this process embargo." … "We can
  implement this embargo period h by setting Y_j = f[[t_{j,0}, t_{j,1} + h]] before purging. A small
  value h ≈ .01T, where T is the number of bars, often suffices to prevent all leakage." (Slide 35 of
  SSRN 3031282 has the same words.)
- Exhibit 6, p. 20 ("Purging overlap plus embargoing training examples after test"): left to right,
  test | overlap (purged) | embargo | train. The embargo band starts where the purged overlap ends.
- Extending each test label's end by h and then purging removes every training label that starts
  before t_{j,1} + h, where t_{j,1} is the *label* end of the test set. For fixed-horizon labels of
  length H that is H + h rows after the last test observation: additive.

**Result — code** (`cv_financial.py:219-225` symmetric purge band ±`purge_gap` around every test index;
`:236-246` embargo of `ceil(embargo_pct*n)` rows from `end+1`; `:250` `remove_indices = purge_indices |
embargo_indices`). Script `p4_embargo.py` → `p4_embargo.out`, middle fold of `PurgedKFold(n_splits=5)`:

```
n= 1000 purge_gap= 5 embargo_pct=0.010 n_embargo= 10 | ... excluded_after_test= 10 max()= 10 additive= 15
n= 1000 purge_gap= 5 embargo_pct=0.020 n_embargo= 20 | ... excluded_after_test= 20 max()= 20 additive= 25
n=  200 purge_gap= 5 embargo_pct=0.010 n_embargo=  2 | ... excluded_after_test=  5 max()=  5 additive=  7
n=  200 purge_gap= 5 embargo_pct=0.020 n_embargo=  4 | ... excluded_after_test=  5 max()=  5 additive=  9
```
All 12 configurations equal max(purge_gap, n_embargo). `PurgedWalkForward` (n=400, three folds):
`n_embargoed=0` in every fold, gap before test = `purge_gap` (5, or 0) whatever `embargo_pct` (0.02,
0.05). Its docstring says so (`cv_financial.py:651-655, 684-687`): the train window precedes the test
window, so a one-sided after-test embargo has nothing to remove.

**Still open.** The book's own Snippet 7.3 code (`maxT1Idx+mbrg`) and its floor rounding are known
here only from C's transcription (secondary). The author's paper and slides settle the semantics, not
the exact book wording.

**Verdict:** López de Prado's embargo is an additive band: test label ends are extended by h before
purging, so the embargo sits after the purged overlap (10 Reasons p. 12, Exhibit 6); temporalcv's
`PurgedKFold` removes max(purge_gap, ceil(e·n)) rows after each test run (5 vs additive 7–9 at n=200),
and `PurgedWalkForward`'s embargo removes nothing — C05 and G05:35 are right, G04:178's "sound" is not.

---

## P5 — Hansen (2005) SPA and White (2000) RC: recentring, studentization, T^SPA

**Question.** What are μ̂ˡ, μ̂ᶜ, μ̂ᵘ, the threshold, the studentization and T^SPA (floored or not)? Are
C's and G's formulas equivalent to the paper?

**Positions**
- C04:179-180: "Hansen's “lower” … is d̄* − max(d̄, 0) = (d̄* − d̄) + min(d̄, 0)"; C04:185: "T^SPA lacks
  the max(0, ·)"; C04:192: "Implement Hansen's three μ̂ estimators exactly (μ̂ˡ = max(d̄,0); μ̂ᶜ with
  the √(2 log log n) threshold; μ̂ᵘ = d̄)". C04:330-338: the statistic is √n too large; "Divide by
  `sqrt(var)`, without the extra √n"; "White (2000) defines the RC statistic without studentization
  (max_k √n f̄_k) … I recall this from the literature and did not re-read the paper text".
- G04:113: "T_SPA = max(max_k √n d̄_k/ω̂_k, 0) with μ̂ˡ_k = min(d̄_k, 0), μ̂ᶜ_k = d̄_k 1{√n d̄_k/ω̂_k ≤
  −√(2 log log n)}, and μ̂ᵘ_k = 0 … enforcing p_l ≤ p_c ≤ p_u deterministically".
- X03:111: map each output to the paper's rule; no formula.

**Access.** Hansen: cached UNC postprint `$S/refuter/sources/hansen/spa_unc.pdf` (*JBES* 23(4):365–380,
sha256 `e6f45856…`), pages 368, 370–372 rendered (`$EV/local/spaimg/`). White: *Econometrica*
68(5):1097–1126 copy on Bruce Hansen's course site
`https://users.ssc.wisc.edu/~bhansen/718/White2000.pdf` → `$EV/downloads/white2000/White2000.pdf`
(sha256 `675eb322…`), p. 1102 rendered. Neither is in research-kb.

**Result — the papers**
- Hansen p. 367: "d_{k,t} ≡ L(ξ_t, δ_{0,t−h}) − L(ξ_t, δ_{k,t−h})" (benchmark loss minus model loss; H0: µ ≤ 0).
- Hansen p. 368: "1. Use the studentized test statistic, T^SPA_n ≡ max[max_{k=1,…,m} n^{1/2}d̄_k/ω̂_k, 0],
  where ω̂²_k is some consistent estimator of ω²_k ≡ var(n^{1/2}d̄_k). 2. Invoke a null distribution that
  is based on N_m(µ̂ᶜ, Ω̂) … µ̂ᶜ_k = d̄_k 1{n^{1/2}d̄_k/ω̂_k ≤ −√(2 log log n)}".
- Hansen p. 371: "µ̂ˡ_k ≡ min(d̄_k, 0) and µ̂ᵘ_k = 0, k = 1, …, m, where the latter yields the LFC-based
  test. It is simple to verify that µ̂ˡ ≤ µ̂ᶜ ≤ µ̂ᵘ".
- Hansen p. 372: "Z*_{k,b,t} ≡ d*_{k,b,t} − g_i(d̄_k), i = l, c, u … where g_l(x) = max(0, x),
  g_c(x) = x·1{x ≥ −√((ω̂²_k/n) 2 log log n)}, and g_u(x) = x. It is simple to verify that the expected
  values of Z*_{k,b,t}, i = l, c, u … are given by µ̂ˡ, µ̂ᶜ, and µ̂ᵘ." Bootstrap statistic
  "T^{SPA*}_{b,n} = max{0, max_k[n^{1/2}Z̄*_{k,b}/ω̂_k]}"; ω̂²_k recommended as the stationary-bootstrap
  population value γ̂_{0,k} + 2Σ_{i=1}^{n−1} κ(n,i)γ̂_{i,k}.
- White p. 1102: "V̄_l ≡ max_{k=1,…,l} n^{1/2} f̄_k, is thus known under the element of the null least
  favorable to the alternative" — not studentized. White p. 1108: "As our statistics are nonpivotal …
  Nevertheless, recentering and rescaling may afford improvements. We leave investigation of this
  issue to subsequent research."

**Result — script** `p5_recentring.py` → `p5_recentring.out`:
```
identity dbar - g_i(dbar) == mu_i: 20,000 scenarios, max abs error 0.000e+00
scenarios where mu_c differs from both mu_l and mu_u: 5,805
p_l <= p_c <= p_u with common draws: 300/300 scenarios (B=499); mean p_u - p_l = 0.373
```

**Equivalence**
- G04:113 is Hansen's notation and formulas verbatim (µ̂ⁱ, threshold, T^SPA floored at 0). Its
  "enforce p_l ≤ p_c ≤ p_u" holds automatically when the three p-values share bootstrap draws
  (g_l ≥ g_c ≥ g_u pointwise; 300/300).
- C04:192's three values are Hansen's g_l(d̄), g_c(d̄), g_u(d̄) — the amounts subtracted from d* — not
  the µ̂ⁱ (d̄ − g_i(d̄) = µ̂ⁱ exactly). Read as "subtract from the bootstrap draws" they reproduce Hansen;
  plugged in as null means under the µ̂ labels they would be wrong. C04:179-180 shows C has the
  mechanics right.
- C04:185 (missing max(0,·)) matches p. 368. C04:330-338: with ω̂²_k = var(n^{1/2}d̄_k), Hansen's
  n^{1/2}d̄_k/ω̂_k equals d̄_k/sd(d̄_k), so "divide by sqrt(var) without the extra √n" (var = variance of
  the mean) is Hansen's studentization. C's White claim is confirmed by p. 1102.

**Still open.** Hansen's two thresholds disagree on a null set: µ̂ᶜ uses "≤ −√(2 log log n)", g_c uses
"x ≥ −…", so at exact equality d̄ − g_c(d̄) = 0 ≠ µ̂ᶜ = d̄. Immaterial in practice.

**Verdict:** Hansen recentres by g_l = max(0,x), g_c (threshold −√((ω̂²/n)·2 log log n)), g_u = x, whose
bootstrap means are µ̂ˡ = min(d̄,0), µ̂ᶜ, µ̂ᵘ = 0, studentizes by ω̂_k = sd(n^{1/2}d̄_k), and floors T^SPA at
0; G's formula is the paper's, C's is the same algorithm with the g-values mislabelled as µ̂ (identity
exact in 20,000 cases) — relabel C04:192, and both agree White's RC is unstudentized.

---

## P6 — Bellman Conformal Inference (arXiv 2402.05203): versions, authors, code

**Question.** Version history and authors; does a later revision add a coauthor? Is there reference
code, and under what licence? Which parameters does a faithful implementation need?

**Positions**
- X03:79: "The paper's October 2026 revision adds a coauthor and changes its coverage claims."
- G07:64 and G04:19: "Yang, Z., Candès, E.J., & Lei, L. (2025). … *ICLR 2025*".
- C12:833: first author Zitong Yang, "four authors"; C04:448 read only the abstract.

**Access.** `https://arxiv.org/abs/2402.05203` and `…v1`, `…v2`, `…v3`, saved as
`$EV/downloads/arxiv_2402.05203/abs*.html` (authors from `citation_author` meta tags); PDFs v2
(17 pp., sha256 `e25d3c18…`) and v3 (36 pp., sha256 `bbb9bd99…`). Repository via read-only
`gh api repos/ZitongYang/bellman-conformal-inference` (files at commit `6284492aa2` saved in
`$EV/downloads/bci_repo/`).

**Result — versions** (abs page "Submission history", From: Lihua Lei)
| Version | Date (UTC) | Size | Authors | Comments |
|---|---|---|---|---|
| v1 | Wed, 7 Feb 2024 19:15:33 | 1,504 KB | Zitong Yang, Emmanuel Candès, Lihua Lei | 17 pages, 4 figures |
| v2 | Fri, 9 Feb 2024 16:47:02 | 1,504 KB | Zitong Yang, Emmanuel Candès, Lihua Lei | 17 pages, 4 figures |
| v3 | Wed, 14 Oct 2026 16:26:28 | 1,149 KB | Zitong Yang, Yu Ming Huang, Emmanuel Candès, Lihua Lei | 36 pages, 5 figures |

No journal-ref on any version; the ICLR 2025 venue in G07:64 is not confirmed by arXiv or my search.
Abstract changes: v2 says "provides approximately calibrated prediction intervals"; v1 and v3 say
"calibrated". All three keep "We prove that BCI achieves long-term coverage under arbitrary
distribution shifts and temporal dependence". v3 adds "When the raw forecast intervals are
approximately calibrated, we prove that BCI is near optimal for its surrogate model predictive
control problem" and narrows the empirical claims ("avoids uninformative intervals with infinite
lengths under our main experimental configuration"; shorter intervals "when the raw forecast
intervals are poorly calibrated").

**Result — code.** v2 p. 7: "The code for reproducing the results in the paper can be found at
https://github.com/ZitongYang/bellman-conformal-inference.git." (v3 has no GitHub link.) GitHub API:
`"license": null`; `GET …/license` → 404; no LICENSE file in the tree; created 2024-01-31, last push
2024-02-09 (commit `6284492aa2`, "arxiv"); README cites the three-author v1. No licence means no
reuse rights are granted; porting or vendoring it needs the authors' permission.

**Result — what a faithful implementation needs**
- Hyperparameters (v3 Algorithm 1, p. 7): "target miscoverage level α; length of receding horizon T;
  maximum weight λmax; initial value λ1 ∈ [0, λmax]; step size γ = cλmax for c ∈ (0, 1)." (v2 omits λ1.)
- Update and safeguard (Algorithm 1): "λt = λt−1 − γ[α − errt−1]"; "Output: αt = α̃t|t(0) if λt ≤ λmax
  and αt = 0 otherwise" (α = 0 is the full, infinite interval).
- Loss: L_{s|t}(β) = |C_{s|t}(1 − β)|, the length of the model's nominal multi-step interval, plus the
  terminal penalty λt·max(ρ/T − ᾱ, 0) (v2 eq. 4, p. 4; DP p. 6).
- Window: "F_{s|t} … the empirical CDF of {βt−1, …, βt−B} for some large B. In our simulation, we set
  B = 100." (v2 p. 4, v3 p. 4; β are the uncalibrated PITs.)
- DP: state ρ ∈ {0,…,T} (count of planned misses), J_{t+T|t}(ρ) = λt max(ρ/T − ᾱ, 0), backward Bellman
  recursion, α̃_{s|t}(ρ) = argmin_α L_{s|t}(α) + D_{s|t}(ρ)F_{s|t}(α); exact over {βt−1,…,βt−B} or by
  grid search (v2 p. 6); re-solved at every t; "For all our experiments, we choose T = 3."
- Reference code: DP grid `dc.dp(bins=200)` on [0,1] (`experiment.py:87`); look-back window `Tp`
  (`utils/dp.py:21-22`, `rhoTp`), set to 0 in the configs; example config `rtfc-bci-AMD.yaml`: alpha0
  0.1, gamma 0.8, lambda_init 5.0, lambda_max 500.0, T 3.
- v3 tuning (p. 15): λmax from a geometric grid over [10⁻⁴, 10⁶] at the plateau of β*(λ) on the first
  100 days, "λinit = 0.01 · λmax", c from a 40-point geometric grid over [10⁻⁴, 1).

**Still open.** I did not diff the v2 and v3 theorems beyond the abstracts and Algorithm 1.

**Verdict:** v1 and v2 (7 and 9 Feb 2024) are by Yang, Candès and Lei; v3 (14 Oct 2026) adds Yu Ming
Huang, so X and C12 are right for the current version and G's three-author citation fits only v1/v2;
the reference code (ZitongYang/bellman-conformal-inference) has no licence, and a faithful port needs
α, T (=3), λmax, λ1, c (γ = cλmax), B (=100), the interval-length loss and a per-step DP.

---

## P7 — Lobato (2001): critical values of the self-normalized statistic

**Question.** Which table and page of Lobato (2001, *JASA* 96:1066–1076) give the K = 1 critical values,
and are 28.31 / 45.40 / 99.76 (90/95/99%, squared statistic) correct?

**Positions**
- C04:80: "Its |t| quantiles are 5.32 / 6.74 / 9.99, which equal √ of Lobato's U critical values
  28.31 / 45.40 / 99.76; my simulation gives 5.29 / 6.72 / 9.97."
- C12:93: "use 6.74/5.25/9.80 (two-sided 5/10/1%)".
- G04:94: "6.725 (verified with 50,000 draws; 10%: 5.297, 1%: 9.969 …)"; G07:17 gives the citation
  *JASA* 96(455), 1066–1076.
- X03:11-36: regenerate quantiles by recorded simulation.

**Access.** **Primary source not reached**: JSTOR / Taylor & Francis paywalled; research-kb has no
Lobato source; no working-paper copy found (only a 1999 Iowa WP title on RePEc, no PDF). Secondary
(marked secondary): Shao (2010), arXiv 1005.2137, cached `$S/refuter/sources/shao/shao.txt:207`: "The
upper critical values of U_q have been tabulated by Lobato (2001) for q = 1, · · · , 20."; Boubacar
Maïnassara et al., arXiv 1912.00013, cached `$S/refuter/sources/sn_secondary/1912.00013.txt:779`:
"U_K(0.95) (for K = 1, . . . , 20) are tabulated in Lobato (see Table 1 in Lobato (2001))". So: Table 1
per a secondary source; page number not established.

**Method.** `p7_lobato_sim.py` → `p7_lobato_sim.out`: U_1 = W(1)²/∫(W(r) − rW(1))²dr, simulated as the
finite-n statistic n·x̄²/(n⁻²ΣS_t²) on i.i.d. N(0,1) data, grids N = 1,000 (2,000,000 draws) and
N = 5,000 (1,000,000 draws), 100 batches each, standard errors by batch means, seed 20261208.

**Result**
```
N=5000 steps, 1,000,000 draws (100 batches of 10,000)
  0.90: U1 quantile  28.298 +/- 0.064  Lobato  28.31  (diff/se -0.18)  sqrt:  5.320 (Lobato sqrt  5.321)
  0.95: U1 quantile  45.435 +/- 0.114  Lobato  45.40  (diff/se +0.31)  sqrt:  6.741 (Lobato sqrt  6.738)
  0.99: U1 quantile 100.050 +/- 0.402  Lobato  99.76  (diff/se +0.72)  sqrt: 10.002 (Lobato sqrt  9.988)
  P(U1 > 45.40) = 0.0501, P(U1 > 99.76) = 0.0101, P(U1 > 28.31) = 0.0999
```
The N = 1,000 grid sits 2.2–2.9 SE high (28.418 / 45.641 / 100.564), a discretization effect that
vanishes at N = 5,000.

Consequence for the √ form (two-sided |t| test): Lobato's values give 5.321 / 6.738 / 9.988 at
10 / 5 / 1%. C04:80 matches them. G04:94 (5.297 / 6.725 / 9.969) is within one SE of Lobato's √ values for a
50,000-draw run (scaling the batch SEs above: SE of √U ≈ 0.027 / 0.038 / 0.090, so the gaps are
0.88 / 0.34 / 0.21 SE).
C12:93's 5.25 / 9.80 square to 27.56 / 96.04, which lie 11.5 and 10.0 SE below the simulated 90% and
99% quantiles.

**Still open.** Table number (Table 1) and page are from a secondary source; the printed table was
not seen.

**Verdict:** Lobato's tabulated K = 1 values 28.31 / 45.40 / 99.76 are confirmed by simulation
(28.298 ± 0.064, 45.435 ± 0.114, 100.050 ± 0.402; 10⁶ draws, N = 5,000), located in "Table 1" by a
secondary source only; their square roots 5.32 / 6.74 / 9.99 (C04:80) are right, and C12:93's 5.25 /
9.80 are not.

---

## Files
- Scripts and outputs: `$EV/p4_embargo.py` (`.out`), `$EV/p5_recentring.py` (`.out`), `$EV/p7_lobato_sim.py` (`.out`).
- Local copies and renders: `$EV/local/` (NW94, Andrews 1991, PT 1992, PT 2009 PDFs and text;
  `nw94img/`, `pt92img/`, `pt09img/`, `spaimg/` page images).
- Downloads (untrusted, read only): `$EV/downloads/` (`arxiv_2402.05203/`, `bci_repo/`, `afml/`,
  `white2000/`, `gw/`).
