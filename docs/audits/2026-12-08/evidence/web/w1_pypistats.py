"""W1: What do PyPI download counts say about temporalcv usage?

Question: how many downloads did temporalcv receive in the window pypistats keeps (about 180
days), with and without mirror traffic, and how are they spread over time, Python versions and
operating systems?

Data: JSON saved from the public pypistats.org API on 2026-12-08 into downloads/
(recent, overall, overall?mirrors=true/false, python_minor, system) and the PyPI JSON API
(release upload times). No randomness; no seed needed.

The verdict depends on how much of the total falls in the release days (2026-06-12 to
2026-06-15), when the owner's own CI and mirrors would fetch every new wheel, versus a
steady baseline afterwards.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

DL = Path(sys.argv[1] if len(sys.argv) > 1 else "downloads")
RELEASE_DAYS = {"2026-06-12", "2026-06-13", "2026-06-14", "2026-06-15"}


def load(name: str) -> dict:
    """Load one saved pypistats JSON file."""
    return json.loads((DL / name).read_text())


def by_category(rows: list[dict]) -> dict[str, dict[str, int]]:
    """Group pypistats rows into {category: {date: downloads}}."""
    out: dict[str, dict[str, int]] = defaultdict(dict)
    for r in rows:
        out[r["category"]][r["date"]] = r["downloads"]
    return out


def monthly(series: dict[str, int]) -> dict[str, int]:
    """Sum a {date: n} series by YYYY-MM."""
    out: dict[str, int] = defaultdict(int)
    for d, n in series.items():
        out[d[:7]] += n
    return dict(sorted(out.items()))


def main() -> None:
    recent = load("pypistats_recent.json")["data"]
    print("recent (pypistats, excludes mirrors):", recent)

    overall = by_category(load("pypistats_overall.json")["data"])
    for cat in ("with_mirrors", "without_mirrors"):
        s = overall[cat]
        dates = sorted(s)
        total = sum(s.values())
        rel = sum(n for d, n in s.items() if d in RELEASE_DAYS)
        print(f"\n{cat}: {dates[0]}..{dates[-1]}  days with data={len(dates)}  total={total}")
        print(f"  release days {sorted(RELEASE_DAYS)}: {rel} ({rel / total:.1%})")
        print(f"  all other days: {total - rel}")
        print("  by month:", monthly(s))
        top = sorted(s.items(), key=lambda kv: -kv[1])[:8]
        print("  top days:", top)
    wm, wo = sum(overall["with_mirrors"].values()), sum(overall["without_mirrors"].values())
    print(f"\nmirror share = (with - without)/with = {(wm - wo) / wm:.1%}")

    post = {d: n for d, n in overall["without_mirrors"].items() if d >= "2026-07-01"}
    print(f"\nwithout_mirrors since 2026-07-01: total={sum(post.values())} "
          f"over {len(post)} days with any download")
    print("  daily values since 2026-07-01:", sorted(post.items()))

    for name in ("pypistats_python_minor.json", "pypistats_system.json"):
        cats = by_category(load(name)["data"])
        tot = {c: sum(v.values()) for c, v in cats.items()}
        print(f"\n{name}: totals by category {dict(sorted(tot.items(), key=lambda kv: -kv[1]))}")
        post_tot = {c: sum(n for d, n in v.items() if d >= "2026-07-01") for c, v in cats.items()}
        print(f"  since 2026-07-01: {dict(sorted(post_tot.items(), key=lambda kv: -kv[1]))}")

    pypi = json.loads((DL / "pypi_temporalcv.json").read_text())
    print("\nPyPI releases (first file upload time):")
    for v, files in pypi["releases"].items():
        print(f"  {v}: {files[0]['upload_time'] if files else 'no files'}")


if __name__ == "__main__":
    main()
