"""
Write the error series for the comparison with R, run R on them, and check what R read.

Usage (R with the forecast package must be installed)::

    python tests/cross_validation/r_reference/make_reference.py

It writes ``dm_data.csv`` into a temporary folder and calls ``generate_reference.R``
there, which writes ``dm_reference.csv`` and ``r_session.txt``. Only when R has read
every number bit for bit as it was written are the three files copied next to this
script; a run that fails before that leaves the committed files as they were. The three files are
committed; the tests in ``test_dm_vs_r_forecast.py`` read them and need no R.

Cases
-----
Seven series from a fixed seed, and the five data sets of experiment E1 of the audit of
2026-12-08 (``docs/audits/2026-12-08/evidence/multistep/data``), which the acceptance
line of the multi-step repair names.

==================  =========  ====================================================
case                n          errors
==================  =========  ====================================================
iid_equal           100        both N(0, 1)
model1_better       100        N(0, 0.5) against N(0, 1.5): very small p-values
ma3_biased          100        both MA(3); the second shifted by 0.3
ma1_n500            500        both MA(1); the second scaled by 1.1
small_n30           30         N(0, 1) against N(0, 1.5)
extreme             200        N(0, 0.2) against N(0, 2): p-values far below 1e-16
alternating         40         1 + 0.5 * (-1)**t + noise against 1: the loss differential
                               changes sign every period, so the variance with unit
                               weights is negative at every horizon above 1
e1_ds1 to e1_ds5    60 to 200  the audit's data sets
==================  =========  ====================================================
"""

from __future__ import annotations

import contextlib
import csv
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
AUDIT_DATA = HERE.parents[2] / "docs/audits/2026-12-08/evidence/multistep/data"
SEED = 20261222


def moving_average(rng: np.random.Generator, n: int, theta: list[float]) -> np.ndarray:
    """
    Return ``n`` values of a moving average of unit variance with weights ``theta``.

    Examples
    --------
    >>> moving_average(np.random.default_rng(0), 5, [1.0, 0.5]).shape
    (5,)
    """
    shocks = rng.normal(size=n + len(theta) - 1)
    weights = np.asarray(theta) / np.sqrt(np.sum(np.square(theta)))
    return np.convolve(shocks, weights, mode="valid")


def make_cases() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """
    Return the error series of every case, by name.

    Examples
    --------
    >>> cases = make_cases()
    >>> len(cases), cases["small_n30"][0].shape
    (12, (30,))
    """
    rng = np.random.default_rng(SEED)
    ma3, ma1 = [1.0, 0.8, 0.6, 0.4], [1.0, 0.5]
    cases = {
        "iid_equal": (rng.normal(0, 1, 100), rng.normal(0, 1, 100)),
        "model1_better": (rng.normal(0, 0.5, 100), rng.normal(0, 1.5, 100)),
        "ma3_biased": (moving_average(rng, 100, ma3), moving_average(rng, 100, ma3) + 0.3),
        "ma1_n500": (moving_average(rng, 500, ma1), 1.1 * moving_average(rng, 500, ma1)),
        "small_n30": (rng.normal(0, 1, 30), rng.normal(0, 1.5, 30)),
        "extreme": (rng.normal(0, 0.2, 200), rng.normal(0, 2, 200)),
        "alternating": (
            1.0 + 0.5 * (-1.0) ** np.arange(40) + rng.normal(0, 0.05, 40),
            np.ones(40),
        ),
    }
    for k in range(1, 6):
        table = np.genfromtxt(AUDIT_DATA / f"ds{k}.csv", delimiter=",", names=True)
        cases[f"e1_ds{k}"] = (np.asarray(table["e1"]), np.asarray(table["e2"]))
    return cases


def write_data(cases: dict[str, tuple[np.ndarray, np.ndarray]], path: Path) -> None:
    """
    Write the errors as hexadecimal floats: one row for each case and period.

    Examples
    --------
    >>> import tempfile
    >>> target = Path(tempfile.mkdtemp()) / "dm_data.csv"
    >>> write_data({"a": (np.array([0.5]), np.array([-2.0]))}, target)
    >>> target.read_text().splitlines()
    ['case,i,e1,e2', 'a,1,0x1.0000000000000p-1,-0x1.0000000000000p+1']
    """
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["case", "i", "e1", "e2"])
        for name, (e1, e2) in cases.items():
            # strict: two series of different lengths are an error, not a shorter case
            for i, (a, b) in enumerate(zip(e1, e2, strict=True), start=1):
                writer.writerow([name, i, float(a).hex(), float(b).hex()])


def read_hex_columns(path: Path) -> list[tuple[str, str, str, str]]:
    """
    Read ``case, i, e1, e2`` rows, with each error in Python's own hexadecimal form.

    R prints ``0x1p-1`` where Python prints ``0x1.0000000000000p-1``. Passing both
    through ``float.fromhex(...).hex()`` gives one spelling for one bit pattern, so
    two files compare equal only if every float has the same bits, the sign of a
    zero included, in the same case and period.

    Examples
    --------
    >>> import tempfile
    >>> target = Path(tempfile.mkdtemp()) / "dm_data.csv"
    >>> write_data({"a": (np.array([0.5]), np.array([-0.0]))}, target)
    >>> read_hex_columns(target)
    [('a', '1', '0x1.0000000000000p-1', '-0x0.0p+0')]
    """
    with path.open(newline="") as handle:
        return [
            (
                row["case"],
                row["i"],
                float.fromhex(row["e1"]).hex(),
                float.fromhex(row["e2"]).hex(),
            )
            for row in csv.DictReader(handle)
        ]


def install(source: Path, names: tuple[str, ...], target: Path = HERE) -> None:
    """
    Copy the named files from ``source`` into ``target``, replacing what is there.

    The copies are first written to a new folder inside ``target``. Each is created as
    any new file is, so the umask of the process applies, and takes the permissions of
    the file it replaces where there is one. Only when all copies have succeeded is each
    renamed over its target. A copy that fails leaves every committed file whole. A
    rename does not write, but three renames are not one step: a failure between them
    would leave some files old and some new, and the comparison with R would show it.
    The folder is removed in every case.

    Examples
    --------
    >>> import os, tempfile
    >>> source, target = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    >>> _ = (source / "a.txt").write_text("new"), (target / "a.txt").write_text("old")
    >>> os.chmod(target / "a.txt", 0o644)
    >>> install(source, ("a.txt",), target)
    >>> (target / "a.txt").read_text(), oct((target / "a.txt").stat().st_mode & 0o777)
    ('new', '0o644')
    >>> sorted(path.name for path in target.iterdir())
    ['a.txt']
    """
    staging = Path(tempfile.mkdtemp(prefix=".install.", dir=target))
    try:
        # mkdtemp asks for 0o700 and the umask may take the owner's search bit, without
        # which no file can be made inside. The files themselves keep the umask.
        staging.chmod(0o700)
        for name in names:
            copy = staging / name
            with (source / name).open("rb") as original, copy.open("xb") as new:
                shutil.copyfileobj(original, new)
            if (target / name).exists():
                shutil.copymode(target / name, copy)
        for name in names:
            (staging / name).replace(target / name)
    finally:
        shutil.rmtree(staging)


@contextlib.contextmanager
def scratch_folder() -> Iterator[Path]:
    """
    A temporary folder that its owner can search and write, whatever the umask.

    ``TemporaryDirectory`` asks for mode 0o700, and the umask may take the owner's search
    bit, without which no file can be made inside.

    Examples
    --------
    >>> with scratch_folder() as work:
    ...     (work / "a.txt").write_text("a")
    1
    """
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        work.chmod(0o700)
        yield work


def main() -> int:
    """
    Write the data, run R, and compare what R read with what was written.

    Examples
    --------
    >>> main()  # doctest: +SKIP
    0
    """
    with scratch_folder() as work:
        write_data(make_cases(), work / "dm_data.csv")
        subprocess.run(["Rscript", str(HERE / "generate_reference.R"), str(work)], check=True)
        if read_hex_columns(work / "dm_echo.csv") != read_hex_columns(work / "dm_data.csv"):
            print("R did not read the data bit for bit; the committed files are unchanged.")
            return 1
        install(work, ("dm_data.csv", "dm_reference.csv", "r_session.txt"))
    print("R read every value bit for bit.", (HERE / "r_session.txt").read_text().strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
