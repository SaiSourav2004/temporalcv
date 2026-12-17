"""W4 (supplement): Which version does the GitHub Pages copy of the docs serve?

Question: the audits say GitHub Pages is rebuilt from main on every push. What Sphinx VERSION
string and Last-Modified time does it serve, and which docs workflow run last succeeded?

Data: https://brandon-behring.github.io/temporalcv/ (HTTP headers and
_static/documentation_options.js) and the public Actions runs of the docs workflow, read-only,
2026-12-08. No randomness.
"""

import json
import re
import subprocess
import urllib.request

BASE = "https://brandon-behring.github.io/temporalcv/"
UA = {"User-Agent": "audit-script/1.0"}


def head_and_body(url: str) -> tuple[dict[str, str], str]:
    """GET a URL and return (headers, text)."""
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return dict(r.headers), r.read().decode("utf-8", errors="replace")


def main() -> None:
    hdr, _ = head_and_body(BASE)
    _, js = head_and_body(BASE + "_static/documentation_options.js")
    ver = re.search(r"VERSION: '([^']*)'", js)
    print(f"GitHub Pages {BASE}: Last-Modified={hdr.get('Last-Modified')} "
          f"Sphinx VERSION={ver and ver.group(1)}")
    res = subprocess.run(
        ["gh", "api", "repos/brandon-behring/temporalcv/actions/workflows/docs.yml/runs?per_page=5"],
        capture_output=True, text=True, check=True,
    )
    for run in json.loads(res.stdout)["workflow_runs"]:
        print(f"  docs.yml run {run['id']}: {run['created_at']} {run['head_sha'][:7]} "
              f"event={run['event']} conclusion={run['conclusion']}")
    res = subprocess.run(["gh", "api", "repos/brandon-behring/temporalcv/commits/main"],
                         capture_output=True, text=True, check=True)
    main_c = json.loads(res.stdout)
    print(f"main is at {main_c['sha'][:7]} ({main_c['commit']['committer']['date']})")
    latest_run = json.loads(
        subprocess.run(
            ["gh", "api",
             "repos/brandon-behring/temporalcv/actions/workflows/docs.yml/runs?per_page=1"],
            capture_output=True, text=True, check=True,
        ).stdout
    )["workflow_runs"][0]["id"]
    log = subprocess.run(
        ["gh", "run", "view", str(latest_run), "--repo", "brandon-behring/temporalcv", "--log"],
        capture_output=True, text=True, check=True,
    ).stdout
    log = re.sub(r"(\x1b|\^\[)\[[0-9;]*m", "", log)  # real and caret-notation ANSI codes
    print(f"\nLatest docs.yml run {latest_run} log:")
    for pat in (r"sphinx-build [^\n]*", r"Running Sphinx v[\d.]+", r"myst v[\d.]+",
                r"build (succeeded|finished)[^\n]*"):
        for m in re.finditer(pat, log):
            print(f"  {m.group(0).strip()}")
    print(f"  WARNING lines: {len(re.findall(r'WARNING:', log))}; "
          f"myst.xref_missing: {log.count('myst.xref_missing')}")


if __name__ == "__main__":
    main()
