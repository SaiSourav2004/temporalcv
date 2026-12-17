# Results: E2 (wild cluster bootstrap) and E5 (SPA / Reality Check vs arch 9.0)

Staging folder: `evidence/bootstrap_spa/`.
Interpreter: `PY=$PY` (Python 3.13.17,
editable temporalcv at 55b87d9, numpy 2.5.5, scipy 1.18.1, arch 9.0.0). Every script has a fixed
seed; every number below is copied from the `.out` file named beside it. Monte Carlo rates carry
their binomial standard error ("±") and the replication count.

`ruff format --line-length 100` (Black style) was applied to `e2_wild_cluster.py`, `spa_hansen.py`
and `e5_common.py` after their first runs. Only line breaks changed. `spa_hansen.py` was rerun
afterwards and gave identical output. `e5_spa_size.py` was run after the formatting. Its first
`.out` file was lost to an outside file rewrite, so it was rerun with the same seeds.

---

## E2

### Question
`wild_cluster_bootstrap` (`src/temporalcv/inference/wild_bootstrap.py:149`) takes one statistic per
fold. Its Webb points are ±0.5, ±1, ±1.5 (`:145`). Its CI is the percentile interval of the
uncentred draws mean(w·d) (`:307`, `:313-314`), its SE is their SD (`:310`), and its p-value
compares |draw − mean(draws)| with |d̄| (`:319-320`). With G ∈ {5, 8, 12, 20, 50} clusters, how do
the current p-value and CI behave, and which of the audits' fixes work?

### Positions
- **C** (`docs/audits/2026-12-08/04_methodology_statistical_core.md:221-250`, STAT-06): Webb points
  should be ±√½, ±1, ±√(3/2) (`:239`). CI from d̄ + mean(w(d − d̄)) **or** a t-interval with s/√K
  (`:247`); centred SE; correct Webb points (`:249`); keep the p-value.
- **X** (`03-statistical-validity.md:53-55`): returned interval covered 200/200 at mean 0 and 0/200
  at mean 10; Student interval 193/200 and 189/200 (`:53`). Build a separate CI for a mean of
  independent clusters (`:55`). Does not mention Webb.
- **G** (`<gemini-audit>/04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:144-145`): add `np.sqrt`
  to the Webb points, centre residuals for the SE/CI, and replace the p-value with a studentized
  restricted wild-t (Cameron, Gelbach & Miller 2008).

Source check: Webb (2014), QED Working Paper 1315, eq. (4), p. 7 (rendered page image read):
v_g = ±√(3/2), ±√(2/2), ±√(1/2) with probability 1/6; "The fourth moment of this distribution is
7/6." The cached text file (`$S/refuter/sources/webb/webb.txt:280-285`) loses the root signs; the
PDF shows them. On p. 5 (`webb.txt:212-213`): "when G = 5 there are only 32 unique bootstrap
samples".

### Method
- `e2_wild_cluster.py` → `e2_wild_cluster.out`; command
  `cd <staging> && $PY -I e2_wild_cluster.py > e2_wild_cluster.out 2>&1` (290 s, 48 processes).
  10,000 replications per (DGP, G) cell, B = 999.
  - DGP1 "equal": 50 observations per cluster, intra-cluster correlation 0.2, Gaussian.
  - DGP2 "unequal": cluster sizes 5 to 200, cluster-effect SD 1.0 to 0.2 and error SD 2.0 to 0.5
    (Var(d_g) varies by a factor of about 44), chi-square cluster effects (skewness 2.83) and
    centred-lognormal errors (skewness 6.18). E[d_g] = μ in every cluster.
  - Size at μ = 0; coverage at μ = 0, 0.5·σ_d, 1·σ_d (σ_d = RMS SD of a fold statistic).
  - "Current" p-value and CI are calls to the library itself. A parity check shows that the
    script's re-implementation of `:307-324` reproduces the library exactly on the library's own
    weight draws: `max |library - reimplementation| over 25 samples = 0.000e+00`.
- `e2b_centring.py` → `e2b_centring.out` (mechanism check of the `:319` centring at G = 5).

### Result
Weights (`e2_wild_cluster.out`): "library Webb points 1.1667 (7/6), sqrt-Webb 1.0000, sqrt-Webb
fourth moment 1.1667 (7/6)".

Distinct draws at G = 5: "2^5 = 32 weight vectors; 16 distinct |t*|"; a B = 999 draw "contained 32
of the 32 vectors (each about 31 times)"; the smallest enumerated symmetric p-value is
2/32 = 0.0625 > 0.05. With √Webb points there are 6^5 = 7776 vectors.

**Size at 5%** (10,000 reps per cell; SE ≈ 0.001–0.003):

| p-value | DGP | G=5 | G=8 | G=12 | G=20 | G=50 |
|---|---|---|---|---|---|---|
| current, library `auto` | 1 | 0.0088 | 0.0245 | 0.0307 | 0.0481 | 0.0489 |
| current statistic, ±0.5/1/1.5 at every G | 1 | 0.0093 | 0.0242 | 0.0303 | 0.0315 | 0.0322 |
| current statistic, √Webb | 1 | 0.0437 | 0.0480 | 0.0525 | 0.0494 | 0.0486 |
| current statistic, Rademacher | 1 | 0.0616 | 0.0493 | 0.0522 | 0.0486 | 0.0489 |
| restricted wild-t, Rademacher, symmetric | 1 | 0.0041 | 0.0456 | 0.0526 | 0.0482 | 0.0484 |
| restricted wild-t, Rademacher, equal-tail | 1 | 0.0411 | 0.0482 | 0.0526 | 0.0481 | 0.0489 |
| restricted wild-t, √Webb, symmetric | 1 | 0.0635 | 0.0519 | 0.0536 | 0.0495 | 0.0489 |
| restricted wild-t, √Webb, equal-tail | 1 | 0.0638 | 0.0514 | 0.0540 | 0.0495 | 0.0498 |
| Student t (G − 1 df) | 1 | 0.0522 | 0.0485 | 0.0517 | 0.0479 | 0.0489 |
| current, library `auto` | 2 | 0.0040 | 0.0505 | 0.0609 | 0.0886 | 0.0706 |
| current statistic, ±0.5/1/1.5 at every G | 2 | 0.0040 | 0.0509 | 0.0599 | 0.0639 | 0.0519 |
| current statistic, √Webb | 2 | 0.0607 | 0.0903 | 0.0886 | 0.0867 | 0.0703 |
| current statistic, Rademacher | 2 | 0.1087 | 0.0959 | 0.0895 | 0.0882 | 0.0697 |
| restricted wild-t, Rademacher, symmetric | 2 | 0.0054 | 0.0907 | 0.0892 | 0.0887 | 0.0697 |
| restricted wild-t, Rademacher, equal-tail | 2 | 0.0181 | 0.0923 | 0.0895 | 0.0882 | 0.0710 |
| restricted wild-t, √Webb, symmetric | 2 | 0.1075 | 0.0979 | 0.0909 | 0.0895 | 0.0704 |
| restricted wild-t, √Webb, equal-tail | 2 | 0.1071 | 0.0986 | 0.0899 | 0.0887 | 0.0719 |
| Student t (G − 1 df) | 2 | 0.0509 | 0.0820 | 0.0842 | 0.0856 | 0.0681 |

**95% coverage** (10,000 reps per cell; SE ≈ 0.002–0.005). The centred, Student and wild-t
intervals are translation-equivariant, and the script prints identical coverage at all three μ.

| interval | DGP | μ | G=5 | G=8 | G=12 | G=20 | G=50 |
|---|---|---|---|---|---|---|---|
| current CI (library) | 1 | 0 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| current CI (library) | 1 | 0.5σ_d | 0.9434 | 0.9376 | 0.8790 | 0.3687 | 0.0000 |
| current CI (library) | 1 | 1σ_d | 0.7298 | 0.5067 | 0.1472 | 0.0000 | 0.0000 |
| C (a) = G04:145: centred percentile, √Webb if G<13 else Rademacher | 1 | any | 0.8200 | 0.8846 | 0.9024 | 0.9220 | 0.9405 |
| X = C (b): Student t over cluster statistics | 1 | any | 0.9478 | 0.9515 | 0.9483 | 0.9521 | 0.9511 |
| wild bootstrap-t (unrestricted), Rademacher | 1 | any | 0.9561 | 0.9505 | 0.9449 | 0.9498 | 0.9480 |
| wild bootstrap-t (unrestricted), √Webb | 1 | any | 0.9472 | 0.9486 | 0.9456 | 0.9485 | 0.9488 |
| current CI (library) | 2 | 0 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| current CI (library) | 2 | 0.5σ_d | 0.7381 | 0.6668 | 0.5773 | 0.2716 | 0.0087 |
| current CI (library) | 2 | 1σ_d | 0.5106 | 0.3357 | 0.1734 | 0.0119 | 0.0000 |
| C (a) = G04:145: centred percentile, auto weights | 2 | any | 0.7806 | 0.8300 | 0.8638 | 0.8830 | 0.9172 |
| X = C (b): Student t | 2 | any | 0.9491 | 0.9180 | 0.9158 | 0.9144 | 0.9319 |
| wild bootstrap-t (unrestricted), Rademacher | 2 | any | 0.9527 | 0.9142 | 0.9104 | 0.9091 | 0.9276 |
| wild bootstrap-t (unrestricted), √Webb | 2 | any | 0.9471 | 0.9114 | 0.9085 | 0.9093 | 0.9267 |

The centred percentile gives the same coverage with Rademacher or √Webb weights at every G
(e.g. DGP1 G=5: 0.8223 vs 0.8200). Inverting G's restricted wild-t test gives coverage equal to
1 − its size at the true value, i.e. 0.9959 (Rademacher, G=5) and 0.9365 (√Webb, G=5) in DGP1.

SE, as the mean of SE / true SD(d̄) (`seratio_*` rows): the current SE is 1.031–1.056 at μ = 0 for
G < 13 (the 7/6 weight variance) and 1.470, 1.499, 1.502, 1.399, 1.409 at μ = σ_d (DGP1). It grows
with |μ|/σ_d without bound, so C's "19 times" and G's "5.1–5.5×" are both instances of the same
formula. The centred SE is 0.842 (G=5) to 0.985 (G=50) in DGP1: a √((G−1)/G) shortfall.

Centring at `:319` (`e2b_centring.out`, G = 5, Rademacher, 10,000 reps): DGP1 "centred (:319)
0.0578±0.0023, uncentred 0.0025±0.0005, enumerated p=2/32 0.0621±0.0024"; DGP2 "centred (:319)
0.1087±0.0031, uncentred 0.0053±0.0007, enumerated p=2/32 0.1180±0.0032". Subtracting
mean(draws) splits the tie between the w = +1 and w = −1 draws. A sample whose |d̄| is the largest
of the 16 values then gets p ≈ 1/32 rather than 2/32. That is the only route to rejection at G = 5.

### Verdict
- **Webb points: C and G are right.** The library's points have variance 7/6, not 1. This makes
  the current p-value conservative where `auto` uses them (G < 13): size 0.0088, 0.0245, 0.0307
  at G = 5, 8, 12 (DGP1). The same statistic with √Webb points has size 0.0437, 0.0480, 0.0525. At
  G ≥ 13 `auto` switches to Rademacher, and the defect does not affect the default.
- **Current CI: all three audits are right.** It is the acceptance region of the null bootstrap.
  It always contains 0 (coverage 1.0000), and its coverage of a nonzero mean falls to 0.0000 at
  G ≥ 20 when μ = σ_d. The SE is inflated by a factor that grows with |μ|/σ_d.
- **CI fix: X's interval works and C's first option does not.** The Student t over cluster
  statistics (X; also C's option b) covers 0.9478–0.9521 in DGP1 at every G. C's option (a) is the
  centred percentile, and it is what G04:145 describes ("centre residuals" with √ weights). It is
  translation-correct but undercovers with few clusters: 0.8200 at G = 5, 0.8846 at G = 8, 0.9024
  at G = 12 (DGP1), and 0.7806–0.9172 (DGP2). It also gives no gain over the t interval at G = 50.
  A studentized (unrestricted) wild bootstrap-t interval matches the Student t but does not
  improve on it.
- **p-value: C's "keep it with corrected weights" is supported; G's replacement is not.**
  - The restricted wild-t gives no size gain over the corrected current statistic or the Student
    t in either design.
  - With Rademacher at G = 5 it cannot reject (0.0041 and 0.0054), because the smallest
    enumerable p-value is 2/32. With √Webb at G = 5 it over-rejects: 0.0635 (DGP1) and 0.1075
    (DGP2). The corrected current statistic gives 0.0437 and 0.0607 there.
- **Not raised by any audit:**
  - In DGP2 every procedure over-rejects at G = 8–20, including the default p-value at G = 20
    (0.0886) and the Student t (0.0820–0.0856). No position fixes few heterogeneous, skewed
    clusters.
  - With `weight_type="rademacher"`, the centring at `:319` is what lets G = 5 reject at all.

### Still open
- Folds from expanding windows are not independent clusters (the docstring's own caveat). These
  DGPs use independent clusters, so the results are a best case for every method.
- Fixes for heterogeneous clusters (the MacKinnon & Webb 2017 subcluster or score bootstraps, and
  bias-corrected intervals) were not tested.
- The equal-tail p-value uses Webb's (2014) eq. (3). How it handles ties at G = 5 Rademacher
  (0.0411 vs 0.0041 symmetric) is a convention, not a recommendation.

---

## E5

### Question
Do `spa_test` (`<repo>/src/temporalcv/statistical_tests.py:3217`) and `reality_check_test` (`:3059`)
return Hansen's (2005) and White's (2000) p-values? Does delegating to arch 9.0.0 give the same
answers as a correct in-house implementation? How far is the current code from both?

### Positions
- **All three audits: the main SPA p-value sits near 0.5.**
  - C: `04_methodology_statistical_core.md:163-192` (STAT-04) reports "pvalue(main)=0.483".
  - X: `03-statistical-validity.md:89-93` (STAT-11) reports .4985, .4895 and .5105.
  - G: `<gemini-audit>/04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:110-113` reports 0/500 power and
    mean p 0.494.
- **C: delegate.** `11_external_landscape.md:183-201` (EXT-03) recommends option A, thin wrappers
  over `arch.bootstrap` `SPA`/`RealityCheck`/`StepM`/`MCS`, pinned to `arch>=9.0`. As an
  alternative, `04_…:192` proposes implementing Hansen's three recentrings. `04_…:317-338`
  (STAT-09) flags the extra √n, the silent 1e-10 SE floor, and that the RC is not White's.
  - Notation: C's "μ̂ˡ = max(d̄,0) … μ̂ᵘ = d̄" (`04_…:192`) are Hansen's g_l(d̄) and g_u(d̄), the
    amounts subtracted (p. 372). They are not his μ̂ˡ = min(d̄,0) and μ̂ᵘ = 0 (p. 371). The
    algorithm is the same.
- **G: repair in-house.** `<gemini-audit>/04-…:113` proposes exact Hansen with μ̂ˡ = min(d̄,0),
  the μ̂ᶜ threshold and μ̂ᵘ = 0, enforcing p_l ≤ p_c ≤ p_u. `<gemini-audit>/07-LITERATURE-REVIEW-2023-2026.md:89`
  puts the fix in Bucket 1 (in-house), and `:91` puts arch in Bucket 3, as a "parity oracle for
  SPA/RC/MCS" only.

### Sources and code read
- **Hansen (2005), JBES 23(4).** Rendered pages 367–372 of `$S/refuter/sources/hansen/spa_unc.pdf`.
  The equations the prototype uses are listed, with page numbers, in the docstring of
  `spa_hansen.py`:
  - T^SPA = max[max_k √n d̄_k/ω̂_k, 0] (p. 368).
  - ω̂²_k with the stationary-bootstrap weights κ(n,i) = ((n−i)/n)(1−q)^i + (i/n)(1−q)^(n−i)
    (p. 372).
  - Z*_{k,b,t} = d*_{k,b,t} − g_i(d̄_k), with g_l(x) = max(0,x),
    g_c(x) = x·1{x ≥ −√((ω̂²_k/n)·2 log log n)} and g_u(x) = x (p. 372).
  - T*_b = max{0, max_k √n Z̄*_{k,b}/ω̂_k}, "using the same estimate of ω²_k" as in T (p. 372).
  - p = B⁻¹ Σ 1{T*_b > T} (p. 372).
  - One deviation: when T = 0 the prototype returns p = 1, following p. 368 ("the null should not
    be rejected"). The literal formula would give P*(T* > 0).
- **White's RC** is the unstudentized T^RC = max_k √n d̄_k (p. 367), with the bootstrap recentred
  at d̄ (the upper recentring).
- **arch 9.0.0 source** (`arch/bootstrap/multiple_comparison.py` in the dev313 venv):
  - It studentizes inside each bootstrap replication (docstring `:824`, code `:1118`).
  - p = mean(max simulated > max statistic), with no floor at 0 (`:1083`).
  - The recentrings are at `:1101` (lower) and `:1203` (consistent threshold).
  - `class RealityCheck(SPA)` is a "Shallow clone of SPA" (`:1310-1311`), so it studentizes by
    default. White's RC needs `studentize=False`.
- **temporalcv code:**
  - `compute_hac_variance` returns the variance of the mean (`:506`), so `√n·d̄/se` (`:3173`,
    `:3327`) is √n times Hansen's statistic.
  - The main p-value **adds** max(0, √n d̄/se) to the draws (`:3363`).
  - "lower" subtracts one common min d̄ from every model (`:3368-3371`).
  - "consistent" is the fully recentred draw with a fixed se (`:3352-3357`).
  - The RC re-estimates a Bartlett HAC se in every draw (`:3195-3197`).
  - All comparisons use ≥ (`:3203`, `:3375-3377`), and T is not floored.

### Method
- `spa_hansen.py` → `spa_hansen.out` (prototype self-check):
  `cd <staging> && $PY -I spa_hansen.py > spa_hansen.out 2>&1`.
- `e5_spa_compare.py` → `e5_spa_compare.out` (shared loss matrices; 234 s):
  `cd <staging> && $PY -I e5_spa_compare.py > e5_spa_compare.out 2>&1`.
  - Errors are AR(1) (φ = 0.4), correlated 0.7 with the benchmark; squared loss; n = 500
    (`e5_common.py`).
  - D1: 10 models equal to the benchmark. D2: one better model (scale 0.9) and four equal. D3: one
    slightly better model (0.95) and 40 poor ones (1.2).
  - Every implementation gets the same errors and mean block length 10, with B = 10,000. Each is
    run on 20 bootstrap seeds, and the mean p-value ± SE over seeds is reported.
  - "protoarch" is the prototype run with arch's conventions (re-studentized in each draw, no
    floor). Its purpose is to check that the prototype and arch implement the same equations.
- `e5_spa_size.py` → `e5_spa_size.out`: rejection rates at p ≤ 0.05, 500 replications per design,
  B = 999, n = 500, block 10.
  - Nulls: N1-k is k ∈ {1, 5, 20} models all equal to the benchmark. N2-k is one equal model plus
    k − 1 poor ones.
  - Power: A5 is one model at 0.9 plus four equal ones. A20 is one at 0.95 plus 19 poor ones.
  - Command: `cd <staging> && $PY -I e5_spa_size.py > e5_spa_size.out 2>&1`.
- `e5_mcs.py` → `e5_mcs.out`: arch `MCS` (size 0.10, both rules) and `StepM` (size 0.05) once on
  D3, B = 10,000.

### Result
**Prototype self-check** (`spa_hansen.out`):
- "max |kappa - arch implied kernel| = 6.939e-18"
- "max |prototype - arch _KernelVariance| = 1.776e-15"
- "max |prototype - direct O(n^2) loop| = 8.882e-16"
- "stationary bootstrap mean block length 6.992 (target 7)"

**Extra √n** (`e5_spa_compare.out`, every dataset): "ratio 22.3607 vs sqrt(n) = 22.3607". For D2,
temporalcv's `statistic` is 82.226, against 3.677 in Hansen's form computed with temporalcv's own
variance.

**Shared loss matrices**: mean p-value over 20 seeds (± SE over seeds); B = 10,000 per run.
In-sample max t is 0.420 in D1, 4.223 in D2 and 2.726 in D3.

| p-value | D1 all equal | D2 one better | D3 40 poor + 1 slightly better |
|---|---|---|---|
| temporalcv `pvalue` ("main, recommended") | 0.8902 ± 0.0007 | 0.4988 ± 0.0010 | 0.5238 ± 0.0012 |
| temporalcv `pvalue_consistent` | 0.8804 ± 0.0007 | 0.0005 ± 0.0000 | 0.0854 ± 0.0007 |
| temporalcv `pvalue_lower` | 1.0000 ± 0.0000 | 0.0097 ± 0.0002 | 1.0000 ± 0.0000 |
| temporalcv `reality_check_test` | 0.8923 ± 0.0008 | 0.0008 ± 0.0001 | 0.2324 ± 0.0011 |
| arch SPA lower | 0.6299 ± 0.0010 | 0.0002 ± 0.0000 | 0.0036 ± 0.0002 |
| arch SPA consistent | 0.8622 ± 0.0008 | 0.0002 ± 0.0000 | 0.0036 ± 0.0002 |
| arch SPA upper | 0.8945 ± 0.0006 | 0.0002 ± 0.0000 | 0.2685 ± 0.0010 |
| arch RealityCheck(studentize=False) upper = White | 0.8993 ± 0.0008 | 0.0023 ± 0.0001 | 0.5453 ± 0.0010 |
| prototype, Hansen: lower | 0.6192 ± 0.0009 | 0.0000 ± 0.0000 | 0.0033 ± 0.0001 |
| prototype, Hansen: consistent | 0.8522 ± 0.0008 | 0.0001 ± 0.0000 | 0.0033 ± 0.0001 |
| prototype, Hansen: upper | 0.8853 ± 0.0007 | 0.0001 ± 0.0000 | 0.0838 ± 0.0005 |
| prototype, White RC | 0.9004 ± 0.0006 | 0.0023 ± 0.0001 | 0.5440 ± 0.0014 |
| prototype, arch conventions: lower | 0.6296 ± 0.0012 | 0.0002 ± 0.0000 | 0.0038 ± 0.0002 |
| prototype, arch conventions: consistent | 0.8617 ± 0.0006 | 0.0002 ± 0.0000 | 0.0038 ± 0.0002 |
| prototype, arch conventions: upper | 0.8931 ± 0.0005 | 0.0002 ± 0.0000 | 0.2688 ± 0.0010 |

Differences printed by the script (mean ± combined SE):

| difference | D1 | D2 | D3 |
|---|---|---|---|
| prototype (arch conventions) − arch, lower | −0.0002 ± 0.0015 | +0.0000 ± 0.0001 | +0.0001 ± 0.0003 |
| prototype (arch conventions) − arch, consistent | −0.0004 ± 0.0010 | +0.0000 ± 0.0001 | +0.0001 ± 0.0003 |
| prototype (arch conventions) − arch, upper | −0.0014 ± 0.0007 | +0.0000 ± 0.0001 | +0.0003 ± 0.0015 |
| prototype White RC − arch RC | +0.0011 ± 0.0011 | −0.0000 ± 0.0002 | −0.0013 ± 0.0017 |
| Hansen − arch, lower | −0.0107 ± 0.0013 | −0.0001 ± 0.0001 | −0.0003 ± 0.0002 |
| Hansen − arch, consistent | −0.0099 ± 0.0011 | −0.0002 ± 0.0001 | −0.0003 ± 0.0002 |
| Hansen − arch, upper | −0.0092 ± 0.0009 | −0.0002 ± 0.0001 | **−0.1847 ± 0.0011** |
| temporalcv main − Hansen consistent | +0.0380 ± 0.0011 | **+0.4987 ± 0.0010** | **+0.5204 ± 0.0012** |
| temporalcv "consistent" − Hansen upper | −0.0050 ± 0.0010 | +0.0004 ± 0.0000 | +0.0016 ± 0.0008 |
| temporalcv "lower" − Hansen lower | +0.3808 ± 0.0009 | +0.0097 ± 0.0002 | **+0.9967 ± 0.0001** |
| temporalcv RC − White RC | −0.0082 ± 0.0010 | −0.0015 ± 0.0001 | **−0.3116 ± 0.0018** |

**Rejection rates at p ≤ 0.05** (`e5_spa_size.out`). 500 replications per design, so the SE is
about 0.010 near 0.05. N1 and N2 are nulls, A5 and A20 are power designs. The run took 703 s on a
machine with load average near 300.

| p-value | N1-k1 | N1-k5 | N1-k20 | N2-k5 | N2-k20 | A5 | A20 |
|---|---|---|---|---|---|---|---|
| temporalcv `pvalue` (main) | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| temporalcv `pvalue_consistent` | 0.058 | 0.042 | 0.072 | 0.014 | 0.002 | 0.710 | 0.094 |
| temporalcv `pvalue_lower` | 0.206 | 0.040 | 0.004 | 0.000 | 0.000 | 0.392 | 0.000 |
| temporalcv `reality_check_test` | 0.058 | 0.038 | 0.058 | 0.008 | 0.000 | 0.678 | 0.044 |
| arch SPA lower | 0.052 | 0.044 | 0.076 | 0.062 | 0.054 | 0.736 | 0.414 |
| arch SPA consistent | 0.052 | 0.032 | 0.054 | 0.060 | 0.054 | 0.684 | 0.410 |
| arch SPA upper | 0.052 | 0.032 | 0.054 | 0.010 | 0.000 | 0.676 | 0.042 |
| arch RC (studentize=False) = White | 0.056 | 0.034 | 0.038 | 0.002 | 0.000 | 0.648 | 0.010 |
| prototype, Hansen: lower | 0.052 | 0.062 | 0.120 | 0.058 | 0.054 | 0.772 | 0.418 |
| prototype, Hansen: consistent | 0.052 | 0.052 | 0.088 | 0.056 | 0.054 | 0.712 | 0.416 |
| prototype, Hansen: upper | 0.052 | 0.052 | 0.088 | 0.020 | 0.002 | 0.708 | 0.108 |
| prototype, White RC | 0.052 | 0.032 | 0.040 | 0.004 | 0.000 | 0.648 | 0.010 |
| prototype, arch conventions: lower | 0.056 | 0.052 | 0.072 | 0.062 | 0.052 | 0.744 | 0.412 |
| prototype, arch conventions: consistent | 0.056 | 0.036 | 0.062 | 0.060 | 0.052 | 0.678 | 0.406 |
| prototype, arch conventions: upper | 0.056 | 0.036 | 0.062 | 0.012 | 0.000 | 0.672 | 0.036 |

The standard errors printed for these rates are 0.010 at 0.052–0.058, 0.012–0.014 at 0.072–0.108,
0.015 at 0.120 and 0.018 at 0.206. Power rates of 0.39 and above have SEs of 0.019–0.022.

**arch MCS and StepM on D3** (`e5_mcs.out`): the benchmark's mean loss is 1.1081 and the better
model's 0.9207. Across all 42 models the quartiles are 1.439, 1.514 and 1.568, and the maximum is
1.769.
- MCS, method R, size 0.10: "included ['better']", 41 excluded; the benchmark's MCS p-value is
  0.0081.
- MCS, method max, size 0.10: all 42 models included, 0 excluded, every MCS p-value ≥ 0.9931.
  T_max is the largest t of a model above the cross-model average. With 40 poor models that
  average sits among the poor ones, so no model stands out.
- StepM, size 0.05: "superior models ['better']".

### Verdict
- **"The main p-value sits near 0.5": confirmed, and it is worse than that.**
  - The mean p-value is 0.4988 on D2 and 0.5238 on D3, where Hansen's consistent p-value is 0.0001
    and 0.0033.
  - It rejected in 0 of 500 replications in every design, null or alternative. Power is 0.000 at
    A5, where arch's consistent p-value rejects 0.684.
  - The cause is that `:3363` adds max(0, t_k) to each model's draws. The model with the largest
    statistic then has a bootstrap distribution centred on its own observed value.
- **The other temporalcv outputs, item by item.**
  - **Extra √n: confirmed.** The ratio is exactly √500 = 22.3607 on all three datasets.
  - **`pvalue_consistent` is Hansen's upper p-value** (with temporalcv's Bartlett se), as C and G
    say. It differs from the prototype's upper p-value by −0.0050, +0.0004 and +0.0016.
  - **`pvalue_lower` matches no Hansen p-value.** It is 1.0000 on D1 and D3, where Hansen's lower
    p-value is 0.6192 and 0.0033. Its size is 0.206 ± 0.018 at N1-k1.
  - **`reality_check_test` is not White's RC.** It is a studentized, re-studentized upper p-value:
    0.2324 on D3 against White's 0.5440 (prototype) and 0.5453 (arch).
- **Does delegating to arch give the same answers as a correct in-house implementation? Yes for the
  equations; not exactly for "Hansen (2005)" as written.**
  - Run with arch's conventions (re-studentize in each draw, no floor at 0), the prototype matches
    arch 9.0.0 within Monte Carlo error on every dataset. The largest gap is −0.0014 ± 0.0007 (D1,
    upper). The size and power rates agree within about one SE in every design.
  - The prototype's White RC matches `RealityCheck(studentize=False)`: +0.0011 ± 0.0011 on D1 and
    −0.0013 ± 0.0017 on D3.
  - So arch implements Hansen's recentrings, threshold and stationary-bootstrap variance correctly;
    the self-check also matches arch's kernel to 7e-18.
  - **arch 9.0 does differ from Hansen's 2005 algorithm on one point:** it re-studentizes inside
    each replication, while Hansen uses the same ω̂ (p. 372).
    - On D1 all three Hansen p-values are about 0.01 lower than arch's (−0.0107, −0.0099,
      −0.0092, 8–10 SE).
    - On D3 Hansen's upper p-value is 0.0838 against arch's 0.2685. The consistent p-value, the
      one Hansen recommends, agrees (0.0033 vs 0.0036).
    - Under the least favourable null with 20 models (N1-k20), the fixed-ω̂ prototype rejected
      0.088 ± 0.013 (consistent and upper) and 0.120 ± 0.015 (lower). arch's re-studentized
      version rejected 0.054 ± 0.010 and 0.076 ± 0.012 on the same 500 data sets.
    - That is weak evidence (about 2 SE) that arch's convention has the better size with many
      models. At k ≤ 5 the two are indistinguishable.
- **C or G?**
  - **C's delegation:** arch already gives what a correct implementation gives. The only
    difference from a literal Hansen (2005) port is a documented, published refinement.
  - **G's in-house repair:** also yields correct answers. To match arch it must copy arch's
    re-studentization; a literal port gave the over-rejection above.
  - **G's p_l ≤ p_c ≤ p_u requirement holds automatically** when the three p-values share the
    draws (g_l ≥ g_c ≥ g_u). The mean p-values and rejection rates above respect it for arch and
    both prototypes.
  - **Delegation pitfalls a wrapper must handle:**
    - `arch.bootstrap.RealityCheck` is a shallow clone of `SPA`, so it studentizes by default.
      White's RC needs `studentize=False`.
    - arch does not floor T at 0. That matters only when no model beats the benchmark in sample.
    - arch's default block length is √n (22 at n = 500), against temporalcv's n^(1/3).
- **What delegation would add** (`e5_mcs.out`):
  - StepM names the one superior model on D3.
  - MCS gives model sets. On D3 the R rule keeps only `better`, while the max rule keeps all 42
    models (p ≥ 0.9931). A wrapper has to choose and document the rule.

### Still open
- The size study has 500 replications per design (SE ≈ 0.010). The N1-k20 gap between fixed and
  re-studentized ω̂ (0.088 vs 0.054) needs more replications and other n to be settled.
- Only one dependence design (AR(1) errors, φ = 0.4, n = 500) and one block length (10) were
  used. Block-length selection (arch's √n default, temporalcv's n^(1/3), Politis–White) was not
  compared.
- The silent 1e-10 SE floor in temporalcv (`:3172`, `:3326`, `:3197`) was read but not exercised.
- MCS and StepM were run once, as documentation. Their size and power were not studied.
