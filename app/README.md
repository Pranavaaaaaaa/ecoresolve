# ECORESOLVE: survey planning in Karnataka (local application, release 7.0.1)

*Release 7.0.1 (Phase 8) repairs the map projection, unifies the comparison state used by every view and export, and
guards stage loading. The data bundle is unchanged (version 7.0.0). Release 7.0.0 (Phase 7) is kept as built.*

ECORESOLVE answers one question: **should we keep our five survey sites after a new land-cover map arrives?**

It is a historical research prototype for replay and decision support. Field status of every block is unknown. It
does not show current conditions or forecasts. It claims nothing about agroforestry, plantation suitability, drought
attribution, causal benefit or predictive accuracy.

## Launch

| Situation | Command (from the project root) |
|---|---|
| Normal use (offline) | double-click `ECORESOLVE.cmd`, or run `ECORESOLVE.cmd` in a terminal |
| Options | `ECORESOLVE.cmd --port 8800 --no-browser` |
| Stop | Ctrl+C in the window, or **Replay & sources → Stop the local server** |
| One-time data rebuild (separate setup, needs `.venv` and the local caches) | `ECORESOLVE_setup.cmd` (runs `scripts\phase7_build_app_data.py`) |
| Build the stand-alone distribution | `.venv\Scripts\python.exe scripts\phase8_package_app.py` → `dist\ECORESOLVE-7.0.1\` and `.zip` (the Phase-7 packager built 7.0.0 and is not rerun) |

- **Requirements:** Python 3.9 or newer, standard library only. No admin rights and no internet.
- **Python lookup:** the launcher uses `.venv` if present, then `py -3`, then `python`.
- **Port:** the app opens `http://127.0.0.1:8765/` and moves to the next free port if that one is busy.
- **Distribution:** extract `dist\ECORESOLVE-7.0.1.zip` anywhere (paths with spaces are fine) and double-click
  `Start ECORESOLVE.cmd`.

## What is inside

| Part | Files | Role |
|---|---|---|
| Server | `server.py` | Uses only the Python standard library. Binds to 127.0.0.1 and rejects foreign Host headers. Serves only an allowlist: `web/` plus the data files listed in `data/manifest.json`. Checks SHA-256 of every data file at start-up. Sends a strict CSP (`default-src 'self'`). Supports GET/HEAD only, plus a token-protected `POST /api/shutdown`. No uploads, no shell, no outbound requests. |
| Web app | `web/` | Plain ES modules, SVG and canvas. No libraries, fonts, tiles or CDNs. Views: Decision, Compare plans, Block evidence, Replay & sources. Also a CSV export and a printable brief. |
| Data bundle | `data/` | Versioned (7.0.0), deterministic and allowlisted. Built by `scripts/phase7_build_app_data.py` from the frozen Phase-6 evidence through the existing state engine, in an isolated temporary store. See below. |
| Browser tests | `e2e/` | Test-only. Pinned `puppeteer-core` 24.43.1 (Apache-2.0) drives the installed Chrome. Not needed to run the app; never shipped. `fixtures/projection_points.json` holds independent pyproj positions for the map-geometry checks. |

### Data contract

| File | Contents | When the app reads it |
|---|---|---|
| `base.json` | 31 block footprints (EPSG:32643, true 1.92 km squares). District outlines (geoBoundaries ADM2 2021, ODbL, clipped and generalised). Graticule. The 39 stage IDs, without content descriptions. | always |
| `stages/<stage>.json` | The derived state at one replay stage: monitoring up to that month, retrospective labels, and from Stage A the design maps and plan, from Stage B the 2021 intervals, the 111 choices, the separation audit, the X05-unavailable simulation and the dated correction. Sources are filtered to the stage. | only the current stage |
| `grids/archive\|A\|B/<block>.json` | 64 × 64 30 m layers, checked at build time against the Phase-5 pixel counts and footprint origins | only when the stage has reached that tier |
| `cards/<block>.png` | Phase-5 field-card maps (design-stage content) | from Stage A |
| `manifest.json` | Version, SHA-256 of every file, SHA-256 of every research input | at server start |

**Stage gating.** An earlier stage never fetches a later projection or grid. The URL hash is sanitised on every change:
alternative, preference, simulation, units and later layers are dropped before Stage B. Tests cover text, accessible
labels, tooltips, exports, the brief and network requests.

## Tests

```
.venv\Scripts\python.exe -m pytest -o addopts="" tests\test_phase7_app.py     # parity, gating, integrity, server safety
.venv\Scripts\python.exe -m pytest -o addopts="" tests\test_phase8_app.py     # versions, unchanged bundle, view state, projection
cd app\e2e && npm install --ignore-scripts && node run_e2e.cjs http://127.0.0.1:8765 ..\..\reports\phase8\after_p7suite
node phase8_regressions.cjs http://127.0.0.1:8765 ..\..\reports\phase8\after after   # map, selection, print, races
node phase8_demo_walkthrough.cjs http://127.0.0.1:8765 ..\..\reports\phase8\demo
.venv\Scripts\python.exe scripts\phase8_launch_test.py "<folder outside the repo>"   # from the 7.0.1 ZIP: spaces, busy port, restart, corrupt data
```

## Licences

- Code: project code.
- Data: derived from ESA WorldCover (CC BY 4.0), GLAD GLCLUC v2 (see the GLAD dataset terms), Landsat C2 L2 (USGS,
  public domain) and geoBoundaries (ODbL 1.0).
- The distribution includes `NOTICE.txt`. No raw imagery is shipped.
