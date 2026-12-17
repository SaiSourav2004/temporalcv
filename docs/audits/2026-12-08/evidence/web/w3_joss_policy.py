"""W3 (policy): What do the current JOSS submission docs require, and since when?

Question: what do docs/submitting.md and docs/paper.md in openjournals/joss say today about
research impact, AI usage disclosure, build-versus-contribute, public history and resubmission,
and in which commit did each passage first appear?

Data: the two Markdown sources at main (the same text joss.readthedocs.io renders) and their
commit history, via read-only `gh api`, 2026-12-08. No randomness.
"""

import json
import re
import subprocess

REPO = "openjournals/joss"
PASSAGES = {
    "docs/submitting.md": [
        r"Research impact:\*\*",
        r"\*\*2\. Demonstrated research impact\*\*",
        r"There \*\*must be evidence",
        r"Aspirational statements about future use",
        r"public for more than six months",
        r"resubmit in six months or more",
        r"#### AI Usage Policy",
        r"\*\*Author use:\*\*",
        r"\*\*Tool use:\*\*",
        r"\*\*The nature and scope of assistance:\*\*",
        r"\*\*Confirmation of review:\*\*",
        r"Failure to provide a complete and accurate disclosure",
        r"builds upon or extends existing software ecosystems",
        r"It is often better to have an integrated library",
        r"For single-author projects",
    ],
    "docs/paper.md": [
        r"\*\*State of the field\*\*",
        r"\*\*Research impact statement\*\*",
        r"\*\*AI usage disclosure\*\*",
        r"between 750-1750 words",
    ],
}


def gh(args: list[str]) -> str:
    """Run a read-only gh command and return stdout."""
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def first_commit(path: str, needle: str, shas: list[str]) -> str:
    """Return 'sha date' of the oldest listed commit whose patch adds a line matching needle."""
    found = "not found in the last 60 commits"
    for sha in shas:  # newest first; keep overwriting to end at the oldest match
        data = json.loads(gh(["api", f"repos/{REPO}/commits/{sha}"]))
        for f in data.get("files", []):
            if f["filename"] == path and re.search(r"(?m)^\+.*" + needle, f.get("patch", "")):
                found = f"{sha[:7]} {data['commit']['committer']['date']}"
    return found


def main() -> None:
    for path, needles in PASSAGES.items():
        meta = json.loads(gh(["api", f"repos/{REPO}/contents/{path}"]))
        text = subprocess.run(["base64", "-d"], input=meta["content"], capture_output=True,
                              text=True, check=True).stdout
        shas = [c["sha"] for c in json.loads(
            gh(["api", f"repos/{REPO}/commits?path={path}&per_page=60"]))]
        print(f"\n== {path} (blob {meta['sha'][:7]}, {len(shas)} commits listed)")
        lines = text.splitlines()
        for needle in needles:
            hit = [(i + 1, ln) for i, ln in enumerate(lines) if re.search(needle, ln)]
            if not hit:
                print(f"  NOT FOUND: {needle}")
                continue
            n, ln = hit[0]
            print(f"  {path}:{n}  [first added: {first_commit(path, needle, shas)}]")
            print(f"      {ln.strip()[:400]}")


if __name__ == "__main__":
    main()
