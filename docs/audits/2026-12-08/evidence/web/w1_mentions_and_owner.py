"""W1 (supplement): What do the lowercase 'temporalcv' mentions say, and which owner repos use it?

Question: (a) in the non-owner files that w1_gh_code_search.py cached as MENTIONS, is the word
the package temporalcv (a link to its docs, a citation, adapted code) or something else (a
substring of another name, a module of the same name, OCR noise)? (b) which of the owner's
public repositories declare temporalcv in a dependency file or import it?

Data: (a) the files cached in downloads/ghcode/ by w1_gh_code_search.py; (b) the GitHub
contents API (read-only) for each public non-fork repository of the owner, run 2026-12-08.
The owner's dependency-graph SBOM endpoint returned 404 for every repository, so dependency
files are read directly. No randomness.
"""

import base64
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

DL = Path(sys.argv[1] if len(sys.argv) > 1 else "downloads")
OWNER = "brandon-behring"
WORD = re.compile(r".{0,70}(?<![A-Za-z0-9_])temporalcv(?![A-Za-z0-9_]).{0,70}")
DEP_FILES = ["pyproject.toml", "requirements.txt", "setup.cfg", "setup.py", "environment.yml"]


def gh_json(path: str) -> dict | list | None:
    """Read-only `gh api` GET; None if the resource does not exist."""
    res = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=False)
    if res.returncode != 0:
        if "404" in res.stderr:
            return None
        raise RuntimeError(f"gh api {path}: {res.stderr.strip()[:160]}")
    return json.loads(res.stdout)


def mentions() -> None:
    """Print each whole-word 'temporalcv' occurrence in cached non-owner files."""
    print("== (a) whole-word 'temporalcv' in cached non-owner files")
    for f in sorted((DL / "ghcode").iterdir()):
        if f.name.startswith(OWNER + "__"):
            continue
        hits = [m.group(0) for m in WORD.finditer(f.read_text(errors="replace"))]
        if hits:
            print(f"  {f.name.split('__')[0]}/{f.name.split('__')[1]} ({len(hits)} hits)")
            for h in hits[:3]:
                print(f"      ...{h.strip()}...")


def owner_repos() -> None:
    """Print each owner repository whose root dependency files name temporalcv."""
    repos = gh_json(f"users/{OWNER}/repos?per_page=100&type=owner") or []
    public = sorted((r for r in repos if not r["private"] and not r["fork"]), key=lambda r: r["name"])
    print(f"\n== (b) owner's public non-fork repositories: {len(public)}")
    for r in public:
        found = []
        for name in DEP_FILES:
            data = gh_json(f"repos/{OWNER}/{r['name']}/contents/{quote(name)}")
            if not isinstance(data, dict) or "content" not in data:
                continue
            text = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
            for line in text.splitlines():
                if re.search(r"(?<![A-Za-z0-9_])temporalcv(?![A-Za-z0-9_])", line, re.I):
                    found.append(f"{name}: {line.strip()[:90]}")
        if found and r["name"] != "temporalcv":
            print(f"  {r['name']} (pushed {r['pushed_at'][:10]}):")
            for x in found:
                print(f"      {x}")
    print("  (repositories not listed declare no temporalcv in the files checked: "
          f"{', '.join(DEP_FILES)})")


def main() -> None:
    mentions()
    owner_repos()


if __name__ == "__main__":
    main()
