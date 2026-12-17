"""E12: Codex's static doc check -- AST parse + importlib + inspect.signature().bind.

Question: how many README/docs Python fences does a no-execution scan flag, and at what cost?
Method, as described by X (05-documentation-and-examples.md:71,113): extract ```python fences
import os
from README.md and the Sphinx-included docs/**/*.md (docs/audits and docs/plans are excluded
by docs/conf.py:95); parse each with ast.parse; resolve every `from temporalcv... import name`
with importlib; bind every direct call to an imported name with inspect.signature(...).bind,
using the literal count of positional arguments and the keyword names; skip calls with *args
or **kwargs. Scope variants: imports visible in the same fence only ("block"), or in the
same fence and earlier fences on the page ("page"). No randomness.
Output: e12_ast_bind_scan.json (one record per fence) and totals on stdout.
"""

import ast
import importlib
import inspect
import json
import sys
import time
import types
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(os.environ.get("REPO55", Path(os.environ["WORK"]) / "repo55"))
OUT = Path(os.environ["WORK"]) / "e12_ast_bind_scan.json"
sys.path.insert(0, str(ROOT / "src"))


def md_files() -> list[Path]:
    docs = [p for p in sorted((ROOT / "docs").rglob("*.md"))
            if not {"audits", "plans"} & set(p.relative_to(ROOT / "docs").parts[:1])]
    return [ROOT / "README.md", *docs]


def fences(path: Path) -> list[tuple[int, str]]:
    """(1-based line of the opening fence, code) for each ```python fence."""
    toks = MarkdownIt("commonmark").parse(path.read_text(encoding="utf-8"))
    return [(t.map[0] + 1, t.content) for t in toks
            if t.type == "fence" and t.info.split()[:1] == ["python"]]


def resolve(module: str, name: str) -> object:
    mod = importlib.import_module(module)
    if hasattr(mod, name):
        return getattr(mod, name)
    return importlib.import_module(f"{module}.{name}")


def scan_imports(tree: ast.AST) -> tuple[dict[str, object], list[dict]]:
    found, failures = {}, []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module \
                and node.module.split(".")[0] == "temporalcv":
            for a in node.names:
                try:
                    found[a.asname or a.name] = resolve(node.module, a.name)
                except Exception as exc:  # noqa: BLE001 - every failure is a finding
                    failures.append({"line": node.lineno, "import": f"{node.module}.{a.name}",
                                     "error": f"{type(exc).__name__}: {exc}"})
    return found, failures


def check_calls(tree: ast.AST, names: dict[str, object]) -> tuple[int, list[dict]]:
    stored = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)
              and isinstance(n.ctx, ast.Store)}
    checked, failures = 0, []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)):
            continue
        name = node.func.id
        if name not in names or name in stored:
            continue
        if any(isinstance(a, ast.Starred) for a in node.args) or \
                any(k.arg is None for k in node.keywords):
            continue
        obj = names[name]
        checked += 1
        if isinstance(obj, types.ModuleType):
            failures.append({"line": node.lineno, "call": name, "error": "calls a module"})
            continue
        try:
            sig = inspect.signature(obj)
        except (TypeError, ValueError):
            checked -= 1
            continue
        try:
            sig.bind(*[None] * len(node.args), **{k.arg: None for k in node.keywords})
        except TypeError as exc:
            failures.append({"line": node.lineno, "call": name, "error": str(exc)})
    return checked, failures


def main() -> None:
    t0 = time.perf_counter()
    import temporalcv

    t_import = time.perf_counter() - t0
    records = []
    for path in md_files():
        rel, page_names = str(path.relative_to(ROOT)), {}
        for line, code in fences(path):
            rec = {"file": rel, "fence_line": line, "parsed": True}
            try:
                tree = ast.parse(code)
            except SyntaxError as exc:
                rec.update(parsed=False, syntax_error=f"{exc.msg} (line {exc.lineno})")
                records.append(rec)
                continue
            names, imp_fail = scan_imports(tree)
            page_names.update(names)
            n_block, bind_block = check_calls(tree, names)
            n_page, bind_page = check_calls(tree, page_names)
            rec.update(n_imports=len(names) + len(imp_fail), import_failures=imp_fail,
                       calls_block=n_block, bind_failures_block=bind_block,
                       calls_page=n_page, bind_failures_page=bind_page)
            records.append(rec)
    elapsed = time.perf_counter() - t0
    OUT.write_text(json.dumps(records, indent=1))
    parsed = [r for r in records if r["parsed"]]
    s = lambda k: sum(len(r[k]) if isinstance(r[k], list) else r[k] for r in parsed)  # noqa
    blocks = lambda k: sum(bool(r[k]) for r in parsed)  # noqa
    print(f"temporalcv {temporalcv.__version__} from {temporalcv.__file__}")
    print(f"files: {len(md_files())}; python fences: {len(records)}; parsed by ast: "
          f"{len(parsed)}; syntax errors: {len(records) - len(parsed)}")
    print(f"temporalcv symbol imports: {s('n_imports')}; failed: {s('import_failures')} "
          f"(in {blocks('import_failures')} fences)")
    print(f"block scope: calls bound {s('calls_block')}; bind failures "
          f"{s('bind_failures_block')} (in {blocks('bind_failures_block')} fences)")
    print(f"page scope:  calls bound {s('calls_page')}; bind failures "
          f"{s('bind_failures_page')} (in {blocks('bind_failures_page')} fences)")
    flagged = {(r["file"], r["fence_line"]) for r in parsed
               if r["import_failures"] or r["bind_failures_page"]}
    print(f"fences flagged (import failure or page-scope bind failure): {len(flagged)}")
    print(f"runtime: {elapsed:.2f} s total, of which import temporalcv {t_import:.2f} s")


if __name__ == "__main__":
    main()
