"""
#133: what the regime indicators of a row take from later rows, and what train_size changes.

Series of 120 rows: normal noise with standard deviation 0.5, and a level shift of 3 at row 60.
Each detector runs with the defaults of detect_changepoints: the variance one (penalty 3.0,
window 8, segments of at least 4 rows), and PELT with the "bic" penalty where ruptures is
installed. The indicators are those of create_regime_indicators, with its default labels
(method "volatility").

1. One series (seed 133): the changepoints found on the first L rows, for every L from 20 to
   120. The first L whose changepoints include one within two rows of 60, and the prefixes
   with a changepoint that the whole series does not have.
2. 200 series (seeds 0 to 199): for every row t from 19 to 119, its indicators from a detection
   on the whole series against those from a detection on rows 0 to t, the ones known at t.
   For each indicator, the mean number of the 101 rows where they differ, and the share of
   series with such a row.
3. The same 200 series, for train_size 40, 70 and 100: the changepoints of the first
   train_size rows, and the rows from train_size on replaced by 10 + 5 z, z standard normal.
   The rows whose indicators change, with train_size (the largest count over the series) and
   without it (the mean count, over all rows and over the training rows).

The first line is the start of the SHA-256 of the changepoint.py that was imported. Run from
this folder, with the repository's src on PYTHONPATH:

    python lookahead.py
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Literal

import numpy as np

import temporalcv.changepoint as cp

Method = Literal["variance", "pelt"]

KEYS = ("is_regime_change", "periods_since_change", "regime_labels")
SERIES = 200


def series(seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return np.concatenate([np.zeros(60), np.full(60, 3.0)]) + 0.5 * rng.standard_normal(120)


def found(values: np.ndarray, method: Method) -> list[int]:
    return [c.index for c in cp.detect_changepoints(values, method=method).changepoints]


def prefixes(values: np.ndarray, method: Method) -> None:
    """Part 1: the changepoints of the first L rows of one series."""
    whole = set(found(values, method))
    first, extra = None, []
    for length in range(20, values.size + 1):
        rows = found(values[:length], method)
        if first is None and any(abs(r - 60) <= 2 for r in rows):
            first = length
        if set(rows) - whole:
            extra.append((length, rows))
    print(f"  whole series: {sorted(whole)}")
    print(f"  first L with a changepoint within 2 rows of 60: {first}")
    print(f"  prefixes with a changepoint the whole series does not have: {len(extra)} of 101")
    for length, rows in extra[:: max(1, len(extra) // 6)]:
        print(f"    L = {length:3d}: {rows}")


def known_at_each_row(values: np.ndarray, method: Method) -> dict[str, int]:
    """Part 2, one series: the rows where each indicator differs from the one known then."""
    offline = cp.create_regime_indicators(values, cp.detect_changepoints(values, method=method))
    differ: dict[str, int] = dict.fromkeys(KEYS, 0)
    for t in range(19, values.size):
        head = values[: t + 1]
        online = cp.create_regime_indicators(head, cp.detect_changepoints(head, method=method))
        for key in KEYS:
            differ[key] += int(offline[key][t] != online[key][t])
    return differ


def later_rows(values: np.ndarray, method: Method, size: int) -> tuple[int, int, int]:
    """Part 3, one series: rows changed with train_size, without it, and training rows."""
    result = cp.detect_changepoints(values[:size], method=method)
    later = values.copy()
    later[size:] = 10.0 + 5.0 * np.random.default_rng(1).standard_normal(values.size - size)
    changed = []
    for given in (size, None):
        a = cp.create_regime_indicators(values, result, train_size=given)
        b = cp.create_regime_indicators(later, result, train_size=given)
        rows = np.zeros(values.size, dtype=bool)
        for key in a:
            rows |= np.asarray(a[key] != b[key])
        changed.append(rows)
    return int(changed[0].sum()), int(changed[1].sum()), int(changed[1][:size].sum())


def main() -> int:
    digest = hashlib.sha256(Path(cp.__file__).read_bytes()).hexdigest()[:16]
    print(f"sha256 of the changepoint.py that was imported: {digest}")
    methods: list[Method] = ["variance", "pelt"] if cp.HAS_RUPTURES else ["variance"]
    if not cp.HAS_RUPTURES:
        print("ruptures is not installed: PELT is not run")
    draws = [series(seed) for seed in range(SERIES)]
    for method in methods:
        print(f"\n{method}")
        print("1. One series (seed 133): changepoints found on the first L rows")
        prefixes(series(133), method)

        print(f"2. {SERIES} series: indicators of row t, whole series against rows 0 to t")
        counts = [known_at_each_row(values, method) for values in draws]
        print(f"    {'indicator':<22}{'mean rows of 101':>17}{'series with one':>17}")
        for key in KEYS:
            rows = np.array([c[key] for c in counts])
            print(f"    {key:<22}{rows.mean():>17.2f}{np.mean(rows > 0):>17.3f}")

        print(f"3. {SERIES} series: rows whose indicators change when the later rows change")
        print(
            f"    {'train_size':>10}{'with train_size, at most':>26}{'without, mean':>15}"
            f"{'of them training rows':>23}"
        )
        for size in (40, 70, 100):
            result = np.array([later_rows(values, method, size) for values in draws])
            print(
                f"    {size:>10}{result[:, 0].max():>26d}{result[:, 1].mean():>15.1f}"
                f"{result[:, 2].mean():>23.1f}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
