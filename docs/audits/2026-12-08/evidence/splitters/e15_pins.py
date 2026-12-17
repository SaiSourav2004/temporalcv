"""E15 / which existing tests pin each violating behaviour?

Question. For each violation found by the e15_* grids, which tests in the repository fail when the
behaviour is corrected? A test that fails under the correction pins the current behaviour (or
depends on it). A test that passes under both does not detect the violation.
Method. In one process, apply one correction by monkeypatching the installed temporalcv (the
repository is not edited), then run the repository's test suite with pytest.main. Corrections:
  baseline            no change (pre-existing failures)
  wf_fold_count       WalkForwardCV raises ValueError when fewer than n_splits folds fit
  wf_expanding_min    WalkForwardCV(expanding, window_size=W) raises when a fold trains on < W rows
  blocked_end_anchor  BlockedTimeSeriesCV tiles blocks from the end: test windows and gaps move
                      forward by n mod block_size; the training set keeps every older row
  embargo_exact_ceil  ceil(embargo_pct * n) is taken after rounding the product to 9 decimals
  embargo_additive    the embargo band starts after the purge band (end + purge_gap + 1)
Usage: python -I e15_pins.py <correction> <result file> [pytest targets and options...].
With no targets the whole suite runs. Output: the failing test node ids.
Data. Hypothesis property tests draw random examples unless a seed is passed; the seeded sweep
passes --hypothesis-seed=0..9 over the two splitter property files so the failing set is
reproducible.
"""

from __future__ import annotations

import math
import os
import sys
from collections.abc import Generator
from pathlib import Path

import numpy as np
import pytest
import temporalcv.cv as cv_mod
import temporalcv.cv_financial as fin

REPO_TESTS = str(Path(os.environ.get("TEMPORALCV_REPO", Path(__file__).resolve().parents[5])) / "tests")


def patch_wf_fold_count() -> None:
    """WalkForwardCV: fewer folds than n_splits becomes a ValueError."""
    orig = cv_mod.WalkForwardCV._calculate_splits

    def calc(self, n_samples: int) -> list:
        splits = orig(self, n_samples)
        if len(splits) < self.n_splits:
            raise ValueError(f"only {len(splits)} of n_splits={self.n_splits} folds fit")
        return splits

    cv_mod.WalkForwardCV._calculate_splits = calc


def patch_wf_expanding_min() -> None:
    """WalkForwardCV(expanding, window_size=W): a fold with < W training rows is a ValueError."""
    orig = cv_mod.WalkForwardCV._calculate_splits

    def calc(self, n_samples: int) -> list:
        splits = orig(self, n_samples)
        if self.window_type == "expanding" and self.window_size is not None:
            if splits and min(len(tr) for tr, _ in splits) < self.window_size:
                raise ValueError(f"a fold trains on fewer than window_size={self.window_size}")
        return splits

    cv_mod.WalkForwardCV._calculate_splits = calc


def patch_blocked_end_anchor() -> None:
    """BlockedTimeSeriesCV: blocks tiled from the end; older rows stay in training."""
    orig = cv_mod.BlockedTimeSeriesCV.split

    def split(self, X, y=None, groups=None) -> Generator:
        n = np.asarray(X).shape[0]
        k, g = self.n_splits, self.gap_blocks
        bs = self.block_size if self.block_size is not None else max(1, n // (2 * k + g + 1))
        r = n - (n // bs) * bs
        for tr, te in orig(self, np.zeros(n - r)):
            yield np.arange(0, int(tr[-1]) + r + 1, dtype=np.intp), te + r

    cv_mod.BlockedTimeSeriesCV.split = split


class _ExactCeil:
    """Stand-in for the math module inside cv_financial with a float-safe ceil."""

    def __getattr__(self, name: str):
        return getattr(math, name)

    @staticmethod
    def ceil(x: float) -> int:
        return math.ceil(round(x, 9))


def patch_embargo_exact_ceil() -> None:
    """cv_financial: ceil(0.07 * 100) gives 7, not 8."""
    fin.math = _ExactCeil()


def patch_embargo_additive() -> None:
    """cv_financial: embargo rows follow the purge band instead of overlapping it."""

    def apply(train_indices, test_indices, n_samples, purge_gap, embargo_pct):
        train_set = set(train_indices)
        purge = {
            t + o
            for t in test_indices
            for o in range(-purge_gap, purge_gap + 1)
            if t + o in train_set
        }
        n_embargo = math.ceil(embargo_pct * n_samples)
        embargo: set[int] = set()
        if n_embargo > 0 and len(test_indices) > 0:
            s = np.unique(test_indices)
            for end in s[np.append(np.diff(s) != 1, True)]:
                first = int(end) + 1 + purge_gap
                embargo |= {
                    i for i in range(first, min(first + n_embargo, n_samples)) if i in train_set
                }
        removed = purge | embargo
        kept = np.array([i for i in train_indices if i not in removed], dtype=np.intp)
        return kept, len(purge - embargo), len(embargo)

    fin._apply_purge_and_embargo = apply


PATCHES = {
    "baseline": lambda: None,
    "wf_fold_count": patch_wf_fold_count,
    "wf_expanding_min": patch_wf_expanding_min,
    "blocked_end_anchor": patch_blocked_end_anchor,
    "embargo_exact_ceil": patch_embargo_exact_ceil,
    "embargo_additive": patch_embargo_additive,
}


class FailureCollector:
    """pytest plugin that records failing node ids."""

    def __init__(self) -> None:
        self.failed: list[str] = []
        self.passed = 0

    def pytest_runtest_logreport(self, report) -> None:
        if report.failed:
            self.failed.append(report.nodeid)
        elif report.passed and report.when == "call":
            self.passed += 1


def main() -> None:
    """Apply one correction, run the suite, write the failures to <correction>.result.

    The result file is opened only after the run, so it is complete even if the progress log
    is disturbed while pytest runs.
    """
    name, out_path = sys.argv[1], sys.argv[2]
    targets = sys.argv[3:] or [REPO_TESTS]  # optional: test paths and extra pytest options
    PATCHES[name]()
    collector = FailureCollector()
    args = [*targets, "-p", "no:cacheprovider", "-o", "addopts=", "-q", "--tb=no"]
    code = pytest.main(args, plugins=[collector])
    lines = [
        f"== correction {name}: pytest exit code {int(code)}; passed {collector.passed}; "
        f"failed {len(set(collector.failed))}"
    ]
    lines += [f"FAILED {nodeid}" for nodeid in sorted(set(collector.failed))]
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
