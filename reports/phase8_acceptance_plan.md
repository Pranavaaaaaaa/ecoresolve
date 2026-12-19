# Phase 8 acceptance plan (recorded 2026-12-19, before any change)

**Starting point**
- HEAD `0b1503e`. Working tree: four untracked files that this phase leaves alone:
  - `reports/phase3/karnataka_debug_summary.zip`;
  - `app.zip`, `reports/phase7/exports.zip` and `reports/phase7/screenshots.zip`, which are user copies of Phase-7
    outputs and are not used as inputs.
- `ECORESOLVE_Phase_8.md` is kept unchanged.

**Initial hashes:** `data/processed/phase8/hashes_initial.json`. It covers the 47 protected research inputs listed by
the Phase-7 audit, the 7.0.0 release ZIP, the Phase-6 and Phase-7 reports, the handovers, manuscripts, briefs, the app
data bundle, the app runtime code and the four untracked files above. At the end of the phase, `scripts/phase8_hashes.py
--compare initial final` must show:
- no change to the protected research inputs, the 7.0.0 ZIP, the briefs or the untracked files;
- changes to the Phase-6 and Phase-7 reports only as dated appended pointers, if any are needed.

**Frozen.** The six-loss rule, tie breaks, exact arithmetic, 27 of 31 eligible blocks, the plan B03 X05 X06 X07 X17,
scores, exclusions, dates and recommendations. No selection is rerun, no data downloaded and no lock opened.

## Pass criteria (READY FOR LOCAL RESEARCH DEMONSTRATION requires all of A–E)

| ID | Check | Pass when |
|---|---|---|
| A1 | Map defect reproduced on the 7.0.0 build | before screenshot saved; context-layer pixel difference ≈ 0 inside the viewport |
| A2 | Map geometry after repair | known district and graticule vertices, transformed by the browser's actual matrix, agree with an independent pyproj projection and with (w/2 + (x−cx)k, hh/2 + (cy−y)k) within 0.5 px, at fit, after pan, after zoom and after resize |
| A3 | Map pixels after repair | context on minus context off gives visible stroke pixels in label-free viewport areas; same area matches between print and screen |
| A4 | Map usability | overlay product, year and radius readable at 390–1440 px; legend, loading and failed-layer states; stale image removed on change; markers clear of controls at fit (X15 on phone); zoom to block fills about 60 % of the shorter unobstructed side (X05, X13); coordinates wrap at 390 px; focus visible after re-render |
| B1 | Rank-5 → 2021-only sequence | plan shown = map = highlighted row = CSV `is_selected` = print |
| B2 | Rank-5 → Decision sequence | the X13 best-swap statement is never paired with an X16 table or difference |
| B3 | Filters, sort, hectares, latest-only, simulation, reset | hidden selection made explicit; nothing unrelated marked; exports equal the advertised rows and units; SIMULATED carried; reset restores the real view |
| B4 | Print per stage (archive, A, monthly, B) | no future legend or decision before selection; replay order described as a convention |
| C1 | Delayed and reversed responses | B → archive → A, backward during play, failure then success, late overlay, invalid deep links: final screen equals the last requested stage; no transient later content |
| C2 | Print and CSV during loading or playback | blocked or stable snapshot only |
| D1 | Research values | 111 plans, ranks and tie breaks, 12.49 / 15.58 / 3.09 pp, separation 649/4276 vs 259/2074 (2.69 pp), 39 stages, 31 footprints, 4 exclusions, monitoring 1,116 / 822 / 180 / 114 / 160 of 180, zero cohort ×4, X12 = 9 |
| D2 | Protected inputs | unchanged before and after |
| E1 | Release 7.0.1 | separate ZIP; extracted to a clean path with spaces outside the repository; launcher, port fallback, shutdown, restart, corrupt file, cold offline, all browser checks and regressions pass on the extracted copy |
| E2 | Python suite | full suite passes; skips and warnings recorded |

**Manuscript review status is reported separately** and does not gate the demonstration status.
