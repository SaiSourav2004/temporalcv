"""
How far ``dm_test`` is from R's ``forecast::dm.test`` on the committed reference.

Usage, from the repository root, once for each source tree, with a label for it::

    PYTHONPATH=src python docs/audits/evidence_2.6.0/dm_multistep/r_parity.py branch

It reads ``tests/cross_validation/r_reference`` (the data, and what R returned for
them) and prints, for each horizon, the largest difference in the statistic and in the
p-value over the rows where R's variance estimate is positive, and the same against
R's ``varestimator = "bartlett"`` over the rows where it is not.
"""

from __future__ import annotations

import csv
import hashlib
import sys
import warnings
from pathlib import Path

import numpy as np

from temporalcv import statistical_tests
from temporalcv.statistical_tests import dm_test

REFERENCE = Path(__file__).resolve().parents[4] / "tests/cross_validation/r_reference"
LOSS = {"1": "absolute", "2": "squared"}


def read_errors() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """
    Return the two error series of every case.

    Examples
    --------
    >>> sorted(read_errors())[0]
    'alternating'
    """
    columns: dict[str, tuple[list[float], list[float]]] = {}
    with (REFERENCE / "dm_data.csv").open(newline="") as handle:
        for row in csv.DictReader(handle):
            e1, e2 = columns.setdefault(row["case"], ([], []))
            e1.append(float.fromhex(row["e1"]))
            e2.append(float.fromhex(row["e2"]))
    return {case: (np.array(e1), np.array(e2)) for case, (e1, e2) in columns.items()}


def source_digest() -> str:
    """
    Return the first 16 hexadecimal digits of the SHA-256 of the imported module's file.

    The label on the first line is typed by whoever runs the script. This line is not: it
    says which source tree the numbers below came from.

    Examples
    --------
    >>> len(source_digest())
    16
    """
    return hashlib.sha256(Path(statistical_tests.__file__).read_bytes()).hexdigest()[:16]


def main() -> None:
    """
    Print one line for each horizon and each kind of row.

    Examples
    --------
    >>> main()  # doctest: +SKIP
    """
    errors = read_errors()
    with (REFERENCE / "dm_reference.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    label = sys.argv[1] if len(sys.argv) > 1 else "source tree not named"
    session = (REFERENCE / "r_session.txt").read_text().splitlines()
    print(f"temporalcv: {label}; reference: {session[0]}, {session[1]}")
    print(f"sha256 of the statistical_tests.py that was imported: {source_digest()}")
    flags = {row["fell_back_to_h1"] for row in rows}
    if flags != {"FALSE", "TRUE"}:
        raise ValueError(
            f"fell_back_to_h1 must be FALSE or TRUE in every row; found {sorted(flags)}"
        )
    print("rows where R's variance estimate is positive: against R's default")
    print("h | rows | max abs diff, statistic | max abs diff, p-value | rows with a warning")
    for kind, fell_back, stat, pval in (
        ("default", "FALSE", "statistic", "pvalue"),
        ("bartlett", "TRUE", "statistic_bartlett", "pvalue_bartlett"),
    ):
        if kind == "bartlett":
            print('rows where it is not: against R\'s varestimator = "bartlett"')
        for h in ("1", "2", "4", "8"):
            chosen = [row for row in rows if row["h"] == h and row["fell_back_to_h1"] == fell_back]
            if not chosen:
                continue
            d_stat, d_p, warned = [], [], 0
            for row in chosen:
                e1, e2 = errors[row["case"]]
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    result = dm_test(
                        e1,
                        e2,
                        h=int(h),
                        loss=LOSS[row["power"]],
                        alternative=row["alternative"].replace(".", "-"),
                    )
                warned += bool(caught)
                d_stat.append(abs(result.statistic - float(row[stat])))
                d_p.append(abs(result.pvalue - float(row[pval])))
            # np.max returns nan if any difference is nan; the built-in max would hide it.
            print(f"{h} | {len(chosen)} | {np.max(d_stat):.3e} | {np.max(d_p):.3e} | {warned}")


if __name__ == "__main__":
    main()
