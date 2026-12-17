"""E15 / PurgedWalkForward: does every fold honour the requested sizes?

Question. `PurgedWalkForward(n_splits, train_size, test_size, purge_gap, embargo_pct, extra_gap)`
(src/temporalcv/cv_financial.py:633) promises, in its docstring (cv_financial.py:641-687):
  - "split always yields exactly n_splits folds whose geometric train window is exactly
    train_size (when fixed)"; otherwise ValueError at split time;
  - train_size=None means an expanding window; test_size "Fixed test window size";
  - "the train window already sits purge_gap + extra_gap before the test window", and the
    one-sided embargo removes nothing in this geometry.
Data. No randomness: split() depends only on n. The grid covers n, n_splits, train_size,
test_size, purge_gap, embargo_pct and extra_gap.
Verdict depends on: for each property, the count of configurations in which a yielded fold differs
from the request without an exception or a warning. A ValueError is the documented outcome for
configurations that do not fit, so it is counted separately; we also ask whether the automatic
test_size raises on a configuration that an explicit test_size would fit.
"""

from __future__ import annotations

import itertools
import warnings
from collections import Counter

import numpy as np
import temporalcv
from temporalcv import PurgedWalkForward

NS = (2, 3, 5, 8, 10, 13, 20, 30, 50, 60, 100, 120, 200, 500)
KS = (1, 2, 3, 5, 10)
TRAIN = (None, 10, 50, 80)
TEST = (None, 1, 5, 20)
PURGE = (0, 3, 10)
EMBARGO = (0.0, 0.01, 0.05)
EXTRA = (0, 2, 10)


def run(n: int, kw: dict) -> tuple[str, object, list[str]]:
    """Return ("raise", message, []) or ("ok", folds, warning messages)."""
    cv = PurgedWalkForward(**kw)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            folds = list(cv.split(np.zeros((n, 1))))
        except ValueError as err:
            return "raise", str(err), []
    return "ok", folds, [str(w.message) for w in caught]


def explicit_fit_exists(n: int, kw: dict) -> int | None:
    """Smallest explicit test_size >= 1 that yields n_splits folds, or None."""
    for t in range(1, n + 1):
        status, out, _ = run(n, {**kw, "test_size": t})
        if status == "ok":
            return t
    return None


def main() -> None:
    """Run the grid and print counts per property with one example each."""
    print("temporalcv", temporalcv.__version__)
    tried: Counter = Counter()
    viol: Counter = Counter()
    example: dict[str, str] = {}
    warned = raised = total = 0
    auto_raise = auto_raise_fittable = 0
    auto_example = ""
    for n, k, trs, ts, pg, ep, eg in itertools.product(NS, KS, TRAIN, TEST, PURGE, EMBARGO, EXTRA):
        total += 1
        kw = dict(
            n_splits=k, train_size=trs, test_size=ts, purge_gap=pg, embargo_pct=ep, extra_gap=eg
        )
        status, out, warns = run(n, kw)
        tag = f"n={n} {kw}"
        if status == "raise":
            raised += 1
            if ts is None and ep == 0.0:
                auto_raise += 1
                t = explicit_fit_exists(n, kw)
                if t is not None:
                    auto_raise_fittable += 1
                    auto_example = f"{tag}: auto raises; test_size={t} fits"  # keep the largest n
            continue
        folds = out
        warned += bool(warns)

        def bad(prop: str, cond: bool, detail: str, tag: str = tag) -> None:
            tried[prop] += 1
            if cond:
                viol[prop] += 1
                example.setdefault(prop, f"{tag}: {detail}")

        lens = [len(tr) for tr, _ in folds]
        starts = [int(tr[0]) for tr, _ in folds]
        tlens = [len(te) for _, te in folds]
        bad("fold count == n_splits", len(folds) != k, f"yielded {len(folds)}")
        bad(
            "get_n_splits() == folds yielded",
            PurgedWalkForward(**kw).get_n_splits() != len(folds),
            "",
        )
        if ts is not None:
            bad("test size == test_size", any(L != ts for L in tlens), f"test lengths {tlens}")
        else:
            bad("auto test size equal across folds", len(set(tlens)) != 1, f"test lengths {tlens}")
        seps = [int(te[0] - tr[-1] - 1) if len(tr) and len(te) else -1 for tr, te in folds]
        bad("separation == purge_gap + extra_gap", any(s != pg + eg for s in seps), f"seps {seps}")
        contiguous = all(
            len(tr) and np.array_equal(tr, np.arange(tr[0], tr[-1] + 1)) for tr, _ in folds
        )
        bad("train is one contiguous run (embargo/purge remove nothing)", not contiguous, "")
        faults = []
        for tr, te in folds:
            if len(tr) == 0 or len(te) == 0:
                faults.append("empty")
            elif min(tr.min(), te.min()) < 0 or max(tr.max(), te.max()) >= n:
                faults.append("out_of_range")
            elif np.intersect1d(tr, te).size or tr.max() >= te.min():
                faults.append("overlap/order")
        bad("no empty/out-of-range/overlap/order fault", bool(faults), str(faults))
        rows = np.concatenate([te for _, te in folds])
        bad("test folds disjoint", len(set(rows.tolist())) != len(rows), "")
        if trs is not None:
            bad("fixed: train length == train_size", any(L != trs for L in lens), f"lengths {lens}")
            bad(
                "fixed: start strictly increases",
                any(b <= a for a, b in zip(starts, starts[1:], strict=False)),
                f"starts {starts}",
            )
        else:
            bad("expanding: start == 0 in every fold", any(s != 0 for s in starts), f"{starts}")
    print(f"configurations: {total}; raised ValueError: {raised}; yielded folds: {total - raised}")
    print(f"configurations that emitted any warning during split(): {warned}")
    for prop in tried:
        print(f"[{prop}] tested={tried[prop]} violations={viol[prop]}")
        if prop in example:
            print("    example:", example[prop])
    print(
        f"test_size=None configs (embargo_pct=0) that raised: {auto_raise}; of these, an explicit"
        f" test_size >= 1 would have fitted: {auto_raise_fittable}"
    )
    if auto_example:
        print("    example:", auto_example)
    show_examples()


def show_examples() -> None:
    """Print folds and errors for the configurations quoted in RESULTS.md."""
    X = np.zeros((100, 1))
    cv = PurgedWalkForward(n_splits=5, train_size=40, test_size=10, purge_gap=3, extra_gap=2)
    rows = [(int(tr[0]), int(tr[-1]), len(tr), int(te[0]), int(te[-1])) for tr, te in cv.split(X)]
    print("n=100 PurgedWalkForward(5, train_size=40, test_size=10, purge_gap=3, extra_gap=2):")
    print("    (train_start, train_end, train_len, test_start, test_end):", rows)
    for kw in (
        dict(n_splits=10, train_size=50, test_size=10),
        dict(n_splits=5, train_size=50, purge_gap=5, embargo_pct=0.0),
        dict(n_splits=5, train_size=50, test_size=9, purge_gap=5, embargo_pct=0.0),
    ):
        try:
            got = list(PurgedWalkForward(**kw).split(X))
            print(f"n=100 {kw}: yielded {len(got)}")
        except ValueError as err:
            print(f"n=100 {kw}: ValueError: {err}")
    for n in (0, 1, 2):
        try:
            got = list(PurgedWalkForward(n_splits=3).split(np.zeros((n, 1))))
            print(f"n={n} PurgedWalkForward(n_splits=3): yielded {len(got)}")
        except ValueError as err:
            print(f"n={n} PurgedWalkForward(n_splits=3): ValueError: {err}")


if __name__ == "__main__":
    main()
