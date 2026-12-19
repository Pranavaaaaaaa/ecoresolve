# Phase 8 verdict (one page), 2026-12-19

## Application: **READY FOR LOCAL RESEARCH DEMONSTRATION**
Release **ECORESOLVE 7.0.1** (data/evidence version 7.0.0, unchanged), `dist/ECORESOLVE-7.0.1.zip`,
SHA-256 `4a2a2684be2846bd8c3d430d5b946c3954ab122b5221d54df0704a6d913cd92f` (1,448,153 bytes; `reports/phase8/distribution.json`). Release 7.0.0 is untouched (SHA-256 `e24deaf8…6be402`).

Every acceptance criterion of `reports/phase8_acceptance_plan.md` passed on the extracted ZIP (a path with spaces
outside the repository, started through its own `Start ECORESOLVE.cmd`):

| ID | criterion | result |
|---|---|---|
| A1 | map defect reproduced on 7.0.0 | vertices off by 1,415–3,918 px; context-layer pixel difference 0%; before images kept |
| A2 | geometry after repair | browser matrix vs independent pyproj: 0.00 px at fit, pan, zoom and resize, all four widths; print residual 0.001 |
| A3 | pixels after repair | context layer changes 14.5–33.8% of label-free viewport pixels; print and screen show the same area |
| A4 | usability | overlay name, year and radius readable 390–1440 px; legend, loading, failure and stale-image handling; X15 and all markers clear of controls; Zoom to Block 56–59% for X05 and X13; coordinates wrap; focus kept; first decision reachable |
| B1–B3 | selection consistency | screen = map = row = CSV `is_selected` = brief in sequences 1–3; hidden selection explicit; hectare and percent columns distinct; SIMULATED carried; reset restores |
| B4 | print per stage | no future legend or decision before selection; replay order stated as a convention at every stage |
| C1–C2 | races | B → archive → A, backwards during play, failure then success, late overlay, invalid deep link: final screen = last request; no transient later content; CSV and print blocked while loading; print pauses playback |
| D1 | research values | 46/46 checks against the evidence (111 plans; 12.49 / 15.58 / 3.09 pp; X14 tie; 649/4276 vs 259/2074 = 2.69 pp; 39 stages; 31 footprints; 4 exclusions; 1,116 / 822 / 180 / 114; 160/180; zero cohort ×4; X12 = 9) |
| D2 | protected inputs | 47/47 unchanged; app data bundle, 7.0.0 ZIP, briefs, earlier reports and handovers unchanged |
| E1 | release | launch 11/11 from the ZIP; Phase-8 regressions 95/95; Phase-7 suite 64/64; demo 11/11; every request loopback |
| E2 | Python suite | 266 passed, 1 skipped (no Phase-4 cache), 98 warnings from earlier tests |

**Residual limitations (do not block the demonstration):** tested in Chrome only; no screen-reader session; requires
Python ≥ 3.9 on the machine; print checked as PDF only.

## Manuscript review status: **draft 3 ready for PI review; not ready for submission**
`manuscripts/landsat_recovery_limits_draft3.md` is a clean review copy with a separate changelog and evidence table.
Every number was re-read from its source; the requested separations and the abstract recount are done (240 words).
Submission is blocked on PI items: authors and contributions, five inaccessible full texts, incomplete citation details,
dataset citations, Appendix C facts (model versions, brief provenance, human checks), table T3 regeneration and the APC
(`reports/phase8_pi_checklist.md`).

## Locks and scope
- No data downloaded, no rainfall work resumed, no holdout opened, no observation period extended.
- No selection rerun; the six-loss rule, tie breaks, 27 eligible blocks and the plan B03 X05 X06 X07 X17 are unchanged.
- No new model, scenario, integration, field module or live feed; X05-unavailable remains the only simulation.
- Nothing pushed, published, submitted or paid; no one contacted.
- Design B remains a paper proposal.
- **No Phase 9 is started.**
