"""X15 (Codex DOC-06): is there no api/index page and no py-modindex, while README links /api/?

Question: Codex 05-documentation-and-examples.md:84 says the HTML has 21 API pages but no
api/index.html for the README's "Full API docs" link (README.md:185), and the homepage links
py-modindex.html, which does not exist.

Method (stdlib only, read-only): (1) docs source: list docs/api/, look for an index source, the
toctree entries in docs/index.rst, the :ref:`modindex` line, and any py:module / automodule
directive (Sphinx builds py-modindex.html only when a module is declared); (2) the README line;
(3) the local HTML build at $DOCS_HTML (a local Sphinx HTML build).

Verdict depends on: absence of an api index source and of module declarations, and the build.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

REPO = Path(os.environ.get("TEMPORALCV_REPO", Path(__file__).resolve().parents[5]))
HTML = Path(os.environ.get("DOCS_HTML", "docs/_build/html"))


def main() -> None:
    api = sorted(p.name for p in (REPO / "docs/api").iterdir())
    print(
        f"docs/api/ has {len(api)} files; index sources: {[a for a in api if a.startswith('index')]}"
    )
    idx = (REPO / "docs/index.rst").read_text().splitlines()
    toc = [line.strip() for line in idx if line.strip().startswith("api/")]
    print(f"docs/index.rst toctree api entries: {len(toc)} (first {toc[0]}, last {toc[-1]})")
    for n, line in enumerate(idx, 1):
        if "modindex" in line or "genindex" in line:
            print(f"  docs/index.rst:{n}: {line.strip()}")
    pat = re.compile(r"automodule|py:module|\.\. module::|\{module\}")
    hits = {p.name: len(pat.findall(p.read_text())) for p in (REPO / "docs/api").glob("*.md")}
    hits_rst = [p for p in (REPO / "docs").rglob("*.rst") if pat.search(p.read_text())]
    print(
        f"module-declaring directives in docs/api/*.md: {sum(hits.values())}; in docs/**/*.rst: {len(hits_rst)}"
    )
    cur = [p.name for p in (REPO / "docs/api").glob("*.md") if "currentmodule" in p.read_text()]
    print(f"files using currentmodule (does not declare a module): {cur}")
    readme = (REPO / "README.md").read_text().splitlines()
    print(f"README.md:185: {readme[184].strip()}")

    print(f"local build: {HTML}")
    pages = sorted(p.name for p in (HTML / "api").glob("*.html"))
    print(
        f"  api/*.html pages: {len(pages)}; api/index.html exists: {(HTML / 'api/index.html').exists()}"
    )
    print(f"  py-modindex.html exists: {(HTML / 'py-modindex.html').exists()}")
    print(f"  genindex.html exists: {(HTML / 'genindex.html').exists()}")
    home = (HTML / "index.html").read_text()
    print(
        f"  index.html links to py-modindex.html: {home.count('href="py-modindex.html"')} time(s)"
    )


if __name__ == "__main__":
    main()
