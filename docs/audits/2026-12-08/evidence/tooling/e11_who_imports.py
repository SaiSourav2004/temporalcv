"""E11: which line of src/temporalcv/__init__.py first pulls in each heavy package?

Question: for statsmodels, pandas, matplotlib, sklearn, scipy, arch (and patsy), find the
import chain, starting at temporalcv/__init__.py, that loads the package first. No randomness.
Method: a sys.meta_path finder that never finds anything itself; it only records, at the first
request for each heavy top-level package, the temporalcv frames on the call stack. Only the
*first* importer is reported by the hook, so a static pass (`module_level_importers`) also lists
every eagerly loaded temporalcv module that imports the package at module level (top-level
statements, including those inside a top-level try/if). Making the first importer lazy would
only move the cost to the next one on that list.
"""

import ast
import importlib.abc
import sys
import traceback

HEAVY = ("statsmodels", "pandas", "matplotlib", "sklearn", "scipy", "arch", "patsy")


class Recorder(importlib.abc.MetaPathFinder):
    def __init__(self) -> None:
        self.first: dict[str, list[str]] = {}

    def find_spec(self, fullname: str, path: object, target: object = None) -> None:
        top = fullname.split(".")[0]
        if top in HEAVY and top not in self.first and top not in sys.modules:
            chain = [
                f"{f.filename.split('/src/')[-1]}:{f.lineno}  {(f.line or '').strip()[:70]}"
                for f in traceback.extract_stack()
                if "/temporalcv/" in f.filename and "/src/" in f.filename
            ]
            self.first[top] = chain
        return None


def top_level_imports(path: str) -> set[str]:
    """Top-level package names imported by module-level statements of a source file."""
    tree = ast.parse(open(path, encoding="utf-8").read())
    stack, found = list(tree.body), set()
    while stack:
        node = stack.pop()
        if isinstance(node, ast.Import):
            found |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split(".")[0])
        elif isinstance(node, (ast.Try, ast.If)):
            stack += node.body + node.orelse + getattr(node, "finalbody", [])
            stack += [s for h in getattr(node, "handlers", []) for s in h.body]
    return found


def module_level_importers() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {pkg: [] for pkg in HEAVY}
    for name, mod in sorted(sys.modules.items()):
        path = getattr(mod, "__file__", None)
        if not name.startswith("temporalcv") or not path or not path.endswith(".py"):
            continue
        for pkg in top_level_imports(path) & set(HEAVY):
            out[pkg].append(name)
    return out


def main() -> None:
    rec = Recorder()
    sys.meta_path.insert(0, rec)
    import temporalcv

    print(f"temporalcv {temporalcv.__version__} from {temporalcv.__file__}\n")
    for pkg in HEAVY:
        print(f"{pkg}: loaded={pkg in sys.modules}")
        for link in rec.first.get(pkg, []):
            print(f"    {link}")
    eager = sorted({m.split(".")[1] for m in sys.modules if m.startswith("temporalcv.")})
    print(f"\ntemporalcv submodules loaded eagerly ({len(eager)}): {', '.join(eager)}")
    print("\nEagerly loaded temporalcv modules importing each package at module level:")
    for pkg, mods in module_level_importers().items():
        print(f"  {pkg} ({len(mods)}): {', '.join(mods) if mods else '-'}")


if __name__ == "__main__":
    main()
