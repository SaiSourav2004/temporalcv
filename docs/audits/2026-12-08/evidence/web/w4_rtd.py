"""W4: Which temporalcv version do the Read the Docs `stable` and `latest` URLs actually serve?

Question: (1) what does RTD's API say `stable` and `latest` point at; (2) which build produced
the HTML actually served; (3) why do builds fail; (4) how many Sphinx warnings, and how many
`myst.xref_missing`, does each recent build log show?

Data: public RTD API v3 (project, versions, builds) and v2 (per-build commands and output),
the served HTML response headers, and the served `_static/documentation_options.js`, all
fetched on 2026-12-08 into downloads/. The script downloads the v2 JSON for every build that it
has not saved yet. No randomness; no seed needed.

The verdict depends on matching the served pages' Last-Modified time and Sphinx VERSION string
to a specific successful build, not on the version metadata alone: RTD keeps serving the last
successful build when newer builds fail.
"""

import json
import re
import subprocess
import sys
import time
from pathlib import Path

DL = Path(sys.argv[1] if len(sys.argv) > 1 else "downloads")
API2 = "https://readthedocs.org/api/v2/build/{}/"
WARN_RE = re.compile(r"WARNING: .*")
TAG_RE = re.compile(r"\[([a-z_]+\.[a-z_]+)\]\s*$")


def build_json(build_id: int) -> dict | None:
    """Return the v2 JSON for one build, downloading it if needed; None (reported) on failure."""
    path = DL / f"rtd_build_v2_{build_id}.json"
    for attempt in range(4):
        if not path.exists():
            time.sleep(45 * attempt + 10)  # readthedocs.org answers bursts with HTTP 429
            subprocess.run(
                ["curl", "-sS", "-A", "audit-script/1.0", API2.format(build_id),
                 "-o", str(path)],
                check=True,
            )
        try:
            return json.loads(path.read_text())
        except json.JSONDecodeError:
            path.unlink()  # e.g. a Cloudflare challenge page instead of JSON
    print(f"  !! build {build_id}: could not download valid JSON after 4 attempts (skipped)")
    return None


def sphinx_summary(cmd: dict) -> tuple[str, list[str]]:
    """Return the builder name and the WARNING lines of one sphinx command."""
    m = re.search(r"-b (\w+)", cmd["command"])
    return (m.group(1) if m else "?"), WARN_RE.findall(cmd.get("output", ""))


def describe_build(b: dict) -> None:
    """Print commit, result, failing command and warning counts for one build."""
    d = build_json(b["id"])
    if d is None:
        return
    print(f"\nbuild {b['id']} version={b['version']} commit={d['commit'][:7]} "
          f"created={b['created'][:19]} success={d['success']}")
    for cmd in d["commands"]:
        if "sphinx" not in cmd["command"] or "-b" not in cmd["command"]:
            if cmd["exit_code"] != 0:
                print(f"  FAILED exit={cmd['exit_code']}: {cmd['command'][:90]}")
            continue
        builder, warns = sphinx_summary(cmd)
        sv = re.search(r"Running Sphinx v([\d.]+)", cmd.get("output", ""))
        mv = re.search(r"myst v([\d.]+)", cmd.get("output", ""))
        tags: dict[str, int] = {}
        for w in warns:
            t = TAG_RE.search(w)
            key = t.group(1) if t else "untagged"
            tags[key] = tags.get(key, 0) + 1
        flag = "-W " if " -W " in cmd["command"] else ""
        print(f"  sphinx {flag}-b {builder}: exit={cmd['exit_code']} sphinx={sv and sv.group(1)} "
              f"myst={mv and mv.group(1)} warnings={len(warns)} by_tag={tags}")
        if cmd["exit_code"] != 0 or builder == "html":
            for w in sorted(set(warns))[:5]:
                print(f"      {w[:150]}")


def main() -> None:
    versions = json.loads((DL / "rtd_projects_temporalcv_versions__limit_100.json").read_text())
    print("Active versions (API v3):")
    for v in versions["results"]:
        if v["active"]:
            print(f"  slug={v['slug']} ref={v.get('ref')} identifier={v['identifier'][:12]} "
                  f"type={v['type']} built={v['built']}")
    proj = json.loads((DL / "rtd_projects_temporalcv_.json").read_text())
    print(f"Project repository URL: {proj['repository']['url']}")

    builds = json.loads((DL / "rtd_builds_all.json").read_text())["results"]
    print(f"\nBuilds listed: {len(builds)}")
    for slug in ("stable", "latest"):
        mine = [b for b in builds if b["version"] == slug]
        ok = [b for b in mine if b["success"]]
        print(f"  {slug}: {len(mine)} builds, last attempt {mine[0]['created'][:19]} "
              f"commit {mine[0]['commit'][:7]} success={mine[0]['success']}; "
              f"last SUCCESS {ok[0]['created'][:19]} finished {ok[0]['finished'][:19]} "
              f"commit {ok[0]['commit'][:7]}")
        n_fail = 0
        for b in mine:
            if b["success"]:
                break
            n_fail += 1
        print(f"     consecutive failed builds since last success: {n_fail}")

    for slug in ("stable", "latest"):
        hdr = (DL / f"rtd_page_{slug}.headers").read_text()
        lm = re.search(r"(?im)^last-modified: (.*)$", hdr)
        js = (DL / f"rtd_docopts_{slug}.js").read_text()
        ver = re.search(r"VERSION: '([^']*)'", js)
        print(f"\nServed /en/{slug}/: Last-Modified={lm and lm.group(1).strip()} "
              f"Sphinx VERSION={ver and ver.group(1)}")

    print("\nPer-build detail (every build since 2026-04-29):")
    for b in builds:
        if b["created"] >= "2026-04-29":
            describe_build(b)


if __name__ == "__main__":
    main()
