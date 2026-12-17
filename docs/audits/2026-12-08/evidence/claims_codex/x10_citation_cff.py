"""X10 (Codex, 02-code-and-release-quality.md:82): does CITATION.cff fail the CFF 1.2.0 schema?

Question: Codex says validating the file against the official 1.2.0 JSON schema reports one type
error, at references[1].conference, where the string "NeurIPS" is stored but the schema expects
an entity object.

Method: two independent validators, run in a staging venv (cffvenv: cffconvert 2.0.0, which
bundles the 1.2.0 schema and pins jsonschema 3.2.0):
1. `cffconvert --validate --infile <repo>/CITATION.cff` (the official CLI);
2. jsonschema Draft7Validator against schema.json downloaded from the citation-file-format
   repository at tag 1.2.0 (downloads/cff_schema_1.2.0.json), listing every error.
Run with: cffvenv/bin/python -I x10_citation_cff.py (not $PY: this needs the staging venv).

Verdict depends on: whether both validators fail, and on which paths.
"""

from __future__ import annotations

import os
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import jsonschema
from ruamel.yaml import YAML

CFF = (Path(os.environ.get("TEMPORALCV_REPO", Path(__file__).resolve().parents[5])) / "CITATION.cff")
HERE = Path(__file__).resolve().parent
SCHEMA = Path(os.environ.get("CFF_SCHEMA", HERE / "downloads" / "cff_schema_1.2.0.json"))
CLI = Path(sys.executable).parent / "cffconvert"


def main() -> None:
    print(f"CITATION.cff sha256={hashlib.sha256(CFF.read_bytes()).hexdigest()}")
    print(f"schema sha256={hashlib.sha256(SCHEMA.read_bytes()).hexdigest()}")
    import cffconvert

    bundled = Path(cffconvert.__file__).parent / "schemas" / "1.2.0" / "schema.json"
    same = json.loads(bundled.read_text()) == json.loads(SCHEMA.read_text())
    print(f"cffconvert's bundled 1.2.0 schema equals the downloaded one (parsed JSON): {same}")
    proc = subprocess.run(
        [str(CLI), "--validate", "--infile", str(CFF)], capture_output=True, text=True
    )
    print(f"1. cffconvert --validate exit code={proc.returncode}")
    tail = (proc.stdout + proc.stderr).strip().splitlines()
    for line in tail[-6:]:
        print(f"   | {line[:160]}")

    data = YAML(typ="safe").load(CFF.read_text(encoding="utf-8"))
    data = json.loads(json.dumps(data, default=str))  # dates -> str as YAML 1.2 tooling does
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    errors = sorted(jsonschema.Draft7Validator(schema).iter_errors(data), key=lambda e: e.path)
    print(f"2. jsonschema {jsonschema.__version__} Draft7: {len(errors)} top-level error(s)")
    for err in errors:
        path = ".".join(str(p) for p in err.absolute_path)
        print(f"   path={path} message={err.message[:120]}")
        for sub in sorted(err.context or [], key=lambda e: list(e.absolute_path))[:6]:
            sub_path = ".".join(str(p) for p in sub.absolute_path)
            print(f"     sub: {sub_path or '(root)'} -> {sub.message[:100]}")


if __name__ == "__main__":
    main()
