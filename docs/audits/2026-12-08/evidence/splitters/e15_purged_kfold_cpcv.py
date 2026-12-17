"""E15 / PurgedKFold and CombinatorialPurgedCV: do the folds honour purge, embargo and coverage?

Question. Both classes share `_apply_purge_and_embargo` (src/temporalcv/cv_financial.py:182).
Their docstrings promise:
  - purge_gap: "Remove training samples within this distance of test samples" (:271-272, :479-480);
  - embargo_pct: "Fraction of samples (ceil) embargoed immediately after each contiguous test run"
    (:273-275, :481-483);
  - PurgedKFold: "split always yields exactly n_splits folds with non-empty train and test sets",
    else ValueError (:292-296); folds are K-fold blocks, so each row is tested once;
  - CPCV: "Every sample is tested the same number of times ... C(n_splits-1, n_test_splits-1)"
    (:469-471); "split always yields exactly get_n_splits() paths" (:500-504).
Reference. For each fold we rebuild the training set the docstring describes: all non-test rows,
minus rows within purge_gap of a test row, minus the ceil(embargo_pct * n) rows after each
contiguous test run. The ceiling is taken in exact decimal arithmetic (fractions.Fraction of the
literal), so 0.07 * 100 is 7. We also report the reading of AFML Snippet 7.3 (embargo added
after the purged band), which the docstring does not promise.
Data. No randomness except the deprecated shuffle=True path, which the library seeds itself.
Verdict depends on: rows kept that the docstring removes (leaks), rows removed that it keeps
(over-removal), coverage counts and fold counts, each without an exception or a warning.
"""

from __future__ import annotations

import itertools
import math
import warnings
from collections import Counter
from fractions import Fraction

import numpy as np
import temporalcv
from temporalcv import CombinatorialPurgedCV, PurgedKFold

NS = (2, 3, 5, 8, 10, 13, 20, 30, 50, 60, 100, 120, 200, 500, 1000)
PURGE = (0, 1, 3, 10)
EMBARGO = (0.0, 0.01, 0.02, 0.05, 0.07, 0.1, 0.14, 0.28, 0.29, 0.57)


def exact_embargo(e: float, n: int) -> int:
    """ceil(e * n) with e read as the decimal literal the user typed."""
    return math.ceil(Fraction(str(e)) * n)


def run_ends(test: np.ndarray) -> list[int]:
    """Last index of each maximal contiguous run of test rows."""
    s = np.unique(test)
    return [int(x) for x in s[np.append(np.diff(s) != 1, True)]]


def bands(n: int, test: np.ndarray, purge: int, n_emb: int) -> tuple[set, set]:
    """Rows the docstring removes from training: (purge band, embargo band), test rows excluded."""
    tset = set(test.tolist())
    purge_band = {j for t in tset for j in range(t - purge, t + purge + 1) if 0 <= j < n}
    emb_band = {j for end in run_ends(test) for j in range(end + 1, min(end + 1 + n_emb, n))}
    return purge_band - tset, emb_band - tset


def post_test_exclusion(n: int, train: set, test: set, end: int) -> int:
    """Rows after a test run end that are in neither train nor test (stops at either)."""
    j, count = end + 1, 0
    while j < n and j not in train and j not in test:
        count, j = count + 1, j + 1
    return count


def check_fold(
    n: int, train: np.ndarray, test: np.ndarray, purge: int, e: float, bad: "Recorder", tag: str
) -> None:
    """Compare one delivered fold with the docstring's fold; record violations via `bad`."""
    n_exact = exact_embargo(e, n)
    pband, eband = bands(n, test, purge, n_exact)
    tr, te = set(train.tolist()), set(test.tolist())
    expected = set(range(n)) - te - pband - eband
    leak = sorted(tr & (pband | eband))
    over = sorted(expected - tr)
    bad("no leak: purge and embargo bands absent from train", bool(leak), f"{tag}: kept {leak[:5]}")
    bad(
        "no over-removal beyond the docstring's bands",
        bool(over),
        f"{tag}: also removed {over[:8]}",
    )
    bad(
        "over-removal not explained by the float ceiling",
        bool(over) and math.ceil(e * n) == n_exact,
        f"{tag}: also removed {over[:8]}",
    )
    bad(
        "train and test disjoint, non-empty, in range",
        bool(tr & te) or not tr or not te or min(tr | te) < 0 or max(tr | te) >= n,
        tag,
    )
    if purge > 0 and n_exact > 0:
        # AFML Snippet 7.3 reading: embargo rows come after the purged band, so they add up.
        # Only runs with room for the full band after them can show the difference: not at the
        # series end, and no later test row whose own purge band would reach into the window
        # (no test row in (end, end + 2*purge + n_exact + 1]). Other runs are not counted.
        eligible = [
            (end, post_test_exclusion(n, tr, te, end), purge + n_exact)
            for end in run_ends(test)
            if end + purge + n_exact < n
            and not (te & set(range(end + 1, end + 2 * purge + n_exact + 2)))
        ]
        short = [s for s in eligible if s[1] < s[2]]
        if eligible:
            bad(
                "[AFML reading] post-test exclusion == purge_gap + embargo",
                bool(short),
                f"{tag}: (run end, excluded, purge+embargo) {short[:2]}",
            )
        if eligible and not short:
            # Diagnostic: a fold that meets the additive reading should do so only by accident,
            # when purge_gap=1 and the float ceiling adds one row (max(1, m+1) == 1 + m).
            accident = purge == 1 and math.ceil(e * n) == n_exact + 1
            bad(
                "[AFML reading] passing folds not explained by purge_gap=1 + float ceiling",
                not accident,
                f"{tag}",
            )


def collect(cv, X: np.ndarray) -> tuple[str, object, int]:
    """Return ("raise", message, 0) or ("ok", folds, number of warnings)."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            folds = list(cv.split(X))
        except ValueError as err:
            return "raise", str(err), 0
    return "ok", folds, sum(not issubclass(w.category, DeprecationWarning) for w in caught)


class Recorder:
    """Count each property once per configuration and keep one example violation.

    The example kept is the first violation with n >= 100, or the first one if none has.
    """

    def __init__(self) -> None:
        self.tried: Counter = Counter()
        self.viol: Counter = Counter()
        self.example: dict[str, str] = {}
        self._seen: dict[str, None] = {}  # insertion-ordered, so output order is stable
        self._hits: dict[str, str] = {}
        self._n = 0

    def start(self, n: int) -> None:
        """Begin a configuration on n rows."""
        self._seen, self._hits, self._n = {}, {}, n

    def __call__(self, prop: str, cond: bool, detail: str) -> None:
        """Record one check of `prop`; `cond` True means violated."""
        self._seen[prop] = None
        if cond and prop not in self._hits:
            self._hits[prop] = detail

    def finish(self) -> None:
        """Close the configuration: each property counts once."""
        for prop in self._seen:
            self.tried[prop] += 1
            if prop in self._hits:
                self.viol[prop] += 1
                old = self.example.get(prop)
                if old is None or (self._n >= 100 and not old.startswith("n>=100")):
                    self.example[prop] = ("n>=100 " if self._n >= 100 else "") + self._hits[prop]


def report(name: str, total: int, raised: int, warned: int, rec: Recorder) -> None:
    """Print the per-property counts (configurations, not folds) for one splitter."""
    print(
        f"== {name}: configurations {total}; raised ValueError {raised}; yielded {total - raised}"
    )
    print(f"   configurations that emitted a non-deprecation warning during split(): {warned}")
    for prop in rec.tried:
        print(f"[{prop}] configs tested={rec.tried[prop]} violating={rec.viol[prop]}")
        if prop in rec.example:
            print("    example:", rec.example[prop].removeprefix("n>=100 "))


def grid_purged_kfold() -> None:
    """PurgedKFold over n x n_splits x purge_gap x embargo_pct x shuffle."""
    bad = Recorder()
    total = raised = warned = 0
    masked = masked_tried = 0
    for n, k, p, e, sh in itertools.product(NS, (2, 3, 5, 10), PURGE, EMBARGO, (False, True)):
        if sh and n > 200:
            continue
        total += 1
        with warnings.catch_warnings():
            # shuffle=True is deprecated (cv_financial.py:317); the warning is expected here.
            warnings.simplefilter("ignore", DeprecationWarning)
            cv = PurgedKFold(k, purge_gap=p, embargo_pct=e, shuffle=sh)
        status, out, w = collect(cv, np.zeros(n))
        if status == "raise":
            raised += 1
            continue
        warned += bool(w)
        bad.start(n)
        tag = f"n={n} PurgedKFold(n_splits={k}, purge_gap={p}, embargo_pct={e}, shuffle={sh})"
        bad("fold count == n_splits == get_n_splits()", len(out) != k, tag)
        counts = np.bincount(np.concatenate([te for _, te in out]), minlength=n)
        bad("coverage: every row tested exactly once", not np.all(counts == 1), tag)
        if not sh:
            sizes = [len(te) for _, te in out]
            bad(
                "test sizes are KFold sizes (n//k, +1 for the first n%k)",
                sizes != [n // k + (i < n % k) for i in range(k)],
                f"{tag}: {sizes}",
            )
        for tr, te in out:
            check_fold(n, tr, te, p, e, bad, tag)
        bad.finish()
        n_exact = exact_embargo(e, n)
        if e > 0 and p > 0 and not sh:
            masked_tried += 1
            masked += n_exact <= p
    report("PurgedKFold", total, raised, warned, bad)
    print(
        f"   configs with purge_gap>0 and embargo_pct>0 (shuffle=False): {masked_tried}; "
        f"embargo removes no row beyond the purge band (ceil(e*n) <= purge_gap): {masked}"
    )
    psplits = list(PurgedKFold(5, purge_gap=0, embargo_pct=0.07).split_detailed(np.zeros(100)))
    print(
        "   n=100 PurgedKFold(5, purge_gap=0, embargo_pct=0.07):"
        " rows removed after each test block",
        [s.n_embargoed for s in psplits],
        "(exact ceil(0.07*100) = 7)",
    )
    folds = list(PurgedKFold(5, purge_gap=5, embargo_pct=0.01).split(np.zeros(200)))
    tr, te = folds[1]
    print(
        "   n=200 PurgedKFold(5, purge_gap=5, embargo_pct=0.01) fold 1: test",
        (int(te[0]), int(te[-1])),
        "train rows nearest the test block:",
        int(tr[tr < te[0]].max()),
        int(tr[tr > te[-1]].min()),
        f"-> excluded after = {int(tr[tr > te[-1]].min() - te[-1] - 1)}, ceil(0.01*200) = 2",
    )


def grid_cpcv() -> None:
    """CombinatorialPurgedCV over n x n_splits x n_test_splits x purge_gap x embargo_pct."""
    bad = Recorder()
    total = raised = warned = 0
    for n, N, p, e in itertools.product(NS, (2, 3, 4, 5, 6, 8), PURGE, (0.0, 0.01, 0.05, 0.07)):
        for kt in range(1, N):
            total += 1
            status, out, w = collect(CombinatorialPurgedCV(N, kt, p, e), np.zeros(n))
            if status == "raise":
                raised += 1
                continue
            warned += bool(w)
            bad.start(n)
            tag = f"n={n} CPCV(n_splits={N}, n_test_splits={kt}, purge_gap={p}, embargo_pct={e})"
            nominal = CombinatorialPurgedCV(N, kt, p, e).get_n_splits()
            bad(
                "split count == get_n_splits() == C(N,k)",
                len(out) != nominal or nominal != math.comb(N, kt),
                tag,
            )
            counts = np.bincount(np.concatenate([te for _, te in out]), minlength=n)
            want = math.comb(N - 1, kt - 1)
            bad(
                "coverage: every row tested C(N-1,k-1) times",
                not np.all(counts == want),
                f"{tag}: counts {sorted(set(counts.tolist()))} vs {want}",
            )
            groups = np.array_split(np.arange(n), N)
            sizes = sorted({len(te) for _, te in out})
            bad(
                "test set is a union of k groups of size n//N or n//N+1",
                not all(
                    any(
                        np.array_equal(te, np.concatenate([groups[g] for g in c]))
                        for c in itertools.combinations(range(N), kt)
                    )
                    for _, te in out
                ),
                f"{tag}: sizes {sizes}",
            )
            for tr, te in out:
                check_fold(n, tr, te, p, e, bad, tag)
            bad.finish()
    report("CombinatorialPurgedCV", total, raised, warned, bad)
    cv = CombinatorialPurgedCV(6, 2, 0, 0.0)
    print(
        f"   CPCV(6, 2): get_n_splits()={cv.get_n_splits()}, splits yielded="
        f"{len(list(cv.split(np.zeros(60))))}, AFML backtest paths phi=C(5,1)={math.comb(5, 1)}"
    )


def float_ceiling_table() -> None:
    """How often math.ceil(e * n) (cv_financial.py:236) exceeds the exact ceiling."""
    hits, total, first = 0, 0, []
    for pct in range(1, 100):
        e = pct / 100
        for n in range(1, 1001):
            total += 1
            if math.ceil(e * n) != exact_embargo(e, n):
                hits += 1
                if len(first) < 6:
                    first.append((e, n, e * n, math.ceil(e * n)))
    print(
        f"== float ceiling: embargo_pct in 0.01..0.99, n in 1..1000: {total} pairs; "
        f"math.ceil(e*n) exceeds exact ceil by one row in {hits} ({hits / total:.2%})"
    )
    print("   first cases (e, n, e*n as float, rows embargoed):", first)


def small_n() -> None:
    """What a too-small n produces."""
    for n in (0, 1, 2, 4, 5):
        for cv in (
            PurgedKFold(5, purge_gap=0, embargo_pct=0.0),
            CombinatorialPurgedCV(5, 2, 0, 0.0),
        ):
            status, out, _ = collect(cv, np.zeros(n))
            name = type(cv).__name__
            if status == "raise":
                print(f"n={n} {name}(5,...): ValueError: {out}")
            else:
                shortest = min(len(t) for t, _ in out)
                print(f"n={n} {name}(5,...): yielded {len(out)}, min train {shortest}")


def main() -> None:
    """Run both grids, the float-ceiling table and the small-n probes."""
    print("temporalcv", temporalcv.__version__)
    grid_purged_kfold()
    grid_cpcv()
    float_ceiling_table()
    small_n()


if __name__ == "__main__":
    main()
