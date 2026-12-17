"""Inventory: for every public temporalcv object, print file:line and the citations in its docstring.

Question: which public objects implement a literature method, and what paper does each cite?
Method: import temporalcv (editable install at 55b87d9), walk __all__ plus public subpackage __all__,
and print the docstring's References section (or author-year matches) with source file:line.
No randomness.
"""

from __future__ import annotations

import importlib
import inspect
import re

MODULES = [
    "temporalcv",
    "temporalcv.inference",
    "temporalcv.metrics",
    "temporalcv.metrics.event",
    "temporalcv.statistical_tests",
    "temporalcv.bagging",
]
YEAR = re.compile(r"[A-Z][A-Za-z\-]+.{0,60}?\(?(19[5-9]\d|20[0-2]\d)\)?")


def references(doc: str) -> list[str]:
    """Return the lines of a NumPy-style References section, or author-year lines if none."""
    lines = doc.splitlines()
    out: list[str] = []
    for i, line in enumerate(lines):
        if line.strip() == "References":
            for nxt in lines[i + 2 :]:
                if re.match(r"^\s*[A-Z][a-z]+\s*$", nxt) and nxt.strip() in {
                    "Examples",
                    "Notes",
                    "Parameters",
                    "Returns",
                    "Raises",
                    "Attributes",
                    "See",
                }:
                    break
                if nxt.strip().startswith("---"):
                    break
                if nxt.strip():
                    out.append(nxt.strip())
            return out
    return [ln.strip() for ln in lines if YEAR.search(ln)][:6]


def main() -> None:
    seen: set[int] = set()
    for modname in MODULES:
        mod = importlib.import_module(modname)
        for name in getattr(mod, "__all__", []):
            obj = getattr(mod, name, None)
            if obj is None or id(obj) in seen or not (inspect.isfunction(obj) or inspect.isclass(obj)):
                continue
            seen.add(id(obj))
            try:
                src = inspect.getsourcefile(obj) or "?"
                line = inspect.getsourcelines(obj)[1]
            except (TypeError, OSError):
                src, line = "?", 0
            src = src.split("src/temporalcv/")[-1]
            refs = references(inspect.getdoc(obj) or "")
            print(f"## {modname}.{name}  {src}:{line}")
            for r in refs[:12]:
                print(f"    {r}")


if __name__ == "__main__":
    main()
