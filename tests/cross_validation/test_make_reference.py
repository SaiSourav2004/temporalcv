"""
The installer of the R reference files: what a regeneration leaves behind.

``make_reference.py`` runs R and is not run by the suite. Its ``install`` step, which
puts the new files in place, is tested here on temporary folders.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parent / "r_reference" / "make_reference.py"


@pytest.fixture(scope="module")
def make_reference() -> ModuleType:
    spec = importlib.util.spec_from_file_location("make_reference", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def folders(tmp_path: Path, names: tuple[str, ...]) -> tuple[Path, Path]:
    source, target = tmp_path / "source", tmp_path / "target"
    source.mkdir()
    target.mkdir()
    for name in names:
        (source / name).write_text(f"new {name}")
        (target / name).write_text(f"old {name}")
    return source, target


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission bits")
def test_the_permissions_of_a_replaced_file_are_kept(
    make_reference: ModuleType, tmp_path: Path
) -> None:
    source, target = folders(tmp_path, ("a.csv",))
    os.chmod(target / "a.csv", 0o640)
    (source / "b.txt").write_text("new b.txt")
    control = tmp_path / "control.txt"
    control.write_text("a file created as any other")

    make_reference.install(source, ("a.csv", "b.txt"), target)

    assert (target / "a.csv").read_text() == "new a.csv"
    assert (target / "a.csv").stat().st_mode & 0o777 == 0o640
    assert (target / "b.txt").stat().st_mode & 0o777 == control.stat().st_mode & 0o777


# The umask belongs to the whole process: a child process sets it, after the import, under
# which Python could make a __pycache__ folder beside the script that it cannot search.
UNDER_A_UMASK_OF_0O177 = """
import importlib.util, os, sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("make_reference", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
os.umask(0o177)
with module.scratch_folder() as work:
    (work / "dm_data.csv").write_text("written")
    print((work / "dm_data.csv").read_text())
module.install(Path(sys.argv[2]), ("a.csv",), Path(sys.argv[3]))
"""


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission bits")
def test_a_umask_that_takes_the_owners_search_bit(tmp_path: Path) -> None:
    """
    Under a umask of 0o177 a new folder lacks its owner's search bit, and no file can be
    made inside: the scratch folder of ``main`` and the staging folder of ``install`` are
    given it back.
    """
    source, target = folders(tmp_path, ("a.csv",))

    run = subprocess.run(
        [sys.executable, "-B", "-c", UNDER_A_UMASK_OF_0O177, str(SCRIPT), str(source), str(target)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert run.returncode == 0, run.stderr
    assert run.stdout.strip() == "written"
    assert (target / "a.csv").read_text() == "new a.csv"
    assert [path.name for path in target.iterdir()] == ["a.csv"]
    cache = SCRIPT.parent / "__pycache__"
    assert not cache.exists() or cache.stat().st_mode & 0o100  # the owner can search it


def test_a_failed_rename_leaves_no_copies(
    make_reference: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    names = ("a.csv", "b.csv", "c.txt")
    source, target = folders(tmp_path, names)
    renamed: list[Path] = []
    replace = Path.replace

    def fail_on_the_second(self: Path, destination: Path) -> Path:
        if len(renamed) == 1:
            raise OSError("the second rename fails")
        renamed.append(destination)
        return replace(self, destination)

    monkeypatch.setattr(Path, "replace", fail_on_the_second)

    with pytest.raises(OSError, match="the second rename fails"):
        make_reference.install(source, names, target)

    assert sorted(path.name for path in target.iterdir()) == sorted(names)
    assert [(target / name).read_text() for name in names] == [
        "new a.csv",
        "old b.csv",
        "old c.txt",
    ]
