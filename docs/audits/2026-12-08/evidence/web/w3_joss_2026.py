"""W3: How do single-author JOSS papers published in 2026 handle research impact and AI use?

Question: among JOSS papers published in 2026 with exactly one author, which contain an
"AI usage disclosure" section and a "Research impact statement" section, and what do those
sections say?

Data: Crossref REST API (prefix 10.21105, publication year 2026) for the list of papers and
their authors; the published JATS file of each single-author paper from the public
openjournals/joss-papers repository (joss.NNNNN/paper.jats). Fetched 2026-12-08; JATS files
are cached in downloads/joss/jats/. No randomness.

Single authorship on the paper is used as a proxy for a solo maintainer; the chosen examples
are then checked against their repositories' contributor lists separately.
"""

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html import unescape
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "downloads") / "joss"
UA = {"User-Agent": "audit-script/1.0 (read-only literature check)"}
CROSSREF = (
    "https://api.crossref.org/works?filter=prefix:10.21105,from-pub-date:2026-01-01,"
    "until-pub-date:2026-12-31,type:journal-article&rows=1000&select=DOI,title,author,published"
    "&cursor={}"
)
JATS = (
    "https://raw.githubusercontent.com/openjournals/joss-papers/master/"
    "joss.{0}/paper.jats/10.21105.joss.{0}.jats"
)
SEC_RE = re.compile(r"<sec[^>]*>\s*<title>(.*?)</title>(.*?)</sec>", re.S)


def get(url: str) -> bytes | None:
    """GET a URL; return None (and say so) on HTTP or network errors."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return r.read()
    except (urllib.error.HTTPError, urllib.error.URLError) as exc:
        print(f"  fetch failed {url}: {exc}")
        return None


def crossref_2026() -> list[dict]:
    """Return every Crossref JOSS record published in 2026 (cursor pagination)."""
    items: list[dict] = []
    cursor = "*"
    while True:
        body = get(CROSSREF.format(urllib.parse.quote(cursor)))
        if body is None:
            raise RuntimeError("Crossref listing failed; cannot continue")
        msg = json.loads(body)["message"]
        items.extend(msg["items"])
        if not msg["items"] or len(items) >= msg["total-results"]:
            return items
        cursor = msg["next-cursor"]
        time.sleep(1)


def text(xml: str) -> str:
    """Strip tags and collapse whitespace."""
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", xml))).strip()


def sections(jats: str) -> dict[str, str]:
    """Map lower-cased top-level section titles to their plain text."""
    return {text(t).lower(): text(b) for t, b in SEC_RE.findall(jats)}


def main() -> None:
    (OUT / "jats").mkdir(parents=True, exist_ok=True)
    items = crossref_2026()
    items = [i for i in items if "/joss." in i["DOI"]]  # drop JOSE and JCON records
    solo = [i for i in items if len(i.get("author", [])) == 1]
    print(
        f"Crossref JOSS (joss.*) records published in 2026: {len(items)}; "
        f"single-author: {len(solo)}"
    )
    with_ai, with_both = [], []
    for it in sorted(solo, key=lambda x: x["DOI"]):
        num = it["DOI"].split("joss.")[-1]
        cache = OUT / "jats" / f"{num}.jats"
        if not cache.exists():
            body = get(JATS.format(num))
            if body is None:
                continue
            cache.write_bytes(body)
            time.sleep(0.3)
        secs = sections(cache.read_text(errors="replace"))
        ai = [k for k in secs if "ai usage" in k or "use of ai" in k or "generative ai" in k]
        ri = [k for k in secs if "research impact" in k]
        if ai:
            with_ai.append(it)
        if ai and ri:
            with_both.append((it, secs, ai[0], ri[0]))
    print(f"single-author 2026 papers with an AI-usage section: {len(with_ai)}; "
          f"with both AI-usage and research-impact sections: {len(with_both)}")
    for it, secs, ai, ri in with_both:
        a = it["author"][0]
        date = "-".join(str(x) for x in it["published"]["date-parts"][0])
        print(f"\n=== https://doi.org/{it['DOI']}  published {date}  "
              f"author {a.get('given', '')} {a.get('family', '')}")
        print(f"title: {it['title'][0]}")
        print(f"[{ri}] {secs[ri][:1500]}")
        print(f"[{ai}] {secs[ai][:1500]}")


if __name__ == "__main__":
    main()
