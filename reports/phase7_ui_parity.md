# Phase 7: values shown in the application, for parity checks (2026-12-19)

Every value below is displayed by the app and asserted by `tests/test_phase7_app.py` (bundle) or
`app/e2e/run_e2e.cjs` (rendered page). The data source is the bundle built from the frozen Phase-6 evidence; the
strategist CSV is not read.

| UI place | Shown | Exact / count | Source in bundle |
|---|---|---|---|
| Decision headline (Stage B) | Keep all five survey blocks: B03 X05 X06 X07 X17 | — | `stages/B_wc2021.json` → `decision.kept_plan` |
| Keep, worst case | 12.49 % (limiting: WorldCover 2021 · 120 m) | 259/2074 | `decision.alternatives[0]` |
| Best swap X05 → X13, worst case | 15.58 % (limiting: GLCLUC 2020 · 120 m) | 31/199 | `decision.conservative_best_swap` |
| Tie on worst case | X05 → X14 (mean 11.68 % vs 9.58 %) | 31/199 | same |
| Difference | 3.09 pp | 3.0899 pp | `decision.difference_pp` |
| "Why this holds" | lowest swap 15.18 % (X05 → X16) vs keep's highest possible 12.49 %; gap 2.6898 pp | 649/4276 vs 259/2074 | `decision.separation` |
| Keep, six losses | 0.00 / 3.12 / 3.18 / 4.44 %; 2021: 9.68–11.85 %, 9.71–12.49 % | 0/1, 31/995, 40/1257, 65/1463; 191/1973–229/1932; 415/4276–259/2074 | `decision.alternatives[0]` |
| Comparison table | 111 rows; rank frozen under filter and sort | ranks 1–111 equal `partC_111_alternatives.csv` | `decision.alternatives` |
| Filter Out = X05 | 22 rows | — | — |
| 2021-only preference | B03 X06 X07 X13 X17; zero 2021 regret; original-map worst 15.58 % | 31/199 | `decision.latest_map_only` |
| Simulated X05 unavailable | 22 feasible; X13 = X14 at 15.58 %; X13 wins on mean (9.58 % vs 11.68 %) | — | `decision.x05_unavailable` |
| Stage A plan | B03 X05 X06 X07 X17 at 4.44 %; runner-up 6.80 % | 65/1463 | `stages/A_design_maps.json` → `design` |
| Map | 31 blocks; Stage A/B: 27 eligible, 4 excluded (B07, B11, X00, X01) | — | `base.json`, `design.blocks` |
| Monitoring, all blocks (Stage B) | 822 of 1,116 block-months reportable | 180 below cohort threshold (144 + 36 X12), 114 suppressed | `monitoring` |
| Monitoring, five planned blocks | 160 of 180 | — | — |
| X05 | cohort 17 px; 29 of 36 reportable; 7 suppressed months left blank | — | — |
| X13 | cohort 0; 36 visible, 0 reportable; "missing monitoring, not absence" | — | — |
| X12 | cohort 9; "insufficient cohort (minimum 10), not absence" | — | — |
| B03 June 2021 | observed 2021-06; imported at arrival 8196–8202 of 8202; 0 rows before import, 1 after | — | `late_arrival` (from M2021-06) |
| Retrospective labels | 37 (10 reported, 27 suppressed) | — | `retrospective` |
| Replay | 39 stages: archive, 36 months, A, B | state hashes equal the Phase-7 audit; A and B equal Phase 6 | `stage.snapshot_hash` |
| Correction | 2 current conservative bounds; 2 Phase-5 published values "superseded — not used" | — | `decision.corrections` |
