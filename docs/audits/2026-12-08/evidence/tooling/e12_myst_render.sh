#!/usr/bin/env bash
# E12: do the two runners' in-page markers survive the docs' own renderer, and are they honoured?
# Builds one MyST page with Sphinx 9.2.0 + myst-parser 5.2.0 (the versions in dev313; extensions as
# in docs/conf.py:79-86) under -W, then runs Sybil and pytest-markdown-docs on the same page.
set -uo pipefail
ST=${WORK:?set WORK to a scratch folder}
D=$ST/e12_myst_render
rm -rf "$D"; mkdir -p "$D/src"
cat > "$D/src/conf.py" <<'EOF'
extensions = ["myst_parser"]
myst_enable_extensions = ["colon_fence", "deflist", "dollarmath", "fieldlist", "substitution",
                          "tasklist"]
source_suffix = {".md": "markdown"}
master_doc = "index"
EOF
cat > "$D/src/index.md" <<'EOF'
# Render check

```python
a = 1
```

```python continuation
b = a + 1
assert b == 2
```

```python notest
c = undefined_name
```

<!-- skip: next "illustration" -->

```python
d = undefined_name
```

% skip: next

```python
e = undefined_name
```

<!--- invisible-code-block: python
hidden = 6
--->

```python
assert hidden == 6
```
EOF
echo "== Sphinx -W build"
"$ST/venvs/e12sphinx/bin/python" -I -m sphinx -b html -W --keep-going -q "$D/src" "$D/out"
echo "sphinx exit $?"
echo "code blocks rendered as highlight-python: $(grep -c 'class="highlight-python notranslate"' "$D/out/index.html")"
echo "info-string words leaked into HTML: $(grep -c -E '>(continuation|notest)<' "$D/out/index.html")"
echo "HTML comments kept as comments: $(grep -c -E '^<!--' "$D/out/index.html")"
echo "MyST % comment line in HTML: $(grep -c 'skip: next$' "$D/out/index.html")"

cp "$D/src/index.md" "$D/page.md"
cat > "$D/conftest.py" <<'EOF'
from sybil import Sybil
from sybil.parsers.myst import ClearNamespaceParser, PythonCodeBlockParser, SkipParser

pytest_collect_file = Sybil(
    parsers=[PythonCodeBlockParser(), SkipParser(), ClearNamespaceParser()], patterns=["page.md"]
).pytest()
EOF
cd "$D" || exit 1
echo "== Sybil on page.md"
"$ST/venvs/e12docs/bin/python" -m pytest -p no:cacheprovider -q -rA page.md 2>&1 \
  | grep -E "^(PASSED|FAILED|SKIPPED|ERROR)|passed|failed" | sed "s#$D/##"
rm conftest.py
echo "== pytest-markdown-docs on page.md"
"$ST/venvs/e12docs/bin/python" -m pytest -p no:cacheprovider -q -rA --markdown-docs page.md 2>&1 \
  | grep -E "^(PASSED|FAILED|SKIPPED|ERROR)|passed|failed" | sed "s#$D/##"
