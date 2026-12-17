"""G16 and G17: API-doc code blocks, and the README Mermaid routing.

G16 question: Gemini (08) says every code block in docs/api/lag_selection.md and
docs/api/stationarity.md raises ImportError.  Method: extract each ```python block, execute it
alone in a fresh namespace with `series` pre-bound to a seeded random walk (the blocks use it
without defining it), and print what it raises.  Also list the names the two modules do
define, for comparison with the names the docs import.

G17 question: Gemini (08) says the README Mermaid diagram routes PASS to deployment while the
README's own table defines PASS as "No signal".  Method: parse the ```mermaid block in
README.md, follow the edges from the PASS branch, and print the status table rows.  Then run
`gate_signal_verification` (the gate the README quick start uses) on a leak-free AR(1) with
lag features (a model with genuine skill) and on pure-noise features (a model with none),
5 seeds each, to show which status each kind of model gets.

The verdict depends on: the exception type per block (G16) and the PASS path (G17).
"""

from __future__ import annotations

from pathlib import Path

import os

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_var] = "1"

import re  # noqa: E402
import warnings  # noqa: E402

import numpy as np  # noqa: E402

REPO = str(Path(os.environ.get("TEMPORALCV_REPO", Path(__file__).resolve().parents[5])))


def blocks(path: str, lang: str) -> list[tuple[int, str]]:
    text = open(path, encoding="utf-8").read()
    out = []
    for m in re.finditer(rf"^```{lang}\n(.*?)^```", text, flags=re.S | re.M):
        out.append((text[: m.start()].count("\n") + 1, m.group(1)))
    return out


def run_g16() -> None:
    import temporalcv.lag_selection as ls
    import temporalcv.stationarity as st

    print("=== G16: docs/api code blocks executed one by one ===")
    series = np.cumsum(np.random.default_rng(42).standard_normal(300))
    for doc in ("lag_selection.md", "stationarity.md"):
        for line, code in blocks(f"{REPO}/docs/api/{doc}", "python"):
            first = next(s for s in code.splitlines() if s.strip())
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    exec(compile(code, f"{doc}:{line}", "exec"), {"series": series})
                res = "runs without error"
            except Exception as e:  # noqa: BLE001 - the exception is the observation
                res = f"{type(e).__name__}: {e}"
            print(f"  {doc}:{line:<4d} first line {first.strip()[:45]!r:48s} -> {res[:95]}")
    for mod in (ls, st):
        names = sorted(n for n in vars(mod) if not n.startswith("_") and callable(vars(mod)[n])
                       and getattr(vars(mod)[n], "__module__", "") == mod.__name__)
        print(f"  {mod.__name__} defines: {', '.join(names)}")


def run_g17() -> None:
    print("\n=== G17: README Mermaid diagram ===")
    (line, code), = blocks(f"{REPO}/README.md", "mermaid")
    edges: dict[str, list[tuple[str, str]]] = {}
    labels: dict[str, str] = {}
    for m in re.finditer(r"(\w)(?:[\[{]([^\]}]*)[\]}])?\s*-->\s*(?:\|(\w+)\|\s*)?(\w)(?:[\[{]([^\]}]*)[\]}])?",
                         code):
        src, src_lab, edge, dst, dst_lab = m.groups()
        labels.setdefault(src, src_lab or src)
        if src_lab:
            labels[src] = src_lab
        if dst_lab:
            labels[dst] = dst_lab
        edges.setdefault(src, []).append((edge or "", dst))
    print(f"  README.md:{line} mermaid block, edges: "
          + "; ".join(f"{labels[s]} -{e or '-'}-> {labels[d]}" for s, v in edges.items()
                      for e, d in v))
    for branch in ("PASS", "WARN", "HALT"):
        node = next(d for s, v in edges.items() for e, d in v if e == branch)
        path = [labels[node]]
        while node in edges:
            node = edges[node][0][1]
            path.append(labels[node])
        print(f"  {branch} path: {' -> '.join(path)}")
    readme = open(f"{REPO}/README.md", encoding="utf-8").read().splitlines()
    for i, row in enumerate(readme, start=1):
        if row.startswith(("| **HALT**", "| **WARN**", "| **PASS**")):
            print(f"  README.md:{i}: {row}")

    from sklearn.linear_model import Ridge

    from temporalcv.gates import gate_signal_verification

    def lags(z: np.ndarray, k: int = 5) -> tuple[np.ndarray, np.ndarray]:
        X = np.column_stack([z[k - j: len(z) - j] for j in range(1, k + 1)])
        return X, z[k:]

    status: dict[str, list[str]] = {"leak-free AR(1) lags": [], "pure-noise features": []}
    for seed in range(5):
        rng = np.random.default_rng(seed)
        e = rng.standard_normal(500)
        z = np.zeros(500)
        for t in range(1, 500):
            z[t] = 0.9 * z[t - 1] + e[t]
        X, y = lags(z)
        status["leak-free AR(1) lags"].append(gate_signal_verification(
            Ridge(), X, y, n_shuffles=99, random_state=seed).status.name)
        status["pure-noise features"].append(gate_signal_verification(
            Ridge(), rng.standard_normal(X.shape), rng.standard_normal(len(y)), n_shuffles=99,
            random_state=seed).status.name)
    for k, v in status.items():
        print(f"  gate_signal_verification on {k:22s} (5 seeds): {v}")


if __name__ == "__main__":
    run_g16()
    run_g17()
