"""W5: Do the papers that the X and G audits cite exist, and who wrote them?

Question: for each cited arXiv id or DOI, what are the registered title, authors, date, venue
and abstract? The abstract is printed so the claimed use can be checked against it by reading.

Data: arXiv export API (Atom) and the Crossref REST API, queried on 2026-12-08; raw responses
saved under downloads/papers/. No randomness.

The verdict for each citation depends on whether the registry's title and authors match what
the audit wrote, and whether the abstract supports the use the audit makes of the paper.
"""

import json
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "downloads") / "papers"
UA = {"User-Agent": "audit-script/1.0 (read-only citation check)"}
ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV = {
    "2510.13654": "G07:49 Meyer, Kaltenpoth, Zalipski & Mueller (2025) TSFM leakage",
    "2606.28670": "G07:50 Carriero, Pettenuzzo & Shekhar (2026) MACROCAST",
    "2605.26161": "G07:51 TSFMAudit (May 2026)",
    "2605.07404": "G07:77 self-normalized multistep CPA (May 2026)",
    "2410.10393": "G07:48 Aksu, Woo, Sahoo et al. (2024) GIFT-Eval",
    "2510.04318": "temporalcv .tracking/technical_debt.yaml:76 TD-005 'self-normalized DM'; "
    "G07:16 says it is Gauthier, Bach & Jordan (2025) on conformal coverage",
}
DOIS = {
    "10.1155/er/4433079": "X07:111 Jeon et al. (Oct 9 2026) decomposition leakage",
    "10.1002/for.70150": "X07:122 Grant, Mrazik & Satchell (Mar 22 2026) joint multi-horizon",
    "10.3390/forecast8060124": "X07:124 Saleem et al. (Dec 3 2026) forecast-origin phase",
}


def get(url: str) -> bytes | None:
    """GET a URL; print and return None on failure."""
    time.sleep(3)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return r.read()
    except (urllib.error.HTTPError, urllib.error.URLError) as exc:
        print(f"  fetch failed {url}: {exc}")
        return None


def clean(s: str | None) -> str:
    """Collapse whitespace and drop JATS tags."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def show_arxiv() -> None:
    """Print title, authors, dates and abstract for each arXiv id."""
    body = get("https://export.arxiv.org/api/query?id_list=" + ",".join(ARXIV) + "&max_results=20")
    if body is None:
        return
    (OUT / "arxiv.xml").write_bytes(body)
    for e in ET.fromstring(body).findall(f"{ATOM}entry"):
        aid = e.findtext(f"{ATOM}id", "").rsplit("/", 1)[-1]
        key = re.sub(r"v\d+$", "", aid)
        authors = [a.findtext(f"{ATOM}name", "") for a in e.findall(f"{ATOM}author")]
        print(f"\n=== arXiv:{aid}   [cited as: {ARXIV.get(key, '?')}]")
        print(f"title: {clean(e.findtext(f'{ATOM}title'))}")
        print(f"authors ({len(authors)}): {', '.join(authors)}")
        print(f"published: {e.findtext(f'{ATOM}published')}  updated: {e.findtext(f'{ATOM}updated')}")
        cats = [c.get("term") for c in e.findall(f"{ATOM}category")]
        print(f"categories: {cats}  journal_ref: "
              f"{e.findtext('{http://arxiv.org/schemas/atom}journal_ref')}")
        print(f"abstract: {clean(e.findtext(f'{ATOM}summary'))}")


def show_crossref() -> None:
    """Print Crossref metadata and abstract (when deposited) for each DOI."""
    for doi, cited in DOIS.items():
        body = get(f"https://api.crossref.org/works/{doi}")
        print(f"\n=== doi:{doi}   [cited as: {cited}]")
        if body is None:
            continue
        (OUT / f"crossref_{doi.replace('/', '_')}.json").write_bytes(body)
        m = json.loads(body)["message"]
        authors = [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in m.get("author", [])]
        pub = m.get("published", {}).get("date-parts", [[None]])[0]
        print(f"title: {clean((m.get('title') or [''])[0])}")
        print(f"authors ({len(authors)}): {', '.join(authors)}")
        print(f"venue: {(m.get('container-title') or [''])[0]}  vol={m.get('volume')} "
              f"issue={m.get('issue')} article={m.get('article-number') or m.get('page')}")
        online = m.get("published-online", {}).get("date-parts", [[None]])[0]
        print(f"published: {pub}  published-online: {online}  type: {m.get('type')}")
        print(f"abstract: {clean(m.get('abstract')) or '(none deposited with Crossref)'}")


def meyer_fulltext() -> None:
    """G07:49 says Meyer et al. list three leakage kinds incl. 'temporal hindsight bias'.

    Count the terms in the arXiv HTML full text (v3) and print the sentence naming the kinds.
    """
    body = get("https://arxiv.org/html/2510.13654v3")
    print("\n=== full-text check, arXiv:2510.13654v3 HTML")
    if body is None:
        return
    (OUT / "meyer_2510.13654v3.html").write_bytes(body)
    txt = clean(body.decode("utf-8", errors="replace"))
    for kw in ("hindsight", "spatiotemporal", "sibling", "direct information leakage",
               "indirect information leakage"):
        print(f"  {kw!r}: {len(re.findall(re.escape(kw), txt, re.I))} occurrences")
    m = re.search(r"We identify two such sources.{0,420}", txt)
    print(f"  sentence: {m.group(0) if m else 'NOT FOUND'}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    show_arxiv()
    show_crossref()
    meyer_fulltext()


if __name__ == "__main__":
    main()
