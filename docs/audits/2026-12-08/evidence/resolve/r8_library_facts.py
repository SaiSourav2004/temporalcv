"""S2 and S12: library facts the audits disagree on.

S2: does the installed statsmodels (latest on PyPI is 0.15.0) ship a Diebold-Mariano test and a
Pesaran-Timmermann test? Gemini says "0.15 & 0.16 shipped" DM and that statsmodels lacks PT;
Claude and Codex say 0.15 has both.
S12: can a dataset name escape the checkpoint folder? The runner builds the file name with
``dataset_name.replace("/", "_").replace(" ", "_").lower()`` (compare/runner.py:378), mirrored here.
"""

import importlib.metadata as md
import inspect
import ntpath
import posixpath

import statsmodels.stats.diagnostic as diag
import statsmodels.tsa.stattools as st

print("statsmodels", md.version("statsmodels"), "| arch", md.version("arch"))
for mod, name in ((st, "diebold_mariano_test"), (diag, "pesaran_timmermann")):
    fn = getattr(mod, name, None)
    if fn is None:
        print(f"{mod.__name__}.{name}: absent")
        continue
    src = inspect.getsourcefile(fn).split("site-packages/")[-1]
    print(f"{mod.__name__}.{name}: present at {src}:{inspect.getsourcelines(fn)[1]}")


def safe_name(dataset_name: str) -> str:
    """Mirror compare/runner.py:378."""
    return dataset_name.replace("/", "_").replace(" ", "_").lower()


for name in ("../../etc/x", "..\\..\\Windows\\x", "a b/c"):
    s = safe_name(name)
    print(f"{name!r:24} -> {s!r:24} POSIX parent {posixpath.dirname(posixpath.normpath(s)) or '.'!r}"
          f" | Windows parent {ntpath.dirname(ntpath.normpath(s)) or '.'!r}")
