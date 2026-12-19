# RESEARCH HANDOVER: Phase 8, final evaluation and local release (2026-12-19)

**Phase.** Phase 8, the final planned engineering phase: repair of the application defects identified in review, final
evaluation, manuscript review copy and local release packaging.
- **Starting HEAD:** `0b1503e` (Phase 7 accepted).
- **Status:** complete and stopped at the final handover. **No Phase 9 was started.**
- **Previous handovers** are kept: `RESEARCH_HANDOVER_phase7.md` (archived unchanged), `_phase6.md`, `_phase5.md`,
  `_phase4.md`, `_phase3.md`, `_phase2c.md`, `_phase2b.md`, `_phase2.md`.
- **Boundary kept.** Local commits only. No push, publication, submission, contact, payment or account. No data
  downloaded, no rainfall work resumed, no holdout opened, no selection rerun.

## 1. Verdicts (`reports/phase8_verdict.md`)
- **Application: READY FOR LOCAL RESEARCH DEMONSTRATION.** Every map, export, replay, integrity and packaged-launch
  check passed on `dist/ECORESOLVE-7.0.1.zip`, extracted to a path with spaces outside the repository and started
  through its own launcher.
- **Manuscript: draft 3 ready for PI review; not ready for submission.** It is blocked on PI items: authorship, five
  full texts, citation details, Appendix C facts, table T3 and the APC.

## 2. Final archives and digests
| archive | SHA-256 | bytes |
|---|---|---|
| `dist/ECORESOLVE-7.0.1.zip` (runnable release; app 7.0.1, data 7.0.0) | `4a2a2684be2846bd8c3d430d5b946c3954ab122b5221d54df0704a6d913cd92f` | 1,448,153 |
| `reports/phase8/phase8_diagnostics.zip` | `9b5a9dfdaf455455c306764d64d1be68450c9ae1d6d26af564e5995b2a117066` | 7,322,811 |
| `dist/ECORESOLVE-7.0.0.zip` (Phase 7, untouched) | `e24deaf8726552b5f47567c96c641eafce6cb28625fb0d7b1564e417566be402` | unchanged |

`dist/` is git-ignored, as in Phase 7. Rebuild the release with `python scripts/phase8_package_app.py` from committed
files only. The diagnostics ZIP was extracted and verified (91 members, 0 checksum failures, 0 broken links;
`reports/phase8/phase8_diagnostics_manifest.json`).

## 3. Launch
1. Extract `dist/ECORESOLVE-7.0.1.zip`.
2. Double-click `ECORESOLVE-7.0.1\Start ECORESOLVE.cmd`. This needs Python ≥ 3.9; no admin rights and no internet.
3. The app opens at `http://127.0.0.1:8765/`, or the next free port.

To stop it, press Ctrl+C or use **Replay & sources → Stop the local server**. From the repository you can also run
`ECORESOLVE.cmd`. All commands are in `reports/phase8_commands.md`.

## 4. Work completed (by brief section)
1. **Map repair (§1).**
   - **Reproduction on 7.0.0:** 35/95 checks passed; vertices were off by 1,415–3,918 px, and the context layer changed
     no pixel.
   - **Fix:** the world transform becomes `translate(w/2 − cx·k, hh/2 + cy·k) scale(k)`, one `projection()` function
     shared by screen and print.
   - **Proof:** the browser matrix matches an independent pyproj fixture to 0.00 px at fit, pan, zoom and resize; the
     context layer now changes 14.5–33.8% of label-free pixels; print and screen were compared.
   - **Usability:**
     - a toolbar above the map with a labelled **Go to block** picker by code and district;
     - the overlay name with product, year and radius, plus a legend and loading and failure messages;
     - stale imagery removed on change;
     - markers clear of controls at fit, X15 included;
     - Zoom to Block about 60% of the unobstructed area (X05, X13: 56–59%);
     - wrapped coordinates, focus kept after re-render, no horizontal overflow at 390 px.
2. **Selection consistency (§2).**
   - `resolveView` is the single resolved view state for the screen, map, CSV and brief.
   - The comparator and any set-aside selection are stated.
   - A filter that hides the compared plan says so, and the CSV header records it.
   - Unit-named CSV columns (`*_regret_pct`, `*_area_ha`), with a units line.
   - SIMULATED appears in the screen, file name, columns and brief.
   - Briefs before Stage A have no future legend; every brief and CSV states the replay-order convention.
3. **Race guard (§3).**
   - A generation guard commits each stage together with the state that depends on it.
   - Late and failed responses are discarded; a failed request is evicted from the cache.
   - CSV and print are disabled while loading; print pauses playback.
   - Already guarded in 7.0.0 and kept as regression tests: late overlay, invalid deep link, restart from B, and the
     B03 late June 2021 record.
4. **Values and package (§4).**
   - 46/46 value checks against the evidence and the downloaded CSVs.
   - Protected inputs 47/47 unchanged.
   - Release 7.0.1 built separately from 7.0.0 and tested from the extracted ZIP: launch 11/11, regressions 95/95,
     Phase-7 suite 64/64, demo 11/11.
   - pytest: 266 passed, 1 skipped.
5. **Writing (§5).**
   - Engineering report with diagram and the X05/X13 worked example.
   - Corrected demo, which reselects X05 after X13.
   - Manuscript draft 3 with changelog and evidence table.
   - Final project summary, PI checklist and contribution log.

## 5. Tests (`reports/phase8_test_report.md`)
| suite | result |
|---|---|
| launch from the ZIP | 11/11 |
| Phase-8 regressions (map, selection, print, races, network) | 95/95 (7.0.0: 35/95) |
| Phase-7 browser suite, unchanged expectations | 64/64 |
| research values | 46/46 |
| demo walk-through | 11/11 |
| pytest | 266 passed, 1 skipped (`test_phase4_locks.py:38`, no Phase-4 cache), 98 warnings from earlier tests |

All browser requests went to loopback only. The only console errors are the two HTTP 503 responses the failure tests
inject on purpose.

**Tested environment:** Windows 11 10.0.26300; Python 3.13.0; Chrome 158.0.8127.108 (headless); Node 20.20.2;
puppeteer-core 24.43.1 (test-only).

**Declared support:** Windows with Python ≥ 3.9. Other browsers and screen readers are untested.

## 6. Research values (unchanged; re-verified)
- 111 plans.
- Keep 12.49% (259/2074) vs X05 → X13 15.58% (31/199): 3.09 pp. X14 ties on the worst case and loses on the mean
  (9.58% vs 11.68%).
- Separation: 649/4276 (X05 → X16) vs 259/2074, 2.69 pp.
- 39 stages, 31 footprints, 4 exclusions.
- Monitoring 1,116 rows: 822 reportable, 180 below the cohort threshold, 114 otherwise suppressed; 160/180 for the
  shortlist; zero-cohort X04, X13, X14, X15; X12 = 9 pixels.
- B03's June 2021 value is absent at 2021-05 and present from 2021-06.

## 7. Integrity and unrelated files
- **Hash comparison, initial vs final** (`data/processed/phase8/hash_compare_initial_vs_final.json`):
  - unchanged: the protected research inputs, the 7.0.0 ZIP, the briefs, the Phase-6 and Phase-7 reports, the earlier
    manuscripts and the app data bundle;
  - changed: the app runtime code (6 files, intended), `RESEARCH_HANDOVER.md` (this file);
  - added: draft-3 files and `RESEARCH_HANDOVER_phase7.md`.
- `reports/phase3/karnataka_debug_summary.zip` is untouched (same SHA-256) and not committed.
- **Your Phase-7 copies were removed outside this session.** `app.zip`, `reports/phase7/exports.zip` and
  `reports/phase7/screenshots.zip` were untracked user copies.
  - `app.zip` was already absent when the initial hash snapshot was written, at 21:38:01.
  - The two `reports/phase7/*.zip` files were present then, and the folder's modification time shows they were removed
    at 21:38:16.
  - No command in this session's log deletes them, and Phase 8 neither restored nor recreated them.
  - The unpacked `reports/phase7/exports/` and `reports/phase7/screenshots/` are intact.
  - Please confirm this was intended (PI checklist §B).

## 8. Limitations
- **Scope:**
  - a historical research prototype with field status unknown;
  - mapped crop–tree proximity motivates a survey, and cannot establish agroforestry, planting suitability, forest
    resilience or field benefit;
  - X05 unavailable remains the only simulation.
- **Testing:**
  - Chrome only; no screen-reader session; print checked as PDF only;
  - needs Python on the machine; no executable (accepted in the brief).
- **Rebuilding `app/data`** needs private git-ignored caches (`reports/phase8_commands.md`). The release and the tests
  do not.
- **Scientific status, unchanged:**
  - the international hindcast is exploratory, and its worst-case gain under unresolved labels spans zero;
  - Phase 4 was INCONCLUSIVE on coverage, and no held-out performance was measured;
  - the rainfall sensitivity is incomplete (`reports/phase8_final_project_summary.md`).

## 9. Files and commits
- **Commits (local only):** `efa3834` Phase-8 boundary (app 7.0.1, scripts, tests, reports, manuscript draft 3, records,
  strategist brief); a follow-up commit records this id. Nothing pushed.
- **Reports:**
  - `reports/phase8_verdict.md`, `phase8_test_report.md`, `phase8_ui_parity.md`;
  - `phase8_engineering_report.md` (diagram `reports/phase8/architecture.svg`), `phase8_demo_script.md`;
  - `phase8_commands.md`, `phase8_pi_checklist.md`, `phase8_contribution_log.md`;
  - `phase8_final_project_summary.md`, `phase8_acceptance_plan.md`;
  - `reports/phase8/` (before/after runs, demo, logs, diagnostics ZIP and manifest).
- **Manuscript:** `manuscripts/landsat_recovery_limits_draft3.md`, `manuscripts/draft3_changelog.md`,
  `manuscripts/draft3_evidence_table.md`. Drafts 1–2.2 are unchanged.
- **Code:**
  - `app/server.py` and `app/web/` (7.0.1), `app/README.md`;
  - `app/e2e/phase8_regressions.cjs`, `phase8_demo_walkthrough.cjs`, `fixtures/projection_points.json`;
  - `scripts/phase8_hashes.py`, `phase8_projection_fixture.py`, `phase8_verify_values.py`, `phase8_package_app.py`,
    `phase8_launch_test.py`, `phase8_diagnostics.py`;
  - `tests/test_phase8_app.py`, `tests/phase8_view_logic.mjs`.
- **Strategist input:** `ECORESOLVE_Phase_8.md`, committed unchanged.
- **Progress records:**
  - `PROJECT_STATUS.md`, `TASKS.md`, `BLOCKERS.md`;
  - `DECISIONS.md` (D-052–D-054), `CHANGELOG.md`;
  - `research/research_readiness.md` (gate G8).

## 10. Decisions for the PI (none blocks the demonstration)
1. Accept release 7.0.1 for local demonstration.
2. Work through the manuscript checklist (`reports/phase8_pi_checklist.md`):
   - authors and contributions;
   - full texts and citation details;
   - Appendix C facts;
   - APC and submission.
3. Optional: a person-run screen-reader and second-browser check.
4. Confirm the removal of the three Phase-7 ZIP copies.
5. Design B remains a paper proposal; any review of it is a PI decision.
