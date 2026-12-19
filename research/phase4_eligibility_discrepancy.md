# ESA CCI planning eligibility vs GLCLUC tall-tree frame eligibility (Phase 4, 2026-12-19)

**What happened.** Both Mediterranean held-out cells passed the Phase-2C planning screen, which asked whether each cell
could supply ≥ 4 tree blocks. Under the frozen Phase-3/4 sampling frame, however, both have **zero** eligible tall-tree
blocks:
- 115.5° E, 27.5° S (Southwest Australia savanna ecoregion);
- 135.5° E, 33.5° S (Eyre and York mallee).

**Consequences.**
- The pre-specified Phase-4 coverage check (≥ 1 scored cell in each of 6 biomes) could not pass.
- The confirmation verdict is therefore **INCONCLUSIVE (coverage failure)**, recorded before any held-out Landsat
  request (`reports/phase4/coverage_disposition_prelabel.json`, commit `d5da4b4`).
- No cell was substituted and no threshold was relaxed.

**Table.** All 36 cells: `reports/phase4/eligibility_cci_vs_glcluc.csv`.

## 1. The two rules are different measurements

| | planning screen (Phase 2C) | frozen sampling frame (Phase 3/4) |
|---|---|---|
| product | ESA CCI Land Cover 2000, `lccs_class`, 300 m (Planetary Computer `esa-cci-lc`) | GLAD GLCLUC 2000 v2, 30 m, read on an 8 × 8 lattice (240 m) per block |
| tree definition | classes 50–100, 160, 170 (CCI tree-cover and tree-dominated mosaic and flooded-tree classes) | classes 27–48 (tree height ≥ 5 m, terra firma) |
| unit | 6 × 6 CCI windows (≈ 1.9 km) | 64 × 64 Landsat blocks (1.92 km) whose corners lie inside the cell |
| threshold | window tree share ≥ 0.5, then a greedy count of windows ≥ 8 km apart; "can_4" means ≥ 4 such windows | block lattice tall-tree share ≥ 0.25; ≤ 4 blocks drawn at random with ≥ 8 km separation |
| code | `scripts/phase2c_global_rescreen.py` (`cci_tree_blocks_8km`, `can_4_tree_blocks`) | `scripts/phase3_extract.py::frame_for_cell`, `scripts/phase4_confirm.py::stage_select` |

**How the two rules differ.**
- **Definitions.** CCI tree classes describe tree *cover* at 300 m. GLCLUC classes 27–48 require trees of *height
  ≥ 5 m* at 30 m.
- **Where they diverge.** In low, open woody vegetation (mallee eucalypt, shrubland with scattered trees, savanna
  woodland edges) a 300 m pixel can be labelled tree cover while few 30 m pixels reach the 5 m height class.
- **Why the frame was not changed.** The planning screen was a feasibility proxy. The frame rule is the scientific
  stratum definition and was frozen in Phase 3. The mismatch was noted for the 3 development Mediterranean cells in
  Phase 3. It was not re-checked for the held-out cells, because doing so would have meant reading the held-out
  GLCLUC frame before the Phase-4 freeze.

## 2. Agreement across the 36 cells

| CCI planning "can supply 4 tree blocks" | GLCLUC frame drew 4 blocks | cells |
|---|---|---|
| yes | yes | 31 |
| yes | **no (0 eligible)** | **2**: both held-out Mediterranean cells |
| no | no | 2: development Mediterranean (20.5 E, 32.5 S), (70.5 W, 28.5 S) |
| no | yes | 1: development Mediterranean (71.5 W, 31.5 S), 117 eligible blocks |

**Pattern.**
- The two rules agree for 33 of 36 cells.
- All 3 disagreements are Mediterranean, the biome with the most low woody vegetation.
- Among held-out cells the low-tree cells are:

  | held-out cell | planning tree share | GLCLUC eligible blocks |
  |---|---|---|
  | 115.5 E | 0.03 | 0 |
  | 135.5 E | 0.19 | 0 |
  | 36.5 W Caatinga | 0.06 | 74 |
  | 131.5 E Arnhem | 0.07 | 2,567 |

**Frame quantities for the two held-out Mediterranean cells.** These were recomputed with the frozen code after the
draw, to rule out a read error. The GLCLUC reads succeeded.

| cell | frame blocks | max block tall-tree share | other |
|---|---|---|---|
| 115.5° E, 27.5° S | 2,875 | 0.016 | median open short-vegetation share 1.0 |
| 135.5° E, 33.5° S | 2,686 | 0.219 | 41 blocks have a share ≥ 0.10; none reach 0.25 |

## 3. What this means
- **For Phase 4.** The 6-biome coverage requirement was infeasible by design for the Mediterranean held-out stratum.
  This was discovered only at the draw. The confirmation could not be completed as specified. Following the
  strategist's decision (Option 1), the remaining 10 held-out cells were **not** extracted and stay sealed.
- **For the development results.** Mediterranean evidence in Phase 3 comes from 5 development cells (20 blocks); 2 of
  the 7 development Mediterranean cells had no tall-tree blocks either. The Mediterranean tall-tree stratum is thin
  everywhere in this design.
- **For any future design (not authorised here).** Screening must use the same product, unit and threshold as the
  frame, run before cells are locked. Alternatively, the coverage requirement should be stated in terms of the frame
  actually used. Either is a strategist decision. This note proposes nothing that alters Phase 4.
