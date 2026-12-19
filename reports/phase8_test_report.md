# Phase 8 test report (2026-12-19)

All results below were obtained on the **packaged release**: `dist/ECORESOLVE-7.0.1.zip`, extracted to
`…\jobs\d493d8c7\tmp\release test 7.0.1\Clean Copy With Spaces\ECORESOLVE-7.0.1` (a path with spaces outside the
repository) and started through its own `Start ECORESOLVE.cmd`. The final archive was rebuilt once after a wording
change in the printed brief, and every check was repeated on the rebuilt archive. The figures below are from that
final run.

## Summary
| suite | result | record |
|---|---|---|
| Launch from the extracted ZIP (members, SHA256SUMS, cold start, versions, data, client, port fallback, two token shutdowns, restart, corrupt file) | **11/11** | `reports/phase8/launch_test.json` |
| Phase-8 regressions (map geometry and pixels, usability, selection consistency, print per stage, races, network) | **95/95**; on 7.0.0: 35/95 | `reports/phase8/after/phase8_regressions_after.json`; `reports/phase8/before/phase8_regressions_before.json` |
| Phase-7 browser suite (unchanged expectations) | **64/64** | `reports/phase8/after_p7suite/e2e_results.json` |
| Research values vs evidence and downloaded CSVs | **46/46** | `reports/phase8/values_verification.json` |
| Corrected demo walk-through | **11/11** | `reports/phase8/demo/demo_walkthrough.json` |
| Python suite | **266 passed, 1 skipped, 98 warnings** | `reports/phase8/pytest_full.txt` |
| Hash comparison, initial vs final | protected inputs 47/47 unchanged; 7.0.0 ZIP, briefs, reports, handovers, manuscripts, app data unchanged | `data/processed/phase8/hash_compare_initial_vs_final.json` |

**Network.** Every browser run used host-resolver rules that make every host except 127.0.0.1 unresolvable, and every
request was logged: 292 (regressions), 95 (Phase-7 suite) and 25 (demo) requests, all loopback.

**Console errors.** Only the two HTTP 503 responses injected on purpose by the failure tests; no page errors.

## Python suite details
- **Skip:** `tests/test_phase4_locks.py:38`, "no Phase-4 cache". This is the same skip as in Phase 7; the private
  Phase-4 cache is not present on this machine.
- **Warnings:** 98, all from earlier tests. 94 come from `tests/test_phase3_locks.py` (a pandas date-format UserWarning
  and a NumPy timedelta DeprecationWarning); the others include one NumPy RuntimeWarning in `tests/test_statespace.py`.
  None comes from a Phase-8 test.
- **New Phase-8 tests:** `tests/test_phase8_app.py`, 7 tests:
  - versions (app 7.0.1, data 7.0.0);
  - the app data bundle is unchanged since the start of Phase 8 (139 files);
  - the 7.0.0 ZIP is untouched;
  - the corrected world-transform formula;
  - exact design regrets for all 111 plans;
  - the resolved view state for the three sequences plus simulation and hectares (`tests/phase8_view_logic.mjs`, run with
    Node);
  - the projection identity.
- **Phase-7 tests:** `tests/test_phase7_app.py` passes unchanged.

## Phase-8 regressions by area (packaged 7.0.1; 7.0.0 in brackets)
| area | checks | 7.0.1 | 7.0.0 |
|---|---|---|---|
| map: geometry, pixels, usability (4 widths) | 55 | 55 | 17 |
| selection consistency (sequences 1–3) | 18 | 18 | 11 |
| print per stage | 7 | 7 | 1 |
| races and delayed responses | 13 | 13 | 4 |
| network (loopback only, no external request) | 2 | 2 | 2 |

**Already guarded in 7.0.0.** These passed before any change and are kept as regression tests:
- a late 2021 overlay response after returning to Stage A is discarded;
- an invalid future deep link at the archive is sanitised;
- play from the last stage restarts at the archive;
- B03's June 2021 record is absent at 2021-05 and reported at 2021-06.

Also unchanged from 7.0.0: the rank-5 → 2021-only screen, highlighted row, map and brief already agreed; only the CSV
disagreed (`is_selected` marked rank 5).

**Key measurements.**
- **Geometry.** Graticule intersections from the browser's actual matrix match an independent pyproj projection to
  0.00 px at fit, after pan and after resize, at all four widths. District vertices match
  (w/2 + (x−cx)k, hh/2 + (cy−y)k) to 0.0 px. On 7.0.0 the error was 1,415–3,918 px and no vertex was visible.
- **Print map.** The print map fits the independent projection with a residual of 0.001.
- **Pixels.** Turning the context layer on changes 20.9% (desktop), 18.1% (laptop), 14.5% (tablet) and 33.8% (phone) of
  label-free viewport pixels; on 7.0.0 it changed 0%.
- **Zoom to Block.** X05 and X13 fill 56–59% of the shorter unobstructed side at all widths (7.0.0: 18%).

## Tested vs declared environments
| | tested | declared |
|---|---|---|
| OS | Windows 11 Home Single Language 10.0.26300 | Windows 10/11 |
| Python | 3.13.0 (`py -3`) for the launcher | ≥ 3.9, standard library only |
| Browser | Google Chrome 158.0.8127.108, headless, via puppeteer-core 24.43.1 on Node 20.20.2 (test-only) | any current Chromium-based browser or Firefox; **only Chrome was tested** |
| Widths | 1440×900, 1280×800, 820×1180, 390×844 | — |
| Print | Chrome print-to-PDF | physical printers not tested |
| Assistive technology | keyboard focus and picker checks only | **no screen-reader session was run** |

## Screenshots and PDFs inspected
- Before and after at four widths: map at fit, context on and off.
- Zoom to Block: X05 and X13.
- Missing monitoring: X13.
- Rank 5 selected; 2021-only; hectares with the chart visible.
- Simulation.
- The phone decision view.
- The print map area against the screen.
- Brief PDFs for S00_archive, M2021-06, A_design_maps and B_wc2021.
- The 11 demo steps.

Defects found by inspection and fixed in Phase 8, each followed by a re-run:
- the phone map was too short for a 60% zoom;
- the phone layout overflowed horizontally on Evidence and Replay;
- print-map labels overlapped symbols;
- a "Monitoring through —: 0 of 0" sentence on the archive brief.
