"""E15 / WalkForwardCV: does every fold honour the requested sizes?

Question. `WalkForwardCV(n_splits, horizon, window_type, window_size, extra_gap, test_size)`
(src/temporalcv/cv.py:603) promises, in its docstring (cv.py:611-634):
  - n_splits "Number of CV folds";
  - window_type="sliding": "Fixed-size training window that slides forward";
  - window_size: "Training window size. ... For expanding window, this is the minimum initial
    training size";
  - total separation = horizon + extra_gap (cv.py:631);
  - test_size "Number of samples in each test fold".
Data. No randomness: split() depends only on n. The grid below covers n, n_splits, horizon,
extra_gap, test_size, window_type and window_size.
Verdict depends on: for each property, the count of configurations in which a yielded fold differs
from the request without an exception or a warning.
"""

from __future__ import annotations

import itertools
import warnings
from collections import Counter

import numpy as np
import sklearn
import temporalcv
from sklearn.model_selection import TimeSeriesSplit
from temporalcv import WalkForwardCV

NS = (2, 3, 5, 8, 10, 13, 20, 30, 50, 60, 100, 120, 200, 500)
KS = (1, 2, 3, 5, 10)
HORIZONS = (None, 1, 3)
EXTRA = (0, 2, 10)
TEST_SIZES = (1, 5, 20)
WINDOWS = (("expanding", None), ("expanding", 10), ("expanding", 50), ("expanding", 80))
WINDOWS += (("sliding", 10), ("sliding", 50), ("sliding", 80))


def run(n: int, kw: dict) -> tuple[str, list, list[str]]:
    """Return ("raise", message, []) or ("ok", folds, warning messages)."""
    cv = WalkForwardCV(**kw)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            folds = list(cv.split(np.zeros((n, 1))))
        except ValueError as err:
            return "raise", str(err), []
    return "ok", folds, [str(w.message) for w in caught]


def basic_faults(folds: list, n: int) -> list[str]:
    """Return structural faults: empty fold, out-of-range index, overlap, order."""
    faults = []
    for tr, te in folds:
        if len(tr) == 0 or len(te) == 0:
            faults.append("empty")
            continue
        if min(tr.min(), te.min()) < 0 or max(tr.max(), te.max()) >= n:
            faults.append("out_of_range")
        if np.intersect1d(tr, te).size:
            faults.append("overlap")
        if tr.max() >= te.min():
            faults.append("order")
    return faults


def main() -> None:
    """Run the grid and print counts per property with one example each."""
    print("temporalcv", temporalcv.__version__, "| scikit-learn", sklearn.__version__)
    tried = Counter()
    viol = Counter()
    drop_tried: Counter = Counter()
    drop_viol: Counter = Counter()
    example: dict[str, str] = {}
    warned = 0
    raised = 0
    sk_raise_wf_silent = 0
    for n, k, h, eg, ts, (wt, ws) in itertools.product(
        NS, KS, HORIZONS, EXTRA, TEST_SIZES, WINDOWS
    ):
        kw = dict(n_splits=k, horizon=h, window_type=wt, window_size=ws, extra_gap=eg, test_size=ts)
        status, out, warns = run(n, kw)
        tag = f"n={n} {kw}"
        if status == "raise":
            raised += 1
            continue
        folds = out
        warned += bool(warns)
        gap = (h or 0) + eg

        def bad(prop: str, cond: bool, detail: str, tag: str = tag) -> None:
            tried[prop] += 1
            if cond:
                viol[prop] += 1
                example.setdefault(prop, f"{tag}: {detail}")

        lens = [len(tr) for tr, _ in folds]
        starts = [int(tr[0]) for tr, _ in folds]
        bad("fold count == n_splits", len(folds) != k, f"yielded {len(folds)} folds")
        mode = f"{wt}, window_size={'auto' if ws is None else 'set'}"
        drop_tried[mode] += 1
        drop_viol[mode] += len(folds) != k
        bad(
            "get_n_splits() == folds yielded",
            cv_n(kw) != len(folds),
            f"get_n_splits()={cv_n(kw)}, yielded {len(folds)}",
        )
        bad(
            "get_n_splits(X) == folds yielded",
            WalkForwardCV(**kw).get_n_splits(np.zeros((n, 1))) != len(folds),
            "mismatch",
        )
        bad("test size == test_size", any(len(te) != ts for _, te in folds), "test lengths differ")
        seps = [int(te[0] - tr[-1] - 1) for tr, te in folds]
        bad("separation == horizon + extra_gap", any(s != gap for s in seps), f"separations {seps}")
        faults = basic_faults(folds, n)
        bad("no empty/out-of-range/overlap/order fault", bool(faults), str(faults))
        test_rows = np.concatenate([te for _, te in folds])
        bad(
            "test folds disjoint",
            len(set(test_rows.tolist())) != len(test_rows),
            "duplicate test rows",
        )
        if wt == "sliding":
            bad(
                "sliding: train length == window_size",
                any(L != ws for L in lens),
                f"lengths {lens}",
            )
            bad(
                "sliding: start strictly increases",
                any(b <= a for a, b in zip(starts, starts[1:], strict=False)),
                f"starts {starts}",
            )
        if wt == "expanding" and ws is not None:
            bad(
                "expanding: train length >= window_size (stated minimum)",
                min(lens) < ws,
                f"train lengths {lens}",
            )
        # sklearn reference for the same request: does it raise where WalkForwardCV drops folds?
        if len(folds) < k and k >= 2:
            try:
                list(TimeSeriesSplit(k, test_size=ts, gap=gap).split(np.zeros((n, 1))))
            except ValueError:
                sk_raise_wf_silent += 1
    total = sum(1 for _ in itertools.product(NS, KS, HORIZONS, EXTRA, TEST_SIZES, WINDOWS))
    print(f"configurations: {total}; raised ValueError: {raised}; yielded folds: {total - raised}")
    print(f"configurations that emitted any warning during split(): {warned}")
    for prop in tried:
        print(f"[{prop}] tested={tried[prop]} violations={viol[prop]}")
        if prop in example:
            print("    example:", example[prop])
    for mode in drop_tried:
        print(f"    fold count by mode [{mode}]: tested={drop_tried[mode]} short={drop_viol[mode]}")
    print(
        "fold-dropping configs (n_splits>=2) where sklearn"
        " TimeSeriesSplit(n_splits, test_size, gap)"
        f" raises ValueError instead: {sk_raise_wf_silent}"
    )
    show_examples()


def cv_n(kw: dict) -> int:
    """get_n_splits() without X."""
    return WalkForwardCV(**kw).get_n_splits()


def show_examples() -> None:
    """Print the folds of the configurations quoted in RESULTS.md."""
    X = np.zeros((100, 1))
    cases = [
        dict(n_splits=10, window_type="sliding", window_size=50, test_size=10),
        dict(n_splits=5, window_type="expanding", window_size=80, test_size=10),
        dict(n_splits=5, test_size=1),
    ]
    for kw in cases:
        cv = WalkForwardCV(**kw)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            folds = list(cv.split(X))
        rows = [(int(tr[0]), int(tr[-1]), len(tr), int(te[0]), int(te[-1])) for tr, te in folds]
        print(f"n=100 {kw}: yielded {len(folds)}, get_n_splits()={cv.get_n_splits()},", end=" ")
        print(f"get_n_splits(X)={cv.get_n_splits(X)}, warnings={len(caught)}")
        print("    (train_start, train_end, train_len, test_start, test_end):", rows)
    kw = dict(n_splits=5, test_size=4)
    cv = WalkForwardCV(**kw)
    folds = list(cv.split(np.zeros((20, 1))))
    print(f"n=20 {kw}: yielded {len(folds)}; get_n_splits()={cv.get_n_splits()}")
    print("    train lengths", [len(tr) for tr, _ in folds])
    # G02:116 reports "n_splits=5 on n=20 yields 2 folds" without the other arguments.
    yields: Counter = Counter()
    first_two = ""
    for h, eg, ts, (wt, ws) in itertools.product(HORIZONS, EXTRA, TEST_SIZES + (4, 6, 7), WINDOWS):
        kw = dict(n_splits=5, horizon=h, window_type=wt, window_size=ws, extra_gap=eg, test_size=ts)
        status, out, _ = run(20, kw)
        got = "raise" if status == "raise" else len(out)
        yields[got] += 1
        if got == 2 and not first_two:
            first_two = str(kw)
    print(
        "n=20, n_splits=5, folds yielded over the other arguments:",
        dict(sorted(yields.items(), key=str)),
    )
    print("    first configuration yielding 2:", first_two)
    for n in (0, 1, 2, 3):
        try:
            got = list(WalkForwardCV(n_splits=3, test_size=1).split(np.zeros((n, 1))))
            print(f"n={n} WalkForwardCV(n_splits=3): yielded {len(got)} folds", got)
        except ValueError as err:
            print(f"n={n} WalkForwardCV(n_splits=3): ValueError: {err}")


if __name__ == "__main__":
    main()
