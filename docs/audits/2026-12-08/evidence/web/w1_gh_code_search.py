"""W1: Which public GitHub repositories import temporalcv?

Question: does any public repository outside the owner's accounts import temporalcv, and which
of the owner's own public repositories depend on it?

Data: GitHub's REST code search (the legacy, token-based index behind `gh search code`), the
contents API and the dependency-graph SBOM API, all read-only, run on 2026-12-08. The index
matches tokens case-insensitively, so a hit on "temporalcv" also returns classes named
TemporalCV. Each candidate file is therefore fetched (cached under downloads/ghcode/) and
checked with a regular expression for a real import or requirement line. No randomness.

The verdict depends on (a) how many fetched files contain `import temporalcv`,
`from temporalcv... import` or a requirement line, and (b) whether the code-search index covers
the owner's own repository at all; if it does not, a zero count is weak evidence.
"""

import base64
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "downloads")
CACHE = OUT / "ghcode"
OWNER = "brandon-behring"
OWNERS = {OWNER, "brandonmbehring-dev"}
IMPORT_RE = re.compile(r"(?m)^\s*(import\s+temporalcv\b|from\s+temporalcv(\.[\w.]+)?\s+import\b)")
# A whole line that is a lowercase requirement spec, e.g. `temporalcv>=2.3` or `"temporalcv",`.
DEP_RE = re.compile(r"(?m)^\s*[\"']?temporalcv(\[[\w,\s]+\])?\s*([<>=!~]=?\s*[\w.*]+)?[\"']?,?\s*$")
QUERIES = [
    "import temporalcv",
    "from temporalcv",
    "temporalcv language:python",
    "temporalcv extension:txt",
    "temporalcv extension:toml",
    "temporalcv extension:ipynb",
    f"temporalcv repo:{OWNER}/temporalcv",
]


def gh_json(args: list[str]) -> dict | list:
    """Run a read-only `gh api` call and return parsed JSON; raise on failure."""
    res = subprocess.run(["gh", "api", *args], capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"gh api {args[-1]} failed: {res.stderr.strip()[:200]}")
    return json.loads(res.stdout)


def search(query: str, max_pages: int = 3) -> tuple[int, list[dict]]:
    """Run one code search with text matches; sleep to respect the 10/min code-search limit."""
    items: list[dict] = []
    total = 0
    for page in range(1, max_pages + 1):
        time.sleep(7)
        data = gh_json(
            [
                "-H",
                "Accept: application/vnd.github.text-match+json",
                f"search/code?q={quote(query)}&per_page=100&page={page}",
            ]
        )
        total = data["total_count"]
        items.extend(data["items"])
        if len(items) >= total or not data["items"]:
            break
    return total, items


def fetch(repo: str, path: str) -> str:
    """Fetch one file's text from the contents API, caching it on disk."""
    cached = CACHE / (repo.replace("/", "__") + "__" + path.replace("/", "__"))
    if cached.exists():
        return cached.read_text(errors="replace")
    data = gh_json([f"repos/{repo}/contents/{quote(path)}"])
    text = base64.b64decode(data.get("content", "")).decode("utf-8", errors="replace")
    cached.write_text(text)
    return text


def literal_hit(item: dict) -> bool:
    """True if any returned fragment contains lowercase 'temporalcv' (not just TemporalCV)."""
    return any("temporalcv" in m.get("fragment", "") for m in item.get("text_matches", []))


def classify(text: str) -> tuple[str, str]:
    """Return (kind, evidence line) for one file's text."""
    for kind, rx in (("IMPORTS", IMPORT_RE), ("REQUIREMENT-LINE", DEP_RE)):
        m = rx.search(text)
        if m:
            return kind, m.group(0).strip()
    for line in text.splitlines():
        if "temporalcv" in line:
            return "MENTIONS (lowercase, no import)", line.strip()[:110]
    return "TOKEN-ONLY (e.g. TemporalCV class)", ""


def owner_repos_depending() -> None:
    """List the owner's public non-fork repositories whose dependency graph names temporalcv."""
    repos = gh_json(["--paginate", f"users/{OWNER}/repos?per_page=100&type=owner"])
    public = [r for r in repos if not r["private"] and not r["fork"]]
    print(f"\n== OWNER ({OWNER}) public non-fork repositories checked via SBOM: {len(public)}")
    for r in sorted(public, key=lambda x: x["name"]):
        try:
            sbom = gh_json([f"repos/{OWNER}/{r['name']}/dependency-graph/sbom"])
        except RuntimeError as exc:
            print(f"  {r['name']}: SBOM unavailable ({str(exc)[-80:]})")
            continue
        names = {p.get("name", "").lower() for p in sbom["sbom"].get("packages", [])}
        hits = sorted(n for n in names if "temporalcv" in n)
        if hits:
            print(f"  {r['name']}: depends on {hits} (pushed {r['pushed_at'][:10]})")
    print("  (repositories not printed above have no temporalcv entry in their SBOM)")


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    seen: dict[tuple[str, str], dict] = {}
    for q in QUERIES:
        total, items = search(q)
        lit = [i for i in items if literal_hit(i)]
        print(f"query {q!r}: total_count={total} returned={len(items)} literal_lowercase={len(lit)}")
        for i in items:
            if q in ("import temporalcv", "from temporalcv") or literal_hit(i):
                seen[(i["repository"]["full_name"], i["path"])] = i
    print(f"\ncandidate files fetched and checked: {len(seen)}")
    rows = []
    for repo, path in sorted(seen):
        try:
            kind, ev = classify(fetch(repo, path))
        except RuntimeError as exc:
            kind, ev = "FETCH-ERROR", str(exc)[:120]
        rows.append((repo, path, kind, ev))
    counts: dict[str, int] = {}
    for _, _, kind, _ in rows:
        counts[kind] = counts.get(kind, 0) + 1
    print(f"classification counts: {counts}")
    print("\n== NON-OWNER files that are not TOKEN-ONLY")
    for repo, path, kind, ev in rows:
        if repo.split("/")[0] not in OWNERS and not kind.startswith("TOKEN"):
            print(f"  {kind:32s} {repo}  {path}\n      {ev}")
    owner_rows = [r for r in rows if r[0].split("/")[0] in OWNERS]
    print(f"\n== OWNER files found by code search: {len(owner_rows)}")
    real = sorted({r for r, _, k, _ in rows if k in ("IMPORTS", "REQUIREMENT-LINE")
                   and r.split("/")[0] not in OWNERS})
    print(f"\nnon-owner repositories with a real import or requirement line: {len(real)} {real}")
    owner_repos_depending()


if __name__ == "__main__":
    main()
