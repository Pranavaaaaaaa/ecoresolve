# ECORESOLVE: engineering report for a computer-science project review

*Release 7.0.1 (application) with evidence/data version 7.0.0. 2026-12-19. A historical research prototype: it replays
archived desk-based planning results for 31 development blocks in Karnataka, India. No block has been visited, no
field status is known, and the application makes no forecast.*

## 1. The decision problem
A survey team can visit **five** of **31** candidate blocks (each 1.92 km × 1.92 km, 64 × 64 Landsat pixels). Four blocks
are ineligible (B07: no crop–tree proximity in any design map; B11, X00, X01: valid map support below 90%), leaving
**27**. The aim is to choose five blocks that together contain as much **mapped crop–tree proximity** as possible:
cropland pixels within 60 m or 120 m of tree cover. Proximity is a reason to survey a place. It does not establish
agroforestry, planting suitability, forest resilience or any field benefit.

Different land-cover maps disagree, so there is no single "true" amount per block. The design uses **six scenarios**:
GLCLUC 2020 and WorldCover 2020 at 60 m and 120 m (the four design maps), plus WorldCover 2021 at 60 m and 120 m (a later
map). WorldCover 2021 labels are incomplete for some pixels, so each 2021 value is an interval [lower, upper], not a
number.

**Regret** of a plan under one scenario is the share of the best achievable proximity it misses:
regret = 1 − (plan's pixels) / (sum of the five largest blocks for that map and radius). Lower is better. It is a ratio
of pixel counts, not a probability or a cost. Fractions are kept exact (for example 259/2074), never rounded before a
comparison.

**Rule (frozen in Phase 5–6).** Choose the plan whose **worst** regret over the six scenarios is smallest, using the upper
end of each 2021 interval (the six-loss rule), and break ties by the mean regret. The rule, its tie break and its
inputs were frozen before this phase; Phase 8 did not rerun any selection.

## 2. Optimisation
- **Stage A (design maps only).** Exhaustive search over all C(27, 5) = 80,730 five-block sets on the four design
  scenarios. The minimax plan is **B03 X05 X06 X07 X17**, worst regret 65/1463 = 4.44% (limiting scenario WorldCover
  2020 · 120 m). Runner-up: B03 X06 X07 X08 X17 at 199/2926 = 6.80%.
- **Stage B (WorldCover 2021 arrives).** The plan is not re-optimised from scratch: the question is whether to keep it or
  make one swap. That gives 1 + 5 × 22 = **111** candidate plans, each scored on all six scenarios with exact interval
  arithmetic. Keeping all five has worst case **259/2074 = 12.49%**. The best swap is **X05 → X13** at **31/199 =
  15.58%**, tied on the worst case with X05 → X14 and preferred by its lower mean (9.58% vs 11.68%). Keeping is
  **3.09 percentage points** better.
- **Separation check (post hoc, Phase 7).** Using the lower end of every 2021 interval for the swaps and the upper end for
  keeping (the most favourable case for swapping), the smallest one-swap lower bound is 649/4276 = 15.18% (X05 → X16),
  still 2.69 points above keeping's 12.49%. No choice of 2021 labels inside the intervals makes any single swap better
  than keeping.

## 3. Worked example: X05 and X13
| scenario | keep all five | X05 → X13 | limiting |
|---|---|---|---|
| GLCLUC 2020 · 60 m | 0.00% (0/1) | 13.45% (39/290) | |
| GLCLUC 2020 · 120 m | 3.12% (31/995) | **15.58% (31/199)** | swap's worst |
| WorldCover 2020 · 60 m | 3.18% (40/1257) | 13.05% (164/1257) | |
| WorldCover 2020 · 120 m | 4.44% (65/1463) | 15.38% (225/1463) | |
| WorldCover 2021 · 60 m | 9.68–11.85% (191/1973 – 229/1932) | 0.00% | |
| WorldCover 2021 · 120 m | 9.71–**12.49%** (415/4276 – 259/2074) | 0.00% | keep's worst |
| worst case | **12.49%** | **15.58%** | |
| mean of the six | 5.85% | 9.58% | |

Why: X13 has **no** GLCLUC 2020 proximity (0 pixels at both radii) and little in WorldCover 2020 (20 and 79 pixels),
but the most in WorldCover 2021 (413–428 pixels at 60 m; 970–1,004 at 120 m). X05 is the opposite: strong on the design
maps (39/124 GLCLUC, 144/399 WorldCover 2020 pixels) and weaker in 2021 (199–222; 486–555). The swap is perfect on the
2021 map and poor on every earlier map; keeping is moderate everywhere. The worst-case rule prefers moderate everywhere.

Monitoring tells a separate story and never enters the choice: X13 has **no** GLCLUC-2015 tall-tree cohort, so it has no
Landsat monitoring at all (missing monitoring, not absence); X05 has a 17-pixel cohort with 29 of 36 months reportable.

## 4. Why each map's top five changes while the robust choice stays fixed
Each scenario on its own has a "best five" (largest proximity):

| scenario | top five |
|---|---|
| GLCLUC 2020 · 60 m | **B03 X05 X06 X07 X17** (identical to the plan) |
| GLCLUC 2020 · 120 m | B02 B03 X06 X07 X17 (B02 instead of X05) |
| WorldCover 2020 · 60 m and 120 m | B03 X05 X06 X07 X08 (X08 instead of X17) |
| WorldCover 2021 · 60 m and 120 m (identified despite label gaps) | B03 X06 X07 X13 X17 (X13 instead of X05) |

The map-specific lists differ by one block each, in different places, because the maps disagree about a few borderline
blocks. The robust plan is the one that is never far from any of them. When the 2021 map arrives, its own top five
swaps X05 for X13, but that swap costs 15.58% on the GLCLUC 120 m map, more than keeping costs anywhere (12.49%). So the
**robust choice stays fixed while the map-specific choice changes**. The original five also matched the GLCLUC-only list:
the Phase-5 list optimised on the two GLCLUC scenarios alone was the same set (`reports/phase5_verdict.md`), and the
set equals the GLCLUC 2020 60 m top five exactly. That agreement is a property of these maps, not of the rule. The app shows the 2021-only view as a
labelled display preference that is never saved.

## 5. Architecture
![ECORESOLVE 7.0.1 architecture](phase8/architecture.svg)

*Text version.* (1) Research results are frozen and read only: the Phase-6 evidence store, the exact-fraction planning
library and the 39-stage state engine. (2) A build script writes 39 stage files, each containing only what was known at
that stage, plus 30 m grids, image cards, a generalised context map and a SHA-256 manifest (data version 7.0.0). (3) A
standard-library Python server binds to 127.0.0.1, verifies every hash at start and serves files; the browser client
(ES modules, content-security policy "self" only) renders the map, decision, comparison, evidence, replay, CSV and
printable brief. Nothing is downloaded, fitted or selected at run time.

**Key modules.**
- `app/server.py` — loopback-only server, host and header allow-list, per-launch shutdown token, data integrity check
  with an actionable error page, port fallback.
- `app/web/js/app.js` — the single state, URL deep links, stage loading with a **generation guard**: a stage and the
  state that depends on it are committed together, late or failed responses are discarded, and CSV/print are disabled
  while a stage is loading. Printing pauses playback.
- `app/web/js/views.js` — `resolveView`: the **one resolved view state** (recommended plan, comparator, preference,
  simulation, units, filters, sort) read by the screen, the map, the CSV and the brief, so they cannot disagree.
- `app/web/js/map.js` — `projection(cx, cy, k, w, hh)` returns both the SVG world transform
  `translate(w/2 − cx·k, hh/2 + cy·k) scale(k)` (paths stored as (x, −y) in UTM 43N metres) and `toScreen`; the screen
  map and the printed map use the same function.
- `app/web/js/export.js` — CSV header lines (version, stage, replay-order convention, scenario, state hash, units,
  recommended plan, comparator, whether the comparator is hidden by a filter) and the printable brief per stage.

## 6. Replay
39 stages: a historical archive, 36 monthly stages 2020-01 … 2022-12 (Landsat monitoring summaries), Stage A (design
maps) and Stage B (WorldCover 2021). Each stage file contains only records available by then; the state hash of every
stage matches the Phase-6 engine. Placing Stage A and B after the monitoring window is a stated **convention**: product
release dates were not verified and are not used to schedule the replay, and every CSV and brief says so. B03's June
2021 monitoring value arrives late (absent at the end of 2021-05, present from 2021-06) and the app shows this.

## 7. What Phase 8 fixed (7.0.0 → 7.0.1)
| defect (reproduced on 7.0.0) | fix | proof on the packaged 7.0.1 |
|---|---|---|
| District outlines and graticule drawn far off the map (vertical translation hh/2 − cy·k; 3,918 px error on desktop) | hh/2 + cy·k, one projection function for screen and print | browser matrix vs independent pyproj projection: 0.00 px at fit, pan, zoom and resize; context layer on vs off changes 14–34% of label-free pixels |
| Labels under controls, truncated overlay name, small zoom, no loading/failure state, no keyboard picker, focus lost, coordinates clipped at 390 px | map toolbar above the map, block picker, legend and states, zoom to 60% of the free area, focus kept, wrapping | 95/95 regression checks |
| CSV marked a different plan from the screen after "rank 5 → 2021-only" and "rank 5 → Decision"; hectare CSV in percent columns | single resolved view state; comparator line in CSV; unit-named columns | CSV `is_selected` = screen = map = brief in all three sequences; hectare areas = pixel sums × 0.09 ha |
| Stage B content under a Stage A picker after fast clicks; failed request cached; print during playback kept playing | generation guard, cache eviction on failure, print freezes playback | race tests with delayed, reversed and failing responses |

## 8. What the application can demonstrate
- How a worst-case (minimax) rule over disagreeing maps keeps a plan stable when a new map arrives, with exact
  arithmetic and visible tie breaks.
- How interval-valued (incomplete) labels can be carried through to a decision without pretending to know them.
- A time-consistent replay where nothing later than the chosen stage is visible, verified by stage hashes.
- Offline, integrity-checked, reproducible delivery: one ZIP, Python standard library only, loopback only.

## 9. Limitations
- **Historical prototype.** It replays 2020–2022 evidence and later maps; it is not current and not operational.
- **No field truth.** No block was visited; proximity is a map-derived reason to survey, nothing more.
- **Fixed scope.** One frozen rule, 27 eligible blocks, one simulation (X05 unavailable). No new model, scenario or
  integration was added.
- **Platform.** Needs Python ≥ 3.9 on Windows; tested in Chrome only (headless and print-to-PDF); no screen-reader
  session was run.
- **Evidence limits** come from the research: the 2021 intervals, the convention-based replay order, and Landsat
  monitoring that describes spectral indices of a tall-tree cohort, not forest health.

No claim is made that this approach is better than any other planning method; no comparison with other methods was
performed.

## 10. Demo
The corrected three-minute demo is `reports/phase8_demo_script.md`. It explicitly reselects X05 after visiting X13
before using **Block** zoom, and it was walked through on the packaged release (`reports/phase8/demo/`, 11/11 steps).
