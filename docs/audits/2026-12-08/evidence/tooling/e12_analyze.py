"""E12: score the three doc-example checkers against C's hand-reviewed block classification.

Question: for Sybil, pytest-markdown-docs (PMD) and the AST + signature-bind scan, how many
blocks does each find, pass and fail; how many failures are real documentation defects; and how
many are false positives, i.e. blocks that are illustrative fragments or reference stubs?
Inputs: e12_{sybil,pmd}_{bare,preamble}.xml (JUnit, from e12_run_tools.sh), e12_ast_bind_scan.json,
and C's block review (/tmp/.../D: blocks.json, res_all.json, final.md; 08_docs_accuracy.md:50-102).
Ground truth (405 fences in C's 42 files): BROKEN = FAILS-API + FAILS-IMPORT (60, listed in
final.md); also FAILS-RUNTIME (2), WRONG-OUTPUT (5), FAILS-DEP (6). Every other block is RUNS,
RUNS-PAGE, FAILS-CONTEXT (needs user data), SIGNATURE (def/class stub) or TEMPLATE; these are
reconstructed from res_all.json with C's own rules (final_classify.py:108-121) and checked
against C's published totals. The 42 fences outside C's scope are summarised by error type.
No randomness.
"""

import os
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ST = Path(os.environ["WORK"])
D = Path(os.environ["C_REVIEW"])  # the audit pass's $S/D (not kept)
REPO55 = Path(os.environ.get("REPO55", ST / "repo55"))
sys.path.insert(0, str(REPO55 / "src"))
DEPS = ("fredapi", "gluonts", "datasetsforecast", "talib", "statsforecast", "ruptures", "arch")
LISTED = ("WRONG-OUTPUT", "FAILS-API", "FAILS-IMPORT", "FAILS-RUNTIME", "FAILS-DEP")
Key = tuple[str, int]


def c_ground_truth() -> dict[Key, str]:
    blocks = {(b["file"], int(b["idx"])): b for b in json.load(open(D / "blocks.json"))}
    listed: dict[tuple[str, int], str] = {}
    section = None
    for line in (D / "final.md").read_text().splitlines():
        if line.startswith("#### "):
            section = line[5:].strip()
        m = re.match(r"- `([^`:]+):\d+` \(block (\d+)\)", line)
        if m and section in LISTED:
            listed[(m.group(1), int(m.group(2)))] = section
    truth = {}
    for r in json.load(open(D / "res_all.json")):
        key = (r["file"], int(r["idx"]))
        b, P, C = blocks[key], _ev(r["P"]), _ev(r.get("C"))
        first = next((ln for ln in b["code"].splitlines()
                      if ln.strip() and not ln.strip().startswith("#")), "")
        perr = (P.get("err") or {}).get("etype")
        if key in listed:
            cat = listed[key]
        elif key == ("docs/api/validators.md", 5):  # C's RUNS_FORCE (final_classify.py:44)
            cat = "RUNS-PAGE"
        elif r["file"].endswith("TEMPLATE.md"):
            cat = "TEMPLATE"
        elif P["status"] == "ERR" and perr in ("SyntaxError", "IndentationError") and \
                first.startswith(("def ", "class ", "@dataclass")):
            cat = "SIGNATURE"
        elif P["status"] == "OK":
            cat = "RUNS"
        elif C and C["status"] == "OK":
            cat = "RUNS-PAGE"
        else:
            cat = "FAILS-CONTEXT"
        truth[(b["file"], int(b["fence_line"]))] = cat
    return truth


def _ev(x: object) -> dict:
    if x is None or isinstance(x, dict):
        return x or {}
    import ast

    return ast.literal_eval(x)


def junit(path: Path, fence_lines: dict[str, list[int]]) -> dict[Key, tuple[bool, str]]:
    """Per fence: (failed?, error text of the first failing item)."""
    out: dict[Key, tuple[bool, str]] = {}
    for tc in ET.parse(path).iter("testcase"):
        cls = tc.attrib["classname"]
        f = "README.md" if cls == "README.md" else cls[:-3].replace(".", "/") + ".md"
        line = int(re.search(r"line:(\d+)", tc.attrib["name"]).group(1))
        fence = max((fl for fl in fence_lines[f] if fl <= line), default=line)
        fail = tc.find("failure")
        if fail is None:
            fail = tc.find("error")
        err = error_of(fail.attrib.get("message", "") + "\n" + (fail.text or "")) \
            if fail is not None else ""
        prev = out.get((f, fence))
        if prev is None or (not prev[0] and fail is not None):
            out[(f, fence)] = (fail is not None, err)
    return out


def error_of(text: str) -> str:
    hits = re.findall(r"^\s*(?:E\s+)?((?:\w+\.)*\w+(?:Error|Exception)|Failed)\b:?\s*(.*)$",
                      text, flags=re.M)
    return f"{hits[-1][0]}: {hits[-1][1]}"[:160] if hits else "unknown"


def kind(err: str, earlier: set[str] = frozenset()) -> str:
    """Coarse cause of a failure, from the error text (and the page's earlier imports)."""
    import temporalcv

    etype = err.split(":")[0]
    if etype in ("SyntaxError", "IndentationError"):
        return "syntax (stub/fragment)"
    if etype == "NameError":
        name = (re.findall(r"name '(\w+)'", err) or [""])[0]
        if name in earlier:
            return "NameError: imported in an earlier fence"
        return "NameError: temporalcv name" if hasattr(temporalcv, name) and name != "cv" \
            else "NameError: other name"
    if etype in ("ModuleNotFoundError", "ImportError"):
        return "optional dependency" if any(d in err for d in DEPS) else "import (temporalcv)"
    if etype in ("TypeError", "AttributeError", "ValueError", "AssertionError"):
        return etype
    return "other"


def earlier_imports() -> dict[Key, set[str]]:
    """For each fence, the names imported by earlier fences of the same page."""
    import ast

    from markdown_it import MarkdownIt

    out: dict[Key, set[str]] = {}
    root = REPO55
    files = [root / "README.md"] + [p for p in sorted((root / "docs").rglob("*.md"))
                                    if p.relative_to(root / "docs").parts[0]
                                    not in ("audits", "plans")]
    for path in files:
        seen: set[str] = set()
        for t in MarkdownIt("commonmark").parse(path.read_text(encoding="utf-8")):
            if t.type != "fence" or t.info.split()[:1] != ["python"]:
                continue
            out[(str(path.relative_to(root)), t.map[0] + 1)] = set(seen)
            try:
                tree = ast.parse(t.content)
            except SyntaxError:
                continue
            for n in ast.walk(tree):
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    seen |= {(a.asname or a.name).split(".")[0] for a in n.names}
    return out


API_KINDS = {"TypeError", "AttributeError", "ValueError", "AssertionError",
             "import (temporalcv)", "NameError: temporalcv name"}


VARIANTS = {"Sybil": "sybil_bare", "PMD": "pmd_bare", "Sybil+pre": "sybil_preamble",
            "PMD+pre": "pmd_preamble"}


def main() -> None:
    scan = json.load(open(ST / "e12_ast_bind_scan.json"))
    fence_lines: dict[str, list[int]] = defaultdict(list)
    for r in scan:
        fence_lines[r["file"]].append(r["fence_line"])
    truth = c_ground_truth()
    earlier = earlier_imports()
    print("C categories reconstructed:", dict(sorted(Counter(truth.values()).items())))
    print("C published (08_docs_accuracy.md:94): RUNS 58, RUNS-PAGE 34, WRONG-OUTPUT 5, "
          "FAILS-API 48, FAILS-IMPORT 12, FAILS-RUNTIME 2, FAILS-DEP 6, FAILS-CONTEXT 152, "
          "SIGNATURE 85, TEMPLATE 3")
    res: dict[str, dict[Key, str]] = {}  # tool -> fence -> "pass" | "api" | "context"
    errs: dict[str, dict[Key, tuple[bool, str]]] = {}
    print("\nItems collected / failure causes (all fences):")
    for t, stem in VARIANTS.items():
        xml = ST / f"e12_{stem}.xml"
        errs[t] = junit(xml, fence_lines)
        kinds = {k: kind(e, earlier.get(k, set())) for k, (f, e) in errs[t].items() if f}
        res[t] = {k: "pass" if not f else "api" if kinds[k] in API_KINDS else "context"
                  for k, (f, _) in errs[t].items()}
        items = sum(1 for _ in ET.parse(xml).iter("testcase"))
        print(f"  {t}: {items} test items; " + ", ".join(
            f"{k} {v}" for k, v in Counter(kinds.values()).most_common()))
    res["AST+bind"] = {(r["file"], r["fence_line"]): "api" if (r.get("import_failures") or
                       r.get("bind_failures_block")) else "pass" for r in scan}
    print("\nPer fence (447 fences): pass / fail (API-type error, context-type error)")
    for t, r in res.items():
        c = Counter(r.values())
        print(f"  {t:>9}: fences {len(r)}; pass {c['pass']}; fail {c['api'] + c['context']} "
              f"(API-type {c['api']}, context-type {c['context']})")

    cats = ["FAILS-API", "FAILS-IMPORT", "FAILS-RUNTIME", "WRONG-OUTPUT", "FAILS-DEP",
            "RUNS", "RUNS-PAGE", "FAILS-CONTEXT", "SIGNATURE", "TEMPLATE"]
    print("\nC scope (405 fences): failing fences, API-type / context-type error, by C class")
    print(f"{'C category':>14} {'n':>4} " + " ".join(f"{t:>10}" for t in res))
    for cat in cats:
        keys = [k for k in truth if truth[k] == cat]
        cells = []
        for t in res:
            c = Counter(res[t].get(k, "missing") for k in keys)
            cells.append(f"{c['api']:>3} /{c['context']:>3}")
        print(f"{cat:>14} {len(keys):>4} " + " ".join(f"{x:>10}" for x in cells))
    broken = ("FAILS-API", "FAILS-IMPORT")
    ok = ("RUNS", "RUNS-PAGE", "FAILS-CONTEXT", "SIGNATURE", "TEMPLATE")
    print("\nSummary vs C (C scope): API defects shown with an API-type error / 60; "
          "false alarms on not-broken fences (API-type + context-type) / 332")
    for t, r in res.items():
        hit = sum(r.get(k) == "api" for k in truth if truth[k] in broken)
        fa = Counter(r.get(k) for k in truth if truth[k] in ok)
        print(f"  {t:>9}: caught {hit}/60; false alarms {fa['api'] + fa['context']} "
              f"({fa['api']} API-type + {fa['context']} context-type)")
    bk = [k for k in truth if truth[k] in broken]
    for t in VARIANTS:
        a = {k for k in bk if res[t].get(k) == "api"}
        b = {k for k in bk if res["AST+bind"].get(k) == "api"}
        print(f"  {t} + AST+bind: union {len(a | b)}/60; AST+bind only {len(b - a)}; "
              f"{t} only {len(a - b)}")
    print("\nAPI-type failures on fences C classed as not broken:")
    for t in VARIANTS:
        for k in sorted(k for k in truth if truth[k] in ok and res[t].get(k) == "api"):
            print(f"  {t}: {k[0]}:{k[1]} [{truth[k]}] {errs[t][k][1][:100]}")
    print("\nOutside C scope (42 fences): pass / API-type / context-type")
    for t, r in res.items():
        c = Counter(v for k, v in r.items() if k not in truth)
        print(f"  {t:>9}: {c['pass']} / {c['api']} / {c['context']}")


if __name__ == "__main__":
    main()
