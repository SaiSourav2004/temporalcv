#!/usr/bin/env bash
# E10: for each numpy venv, run (1) the probe, (2) the conformal tests, (3) the full suite.
# Everything runs against the clean archive copy repo55/ (git archive 55b87d9), never the repo.
# -p no:cacheprovider, PYTHONDONTWRITEBYTECODE=1 and a per-venv --basetemp keep writes in staging.
# addopts is cleared because pytest-cov is not installed in these floor venvs.
set -uo pipefail
ST=${WORK:?set WORK to a scratch folder}
R=${REPO55:-$ST/repo55}
CONF=(tests/test_conformal.py tests/monte_carlo/test_conformal_coverage.py)

run_one() {  # $1 = venv name
  local py=$ST/venvs/$1/bin/python out=$ST/e10_out/$1
  mkdir -p "$out"
  (cd "$ST" && PYTHONDONTWRITEBYTECODE=1 "$py" -I e10_probe.py) > "$out/probe.out" 2>&1
  cd "$R" || exit 1
  local env=(env PYTHONPATH="$R/src" PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg)
  local pt=(-m pytest -p no:cacheprovider -o addopts= --rootdir="$R" -q -rfE)
  "${env[@]}" "$py" "${pt[@]}" --basetemp="$ST/pytest_tmp/$1_c" "${CONF[@]}" \
    > "$out/conformal.out" 2>&1
  "${env[@]}" "$py" "${pt[@]}" --basetemp="$ST/pytest_tmp/$1_f" tests \
    --continue-on-collection-errors > "$out/full.out" 2>&1
  echo "$1 conformal: $(tail -1 "$out/conformal.out")"
  echo "$1 full:      $(tail -1 "$out/full.out")"
}

for v in np1212 np1216 np1220 np1224 np1230 np1235 np1240 np1244; do
  run_one "$v" &
done
wait
