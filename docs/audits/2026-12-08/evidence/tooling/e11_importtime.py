"""E11: what does a bare `import temporalcv` cost, and which heavy packages does it load?

Question: G (03:76-81) says `import temporalcv` eagerly loads statsmodels and pandas and that a
slimmer core would import ~5x faster. How long does the import take, what dominates it, and is
each heavy package in sys.modules afterwards? No randomness. Method: run
`python -I -X importtime -c "import temporalcv"` in fresh subprocesses (one discarded warm-up,
then 3 timed runs) with bytecode redirected to a staging pycache prefix, so nothing is written
into the repository. Times are wall-clock on a shared 128-core machine and vary between runs;
the verdict depends on the order of magnitude and on which packages appear, not on exact ms.
"""

import os
import resource
import statistics
import subprocess
import sys
from pathlib import Path

PY = sys.executable  # run it with $PY
ST = Path(os.environ["WORK"])
PREFIX = ["-I", "-X", f"pycache_prefix={ST / 'pyc313'}"]
HEAVY = ["statsmodels", "pandas", "matplotlib", "sklearn", "scipy", "arch", "patsy", "numpy"]
RUNS = 3
# Proxy for a statsmodels/pandas-free core (G 03:81): the third-party modules that temporalcv
# imports at module level apart from statsmodels and pandas (see e11_who_imports.out).
SLIM = "import numpy, scipy.stats, sklearn.base, sklearn.model_selection"
# Same numpy/scipy/sklearn versions as dev313, but no statsmodels and no pandas installed
# (sklearn 1.9.1 imports pandas whenever it is installed: sklearn/utils/fixes.py:18-21).
PY_NOPANDAS = str(ST / "venvs/e11nopandas/bin/python")

Rows = dict[str, tuple[int, int, int]]  # module -> (self_us, cumulative_us, depth)
CPU: dict[str, float] = {}  # run tag -> user+sys CPU seconds of the child interpreter


def importtime_run(tag: str, code: str = "import temporalcv", py: str = PY) -> Rows:
    """Run one importtime subprocess; keep its log; return the parsed rows."""
    cmd = [py, *PREFIX, "-X", "importtime", "-c", code]
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    CPU[tag] = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    (ST / f"e11_importtime_{tag}.log").write_text(proc.stderr)
    rows: Rows = {}
    for line in proc.stderr.splitlines():
        if not line.startswith("import time:") or "self [us]" in line:
            continue
        self_us, cum_us, raw = line.removeprefix("import time:").split("|")
        depth = (len(raw) - len(raw.lstrip()) - 1) // 2
        rows[raw.strip()] = (int(self_us), int(cum_us), depth)
    return rows


def root_total_ms(rows: Rows) -> float:
    """Sum of cumulative times of the root (depth 0) imports = the whole statement's cost."""
    return sum(cum for _, cum, depth in rows.values() if depth == 0) / 1e3


def heavy_in_sys_modules() -> str:
    code = (
        "import sys, temporalcv; "
        f"print({{m: m in sys.modules for m in {HEAVY!r}}}); "
        "print('modules loaded:', len(sys.modules)); "
        "print('temporalcv from', temporalcv.__file__)"
    )
    return subprocess.run([PY, *PREFIX, "-c", code], capture_output=True, text=True).stdout


def loaded(py: str, code: str, mod: str) -> str:
    check = f"{code}; import sys; print({mod!r} in sys.modules, len(sys.modules))"
    out = subprocess.run([py, *PREFIX, "-c", check], capture_output=True, text=True).stdout
    present, count = out.split()
    return f"{present}; modules loaded: {count}"


def main() -> None:
    print(f"load average at start: {open('/proc/loadavg').read().split()[:3]}")
    variants = {"tcv": ("import temporalcv", PY), "slim": (SLIM, PY), "nopandas": (SLIM, PY_NOPANDAS)}
    for tag, (code, py) in variants.items():
        importtime_run(f"{tag}_warmup", code, py)
    rows: dict[str, list[Rows]] = {tag: [] for tag in variants}
    for i in range(RUNS):  # interleaved, so load changes hit every variant alike
        for tag, (code, py) in variants.items():
            rows[tag].append(importtime_run(f"{tag}{i + 1}", code, py))
    print(f"load average at end:   {open('/proc/loadavg').read().split()[:3]}")

    runs = rows["tcv"]
    totals = [root_total_ms(r) for r in runs]
    tot = statistics.mean(totals)
    print(f"\n`import temporalcv`, cumulative ms over {RUNS} runs: "
          + ", ".join(f"{t:.0f}" for t in totals) + f"; median {statistics.median(totals):.0f}")
    print("Child CPU time (user+sys, whole interpreter incl. startup), s:")
    for tag in variants:
        cpu = [CPU[f"{tag}{i + 1}"] for i in range(RUNS)]
        print(f"  {tag:>9}: " + ", ".join(f"{c:.2f}" for c in cpu)
              + f"; median {statistics.median(cpu):.2f}")
    med = {t: statistics.median(CPU[f"{t}{i + 1}"] for i in range(RUNS)) for t in variants}
    print(f"  CPU-time ratio temporalcv/proxy: dev313 {med['tcv'] / med['slim']:.2f}, "
          f"no-pandas venv {med['tcv'] / med['nopandas']:.2f}")

    names = set.intersection(*(set(r) for r in runs))
    mean_cum = {n: statistics.mean(r[n][1] for r in runs) / 1e3 for n in names}
    print("\n15 largest cumulative imports (mean of 3 runs, ms; share of the mean total):")
    for name, ms in sorted(mean_cum.items(), key=lambda kv: -kv[1])[:15]:
        print(f"  {ms:8.1f}  {100 * ms / tot:5.1f}%  {name}")

    by_pkg: dict[str, float] = {}
    for r in runs:
        for name, (self_us, _, _) in r.items():
            pkg = name.split(".")[0]
            by_pkg[pkg] = by_pkg.get(pkg, 0.0) + self_us / 1e3 / RUNS
    print("\nSelf time summed over every module of a top-level package (mean of 3 runs, ms):")
    for pkg, ms in sorted(by_pkg.items(), key=lambda kv: -kv[1])[:12]:
        print(f"  {ms:8.1f}  {100 * ms / tot:5.1f}%  {pkg}")

    for tag, label in [("slim", "dev313 (pandas installed)"), ("nopandas", "e11nopandas")]:
        code, py = variants[tag]
        slim = [root_total_ms(r) for r in rows[tag]]
        ratio = statistics.median(totals) / statistics.median(slim)
        print(f"\nProxy `{SLIM}` in {label}: cumulative ms "
              + ", ".join(f"{t:.0f}" for t in slim)
              + f"; median {statistics.median(slim):.0f}"
              + f"; pandas in sys.modules: {loaded(py, code, 'pandas')}"
              + f"; ratio temporalcv/proxy (medians) = {ratio:.1f}")

    print("\nAfter a bare `import temporalcv`:")
    print(heavy_in_sys_modules())
    print(f"driver python {sys.version.split()[0]}; child interpreter: {PY}")


if __name__ == "__main__":
    main()
