# Evidence for the 2026-12-08 audit

These scripts and outputs back the verdicts in [16_cross_audit_synthesis.md](../16_cross_audit_synthesis.md) and the blocker table of [14_roadmap.md](../14_roadmap.md). Each script states its question, its data-generating process and its seed in its docstring. Each `.out` file is the output quoted in the audit.

## Environment

All Python scripts ran against temporalcv at commit `55b87d9`, installed in editable mode:

| Placeholder | Meaning |
|---|---|
| `$PY` | Python 3.13.17 with numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, arch 9.0.0, scikit-learn 1.9.1, pandas 2.3.3, matplotlib 3.11.2, Sphinx 9.2.0, myst-parser 5.2.0, mypy 1.20.2 |
| `$LOW` | Python 3.10.22 with the lowest declared versions: numpy 1.21.2, scipy 1.7.2, statsmodels 0.13.1, pandas 2.0.3, scikit-learn 1.0.2, matplotlib 3.5.0 |
| `$R_LIBS` | An R 4.5.2 library with forecast 9.0.2, sandwich, lmtest and urca |
| `<repo>`, `<site-packages>` | The repository root, and `$PY`'s site-packages, in quoted output |
| `$S/`, `$T/` | Scratch folders of the audit pass and of the cross-audit pass. They are not kept; the files that mattered are copied here |
| `WORK` | An environment variable naming a scratch folder, for the `tooling/` scripts that build venvs, copy the repository or write intermediate JSON |
| `REPO55` | A `git archive 55b87d9` copy of the repository (default `$WORK/repo55`), used by `tooling/` so that no run touches the working tree |
| `C_REVIEW` | The audit pass's hand-review of every documentation code block, which `tooling/e12_analyze.py` reads. It is not kept, so that script cannot be rerun from this folder; its output is |

Run every Python script from its own folder with `$PY -I <script>.py > <script>.out 2>&1`; `-I` keeps the current folder off `sys.path`. Files a rerun writes that are not evidence (fetched inputs, JSON, venvs, a local R library) are ignored by `.gitignore` in this folder. Scripts that call R need `R_LIBS` set. Scripts that need data take its path as an argument, as noted below.

## Folders

| Folder | What it holds | Where it is used |
|---|---|---|
| `phase2_verify/` | The main thread's independent re-run of the code-level blockers during the audit (`blockers.py`, `blockers2.py`), and the R reference regeneration (`r/generate_reference.R`, its CSV and its console output) | 14 §1, column "Main ✓" |
| `refuter/` | The Phase 3 refuter's scripts (`c1`–`c17`), the outputs it saved, its R re-generation (`r12/`) and its full report (`verdicts.md`) | 14 §1, column "Refuter"; 00 §5 |
| `resolve/` | The cross-audit pass's checks of code-decidable disagreements (`r1`–`r8`) and the unsuppressed Sphinx build log | 16 §1 (S1–S25) |
| `multistep/` | E1 (DM variance at h > 1, with R and statsmodels parity), E3 (GW at h > 1), E4 (encompassing at h > 1) | 16 §2 |
| `claims_codex/` | E9b: the 16 defect claims only the Codex audit made (X1–X16), each re-run with an independent seeded check | 16 §2, §6 |
| `sources/` | P4, P5, P7: scripts that check what the primary sources say against the code (embargo, SPA recentring, Lobato's critical values). Page references for P1–P7 are in its `RESULTS.md` | 16 §3 |
| `splitters/` | E15: the size contract of the five other splitters (fold count, training and test size, gap, purge, embargo, coverage), compared with scikit-learn's `TimeSeriesSplit`; `e15_pins.py` and `pytest_runs/` record which tests pin each behaviour | 16 §2 (E15) |

| `claims_gemini/` | E9a: the defect claims only the Gemini audit made (G1–G18), each re-run with an independent seeded check | 16 §6 |
| `bootstrap_spa/` | E2 (wild cluster bootstrap) and E5 (SPA, Reality Check, StepM and MCS against arch 9.0), with `spa_hansen.py`, a prototype written from Hansen (2005) | 16 §2 (E2, E5) |
| `gates/` | E6 (the shuffled-target gate under the null, and E6b on the minimum shift), E7 (the two theoretical-bounds gates), E8 (MC-SS), E14 (lag 0) | 16 §2 |
| `tooling/` | E10 (the numpy floor, in eight Python 3.10 venvs), E11 (`import temporalcv`), E12 (which tool runs the documentation's code), E13 (a same-data comparison with R) | 16 §2; 14 §2 |
| `web/` | W1–W5: use of the package, the registry and source facts the audits cite, JOSS's 2026 rules, what Read the Docs serves, the recent papers. All read-only | 16 §4 |
| `replication/` | R1: a replication target for each public method, with the parity and published-table checks that were run (Hansen's and Gneiting and Raftery's tables, KPSS on Nelson–Plosser, M4 Naive2, the bootstrap variances) | 16 §4 (R1); 14 §2 (2.4.0) |

## Commands for `resolve/`

| Script | Settles | Command |
|---|---|---|
| `r1_lag52_cw_shape.py` | S4, S5, S6 | `$PY -I r1_lag52_cw_shape.py`. The saved output omits statsmodels' repeated `SingularMatrixWarning` lines from stderr; stdout is unchanged |
| `r2_aci_variants.py` | S16 | `$PY -I r2_aci_variants.py` (about 20 s) |
| `r3_sn_critical_values.py` | S8, S9 | `$PY -I r3_sn_critical_values.py` (about 20 s) |
| `r4_m4_origins.py` | S7 | `$PY -I r4_m4_origins.py <folder with the official M4 Yearly…Hourly train and test CSVs>` (the `datasetsforecast` cache) |
| `r5_hac_parity.py` | S13 | `$PY -I r5_hac_parity.py` |
| `r6_sliding.py`, `r6b_sliding_grid.py` | S25 | `$PY -I r6_sliding.py`; `$PY -I r6b_sliding_grid.py` |
| `r7_compare_multiple.py` | S1 | `$PY -I r7_compare_multiple.py` |
| `r8_library_facts.py` | S2, S12 | `$PY -I r8_library_facts.py` |
| `sphinx_nosuppress.log` | S3 | From `docs/`: `$PY -m sphinx -b html -E -q -D suppress_warnings=none . <out>/html -d <out>/doctrees -w <out>/warnings.log`. A rerun on 2026-12-08 gave the same counts: 0 `xref_missing`, 8 `toc.not_included`, 3 `docutils` |
| (command only) | S11 | From the repository root: `$PY -m mypy src/temporalcv --show-error-codes --python-version 3.13` (1 error with arch installed), then the same with `--python-executable` pointing at an environment without arch (clean) |

## Commands for the other folders

- `phase2_verify/`: `$PY -I blockers.py`, `$PY -I blockers2.py`. The R script runs with `R_LIBS=$R_LIBS Rscript generate_reference.R`. Their outputs are quoted in 14 §1 rather than saved separately.
- `refuter/`: see the header of `verdicts.md`. Each claim names its script, its environment (`$PY`, or the PyPI 2.3.0 wheel) and its output.
- `multistep/`: `$PY -I e1_dm_size.py`, `$PY -I e3_gw_size.py`, `$PY -I e4_enc_size.py`; `R_LIBS=$R_LIBS $PY -I e1_parity.py` (it writes `data/` and calls `e1_parity.R`). Its `RESULTS.md` holds the agent's full report.
- `claims_codex/`: `$PY -I x01_cw_absolute_scale.py`, and so on for each `x*.py`. The exceptions:
  - `x10_citation_cff.py` needs a separate environment with cffconvert 2.0.0 (`uv venv && uv pip install cffconvert==2.0.0`). It reads the CFF 1.2.0 JSON schema from `$CFF_SCHEMA` (download `schema.json` from the citation-file-format repository at tag 1.2.0; its sha256 begins `0b8d2214`).
  - `x12_season_length.py` reads the official M4 CSVs from `$M4_DIR` (default: the `datasetsforecast` cache under `~/.cache`).
  - `x14_example10.py` and `x16_kfold_pct.py` run the repository's examples; set `MPLBACKEND=Agg`. `x14` takes about 5 minutes.
  - `x15_docs_nav.py` reads a local Sphinx HTML build from `$DOCS_HTML`; `x15b_live_urls.py` makes HTTP requests and records the date.
  - Scripts locate the repository from their own path; `TEMPORALCV_REPO` overrides it.
- `sources/`: `$PY -I p4_embargo.py`, `$PY -I p5_recentring.py`, `$PY -I p7_lobato_sim.py`.
- `splitters/`: `$PY -I e15_walkforward.py`, and likewise for `e15_purged_walkforward.py`, `e15_blocked.py`, `e15_purged_kfold_cpcv.py` and `e15_sklearn_reference.py`. `e15_pins.py <correction> <result file>` patches one correction into the installed package in memory and runs the test suite (the commands are in `RESULTS.md`). Only the `.result` summaries are kept; the full pytest logs are not.

- `claims_gemini/`: `$PY -I -B g01_g02_changepoint.py > g01_g02_changepoint.out 2>&1`, and so on for each `g*.py`. `-B` keeps `__pycache__` out of the folder. The exception is `g12_monash_case.py`, which runs in a separate venv holding datasetsforecast 1.1.0 (the section on G12 in `RESULTS.md` lists its packages). It blocks the network and points `XDG_CACHE_HOME` at an empty folder, so it never downloads.
- `bootstrap_spa/`: `$PY -I e2_wild_cluster.py` (about 5 minutes on 48 processes), `$PY -I e2b_centring.py`, `$PY -I spa_hansen.py`, `$PY -I e5_spa_compare.py`, `$PY -I e5_spa_size.py`, `$PY -I e5_mcs.py`. `e5_common.py` is a module the `e5_*` scripts import.
- `gates/`: `$PY -I -B <script>.py` for each script. The last line of `e8_mcss_inflation.out` ("wall 3.34 s") was appended by hand and is not printed by the script.
- `tooling/`: set `WORK` (and `REPO55` if the copy is elsewhere). `bash e10_build_venvs.sh` builds the eight venvs; `bash e10_run_tests.sh` runs the probe, the conformal tests and the full suite in each, writing `e10_out/<venv>/`. `$PY -I e11_importtime.py` and `$PY -I e11_who_imports.py` measure the import. `bash e12_run_tools.sh` runs Sybil and pytest-markdown-docs; `$PY -I e12_ast_bind_scan.py` runs the scan; `bash e12_myst_render.sh` builds the marker test page. `R_LIBS=$R_LIBS $PY -I e13_dm_vs_r.py` runs the R comparison (it calls `e13_r_dm.R`). Four outputs over 100 KB and the venvs are not kept; `RESULTS.md` lists them.
- `web/`: see the head of `web/RESULTS.md`. These scripts query live services, so a rerun reports the state on the day it runs.
- `replication/`: `$PY -I <script>.py > <script>.out 2>&1` for each script; `Rscript kpss_nporg.R > kpss_nporg_R.out` with `R_LIBS` set. `cw_parity.py` also needs the R package forecastdom 0.1.1 in `R_LIBS`. `data/` holds the inputs the scripts read; `scripts/xlsx_dump.py` and `sim/u1.py` are helpers.

## Rerun checks (2026-12-08)

One representative script per folder copied in the cross-audit pass was rerun from this folder and its output compared with the saved `.out`:

| Folder | Script | Result |
|---|---|---|
| `claims_gemini/` | `g12_monash_case.py` (in its own venv) | Identical after the path placeholders are applied |
| `bootstrap_spa/` | `spa_hansen.py` | Identical |
| `gates/` | `e8_mcss_inflation.py` | Identical, except the hand-appended wall-time line |
| `tooling/` | `e13_dm_vs_r.py` | Identical after the path placeholders are applied |
| `replication/` | `kpss_nporg.py` | Identical |
| `web/` | all eleven scripts | See `web/RESULTS.md`: identical, or differing only where a live service changed or rate-limited |

Earlier reruns reproduced `multistep/`, `claims_codex/`, the `splitters/` grids, and `claims_gemini/` g13, g15 and g16 byte for byte.

## What is not here

- Third-party code that an agent downloaded and read, such as copies of Giacomini's GW code. Its licence is unknown, so the reports describe it and do not redistribute it.
- Primary sources (papers). [16 §3](../16_cross_audit_synthesis.md#3-settled-by-primary-sources) cites each one by page, with how it was accessed.
- Large build outputs (the Sphinx HTML) and the M4 data.
