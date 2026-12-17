#!/usr/bin/env bash
# E10: build Python 3.10.22 venvs that differ only in numpy (other declared floors held where
# their own metadata allows). Wheels only (--only-binary :all:), so nothing is compiled.
# pandas is pinned at 1.5.3 because statsmodels 0.13.x cannot import with pandas >= 2
# (see e10_low310_*.out); pytest 7.0.0 and hypothesis 6.0.0 mirror the existing $LOW venv.
set -euo pipefail
ST=${WORK:?set WORK to a scratch folder}
PYV=3.10.22
COMMON=(statsmodels==0.13.1 scikit-learn==1.0.2 matplotlib==3.5.0 pandas==1.5.3
        pytest==7.0.0 hypothesis==6.0.0)

build() {  # $1 = venv name, $2 = numpy pin, $3 = scipy requirement
  local v=$ST/venvs/$1
  uv venv -q --python "$PYV" "$v"
  uv pip install -q --python "$v/bin/python" --only-binary :all: --resolution lowest-direct \
    "numpy==$2" "$3" "${COMMON[@]}"
  echo "== $1"; uv pip list --python "$v/bin/python" 2>/dev/null \
    | grep -E "^(numpy|scipy|statsmodels|scikit-learn|matplotlib|pandas|pytest|hypothesis) "
}

build np1212 1.21.2 "scipy==1.7.2"
build np1216 1.21.6 "scipy==1.7.2"
build np1220 1.22.0 "scipy==1.7.2"
build np1224 1.22.4 "scipy==1.7.2"
# scipy 1.7.x declares numpy<1.23; take the lowest scipy whose metadata admits the numpy pin.
build np1230 1.23.0 "scipy>=1.7"
build np1235 1.23.5 "scipy>=1.7"
build np1240 1.24.0 "scipy>=1.7"
build np1244 1.24.4 "scipy>=1.7"
