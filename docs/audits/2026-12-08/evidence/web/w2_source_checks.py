"""W2 (source): Do the tagged sources of the cited packages contain the claimed capabilities?

Question: for each capability that G 06 or X 09 attributes to a peer package, does the source
at the cited release tag define it? Checked: MAPIE 1.6.0 ACI/EnbPI update rule; Nixtla
conformalforecast 0.1.0 method classes; PUNCC 0.9.2 regression classes; skfolio 1.15.10
CombinatorialPurgedCV; arch 9.0.0 SPA/StepM/MCS; tsecon 0.6.0 Python API; aeon 1.6.0
forecasting exports and whether any splitter or conformal-interval class exists;
ConformalPrediction.jl EnbPI; conformal-tights 0.5.0 classes.

Data: raw files at the release tags from GitHub (raw.githubusercontent.com) and the GitHub
git-trees API (read-only), fetched 2026-12-08 into downloads/src/. No randomness.

The verdict depends on literal definitions (`class X`, `def f`) at the tag, not on docs.
"""

import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "downloads") / "src"
UA = {"User-Agent": "audit-script/1.0 (read-only source check)"}
RAW = "https://raw.githubusercontent.com/{}/{}/{}"
# (label, repo, ref, path, regex to print matching lines)
FILES = [
    ("MAPIE 1.6.0 TimeSeriesRegressor", "scikit-learn-contrib/MAPIE", "v1.6.0",
     "mapie/regression/time_series_regression.py",
     r"valid_methods_|new_alpha_t =|current_alpha\[alpha_0\] =|def adapt_conformal_inference"),
    ("conformalforecast 0.1.0 exports", "Nixtla/conformalforecast", "v0.1.0",
     "src/conformalforecast/__init__.py", r"^\s+\"[A-Z]\w+\",|^from \.methods"),
    ("PUNCC 0.9.2 regression", "deel-ai/puncc", "v0.9.2", "deel/puncc/regression.py",
     r"^class \w+"),
    ("skfolio 1.15.10 CPCV", "skfolio/skfolio", "v1.15.10",
     "src/skfolio/model_selection/_combinatorial.py",
     r"^class \w+|^\s+def (n_test_paths|get_path_ids)|purged_size: int|embargo_size: int"),
    ("arch 9.0.0 multiple comparison", "bashtage/arch", "v9.0.0",
     "arch/bootstrap/multiple_comparison.py", r"^class \w+"),
    ("tsecon 0.6.0 Python stubs", "cacoleman16/tsecon", "v0.6.0",
     "bindings/python/python/tsecon/__init__.pyi",
     r"^def (backtest|conformal_backtest|dm_test|cw_test|gw_test|spa_test|model_confidence_set|"
     r"mcs)\b"),
    ("aeon 1.6.0 forecasting exports", "aeon-toolkit/aeon", "v1.6.0",
     "aeon/forecasting/__init__.py", r"^\s+\"\w+\","),
    ("ConformalPrediction.jl EnbPI", "juliatrustworthyai/ConformalPrediction.jl", "v0.2.1",
     "src/conformal_models/conformal_models.jl", r"TimeSeriesRegressorEnsembleBatch"),
    ("conformal-tights 0.5.0", "superlinear-ai/conformal-tights", "v0.5.0",
     "src/conformal_tights/__init__.py", r"import|__all__|\"\w+\""),
]
TREES = [("aeon-toolkit/aeon", "v1.6.0",
          r"(?i)splitter|conformal|model_selection|naive_variance|squaring_resid")]


def fetch(repo: str, ref: str, path: str) -> str | None:
    """Download one file at a tag (cached); None with a message if it is missing."""
    dest = OUT / f"{repo.replace('/', '_')}@{ref}__{path.replace('/', '__')}"
    if not dest.exists():
        try:
            req = urllib.request.Request(RAW.format(repo, ref, path), headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                dest.write_bytes(r.read())
        except urllib.error.HTTPError as exc:
            print(f"  MISSING {repo}@{ref}:{path} (HTTP {exc.code})")
            return None
    return dest.read_text(errors="replace")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for label, repo, ref, path, pattern in FILES:
        print(f"\n== {label}: https://github.com/{repo}/blob/{ref}/{path}")
        text = fetch(repo, ref, path)
        if text is None:
            continue
        rx = re.compile(pattern)
        for n, line in enumerate(text.splitlines(), 1):
            if rx.search(line):
                print(f"  {n:5d}: {line.strip()[:110]}")
    for repo, ref, pattern in TREES:
        res = subprocess.run(["gh", "api", f"repos/{repo}/git/trees/{ref}?recursive=1"],
                             capture_output=True, text=True, check=True)
        tree = json.loads(res.stdout)
        paths = [t["path"] for t in tree["tree"]]
        hits = [p for p in paths if re.search(pattern, p)]
        print(f"\n== {repo}@{ref} tree: {len(paths)} paths, truncated={tree['truncated']}; "
              f"paths matching {pattern!r}: {len(hits)}")
        for p in hits:
            print(f"  {p}")


if __name__ == "__main__":
    main()
