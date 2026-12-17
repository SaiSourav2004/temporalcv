"""X15b (Codex DOC-06, live side): what do the hosted docs return for the README's API link?

Question: Codex could not reach Read the Docs (HTTP 403 to automated requests). This checks the
README's /en/latest/api/ link, py-modindex.html, and a known API page as a control, on Read the
Docs and on GitHub Pages. HTTP status after redirects; a 4xx is reported, not raised.

Verdict depends on: 404 for the api/ landing and py-modindex while the control page returns 200.
"""

from __future__ import annotations

import urllib.error
import urllib.request

URLS = [
    "https://temporalcv.readthedocs.io/en/latest/api/",
    "https://temporalcv.readthedocs.io/en/latest/api/index.html",
    "https://temporalcv.readthedocs.io/en/latest/py-modindex.html",
    "https://temporalcv.readthedocs.io/en/latest/api/gates.html",
    "https://brandon-behring.github.io/temporalcv/api/index.html",
    "https://brandon-behring.github.io/temporalcv/py-modindex.html",
    "https://brandon-behring.github.io/temporalcv/api/gates.html",
]


def status(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "docs-link-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return f"{resp.status} (final {resp.geturl()})"
    except urllib.error.HTTPError as exc:
        return f"{exc.code}"
    except urllib.error.URLError as exc:
        return f"error: {exc.reason}"


if __name__ == "__main__":
    for u in URLS:
        print(f"{status(u):<60} {u}")
