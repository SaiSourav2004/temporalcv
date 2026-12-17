# E15: Do the public splitters honour their size contract?

All runs: temporalcv 2.3.0 (editable install of commit 55b87d9), scikit-learn 1.9.1, numpy 2.5.5,
Python 3.13.17 (`PY=$PY`).
Staging folder: `evidence/splitters/`. Each script is run as
`cd evidence/splitters && $PY -I <script>.py > <script>.out 2>&1`.
Splitting is deterministic, so there are no Monte Carlo standard errors. Every count below is
printed in the named `.out` file. "Configs" means distinct constructor-argument and n combinations.
"Silent" means the fold differs from the request and `split()` raises nothing and warns nothing.
Every grid recorded the warnings emitted during `split()`, and none emitted one: 0 in each `.out`.

## Question

Do `WalkForwardCV`, `PurgedWalkForward`, `BlockedTimeSeriesCV`, `PurgedKFold` and
`CombinatorialPurgedCV` deliver the training size, test size, gap, purge, embargo, fold count and
coverage that their docstrings promise? Where they cannot, do they raise, warn, or silently
deliver something else? Which tests pin each violating behaviour?

## Positions

- **C (Claude):**
  - Gaps are exact. "The splitters enforce `gap = horizon + extra_gap` exactly, with zero violations in 1,235 configurations" (`05_methodology_cv_gates_metrics.md:5`).
  - CVG-06 (`05_methodology_cv_gates_metrics.md:194-218`): `WalkForwardCV` silently yields fewer folds in 194 configs and ignores the expanding `window_size` minimum in 61.
  - CVG-20 (`:550-567`): `BlockedTimeSeriesCV` never tests the trailing `n mod block_size` rows.
  - CVG-12 (`:341-367`): the embargo overlaps the purge band, so the exclusion is max, not sum, and `ceil` has float artefacts.
  - CVG-13 (`:371-393`): CPCV calls C(N,k) splits "paths".
- **X (Codex):**
  - Gaps and test sizes are exact. In 48 `WalkForwardCV` configurations (144 folds), "test[0] - train[-1] - 1 == horizon + extra_gap and the requested test size" (`03-statistical-validity.md:124`).
  - CPCV gives "ten fitted splits" but "four full-history test paths" (`07-literature-and-public-tools.md:64`).
  - No fold-count or window-size finding.
- **G (Gemini):**
  - C-07.1 (`<gemini-audit>/02-CODE-QUALITY-AND-COHERENCE-AUDIT.md:116`): `WalkForwardCV` "silently yields fewer folds than `n_splits`… (`n_splits=5` on `n=20` yields 2 folds while `get_n_splits()` returns 5)". The other arguments are not given.
  - SR-24 (`10-SELF-REFUTATION-AND-VERIFICATION-LOG.md:54`) refutes Gemini's own claim that `BlockedTimeSeriesCV` drops folds.
  - `04-MATHEMATICAL-AND-EMPIRICAL-PROBES.md:178` lists "`cv_financial.py` purging & per-run embargo" as "Verified Mathematically Sound".
  - `05-LOCAL-ECOSYSTEM-AND-PORTFOLIO-AUDIT.md:35` instead says the post-test removal is "`max(purge_gap, n_embargo)`, NOT `purge_gap + n_embargo`".
- **Already filed:** temporalcv#62 covers `TimeSeriesCrossValidator(expanding=False)` not sliding, and, under "Related", `min_train_size` not being enforced. Both are re-measured only as row 1 of the table.

## Method

| Script | What it does | Output |
|---|---|---|
| `../resolve/r6b_sliding_grid.py` (the existing grid; moved from `ev/`) | TSCV row 1 | `r6b_sliding_grid.out` |
| `e15_walkforward.py` | `WalkForwardCV` over 13,230 configs: n ∈ {2…500} (14 values), n_splits ∈ {1,2,3,5,10}, horizon ∈ {None,1,3}, extra_gap ∈ {0,2,10}, test_size ∈ {1,5,20}, expanding with window_size ∈ {None,10,50,80}, sliding with window_size ∈ {10,50,80} | `e15_walkforward.out` |
| `e15_purged_walkforward.py` | `PurgedWalkForward` over 30,240 configs: n (14 values) × n_splits {1,2,3,5,10} × train_size {None,10,50,80} × test_size {None,1,5,20} × purge_gap {0,3,10} × embargo_pct {0,0.01,0.05} × extra_gap {0,2,10} | `e15_purged_walkforward.out` |
| `e15_blocked.py` | `BlockedTimeSeriesCV` over 4,800 configs: n (16 values incl. 119) × n_splits {1,2,3,5,10} × block_size {None,1,3,7,20} × gap_blocks {0,1,2} × test_blocks {None,1,2,3} | `e15_blocked.out` |
| `e15_purged_kfold_cpcv.py` | `PurgedKFold`, 4,480 configs: n (15 values, up to 1,000) × n_splits {2,3,5,10} × purge_gap {0,1,3,10} × embargo_pct {0,.01,.02,.05,.07,.1,.14,.28,.29,.57} × shuffle (shuffle=True only for n ≤ 200). `CombinatorialPurgedCV`, 5,280 configs: n × N {2,3,4,5,6,8} × every k < N × purge_gap {0,1,3,10} × embargo_pct {0,.01,.05,.07}. Each fold is compared with the fold the docstring describes, built independently with an exact decimal ceiling (`fractions.Fraction`). Also a float-ceiling table over embargo_pct 0.01…0.99 × n 1…1000 | `e15_purged_kfold_cpcv.out` |
| `e15_sklearn_reference.py` | `TimeSeriesSplit(n_splits, max_train_size=W, test_size, gap)` beside `WalkForwardCV(sliding, W)` on 4,536 configs, and beside TSCV on the #62 configuration | `e15_sklearn_reference.out` |
| `e15_pins.py <correction> <result> [targets]` | Monkeypatches one corrected behaviour into the installed package and runs the repository's tests with `pytest.main`. The repository is not edited. A test that fails under a correction pins, or depends on, the current behaviour. The corrections are `baseline` (none); `wf_fold_count` (raise when fewer than n_splits folds fit); `wf_expanding_min` (raise when an expanding fold trains on fewer than `window_size` rows); `blocked_end_anchor` (tile blocks from the end, keeping older rows in training); `embargo_exact_ceil` (`ceil(round(e·n, 9))`); `embargo_additive` (the embargo starts after the purge band) | `pytest_runs/<correction>.result` (full suite); `pytest_runs/seeded/<correction>_seed<s>.result` (property files, seeds 0–9) |

The pytest runs were launched as below. Each run had its own working directory, created with `mkdir -p` and deleted
afterwards because it held only Hypothesis's example database. `-p no:cacheprovider -o addopts=`
inside the script writes no cache or coverage file into the repository (checked with `git status`):
```
# full suite (2,750 tests collected), one process per correction
for p in baseline wf_fold_count wf_expanding_min blocked_end_anchor embargo_exact_ceil embargo_additive; do
  (cd pytest_runs/$p && PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg $PY -I ../../e15_pins.py $p ../$p.result > ../$p.log 2>&1) & done; wait
# the two splitter property files, Hypothesis seeds 0-9 (failures there depend on drawn examples)
T=<repo>/tests/property
for p in ...same six...; do for s in 0 1 2 3 4 5 6 7 8 9; do
  (cd pytest_runs/seeded/w_${p}_$s && $PY -I ../../../e15_pins.py $p ../${p}_seed$s.result \
     $T/test_cv_invariants.py $T/test_financial_cv_invariants.py --hypothesis-seed=$s > ../${p}_seed$s.log 2>&1) &
done; done; wait
```

Note on reruns: a path-rewriting pass by the coordinator ran over the scratchpad between 14:00:27 and 14:05:41.
It truncated the first set of pytest logs and one `.out`. After it, every grid script was rerun:
- the outputs of `e15_walkforward`, `e15_purged_walkforward`, `e15_blocked`, `e15_purged_kfold_cpcv` and `e15_sklearn_reference` were byte-identical to the earlier runs;
- `r6b_sliding_grid` was rerun at 14:11;
- each `.out` ends with its script's final line.

The pytest runs were repeated with `e15_pins.py` writing its own `.result` file after the run.

## Result

### Summary table

| # | Splitter | Property | Configs tested | Violations | Example (config → folds) | Silent or raises |
|---|---|---|---|---|---|---|
| 1a | TimeSeriesCrossValidator (filed, #62) | `expanding=False` slides (start moves) | 1,858 valid | 1,858 (start never moves) | n=300, k=5, test_size=20, min_train_size=10 → (start, end, len) (190,199,10), (190,219,30), (190,239,50), (190,259,70), (190,279,90) | silent |
| 1b | TimeSeriesCrossValidator (filed, #62) | train ≥ `min_train_size` | — (one config re-run) | — | n=120, k=5, min_train_size=30 → train lengths [20, 40, 60, 80, 100] | silent |
| 2 | WalkForwardCV | folds yielded == `n_splits` | 5,390 | **828** | n=100, k=10, sliding, window_size=50, test_size=10 → 5 folds, trains (0–49), (10–59), (20–69), (30–79), (40–89) | **silent** |
| 3 | WalkForwardCV | `get_n_splits()` == folds yielded | 5,390 | **828** | same: `get_n_splits()`=10, yielded 5 (`get_n_splits(X)`=5, consistent) | **silent** |
| 4 | WalkForwardCV | expanding: train ≥ `window_size` ("minimum initial training size", cv.py:625) | 2,080 | **293** | n=100, k=5, expanding, window_size=80, test_size=10 → train lengths [50, 60, 70, 80, 90] | **silent** |
| 5 | WalkForwardCV | sliding: train == `window_size`, start strictly increases | 2,080 | 0 | — | — |
| 6 | WalkForwardCV | separation == horizon + extra_gap; test size == test_size; no empty, out-of-range, overlapping or misordered fold; test folds disjoint | 5,390 | 0 | — | — |
| 7 | WalkForwardCV | too-small n | — | — | n=2, k=3 → 1 fold (train [0], test [1]); n ≤ 1 → ValueError | silent below k folds |
| 8 | PurgedWalkForward | fold count == n_splits == `get_n_splits()`; fixed train == `train_size` (5,856) with start strictly increasing; test == `test_size` (7,707); separation == purge_gap + extra_gap; train contiguous (embargo removes nothing, as documented); expanding start 0 (3,774); no structural fault | 9,630 | 0 | n=100, k=5, train_size=40, test_size=10, purge_gap=3, extra_gap=2 → trains (5–44), (15–54), … (45–84), tests 50–59 … 90–99 | — |
| 9 | PurgedWalkForward | automatic `test_size` fits when an explicit one would | 1,879 auto configs that raised | 467 | n=100, k=5, train_size=50, purge_gap=5, test_size=None → ValueError "only 45 samples of history"; test_size=9 → 5 folds | raises (loud) |
| 10 | BlockedTimeSeriesCV | fold count == n_splits == `get_n_splits()`; test == test_blocks·block_size; gap == gap_blocks·block_size rows; whole blocks; no structural fault; disjoint tests | 2,278 | 0 | — | — |
| 11 | BlockedTimeSeriesCV | most recent row is used (not a docstring promise) | 2,278 | 886 (up to 19 rows, mean 1.12) | n=119, k=3, block_size=20, gap_blocks=1, test_blocks=1 → tests 40–59, 60–79, 80–99; rows 100–118 never used. sklearn `TimeSeriesSplit(3, test_size=20, gap=20)` tests 59–78, 79–98, 99–118 | silent |
| 12 | PurgedKFold | fold count == n_splits == `get_n_splits()`; every row tested exactly once; KFold test sizes (1,714, shuffle=False); no purge/embargo row left in train; no structural fault | 2,418 | 0 | — | — |
| 13 | PurgedKFold | embargo == ceil(embargo_pct·n) rows (exact decimal) | 2,418 | **146** (all explained by float `ceil`; 0 unexplained) | n=100, k=5, purge_gap=0, embargo_pct=0.07 → `split_detailed().n_embargoed` = [8, 8, 8, 8, 0]; exact ceil(7.0) = 7 | **silent** (one extra row, conservative) |
| 14 | PurgedKFold | [AFML Snippet 7.3 reading, not the docstring] post-test exclusion == purge_gap + embargo | 1,402 eligible | 1,361 (the other 41 pass only by the float coincidence) | n=200, k=5, purge_gap=5, embargo_pct=0.01 → 5 rows excluded after the test block; additive would be 7 | silent; matches the docstring's union |
| 15 | CombinatorialPurgedCV | split count == `get_n_splits()` == C(N,k); every row tested C(N−1,k−1) times; test = union of k `array_split` groups; no purge/embargo row left in train; no structural fault | 3,235 | 0 | — | — |
| 16 | CombinatorialPurgedCV | embargo == ceil(embargo_pct·n) rows (exact decimal) | 3,235 | **151** (all float `ceil`) | n=100, N=2, k=1, purge_gap=0, embargo_pct=0.07 → row 57 also removed (8 rows after test 0–49) | **silent** (conservative) |
| 17 | CombinatorialPurgedCV | [AFML reading] post-test exclusion == purge_gap + embargo | 1,638 eligible | 1,594 (44 pass by float coincidence) | n=100, N=2, k=1, purge_gap=1, embargo_pct=0.01 → 1 row excluded after test end 49; additive 2 | silent; matches docstring |
| 18 | CombinatorialPurgedCV | "paths" count (naming) | — | — | CPCV(6, 2): `get_n_splits()` = 15 = splits yielded; AFML backtest paths φ = C(5,1) = 5 | naming only |

How the float-ceiling defect behaves over all inputs: `math.ceil(e*n)` (cv_financial.py:236)
exceeds the exact ceiling by one row in **141 of 99,000** (embargo_pct, n) pairs (0.14%). The
first cases are (0.07, 100) → 7.000000000000001 → 8, (0.07, 200) → 15, (0.07, 300) → 22.
The grids in rows 13 and 16 over-sample such values on purpose (0.07, 0.14, 0.28, 0.29, 0.57),
so their violation rates are not population rates.

Where the embargo is not additive (rows 14 and 17), it is often swallowed entirely. Of 1,095
`PurgedKFold` configs with purge_gap > 0 and embargo_pct > 0 (shuffle=False), **397** have
ceil(e·n) ≤ purge_gap, so the embargo removes no row beyond the purge band.

### WalkForwardCV

- **Promises** (cv.py:611-634):
  - `n_splits` is the "Number of CV folds".
  - sliding is a "Fixed-size training window that slides forward".
  - `window_size`: "For expanding window, this is the minimum initial training size".
  - `test_size` is the "Number of samples in each test fold".
  - total separation = horizon + extra_gap (:631).
  - The `get_n_splits` docstring (:875-877) concedes the difference: with X it "returns actual number of valid splits", and without X it "returns configured n_splits".
  - Line 621 says expanding "grows from min_train_size", but the class has no such parameter.
- **Mechanism.**
  - The up-front check covers one fold only (cv.py:766-774).
  - The loop `break`s on the first fold that does not fit (:799-805).
  - The expanding branch sets `train_start = 0` and never compares the length with `window_size` (:795-796).
- **Results** (`e15_walkforward.out`):
  - 13,230 configs: 7,840 raise ValueError, 5,390 yield folds, 0 warn.
  - Fold count is short in 828 configs. By mode: expanding with auto window 276/1,230; expanding with `window_size` set 191/2,080; sliding 361/2,080.
  - Expanding minimum violated in 293/2,080.
  - Sliding length and moving start: 0 violations. Separation, test size, structural faults: 0.
  - In 658 of the fold-dropping configs (n_splits ≥ 2), scikit-learn's `TimeSeriesSplit(n_splits, test_size, gap)` raises ValueError instead.
- **G's n=20 example.** At n=20, n_splits=5 the grid (plus test_size 4, 6, 7) gives {raise: 278, 1 fold: 27, 2: 26, 3: 16, 4: 10, 5: 21}. The first configuration yielding 2 is sliding, window_size=10, test_size=5. G's claim is reproducible for some arguments, but G does not state which.
- **sklearn reference** (`e15_sklearn_reference.out`, 4,536 sliding configs):
  - 1,303 give identical folds.
  - 170: WalkForwardCV drops folds, while sklearn yields all n_splits with shorter early windows. `max_train_size` is a maximum in sklearn.
  - 191: sklearn raises, and WalkForwardCV yields fewer folds.
  - 651: WalkForwardCV raises (it needs one full window), and sklearn yields.
  - 2,221: both raise.
  - sklearn itself: 0 fold-count shortfalls, 0 trains longer than `max_train_size`, 821 configs with shorter early windows (its documented "Maximum size"), 0 gap or test-size violations.
  - Example: n=100, k=10, W=50, test_size=10. WalkForwardCV yields 5 folds silently; TimeSeriesSplit raises.

**Verdict:** two violations, both silent.
1. Fewer folds than `n_splits` are yielded, with `get_n_splits()` still returning `n_splits` (828/5,390 configs).
2. The expanding `window_size` minimum is not enforced (293/2,080).

Sliding windows, gaps (horizon + extra_gap) and test sizes are exact. This confirms C's CVG-06
(C's counts, 194 and 61, came from a different grid). It confirms G's C-07.1 in substance. X's
check passed because its 48 configurations all fit.

### PurgedWalkForward

- **Promises** (cv_financial.py:641-658, 677-687): "`split` always yields exactly `n_splits` folds whose geometric train window is exactly `train_size` (when fixed)". Otherwise it raises ValueError. The train window "sits `purge_gap + extra_gap` before the test window", and the embargo removes nothing.
- **Results** (`e15_purged_walkforward.out`): 30,240 configs: 20,610 raise, 9,630 yield, 0 warn. Every property in row 8 has 0 violations.
- **One loud defect.** The automatic `test_size` reserves `train_size` and `extra_gap` but not `purge_gap` (cv_financial.py:806-807, 822). So 467 of the 1,879 auto-sized configs that raised (embargo_pct=0) would fit with some explicit `test_size`. Example: n=100, k=5, train_size=50, purge_gap=5 raises "only 45 samples of history precede the train/test gap"; test_size=9 yields 5 folds.
- **Too-small n.** n = 0, 1, 2 with k=3 raise a ValueError that names the configuration.

**Verdict:** **honours its contract.** Minor: the automatic test size ignores `purge_gap` and
raises on configurations that would fit. That is a usability defect, not a silent one.

### BlockedTimeSeriesCV

- **Promises** (cv.py:1201-1223): "whole blocks stay together in train or test (never split), with a block-level gap". "`split` always yields exactly `n_splits` folds on a valid configuration". There is no sliding option; training starts at row 0.
- **Results** (`e15_blocked.out`): 4,800 configs: 2,522 raise, 2,278 yield, 0 warn. All row-10 properties have 0 violations. n = 0, 1, 2 raise "Not enough blocks (…) Need at least 3 blocks".
- **Outside the stated contract.** `n_blocks = n_samples // block_size` (cv.py:1297) tiles blocks from row 0, so the most recent `n mod block_size` rows are never tested. That happens in 886/2,278 configs, losing up to 19 rows (mean 1.12). scikit-learn's `TimeSeriesSplit` always ends its last test fold at row n−1 (n=119 example in row 11).

**Verdict:** **honours its contract**, and G's SR-24 refutation is right. There is one silent
behaviour the docstring neither promises nor discloses: the newest `n mod block_size` rows are
dropped. This is C's CVG-20.

### PurgedKFold

- **Promises** (cv_financial.py:263-296):
  - purge_gap: "Remove training samples within this distance of test samples".
  - embargo_pct: "Fraction of samples (`ceil`) embargoed immediately after each contiguous test run".
  - "`split` always yields exactly `n_splits` folds with non-empty train and test sets".
- **Results** (`e15_purged_kfold_cpcv.out`):
  - 4,480 configs: 2,062 raise, 2,418 yield, 0 non-deprecation warnings.
  - Fold count, coverage (each row exactly once, including shuffle=True), KFold sizes and absence of purge/embargo leaks: 0 violations.
  - Over-removal versus the docstring's exact bands: 146 configs, all explained by the float ceiling (0 unexplained).
- **Reading of the embargo.** The docstring's two sentences, read literally, give the union of the bands. The code delivers that union (`remove_indices = purge_indices | embargo_indices`, :250). Under AFML Snippet 7.3, where the embargo follows the purged band, 1,361 of 1,402 eligible configs exclude max(purge_gap, embargo) rather than the sum. In 397 of 1,095 configs with both set, the embargo adds nothing. G's "Verified Mathematically Sound" (G04:178) holds only under the union reading. Its own G05:35 says max, not sum. C's CVG-12 says the same. I did not read the book text: the AFML comparison rests on C's transcription (C05:346, 355).

**Verdict:** honours fold count, coverage, test sizes and purge. **One silent violation:** the
embargo is one row larger than `ceil(embargo_pct·n)` when the float product overshoots an
integer: 146 of 2,418 grid configs, 0.14% of (e, n) pairs, e.g. 0.07 × 100 → 8 rows. It errs
toward more exclusion, never toward leakage. The union-versus-sum question is a matter of
specification: the code matches its docstring and differs from AFML.

### CombinatorialPurgedCV

- **Promises** (cv_financial.py:466-504): every sample is tested C(N−1,k−1) times; "`split` always yields exactly `get_n_splits()` paths"; purge and embargo are as in PurgedKFold.
- **Results** (`e15_purged_kfold_cpcv.out`):
  - 5,280 configs: 2,045 raise, 3,235 yield, 0 warn.
  - Split count = `get_n_splits()` = C(N,k), coverage C(N−1,k−1), group structure and absence of leaks: 0 violations.
  - Float-ceiling over-removal: 151 configs (0 unexplained). AFML additive reading: 1,594/1,638 eligible configs differ.
  - Too-small n (n < N) raises "some groups would be empty".
- **Naming.** `get_n_splits` "Return[s] number of combinatorial paths" (:622) and the docstring says "The number of paths is C(n_splits, n_test_splits)" (:497-498). For CPCV(6,2), 15 splits are yielded, but AFML's φ = C(5,1) = 5 backtest paths. This agrees with C's CVG-13 and X07:64.

**Verdict:** honours count and coverage. It has the same silent one-row embargo over-removal as
PurgedKFold (151/3,235), and it miscounts "paths" in its docs (15 splits called paths; φ = 5).

### Tests that pin each violating behaviour

Baseline: the full suite passes (`pytest_runs/baseline.result`: "exit code 0; passed 2742;
failed 0", with 8 skips among the 2,750 collected). The two property files pass for all ten
seeds.

| Violation | Correction | Full suite (unseeded) | Property files, seeds 0–9 | Reading |
|---|---|---|---|---|
| TSCV `expanding=False` grows; `min_train_size` ignored (row 1) | — (filed) | — | — | Pinned by `tests/test_cv_splitters_ported.py:312-335` (`assert slid_lens == [10, 30, 50, 70, 90]  # rolling window grows`) and by the dml_ts parity reference in the same file. Both are listed in #62. |
| WalkForwardCV yields < n_splits folds (rows 2–3) | `wf_fold_count` | 2 failed: `tests/property/test_cv_invariants.py::TestCVCoreInvariants::test_train_precedes_test` (:117), `::TestTestSizeInvariants::test_test_size_respected` (:203) | 1 of 10 seeds fails: seed 5, `::TestSplitInfoInvariants::test_split_indices_monotonic` (:237) | **No test asserts the short fold count.** The property strategy (`test_cv_invariants.py:19-38`) draws `n_splits=5` configs that cannot fit five folds. The tests pass only because `split` drops folds instead of raising, so a fail-loud fix must tighten that strategy. The tests do not detect the violation: `test_test_size_respected` even allows a short last fold (:224-226). The conformance suite checks `get_n_splits(X)` against the folds yielded (`src/temporalcv/conformance.py:117-127`), so it accepts the drop. `tests/test_cv.py:212-216` documents "get_n_splits() with X returns actual splits". |
| WalkForwardCV expanding `window_size` minimum ignored (row 4) | `wf_expanding_min` | 1 failed: `test_cv_invariants.py::TestCVCoreInvariants::test_train_test_never_overlap` (:49) | 1 of 10 seeds (seed 0) fails 6 tests in `test_cv_invariants.py`: `test_gap_always_respected`, `test_indices_within_bounds`, `test_train_precedes_test`, `test_train_test_never_overlap`, `test_test_size_respected`, `test_expanding_window_grows` | Again a dependency, not an assertion: the same strategy draws expanding configs whose early folds are shorter than `window_size`. The one test aimed at the promise, `tests/test_cv.py:362-374` `test_expanding_with_min_size`, asserts `train_sizes[0] >= 30` on n=200 with test_size=1, where the first fold trains on 197 rows. It cannot fail. |
| Blocked: newest `n mod block_size` rows unused (row 11) | `blocked_end_anchor` | 0 failed | 0 failed in all 10 seeds | **Nothing pins it, and nothing detects it.** Every explicit Blocked test uses an n divisible by its block size: `tests/test_cv_splitters_ported.py:133,139` (n=300, block sizes 10/20/25), :349 (n=100, 10), :356 (n=300, 10). The parity reference reproduces `n // block_size` (:87). |
| Embargo float ceiling, +1 row (rows 13, 16) | `embargo_exact_ceil` | 2 failed: `tests/property/test_financial_cv_invariants.py::TestEmbargoInvariants::test_cpcv_embargo_after_each_run` (:406), `::test_purged_kfold_embargo_after_each_run` (:437) | both fail in **10 of 10** seeds | **Pinned.** The oracle in these tests recomputes the library's own float expression, `n_embargo = ceil(embargo_pct * n_samples)` (`test_financial_cv_invariants.py:382`). So it requires the extra row, and the exact ceiling looks like a leak to it. `tests/test_cv_financial.py:197` uses the same float expression. |
| Embargo is max(purge, embargo), not the sum (rows 14, 17; AFML reading) | `embargo_additive` | 4 failed: `tests/test_purged_base_class_parity.py::test_split_indices_bit_identical_across_realign` (:112) for `PurgedKFold(n_splits=4, purge_gap=5, embargo_pct=0.02)` at n=120 and 257 (:42-43), and for `CombinatorialPurgedCV(n_splits=6, n_test_splits=2, purge_gap=3)` (default embargo 0.01) at n=120 and 257 (:51-60) | 0 failed in all 10 seeds (the embargo property checks only for leaks, and a sum removes more) | **Pinned by four golden SHA-256 digests.** The file's docstring calls the PKF config "purge-masked" (:16-19), that is, the union semantics. A change to additive semantics must regenerate these digests, as the 2.2.0 embargo change did. |
| CPCV "paths" naming (row 18) | — | — | — | `tests/test_cv_financial.py:355` (`test_correct_number_of_paths`) and :630 (`assert cv.get_n_splits() == comb(5, 1)  # 5 paths`) use the word for C(N,k). They pin the number, which is correct as a split count, not as a path count. |

Not pinned by any test: PurgedWalkForward's auto-`test_size` raise (row 9), which was not
corrected in this sweep.

## Verdict (per splitter)

- **TimeSeriesCrossValidator:** violates both sliding and `min_train_size`, silently. Already filed as #62.
- **WalkForwardCV:** violates its contract, silently:
  - (1) yields fewer than `n_splits` folds while `get_n_splits()` still says `n_splits` (828/5,390);
  - (2) the expanding `window_size` minimum is not enforced (293/2,080).
  - Sliding, gap and test size are exact.
- **PurgedWalkForward:** honours its contract. Minor, and loud: the automatic test_size ignores `purge_gap`.
- **BlockedTimeSeriesCV:** honours its contract. Undisclosed, and silent: the newest `n mod block_size` rows are unused (886/2,278).
- **PurgedKFold:** honours its contract, except that the embargo is one row too large when `embargo_pct·n` overshoots in floating point (silent, conservative; 0.14% of (e, n) pairs). Union-versus-additive embargo: matches its docstring, differs from AFML.
- **CombinatorialPurgedCV:** as PurgedKFold, plus the "paths" miscount in its docs.

## Still open

- Whether the union embargo is intended is a decision for the maintainer. The AFML comparison rests on a transcription of Snippet 7.3 (C05:346); I did not read the book.
- G02:116 gives no arguments for its n=20 example, so I could only show that some arguments reproduce it.
- `CrossFitCV` (CVG-04) and `NestedWalkForwardCV` were outside this item's list and were not re-measured.
- The pin lists hold for the corrections I patched in. A different fix would break different tests: a warning instead of a ValueError, for example, would leave the WalkForwardCV property tests passing. The WalkForwardCV property-test failures depend on the examples drawn: 1 seed in 10 for each correction, plus the unseeded run.
