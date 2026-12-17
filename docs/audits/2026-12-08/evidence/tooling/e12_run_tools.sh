#!/usr/bin/env bash
# E12: run Sybil and pytest-markdown-docs (PMD) on README.md + the Sphinx-included
# docs/**/*.md (docs/conf.py:95 excludes docs/audits and docs/plans), copied from the 55b87d9
# archive (repo55/). temporalcv comes from repo55/src via PYTHONPATH; nothing is installed or
# written in the repo. Two configurations per tool, each in its own copy:
#   bare     - Sybil exactly as C proposed (09_docs_clarity.md:268); PMD with no conftest.
#   preamble - the same, plus C's tier-P preamble (e12_preamble.py) injected into every
#              namespace: Sybil(setup=...) / PMD's pytest_markdown_docs_globals hook.
set -uo pipefail
ST=${WORK:?set WORK to a scratch folder}
PY=$ST/venvs/e12docs/bin/python
SRC=${REPO55:-$ST/repo55}
ENV=(env PYTHONPATH="$SRC/src" PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg OMP_NUM_THREADS=1
     OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1)
COMMON=(-m pytest -p no:cacheprovider -q -rN --timeout=180 -o junit_family=xunit2)

make_copy() {  # $1 = target dir
  rm -rf "$1"; mkdir -p "$1"
  (cd "$SRC" && cp README.md "$1/" && find docs -name '*.md' -not -path 'docs/audits/*' \
    -not -path 'docs/plans/*' -exec cp --parents {} "$1/" \;)
}

sybil_conftest() {  # $1 = dir, $2 = bare|preamble
  local setup=""
  if [ "$2" = preamble ]; then
    setup=", setup=lambda ns: exec(open('$ST/e12_preamble.py').read(), ns)"
  fi
  cat > "$1/conftest.py" <<EOF
from sybil import Sybil
from sybil.parsers.myst import ClearNamespaceParser, PythonCodeBlockParser, SkipParser

pytest_collect_file = Sybil(
    parsers=[PythonCodeBlockParser(), SkipParser(), ClearNamespaceParser()],
    patterns=["*.md"]$setup,
).pytest()
EOF
}

pmd_conftest() {  # $1 = dir
  cat > "$1/conftest.py" <<EOF
def pytest_markdown_docs_globals():
    ns = {}
    exec(open("$ST/e12_preamble.py").read(), ns)
    return ns
EOF
}

run() {  # $1 = label, $2 = dir, rest = pytest args
  local label=$1 dir=$2; shift 2
  cd "$dir" || exit 1
  local start end rc
  start=$(date +%s%N)
  "${ENV[@]}" "$PY" "${COMMON[@]}" --junitxml="$ST/e12_$label.xml" "$@" > "$ST/e12_$label.out" 2>&1
  rc=$?; end=$(date +%s%N)
  echo "$label: exit $rc  wall $(( (end - start) / 1000000 )) ms  $(tail -1 "$ST/e12_$label.out")"
}

echo "load average before: $(cut -d' ' -f1-3 /proc/loadavg)"
for cfg in bare preamble; do
  make_copy "$ST/e12_trial_sybil_$cfg"; sybil_conftest "$ST/e12_trial_sybil_$cfg" "$cfg"
  make_copy "$ST/e12_trial_pmd_$cfg"
  if [ "$cfg" = preamble ]; then pmd_conftest "$ST/e12_trial_pmd_$cfg"; fi
done
echo "markdown files per copy: $(find "$ST/e12_trial_sybil_bare" -name '*.md' | wc -l)"
run sybil_bare "$ST/e12_trial_sybil_bare" .
run pmd_bare "$ST/e12_trial_pmd_bare" --markdown-docs README.md docs
run sybil_preamble "$ST/e12_trial_sybil_preamble" .
run pmd_preamble "$ST/e12_trial_pmd_preamble" --markdown-docs README.md docs
echo "load average after: $(cut -d' ' -f1-3 /proc/loadavg)"
