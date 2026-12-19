# Phase 7 test and offline-network report (2026-12-19)

All results below come from actual runs on this machine (Windows 11, Python 3.13.0, Node 20.20.2, Google Chrome via
`puppeteer-core` 24.43.1 headless). Raw results: `reports/phase7/e2e_results.json`, `reports/phase7/launch_test.json`,
`reports/phase7/pytest_phase7.txt`.

## 1. Full Python suite

`.venv\Scripts\python.exe -m pytest -o addopts="" -q -rs`: **259 passed, 1 skipped.**

- **Skip:** `tests/test_phase4_locks.py:38` ("no Phase-4 cache"), as in Phase 6; the held-out cache was never
  created.
- **No failures.**
- **New this phase:** 14 tests in `tests/test_phase7_app.py`.

| Test | What it proves |
|---|---|
| manifest integrity | every bundle file matches its SHA-256; every research input hash equals the current file; grid checks 31/31 (cohort, design, 2021, footprint origin) |
| base ids / no stage content | 31 unique blocks as true 1.92 km squares; 39 stages (1 archive, 36 months, A, B); `base.json` holds no eligibility, plan, regret, hash or 2021 product name |
| stage projections reveal nothing later | for all 39 stages: no design before A, no decision before B, no late arrival before 2021-06; no WorldCover 2021/v200 text before B; no WorldCover 2020, plan or eligibility before A; monitoring months never after the stage |
| snapshot hashes | A and B equal Phase 6; all 39 equal the Phase-7 audit |
| 111 alternatives parity | ranks 1–111, blocks and worst cases equal the archived CSV; 259/2074; 31/199; X14 tie; 3.0899 pp |
| separation / latest map only | 649/4276 vs 259/2074, X05→X16, 2.6898 pp, all swaps separated; top five identified, original-map worst 31/199 |
| X05 unavailable, corrections | 22 feasible, X13 = X14 on maximum, X13 wins on mean; 2 current + 2 superseded |
| monitoring parity | 1,116 rows: 822 / 180 / 114; zero cohort X04 X13 X14 X15; X12 = 9; 160 for the five; X05 29; X13 0 of 36; inclusive age 0 when reportable; suppressed never numeric; sampled rows equal the Phase-6 CSV |
| retrospective / late arrival | 37 labels (10 reported); B03 2021-06: 0 rows before import, 1 after; absent at 2021-05 |
| Stage A plan | B03 X05 X06 X07 X17, 65/1463, unique, 27 eligible, 4 exclusions with codes |
| grids agree | per block: overlay pixel counts equal the displayed px and 2021 lo/hi; cohort grid equals n_cohort; archive and A grids carry no 2021 layer |
| server safety | 200 + strict CSP on `/`; foreign Host → 421; traversal and non-allowlisted paths → 404; PUT → 405; shutdown without or with a wrong token → 403, with the token → 200 and the thread ends |
| corrupt / missing data | a one-character change in a copy under a path with spaces is caught by name; the page is HTTP 503 with no script; a missing manifest gives "Missing data bundle" |
| protected inputs unchanged | all 48 protected research files still match the audit hashes |

## 2. Browser tests (real Chrome, headless): 64/64 passed

- **Command:** `node app/e2e/run_e2e.cjs http://127.0.0.1:8770 reports/phase7`.
- **Target:** the packaged distribution (`dist/ECORESOLVE-7.0.0`), started through its own double-click launcher.

| Group | Checks |
|---|---|
| Opening view | Stage B decision; 12.49 % / 15.58 % / 3.09 pp; both status chips; 31 map blocks; 5 kept, 4 excluded, 1 proposed |
| Map | click selects; keyboard Tab + Enter selects; "Block" zoom shows the true footprint (129 px at that zoom) with the 30 m overlay image; Fit returns to the overview |
| Missing data | X13 "no tall-tree cohort … not absence"; X12 insufficient cohort (keyboard picker); X05 strip 29 reported + 7 suppressed; chart has 20 separate line runs (breaks at gaps); 160 of 180 and 822 of 1,116 shown separately; 9 evidence grids |
| Compare | 111 rows; Out = X05 → 22; + In = X13 → rank 2; clear → 111; sort descending with `aria-sort`; row click → rank 5 (X05 → X16); keyboard Enter on a row → rank 3; hectare view separate; 2021-only view says "Nothing is saved" |
| Simulation | banner + 22 rows + X13/X14 tie; CSV labelled SIMULATED; one-action reset removes the banner and the URL state |
| Exports | comparison CSV with header + 111 rows, stage and scenario lines; brief contains IDs, six losses, sources, definition, caveats and scenario; A4 PDF printed; Escape closes |
| Earlier stages | deep link `v=compare&s=M2020-03&alt=5&sim=x05&pref=latest&u=ha&ly=wc21` sanitised to `#v=compare&s=M2020-03&b=X13`; all four views at M2020-03 free of later terms in text, `aria-label` and `title`; no later stage file, grid or card requested; pre-map CSV and brief carry only that stage |
| Replay | late arrival absent at 2021-05 and present at 2021-06 (arrival 8196); Play advances, Pause stops; Stage A shows 4.44 % and no 2021 values; Stage B lists "superseded — not used" |
| Keyboard | arrow keys move between tabs |
| Layout | no horizontal overflow in any of the 4 views at 1366×768, 1440×900, 820×1180 and 390×844 (16 checks) |
| Network / console | 95 requests, **all to 127.0.0.1**; no console errors or warnings |

**Offline method.**
- Chrome ran with `--host-resolver-rules="MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"`, which makes every other host
  unresolvable, and with background networking, sync and component updates disabled.
- Every request was logged and compared against the loopback base URL.
- The page's own CSP (`default-src 'self'`) would block any other origin anyway.
- During development, a CSP violation for inline `style` attributes was found and fixed: styles are now set through
  the CSSOM.

## 3. Launch tests: 7/7 passed

- **Command:** `python scripts/phase7_launch_test.py`.
- **Setup:** the distribution is copied into a temporary folder `…\ecoresolve launch …\My Documents copy\ECORESOLVE
  7.0.0\` and started with the same `cmd /s /c ""…\Start ECORESOLVE.cmd" …"` quoting that Explorer uses for a double
  click.
- **Results:**
  - cold start with health ok;
  - the data bundle is served;
  - a second instance on the busy port moves to the next port and says so;
  - both instances stop through the token-protected API and their processes exit;
  - a restart on the original port works;
  - an altered data file gives HTTP 503 with the named file and an actionable message.
- **Root launcher:** `ECORESOLVE.cmd` was also started from the repository root (health ok, HTTP 200) and stopped
  cleanly through the API.
- **Not needed and not used:** admin rights.

## 4. Visual inspection

- **Inspected:** every screenshot in `reports/phase7/screenshots/`.
- **Fixes made during inspection:**
  - the map fit to the final layout;
  - the legend moved out of the map surface;
  - graticule labels moved to the edges and spaced;
  - district names are dropped where they collide;
  - the X05/X13 cards wrap;
  - the timeline wraps;
  - the anomaly legend no longer overlaps;
  - the map no longer jumps when keyboard focus is restored;
  - caveats are stage-dependent, after the browser test found a "WorldCover 2021" caveat at an earlier stage;
  - the brief map no longer overlaps district names with block IDs.

## 5. Not verified / open

- **No packaged executable** was built; the distribution relies on an installed Python 3.9+.
- **Other browsers:** headless Chrome only; Edge (Chromium) is installed but was not run separately.
- **Screen readers:** no screen-reader session was run. Accessibility is covered by keyboard paths, roles, labels and
  text equivalents only.
- **Real printing:** print output was checked with the browser's PDF printer (A4), not on paper.
