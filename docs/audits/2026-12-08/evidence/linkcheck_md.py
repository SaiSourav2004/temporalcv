"""Check relative links and #anchors in the Claude audit files.

Checks the underscore-named files (``NN_name.md``) and ``evidence/README.md``. A relative link must
resolve to an existing file or folder; an ``#anchor`` into a Markdown file must match one of its
headings, slugged the way GitHub does. External links (http, mailto) are not fetched.

Usage: ``python3 linkcheck_md.py docs/audits/2026-12-08``. Exit code 1 if any problem is found.
"""

import pathlib
import re
import sys


def slug(heading: str) -> str:
    """Return the GitHub-style anchor for a heading, e.g. ``slug("1. A b") == "1-a-b"``."""
    text = heading.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors_of(path: pathlib.Path) -> set[str]:
    """Return the anchors of every heading in a Markdown file."""
    return {slug(m.group(1)) for m in re.finditer(r"^#+ (.+)$", path.read_text(), re.M)}


def check(root: pathlib.Path) -> int:
    """Print each broken link under ``root`` and return the number found."""
    files = sorted(p for p in root.glob("*.md") if re.match(r"\d\d_", p.name))
    files += [p for p in [root / "evidence" / "README.md"] if p.exists()]
    bad = 0
    for page in files:
        text = re.sub(r"```.*?```", "", page.read_text(), flags=re.S)  # skip fenced code
        for match in re.finditer(r"\]\(([^)\s]+)\)", text):
            target = match.group(1)
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            name, _, anchor = target.partition("#")
            dest = (page.parent / name).resolve() if name else page
            if not dest.exists():
                print(f"{page.relative_to(root)}: missing file -> {target}")
                bad += 1
                continue
            if anchor and dest.suffix == ".md" and anchor not in anchors_of(dest):
                print(f"{page.relative_to(root)}: missing anchor -> {target}")
                bad += 1
    print(f"checked {len(files)} files; {bad} problems")
    return bad


if __name__ == "__main__":
    sys.exit(1 if check(pathlib.Path(sys.argv[1])) else 0)
