# Phase 8: launch, test and rebuild commands (as actually run, 2026-12-19)

Run from the repository root; Python is the project venv (`.venv/Scripts/python.exe`) unless stated;
set `PYTHONIOENCODING=utf-8` in Git Bash. Nothing below pushes, uploads or downloads research data.

## Launch (end user)
1. Extract `dist/ECORESOLVE-7.0.1.zip` anywhere (paths with spaces are fine).
2. Double-click `ECORESOLVE-7.0.1\Start ECORESOLVE.cmd`. Needs Python ≥ 3.9 (`py -3` or `python`); no admin rights,
   no internet. The browser opens `http://127.0.0.1:8765/` (or the next free port). Stop with Ctrl+C in the window or
   **Stop the local server** on the Replay & sources view.
- Development copy without packaging: `.venv/Scripts/python.exe app/server.py --port 8791 --no-browser`.

## Tests
| purpose | command | needs |
|---|---|---|
| Python suite | `.venv/Scripts/python.exe -m pytest -o addopts="" -q -rs` | committed files; Node.js for `tests/test_phase8_app.py` view-logic tests (skipped if absent); the Phase-4 lock test skips without the private Phase-4 cache |
| release build | `.venv/Scripts/python.exe scripts/phase8_package_app.py` → `dist/ECORESOLVE-7.0.1/`, `dist/ECORESOLVE-7.0.1.zip`, `reports/phase8/distribution.json` | committed `app/` only; refuses to build 7.0.0 |
| launch tests from the ZIP | `.venv/Scripts/python.exe scripts/phase8_launch_test.py "<folder outside the repo>"` → `reports/phase8/launch_test.json` | Windows `cmd.exe`, `py -3` |
| browser test tooling (once) | `cd app/e2e && npm install --ignore-scripts` (puppeteer-core 24.43.1, pinned in `package-lock.json`; test-only, never shipped) | network once for npm; system Chrome |
| Phase-8 regressions | `node app/e2e/phase8_regressions.cjs http://127.0.0.1:<port> reports/phase8/after after` | a running server; `app/e2e/fixtures/projection_points.json` |
| Phase-7 browser suite | `node app/e2e/run_e2e.cjs http://127.0.0.1:<port> reports/phase8/after_p7suite` | a running server |
| demo walk-through | `node app/e2e/phase8_demo_walkthrough.cjs http://127.0.0.1:<port> reports/phase8/demo` | a running server |
| value verification | `.venv/Scripts/python.exe scripts/phase8_verify_values.py reports/phase8/after/csv reports/phase8/values_verification.json` | committed evidence + `src/ecoresolve` |
| hashes | `.venv/Scripts/python.exe scripts/phase8_hashes.py final` then `--compare initial final` | — |
| diagnostics ZIP | `.venv/Scripts/python.exe scripts/phase8_diagnostics.py` | the outputs above |

## Rebuilds and private caches
| rebuild | command | private (git-ignored) inputs needed |
|---|---|---|
| 7.0.1 release ZIP | `scripts/phase8_package_app.py` | **none** (uses committed `app/`) |
| projection fixture (test-only) | `scripts/phase8_projection_fixture.py` | none (pyproj + committed `app/data/base.json`) |
| app data bundle `app/data` (version 7.0.0; not rebuilt in Phase 8) | `scripts/phase7_build_app_data.py` | **yes**: `data/intermediate/phase5/` (30 m grids), `data/intermediate/benchmark/`, `data/raw/boundaries/geoBoundaries-IND-ADM2_simplified.geojson` |
| research results behind the manuscript | commands in draft 3 §7 | **yes**: Landsat, CHIRPS, IMD and GLCLUC caches regenerated from public sources (large downloads; not done in Phase 8) |
| Phase-6 evidence and replay | `scripts/phase6_*.py` (see `reports/phase6_commands.md`) | yes, as for Phase 6 |
