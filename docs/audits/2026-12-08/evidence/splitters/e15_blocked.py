"""E15 / BlockedTimeSeriesCV: does every fold honour the requested sizes?

Question. `BlockedTimeSeriesCV(n_splits, block_size, gap_blocks, test_blocks)`
(src/temporalcv/cv.py:1200) promises, in its docstring (cv.py:1201-1223):
  - "whole blocks stay together in train or test (never split), with a block-level gap";
  - "split always yields exactly n_splits folds on a valid configuration", else ValueError;
  - block_size "Size of each block"; gap_blocks "Number of blocks between train and test";
    test_blocks "Number of blocks per test set".
It offers no sliding window: training always starts at row 0.
Data. No randomness. The grid covers n, n_splits, block_size, gap_blocks and test_blocks.
Verdict depends on: the count of configurations in which a yielded fold differs from the request
without an exception or a warning, and on which rows are never used.
"""

from __future__ import annotations

import itertools
import warnings
from collections import Counter

import numpy as np
import temporalcv
from sklearn.model_selection import TimeSeriesSplit
from temporalcv import BlockedTimeSeriesCV

NS = (1, 2, 3, 5, 8, 10, 13, 20, 30, 50, 60, 100, 119, 120, 200, 500)
KS = (1, 2, 3, 5, 10)
BLOCK = (None, 1, 3, 7, 20)
GAP = (0, 1, 2)
TESTB = (None, 1, 2, 3)


def run(n: int, kw: dict) -> tuple[str, object, list[str]]:
    """Return ("raise", message, []) or ("ok", folds, warning messages)."""
    cv = BlockedTimeSeriesCV(**kw)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            folds = list(cv.split(np.zeros((n, 1))))
        except ValueError as err:
            return "raise", str(err), []
    return "ok", folds, [str(w.message) for w in caught]


def effective(n: int, kw: dict) -> tuple[int, int, int]:
    """Block size, block count and test blocks as the docstring defines the defaults."""
    k, g = kw["n_splits"], kw["gap_blocks"]
    bs = kw["block_size"] if kw["block_size"] is not None else max(1, n // (2 * k + g + 1))
    nb = n // bs
    tb = kw["test_blocks"] if kw["test_blocks"] is not None else max(1, nb // (k + 1))
    return bs, nb, tb


def main() -> None:
    """Run the grid and print counts per property with one example each."""
    print("temporalcv", temporalcv.__version__)
    tried: Counter = Counter()
    viol: Counter = Counter()
    example: dict[str, str] = {}
    warned = raised = total = 0
    untested_rows: list[int] = []
    for n, k, bs_req, g, tb_req in itertools.product(NS, KS, BLOCK, GAP, TESTB):
        total += 1
        kw = dict(n_splits=k, block_size=bs_req, gap_blocks=g, test_blocks=tb_req)
        status, out, warns = run(n, kw)
        tag = f"n={n} {kw}"
        if status == "raise":
            raised += 1
            continue
        folds = out
        warned += bool(warns)
        bs, nb, tb = effective(n, kw)

        def bad(prop: str, cond: bool, detail: str, tag: str = tag) -> None:
            tried[prop] += 1
            if cond:
                viol[prop] += 1
                example.setdefault(prop, f"{tag}: {detail}")

        bad("fold count == n_splits", len(folds) != k, f"yielded {len(folds)}")
        bad(
            "get_n_splits() == folds yielded",
            BlockedTimeSeriesCV(**kw).get_n_splits() != len(folds),
            "",
        )
        tl = [len(te) for _, te in folds]
        bad("test size == test_blocks * block_size", any(L != tb * bs for L in tl), f"lengths {tl}")
        seps = [int(te[0] - tr[-1] - 1) for tr, te in folds if len(tr) and len(te)]
        bad("gap rows == gap_blocks * block_size", any(s != g * bs for s in seps), f"seps {seps}")
        whole = all(
            tr[0] == 0 and len(tr) % bs == 0 and te[0] % bs == 0 and len(te) % bs == 0
            for tr, te in folds
            if len(tr) and len(te)
        )
        bad("whole blocks only (train from 0, block-aligned)", not whole, "")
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
        last_tested = int(rows.max())
        bad(
            "most recent row (n-1) is tested",
            last_tested != n - 1,
            f"last tested row {last_tested}, rows {last_tested + 1}..{n - 1} never used",
        )
        untested_rows.append(n - 1 - last_tested)
    print(f"configurations: {total}; raised ValueError: {raised}; yielded folds: {total - raised}")
    print(f"configurations that emitted any warning during split(): {warned}")
    for prop in tried:
        print(f"[{prop}] tested={tried[prop]} violations={viol[prop]}")
        if prop in example:
            print("    example:", example[prop])
    arr = np.array(untested_rows)
    print(
        f"most-recent rows never used: max {arr.max()}, mean {arr.mean():.2f}"
        f" over {arr.size} configs"
    )
    show_examples()


def show_examples() -> None:
    """Print folds for the configurations quoted in RESULTS.md, with sklearn alongside."""
    n = 119
    cv = BlockedTimeSeriesCV(n_splits=3, block_size=20, gap_blocks=1, test_blocks=1)
    rows = [
        (int(tr[0]), int(tr[-1]), int(te[0]), int(te[-1])) for tr, te in cv.split(np.zeros((n, 1)))
    ]
    print(f"n={n} BlockedTimeSeriesCV(3, block_size=20, gap_blocks=1, test_blocks=1):", rows)
    sk = TimeSeriesSplit(3, test_size=20, gap=20)
    rows = [
        (int(tr[0]), int(tr[-1]), int(te[0]), int(te[-1])) for tr, te in sk.split(np.zeros((n, 1)))
    ]
    print(f"n={n} sklearn TimeSeriesSplit(3, test_size=20, gap=20):", rows)
    for n in (0, 1, 2, 5):
        try:
            got = list(BlockedTimeSeriesCV(n_splits=3).split(np.zeros((n, 1))))
            print(f"n={n} BlockedTimeSeriesCV(n_splits=3): yielded {len(got)}")
        except ValueError as err:
            print(f"n={n} BlockedTimeSeriesCV(n_splits=3): ValueError: {err}")


if __name__ == "__main__":
    main()
