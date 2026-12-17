"""P4: does temporalcv apply purge and embargo additively (AFML) or as max()?

Question
    López de Prado (AFML ch. 7; the author's own wording in "The 10 Reasons Most Machine Learning
    Funds Fail", Solution #8) implements an embargo of h bars "by setting Y_j = f[[t_j0, t_j1 + h]]
    before purging": the embargo band starts where the test labels end, i.e. after the purge band.
    For fixed-horizon labels of length H the post-test exclusion is therefore H + h (additive).
    temporalcv's ``_apply_purge_and_embargo`` (cv_financial.py:219-250) builds a symmetric purge band
    of ``purge_gap`` around every test index and an embargo band of ``ceil(embargo_pct * n)`` starting
    at the end of each test run, then removes their union.

Data-generating process
    None: the splitters only use the number of samples. X is ``np.zeros((n, 1))``.

What the verdict depends on
    For each configuration we print the number of indices removed immediately after the end of the
    middle PurgedKFold test fold, and compare it with max(purge_gap, n_embargo) and with the
    additive purge_gap + n_embargo. For PurgedWalkForward we print the per-fold ``n_embargoed``
    and the gap between the end of the train window and the start of the test window.

Run
    cd <staging> && $PY -I p4_embargo.py > p4_embargo.out 2>&1
"""

from __future__ import annotations

import math

import numpy as np

from temporalcv.cv_financial import PurgedKFold, PurgedWalkForward

SEED = 0  # no randomness is used; kept for the house convention


def post_test_exclusion(train: np.ndarray, test: np.ndarray, n: int) -> int:
    """Count indices after the test block that are missing from the train set.

    Parameters
    ----------
    train, test : np.ndarray
        Index arrays from one split; ``test`` must be contiguous.
    n : int
        Number of samples.

    Returns
    -------
    int
        Number of consecutive indices after ``test.max()`` that are not in ``train``.

    Examples
    --------
    >>> post_test_exclusion(np.array([0, 1, 7, 8]), np.array([2, 3]), 9)
    3
    """
    if np.any(np.diff(np.sort(test)) != 1):
        raise ValueError("test block is not contiguous")
    train_set = set(int(i) for i in train)
    count = 0
    for i in range(int(test.max()) + 1, n):
        if i in train_set:
            break
        count += 1
    return count


def kfold_rows(n: int, purge_gap: int, embargo_pct: float) -> str:
    """Return one printed row for PurgedKFold(n_splits=5) on the middle fold.

    Examples
    --------
    >>> kfold_rows(1000, 5, 0.01).startswith("n=1000")
    True
    """
    cv = PurgedKFold(n_splits=5, purge_gap=purge_gap, embargo_pct=embargo_pct)
    splits = list(cv.split_detailed(np.zeros((n, 1))))
    mid = splits[2]
    got = post_test_exclusion(mid.train_indices, mid.test_indices, n)
    n_emb = math.ceil(embargo_pct * n)
    return (
        f"n={n:5d} purge_gap={purge_gap:2d} embargo_pct={embargo_pct:.3f} n_embargo={n_emb:3d} | "
        f"test=[{mid.test_indices.min()},{mid.test_indices.max()}] "
        f"excluded_after_test={got:3d} max()={max(purge_gap, n_emb):3d} "
        f"additive={purge_gap + n_emb:3d} | n_purged={mid.n_purged} n_embargoed={mid.n_embargoed}"
    )


def walk_forward_rows(n: int, purge_gap: int, embargo_pct: float) -> list[str]:
    """Return printed rows for PurgedWalkForward(n_splits=3, test_size=50).

    Examples
    --------
    >>> len(walk_forward_rows(400, 5, 0.02))
    3
    """
    cv = PurgedWalkForward(n_splits=3, test_size=50, purge_gap=purge_gap, embargo_pct=embargo_pct)
    rows = []
    for k, s in enumerate(cv.split_detailed(np.zeros((n, 1)))):
        gap = int(s.test_indices.min() - s.train_indices.max() - 1)
        rows.append(
            f"  fold {k}: train=[{s.train_indices.min()},{s.train_indices.max()}] "
            f"test=[{s.test_indices.min()},{s.test_indices.max()}] gap_before_test={gap} "
            f"n_purged={s.n_purged} n_embargoed={s.n_embargoed}"
        )
    return rows


def main() -> None:
    """Print the PurgedKFold and PurgedWalkForward evidence tables."""
    print("PurgedKFold(n_splits=5), middle fold (index 2)")
    for n in (200, 1000):
        for purge_gap in (0, 5):
            for embargo_pct in (0.0, 0.01, 0.02):
                print(kfold_rows(n, purge_gap, embargo_pct))
    print()
    for purge_gap, embargo_pct in ((5, 0.02), (0, 0.05)):
        print(f"PurgedWalkForward(n_splits=3, test_size=50, purge_gap={purge_gap}, "
              f"embargo_pct={embargo_pct}), n=400")
        for row in walk_forward_rows(400, purge_gap, embargo_pct):
            print(row)


if __name__ == "__main__":
    main()
