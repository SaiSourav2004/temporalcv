"""G18: does `import temporalcv` eagerly load statsmodels and pandas?

Question: Gemini (03 §2) says `__init__.py:189,282` (the lag_selection and stationarity imports)
make `import temporalcv` load statsmodels, pandas, patsy, tzdata and python-dateutil, although
pandas is declared only as an optional extra.

Method: in a fresh interpreter, install a meta-path hook that records, for the first import of
each watched top-level package, the innermost temporalcv frame on the stack; then
`import temporalcv` and list which watched packages are in sys.modules.  A second fresh
interpreter makes statsmodels unimportable (sys.modules["statsmodels"] = None) and reports
whether `import temporalcv` still succeeds, and where it fails.

The verdict depends on: the sys.modules membership after the bare import.
"""

from __future__ import annotations

import subprocess
import sys

CHILD = r'''
import sys, traceback
WATCH = ["statsmodels", "pandas", "patsy", "dateutil", "tzdata", "scipy", "sklearn",
         "matplotlib", "numpy"]
first = {}
class Hook:
    def find_spec(self, name, path=None, target=None):
        top = name.split(".")[0]
        if top in WATCH and top not in first:
            frames = [f for f in traceback.extract_stack() if "/temporalcv/" in f.filename
                      and "/src/temporalcv/" in f.filename]
            first[top] = (f"{frames[-1].filename.split('/src/')[-1]}:{frames[-1].lineno}"
                          if frames else "(not from temporalcv)")
        return None
sys.meta_path.insert(0, Hook())
import temporalcv
print("python", sys.version.split()[0], "| temporalcv", temporalcv.__version__)
for w in WATCH:
    print(f"  {w:12s} in sys.modules: {str(w in sys.modules):5s}  first imported from: "
          f"{first.get(w, '-')}")
'''


def main() -> None:
    print("=== G18: modules loaded by a bare `import temporalcv` ===")
    out = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD], capture_output=True,
                         text=True)
    print(out.stdout.rstrip() or out.stderr)
    blocked = (
        "import sys, traceback\n"
        "sys.modules['statsmodels'] = None\n"
        "try:\n"
        "    import temporalcv\n"
        "    print('  import temporalcv succeeded with statsmodels blocked')\n"
        "except ImportError as e:\n"
        "    tb = [f for f in traceback.extract_tb(e.__traceback__) if '/src/temporalcv/' in"
        " f.filename]\n"
        "    print(f'  with statsmodels blocked: ImportError raised at '\n"
        "          f\"{tb[-1].filename.split('/src/')[-1]}:{tb[-1].lineno}: {tb[-1].line}\")\n"
    )
    out = subprocess.run([sys.executable, "-I", "-B", "-c", blocked], capture_output=True,
                         text=True)
    print(out.stdout.rstrip() or out.stderr)


if __name__ == "__main__":
    main()
