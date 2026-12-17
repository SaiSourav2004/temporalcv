"""W2: Do the packages, versions and JOSS DOIs that the audits cite exist?

Question: for each package and version named in G 06, X 07 and X 09, does PyPI (or CRAN) list
that release, and when was it uploaded? For each JOSS DOI, what does Crossref say it is? Which
comparable packages have a JOSS paper at all?

Data: public PyPI JSON API, the crandb mirror of CRAN metadata, and the Crossref REST API,
queried on 2026-12-08. Raw responses are saved under downloads/registry/. No randomness.

The verdict depends on exact version strings in the registries and on Crossref's title and
authors for each DOI, not on any secondary write-up.
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "downloads") / "registry"
UA = {"User-Agent": "audit-script/1.0 (read-only registry check)"}

# (PyPI name, version an audit claims or None, who claims it)
PYPI = [
    ("conformalforecast", None, "G06:14,31,41 'Nixtla conformalforecast Oct 14 2026'; X09:17 0.1.0"),
    ("puncc", "0.9.2", "G06:42"),
    ("mapie", "1.6.0", "G06:40, X09:17"),
    ("skfolio", "1.15.10", "X07:62 (G06:51 says 1.14.6-1.15+)"),
    ("arch", "9.0.0", "G06:50, X09:16"),
    ("tsecon", "0.6.0", "X09:14"),
    ("conformal-tights", "0.5.0", "G06:44"),
    ("aeon", "1.6.0", "G06:29"),
    ("riskfolio-lib", "7.4.1", "G06:53"),
    ("crepes", "0.9.1", "G06:43"),
    ("fev", "0.10.0", "G06:15,34"),
    ("statsmodels", "0.15.0", "G06:13,52"),
    ("skforecast", "0.27.0", "G06:32, X09:13"),
    ("sktime", "1.3.0", "G06:28, X07:15"),
    ("darts", "0.48.1", "G06:30, X07:16"),
    ("statsforecast", "2.1.1", "G06:31"),
    ("mlforecast", "1.1.0", "G06:31, X07:17"),
]
CRAN = [("conformalForecast", "0.2.1", "G06:60"), ("scoringutils", "2.3.0", "G06:61")]
DOIS = [
    "10.21105/joss.02704",  # G06:64, G09:82 as ConformalPrediction.jl
    "10.21105/joss.06533",  # G09:82 IKPLS
    "10.21105/joss.08661",  # G09:82 k-diagram
    "10.21105/joss.09408",  # G09:82 floatCSEP
    "10.21105/joss.10581",  # G09:82 pyhctsa
]
JOSS_QUERIES = [
    "MLJ composable machine learning Julia",  # positive control: known JOSS paper
    "pyCSEP earthquake forecast",  # positive control: known JOSS paper
    "ConformalPrediction.jl",
    "MAPIE",
    "arch",
    "skforecast",
    "sktime",
    "aeon",
    "statsforecast",
    "darts",
    "scoringutils",
    "conformal prediction",
    "time series cross-validation",
    "forecast evaluation",
]


def get_json(url: str, name: str) -> dict | None:
    """GET a URL, save the body, return parsed JSON; print and return None on any failure."""
    time.sleep(0.5)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            body = r.read()
    except urllib.error.HTTPError as exc:
        print(f"  HTTP {exc.code} for {url}")
        return None
    except urllib.error.URLError as exc:
        print(f"  network error for {url}: {exc.reason}")
        return None
    (OUT / name).write_bytes(body)
    return json.loads(body)


def check_pypi() -> None:
    """Report latest version, upload date of the claimed version, and whether it exists."""
    print("== PyPI")
    for name, claimed, who in PYPI:
        d = get_json(f"https://pypi.org/pypi/{name}/json", f"pypi_{name}.json")
        if d is None:
            print(f"  {name}: NOT ON PYPI (claimed by {who})")
            continue
        rel = d["releases"]
        latest = d["info"]["version"]

        def up(v: str) -> str:
            return rel[v][0]["upload_time"][:10] if rel.get(v) else "no files"

        line = f"  {name}: latest={latest} ({up(latest)})"
        if claimed:
            line += f"; claimed {claimed}: " + (f"EXISTS ({up(claimed)})" if claimed in rel
                                                else "NOT A RELEASE")
        line += f"; summary={d['info']['summary']!r}; home={d['info'].get('home_page') or ''}"
        urls = d["info"].get("project_urls") or {}
        src = [u for u in urls.values() if "github" in u.lower()]
        line += f"; github={src[:1]}"
        print(line + f"  [claim: {who}]")


def check_cran() -> None:
    """Report current CRAN version and whether the claimed version is in the CRAN history."""
    print("\n== CRAN (via crandb.r-pkg.org)")
    for name, claimed, who in CRAN:
        d = get_json(f"https://crandb.r-pkg.org/{name}/all", f"cran_{name}.json")
        if d is None:
            print(f"  {name}: not found (claim: {who})")
            continue
        versions = d.get("versions", {})
        latest = d.get("latest")
        when = d.get("timeline", {})
        cur = versions.get(latest, {})
        print(f"  {name}: latest={latest} ({when.get(latest, '?')[:10]}); claimed {claimed}: "
              f"{'EXISTS ' + when.get(claimed, '?')[:10] if claimed in versions else 'NOT A RELEASE'}"
              f"; authors={cur.get('Author', '')[:160]!r}  [claim: {who}]")


def check_crossref() -> None:
    """Resolve the cited DOI and search JOSS (prefix 10.21105) for comparable packages."""
    print("\n== Crossref: cited DOIs")
    for doi in DOIS:
        d = get_json(f"https://api.crossref.org/works/{doi}", f"crossref_{doi.replace('/', '_')}.json")
        if d is None:
            continue
        m = d["message"]
        authors = ", ".join(f"{a.get('given', '')} {a.get('family', '')}" for a in m.get("author", []))
        year = m.get("issued", {}).get("date-parts", [[None]])[0][0]
        print(f"  {doi}: title={m.get('title')} year={year} authors={authors[:160]}")
    print("\n== Crossref: JOSS (prefix 10.21105) title searches, top 5 each")
    for q in JOSS_QUERIES:
        url = (
            "https://api.crossref.org/works?filter=prefix:10.21105&rows=5"
            f"&select=DOI,title,issued,author&query.bibliographic={urllib.parse.quote(q)}"
        )
        d = get_json(url, f"crossref_joss_{q.replace(' ', '_').replace('.', '_')}.json")
        if d is None:
            continue
        print(f"  query {q!r}: {len(d['message']['items'])} shown")
        for it in d["message"]["items"]:
            year = it.get("issued", {}).get("date-parts", [[None]])[0][0]
            first = (it.get("author") or [{}])[0].get("family", "")
            print(f"     {it['DOI']}  {year}  {first}: {(it.get('title') or [''])[0][:110]}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    check_pypi()
    check_cran()
    check_crossref()


if __name__ == "__main__":
    main()
