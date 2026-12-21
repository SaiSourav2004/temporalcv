"""
Purge, embargo and automatic test size of the purged splitters, against their definitions.

Three defects of 2.4.1 (issue #62; audit 2026-12-08, row 15 and E15, evidence
``splitters/e15_purged_kfold_cpcv.py`` and ``splitters/e15_purged_walkforward.py``):

1. The embargo was ``math.ceil(embargo_pct * n)`` in floating point, one row too
   many where the product overshoots an integer (``0.07 * 100``).
2. The embargo began at the row after the test block, so it lay inside the purge
   band and the rows excluded after a block numbered ``max(purge_gap, embargo)``.
   López de Prado applies the embargo "by setting Y_j = f[[t_j0, t_j1 + h]]
   before purging" ("The 10 Reasons Most Machine Learning Funds Fail",
   Solution #8; audit source P4): the embargo follows the purged observations,
   ``purge_gap + embargo`` rows.
3. ``PurgedWalkForward`` sized its test windows without ``purge_gap`` and then
   raised for configurations that a smaller window fits.

Each test that names 2.4.1 values fails on 2.4.1.
"""

from __future__ import annotations

import itertools
import math
from decimal import ROUND_CEILING, Decimal
from fractions import Fraction

import numpy as np
import pytest
from sklearn.model_selection import KFold

from temporalcv.cv_financial import (
    CombinatorialPurgedCV,
    PurgedKFold,
    PurgedWalkForward,
    _apply_purge_and_embargo,
    _embargo_rows,
)


def _rows(n: int) -> np.ndarray:
    return np.zeros((n, 1))


def _exact_ceiling(embargo_pct: float, n: int) -> int:
    """``ceil(embargo_pct * n)`` in decimal arithmetic, by a route the library does not use."""
    return int((Decimal(repr(embargo_pct)) * n).to_integral_value(rounding=ROUND_CEILING))


def _runs(indices: np.ndarray) -> list[tuple[int, int]]:
    """(first, last) of each maximal run of consecutive indices."""
    ordered = np.unique(indices)
    if len(ordered) == 0:
        return []
    breaks = np.flatnonzero(np.diff(ordered) != 1)
    starts = np.concatenate(([0], breaks + 1))
    ends = np.concatenate((breaks, [len(ordered) - 1]))
    return [(int(ordered[a]), int(ordered[b])) for a, b in zip(starts, ends, strict=True)]


def _expected_train(n: int, test: np.ndarray, purge_gap: int, n_embargo: int) -> list[int]:
    """Training rows by the definition: not tested, not purged, not embargoed."""
    excluded = set(test.tolist())
    for first, last in _runs(test):
        excluded.update(range(first - purge_gap, first))  # purge before the block
        excluded.update(range(last + 1, last + 1 + purge_gap + n_embargo))  # purge, then embargo
    return [i for i in range(n) if i not in excluded]


def _blocks(n: int, k: int) -> list[np.ndarray]:
    """``k`` consecutive blocks of ``n`` rows, as scikit-learn's unshuffled ``KFold`` cuts them."""
    return [test for _, test in KFold(n_splits=k).split(_rows(n))]


def _check_against_reference(
    cv: PurgedKFold | CombinatorialPurgedCV,
    n: int,
    expected_tests: list[np.ndarray],
    purge_gap: int,
    embargo_pct: float,
) -> bool:
    """Compare ``cv.split`` with folds built here; return whether the configuration fits.

    The test blocks come from scikit-learn and the training rows from the
    definition, so the splitter decides neither what is expected nor which
    configurations are checked. It must raise exactly when a fold built here
    has no training row.
    """
    n_embargo = _exact_ceiling(embargo_pct, n)
    expected = [(_expected_train(n, test, purge_gap, n_embargo), test) for test in expected_tests]
    if any(len(train) == 0 for train, _ in expected):
        with pytest.raises(ValueError, match="emptied the train set"):
            list(cv.split(_rows(n)))
        return False

    folds = list(cv.split(_rows(n)))
    assert len(folds) == len(expected), repr(cv)
    for (train, test), (expected_train, expected_test) in zip(folds, expected, strict=True):
        assert test.tolist() == expected_test.tolist(), repr(cv)
        assert train.tolist() == expected_train, repr(cv)
    return True


# =============================================================================
# 1. The number of embargoed rows
# =============================================================================


class TestEmbargoRows:
    def test_seven_percent_of_one_hundred_is_seven(self) -> None:
        """``0.07 * 100`` is 7.000000000000001 in floating point; 2.4.1 embargoed 8 rows."""
        assert math.ceil(0.07 * 100) == 8
        assert _embargo_rows(0.07, 100) == 7

    def test_every_two_digit_fraction_up_to_a_thousand_rows(self) -> None:
        """99,000 pairs. The floating-point ceiling is one row too many in 141 of them."""
        overshoots = 0
        for hundredths in range(1, 100):
            embargo_pct = hundredths / 100
            for n in range(1, 1001):
                exact = -((-hundredths * n) // 100)  # integer arithmetic
                assert _embargo_rows(embargo_pct, n) == exact, (embargo_pct, n)
                overshoots += math.ceil(embargo_pct * n) - exact
        # The size of the defect in 2.4.1, as the changelog states it. One IEEE 754
        # double multiplication per pair, so the count does not depend on the platform.
        assert overshoots == 141

    @pytest.mark.parametrize(
        ("embargo_pct", "n", "rows"),
        [
            (0.0, 100, 0),
            (0.001, 100, 1),  # a fraction of a row is a row
            (0.01, 250, 3),
            (0.005, 200, 1),
            (1e-05, 100_000, 1),  # written with an exponent
            (0.1 + 0.2, 100, 31),  # 0.30000000000000004 is above 0.3
            (np.float64(0.07), 100, 7),
            (np.float32(0.07), 100, 7),  # read in its own type, not as 0.07000000029802322
            (np.float16(0.07), 100, 7),
            (Decimal("0.07"), 100, 7),
            (Fraction(7, 100), 100, 7),
            (0.07, np.int64(100), 7),
            (0, 100, 0),  # an int
        ],
    )
    def test_known_values(self, embargo_pct: float, n: int, rows: int) -> None:
        assert _embargo_rows(embargo_pct, n) == rows

    def test_purged_kfold_removes_seven_rows(self) -> None:
        """2.4.1 removed [8, 8, 8, 8, 0] rows after the five test blocks."""
        removed = []
        for train, test in PurgedKFold(n_splits=5, purge_gap=0, embargo_pct=0.07).split(_rows(100)):
            after = [i for i in range(int(test[-1]) + 1, 100) if i not in set(train.tolist())]
            removed.append(len(after))
        assert removed == [7, 7, 7, 7, 0]


# =============================================================================
# 2. The embargo follows the purge band
# =============================================================================

_KFOLD_GRID = list(
    itertools.product(
        (60, 100, 120, 200, 257), (2, 3, 5, 8), (0, 1, 3, 10), (0.0, 0.01, 0.05, 0.07)
    )
)
_CPCV_GRID = list(
    itertools.product(
        (60, 100, 120, 257), (3, 4, 6), (1, 2), (0, 1, 3, 10), (0.0, 0.01, 0.05, 0.07)
    )
)


# (fit, refused): counted with the reference alone. The nine refused all have 60 rows.
_KFOLD_FIT = (320, 0)
_CPCV_FIT = (375, 9)
_CPCV_MULTI_BLOCK = 849  # folds whose test set is more than one block


class TestEmbargoFollowsThePurge:
    def test_the_audit_example(self) -> None:
        """n = 200, five folds, purge 5, embargo 1% (2 rows); second fold tests rows 40..79.

        2.4.1 resumed training at row 85: the two embargoed rows lay inside the
        five purged ones. The purge takes rows 80..84 and the embargo rows 85, 86.
        """
        cv = PurgedKFold(n_splits=5, purge_gap=5, embargo_pct=0.01)
        split = list(cv.split_detailed(_rows(200)))[1]
        train = split.train_indices

        assert (int(split.test_indices[0]), int(split.test_indices[-1])) == (40, 79)
        assert _runs(train) == [(0, 34), (87, 199)]
        assert (split.n_purged, split.n_embargoed) == (10, 2)

    def test_helper_on_a_single_block(self) -> None:
        train, n_purged, n_embargoed = _apply_purge_and_embargo(
            np.concatenate((np.arange(0, 40), np.arange(50, 100))),
            np.arange(40, 50),
            n_samples=100,
            purge_gap=3,
            embargo_pct=0.04,
        )
        # Purge 37..39 and 50..52; embargo 53..56.
        assert _runs(train) == [(0, 36), (57, 99)]
        assert (n_purged, n_embargoed) == (6, 4)

    def test_purged_kfold_grid(self) -> None:
        """``k`` folds, scikit-learn's test blocks, the definition's training rows."""
        fitted = 0
        for n, k, purge_gap, embargo_pct in _KFOLD_GRID:
            cv = PurgedKFold(n_splits=k, purge_gap=purge_gap, embargo_pct=embargo_pct)
            fitted += _check_against_reference(cv, n, _blocks(n, k), purge_gap, embargo_pct)
        assert (fitted, len(_KFOLD_GRID) - fitted) == _KFOLD_FIT

    def test_combinatorial_grid(self) -> None:
        """The same for test sets of several blocks: each block has its own purge and embargo.

        One fold per combination of ``n_test`` of the ``k`` blocks, in the order of
        ``itertools.combinations``.
        """
        fitted = multi_block = 0
        for n, k, n_test, purge_gap, embargo_pct in _CPCV_GRID:
            blocks = _blocks(n, k)
            tests = [
                np.concatenate([blocks[g] for g in groups])
                for groups in itertools.combinations(range(k), n_test)
            ]
            assert len(tests) == math.comb(k, n_test)
            cv = CombinatorialPurgedCV(
                n_splits=k, n_test_splits=n_test, purge_gap=purge_gap, embargo_pct=embargo_pct
            )
            if _check_against_reference(cv, n, tests, purge_gap, embargo_pct):
                fitted += 1
                multi_block += sum(len(_runs(test)) > 1 for test in tests)
        assert (fitted, len(_CPCV_GRID) - fitted) == _CPCV_FIT
        assert multi_block == _CPCV_MULTI_BLOCK

    def test_rows_excluded_after_a_block_are_the_sum(self) -> None:
        """``purge_gap + embargo`` rows, where 2.4.1 excluded ``max(purge_gap, embargo)``."""
        n, purge_gap, embargo_pct = 300, 4, 0.02  # embargo: 6 rows
        for train, test in PurgedKFold(5, purge_gap=purge_gap, embargo_pct=embargo_pct).split(
            _rows(n)
        ):
            last = int(test[-1])
            later = train[train > last]
            if len(later):
                assert int(later[0]) - last - 1 == 4 + 6

    def test_bands_that_leave_no_training_row_raise(self) -> None:
        """Ten rows, purge 3, embargo 2: nothing is left beside the test block 0..4.

        2.4.1 kept rows 8 and 9, because the embargo lay inside the purge band.
        """
        cv = PurgedKFold(n_splits=2, purge_gap=3, embargo_pct=0.2)
        with pytest.raises(ValueError, match="PurgedKFold fold 0: purge/embargo removal emptied"):
            list(cv.split(_rows(10)))

    def test_purged_walk_forward_is_unaffected(self) -> None:
        """Its training window precedes the test window, so no embargo row is in it."""
        with_embargo = PurgedWalkForward(n_splits=4, test_size=15, purge_gap=3, embargo_pct=0.05)
        without = PurgedWalkForward(n_splits=4, test_size=15, purge_gap=3, embargo_pct=0.0)
        for (train_a, test_a), (train_b, test_b) in zip(
            with_embargo.split(_rows(200)), without.split(_rows(200)), strict=True
        ):
            assert train_a.tolist() == train_b.tolist()
            assert test_a.tolist() == test_b.tolist()


# =============================================================================
# 3. PurgedWalkForward sizes its test windows with purge_gap in view
# =============================================================================

_AUTO_GRID = list(
    itertools.product(
        (2, 3, 5, 8, 13, 20, 30, 50, 60, 100, 120, 200, 300, 500),
        (1, 2, 3, 5, 10),
        (None, 10, 50, 80),
        (0, 3, 10),
        (0, 2, 10),
    )
)  # n, n_splits, train_size, purge_gap, extra_gap


def _fits(
    n: int, k: int, train_size: int | None, purge_gap: int, extra_gap: int, size: int
) -> bool:
    """Whether ``k`` test windows of ``size`` rows leave fold 0 its training window."""
    return n - k * size - extra_gap - purge_gap >= (train_size or 1)


class TestAutomaticTestSize:
    def test_the_audit_example(self) -> None:
        """2.4.1 chose 10 rows and raised: "fixed train_size=50 does not fit — only 45"."""
        cv = PurgedWalkForward(n_splits=5, train_size=50, purge_gap=5, embargo_pct=0.0)
        folds = list(cv.split(_rows(100)))

        assert [len(test) for _, test in folds] == [9] * 5
        assert [len(train) for train, _ in folds] == [50] * 5
        assert [(int(tr[0]), int(tr[-1]), int(te[0]), int(te[-1])) for tr, te in folds[:2]] == [
            (0, 49, 55, 63),
            (9, 58, 64, 72),
        ]

    def test_auto_fits_wherever_some_size_fits(self) -> None:
        """2.4.1 raised for 467 configurations of the audit's grid that a size of 1 fits."""
        fitted = refused = 0
        for n, k, train_size, purge_gap, extra_gap in _AUTO_GRID:
            cv = PurgedWalkForward(
                n_splits=k,
                train_size=train_size,
                test_size=None,
                purge_gap=purge_gap,
                embargo_pct=0.0,
                extra_gap=extra_gap,
            )
            # A window of one row leaves the most room, so it decides whether any size fits.
            if _fits(n, k, train_size, purge_gap, extra_gap, 1):
                folds = list(cv.split(_rows(n)))
                assert len(folds) == k, repr(cv)
                assert len({len(test) for _, test in folds}) == 1, repr(cv)
                fitted += 1
            else:
                with pytest.raises(ValueError):
                    list(cv.split(_rows(n)))
                refused += 1
        assert (fitted, refused) == (1273, 1247)

    def test_a_size_that_fitted_is_unchanged(self) -> None:
        """Where the size of 2.4.1 fits, it is still the size."""
        unchanged = smaller = 0
        for n, k, train_size, purge_gap, extra_gap in _AUTO_GRID:
            if not _fits(n, k, train_size, purge_gap, extra_gap, 1):
                continue
            reserve = train_size or n // (k + 1)
            old_size = max(1, (n - reserve - extra_gap) // k)
            cv = PurgedWalkForward(
                n_splits=k,
                train_size=train_size,
                purge_gap=purge_gap,
                embargo_pct=0.0,
                extra_gap=extra_gap,
            )
            size = len(next(iter(cv.split(_rows(n))))[1])
            if _fits(n, k, train_size, purge_gap, extra_gap, old_size):
                assert size == old_size, repr(cv)
                unchanged += 1
            else:
                assert size == max(1, (n - reserve - extra_gap - purge_gap) // k), repr(cv)
                assert size < old_size or old_size == 1, repr(cv)
                smaller += 1
        assert unchanged > 500
        assert smaller > 300
