"""G12: does load_m3 pass a group name that datasetsforecast rejects?  (no network)

Question: `load_m3` (benchmarks/monash.py:128) calls `M3.load(..., group=subset)` with the
lowercase literal it accepts ('monthly'), while `load_m4` (:216) passes `subset.title()`.
Which group names does the upstream loader accept, and what happens on a real call?

Environment: run with the staging venv `venv_dsf` (Python 3.13, datasetsforecast 1.1.0 from the
local uv cache, pandas 3.1.2), with the repo's `src/` put on sys.path (repo at 55b87d9, not
installed).  `aiohttp` (not in the offline cache for cp313) is replaced by an empty stub; it is
imported at module top by datasetsforecast.utils but never called on the paths exercised here.
Network is blocked: `socket.socket.connect` raises, and the upstream download functions are replaced
by functions that raise.  XDG_CACHE_HOME points to the staging folder, so the user's real
~/.cache/datasetsforecast is not touched.

The verdict depends on: the exception `load_m3('monthly')` raises (unknown group vs blocked
download) and the upstream list of accepted groups.
"""

from __future__ import annotations

import os
import socket
import sys
import types
from pathlib import Path

REPO_SRC = str(Path(os.environ.get("TEMPORALCV_REPO", Path(__file__).resolve().parents[5])) / "src")
STAGING = Path(__file__).resolve().parent


class NetworkBlocked(RuntimeError):
    pass


def blocked(*args: object, **kwargs: object) -> None:
    raise NetworkBlocked("download attempted (network blocked in this probe)")


def main() -> None:
    os.environ["XDG_CACHE_HOME"] = str(STAGING / "xdg_cache")
    stub = types.ModuleType("aiohttp")
    stub.ClientSession = object  # type: ignore[attr-defined] - only used as an annotation
    sys.modules["aiohttp"] = stub
    sys.path.insert(0, REPO_SRC)

    import datasetsforecast
    import datasetsforecast.m3 as m3mod
    import datasetsforecast.m4 as m4mod

    import temporalcv.benchmarks.monash as monash

    socket.socket.connect = blocked  # type: ignore[method-assign]
    socket.socket.connect_ex = blocked  # type: ignore[method-assign]

    print(f"=== G12: datasetsforecast {datasetsforecast.__version__} at"
          f" {Path(m3mod.__file__).parent} ===")
    print(f"  temporalcv imported from {Path(monash.__file__).parent.parent}")
    print(f"  upstream M3 accepted groups: {m3mod.M3Info.groups}")
    print(f"  upstream M4 accepted groups: {m4mod.M4Info.groups}")

    m3mod.download_file = blocked
    m4mod.M4.download = staticmethod(blocked)
    seen: list[tuple[str, str]] = []
    orig_m3, orig_m4 = m3mod.M3.load, m4mod.M4.load

    def spy3(directory: str, group: str) -> object:
        seen.append(("M3.load", group))
        return orig_m3(directory=directory, group=group)

    def spy4(directory: str, group: str, **kw: object) -> object:
        seen.append(("M4.load", group))
        return orig_m4(directory=directory, group=group, **kw)

    m3mod.M3.load = staticmethod(spy3)
    m4mod.M4.load = staticmethod(spy4)
    for call, fn, arg in [
        ("load_m3('monthly')", monash.load_m3, "monthly"),
        ("load_m3('yearly')", monash.load_m3, "yearly"),
        ("load_m4('monthly')", monash.load_m4, "monthly"),
    ]:
        try:
            fn(arg)
            print(f"  {call}: returned (unexpected without data)")
        except NetworkBlocked as e:
            print(f"  {call}: group accepted; reached download -> {e}")
        except Exception as e:  # noqa: BLE001 - the exception is the observation
            print(f"  {call}: raises {type(e).__name__}: {e}")
        print(f"      group passed upstream: {seen[-1] if seen else None}")
    for g in ("monthly", "Monthly"):
        try:
            print(f"  upstream M3Info.get_group({g!r}) -> {m3mod.M3Info.get_group(g).__name__}")
        except Exception as e:  # noqa: BLE001
            print(f"  upstream M3Info.get_group({g!r}) raises {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
