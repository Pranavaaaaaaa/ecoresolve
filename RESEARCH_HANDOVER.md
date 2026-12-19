# RESEARCH HANDOVER: Phase 3 (2026-12-19)

**Status.** Phase 3 is complete and stops at the phase boundary: one frozen run plus a paper draft. Previous handovers
are kept as `RESEARCH_HANDOVER_phase2c.md` (with an erratum) and `RESEARCH_HANDOVER_phase2b.md`.

**Locks.** Everything here is development-only. Not read:
- the 12 held-out international cells;
- Arnhem Land;
- the Karnataka locked regions;
- any outcome dated 2023-06 or later.

**One-page decision summary:** `reports/phase3_decision_summary.md`.

## 1. Work completed
1. **Freeze, before any outcome** (`f31b140`).
   - Frozen artefacts: protocol, manifest, feature availability, seeds, cell roles and lock tests.
   - Reconstruction: the 36 cells were rebuilt and all 4 input hashes match.
   - Roles: 24 development cells (5 / 3 / 3 / 7 / 4 / 2 by biome) and 12 held out.
   - Taluk working links: recorded, with a sensitivity that excludes the 5 affected blocks (`reports/phase3/taluk_sensitivity.csv`).
2. **Methods manuscript** `manuscripts/landsat_recovery_limits.md`.
   - Content: 5 figures and 9 tables, every number linked to a file and commit (Appendix A).
   - Contrasts: Yan 2025 (metadata only) and De Vos 2025 (abstract reconstructed from OpenAlex).
   - Required corrections included:
     - 9/90 = 0.10 still passes; failure starts at 10/90;
     - TM fits an unrecovered fraction but cannot time non-recovery;
     - no universal 4-month cutoff;
     - cluster counts 9 / 5 / 3, with the two clocks kept distinct;
     - future-based exclusions disclosed;
     - the cutoff rebuild held some inputs fixed.
   - The Phase-2C scorecard errata are recorded as D-035.
3. **International development sample** (`f44a752`).
   - 88 tall-tree blocks in 22 cells plus 6 shrub/open descriptive blocks.
   - Constraints: 8 km separation and 10 km from test cells.
   - Two Mediterranean cells have no tall-tree frame; no substitution was made.
4. **Technical check**, one cell per biome, masks only (`ce70ea1`; `reports/phase3_technical_check.md`).
   - Passed for all 6 biomes.
   - Boreal uses a growing-season calendar.
   - Harmonised ETM+ NDMI is above OLI by 0.027 in the Mediterranean cell. Reported only; nothing was fitted.
5. **Extraction of all 94 blocks** (`fe4894c`).
   - Sources: Landsat C2 L2, MCD64A1 fire and rainfall.
   - The CHIRPS server became unreachable, so 7 cells (28 blocks) use the ERA5 fallback, pre-declared before labels
     (`959dc72`).
6. **Hindcast**, single frozen run (`reports/phase3_hindcast_results.md`).

## 2. Result
| | |
|---|---|
| Test records | 1,304 (22 cells, 88 blocks, 18 half-years, 2014–2022) |
| MAE, midpoint labels | M0 0.183 · M1 0.172 · M2a 0.173 · M2b 0.152 · **M3 0.151** (strongest baseline) · **M4 0.146** |
| M4 − M3 | −0.0052 (lower −0.0029, upper −0.0072); bootstrap 95% −0.0079 to −0.0024 |
| Worst-case label range | **−0.0156 to +0.0055** |
| Cluster / cell deletion | Every deletion still favours M4 (−0.0060 to −0.0040) |
| Frozen decision | **ADVANCE (positive)**: all four components met |
| Caveats | OLI-only check uninformative (90% unresolved); 84% of the skill over the intercept is observation opportunity; boreal shows no gain |

**Recommendation.** Do not expand forecasting. Choose one:
- **(a)** A single frozen confirmation on the held-out cells, with an added worst-case-label criterion.
- **(b)** The monitoring-only fallback.

## 3. Tests and checks
- `python -m pytest`: **111 passed**, including Phase-3 stress rules, cutoff invariance and lock tests.
- Cutoff invariance on real blocks: 80/80 identical.
- Secret scan before commit: no credentials or tokens in tracked files (see §6).

## 4. Partial completion and deviations (honest list)
- **CHIRPS.** 7 cells use the ERA5 fallback. The CHIRPS run for them is still to do once the server returns
  (sensitivity only).
- **Global merge.** The global-merge cluster sensitivity is degenerate: all episodes chain into one cluster.
- **OLI-only.** The single-sensor sensitivity is uninformative at this observation density.
- **Descriptive shrub/open blocks.** They yield no stress fractions, because the frozen risk set uses tall-tree pixels.
  They remain a feasibility record.
- **Extraction order.** Non-check extraction ran in parallel with the technical check, for throughput. No label was
  computed before the check was written up.
- **Host memory.** Memory pressure stopped background extractors once. They were restarted from caches; no data value
  changed.
- **Fire items.** MODIS items have no single datetime; the fix uses the item start date.
- **Literature.** Full texts are still missing for the manuscript's related work (B-3).

## 5. Decisions needed
1. Held-out confirmation **(a)** or monitoring-only fallback **(b)** (B-16).
2. Whether to re-run the 7 fallback cells with CHIRPS when the server returns (B-15).
3. Manuscript: author list, target venue, and full-text access for Dou 2024, Yan 2025, De Vos 2025, Kahveci 2026 and
   Anwer 2026.
4. Confirm the taluk working links (B-13).

## 6. Files and commands
**Protocol and design:**
- `research/phase3_protocol.md` (§8 feasibility record)
- `configs/phase3_manifest.json`
- `research/phase3_feature_availability.csv`
- `data/processed/phase3/lock_lists.json`, `cells_phase3.csv`, `blocks_phase3.csv`, `sampling_manifest.json`,
  `frame_feasibility.csv`, `cell_calendar.csv`, `clusters.csv`

**Results:**
- `reports/phase3_hindcast_results.md`
- `reports/phase3_decision_summary.md`
- `reports/phase3/*.csv|json`: attrition, per-fold predictions, period scores, sensitivities, deletions, calibration,
  invariance
- `reports/phase3/figures/`

**Manuscript:** `manuscripts/landsat_recovery_limits.md`, plus `manuscripts/figures/` and `manuscripts/tables/`.

**Commands:** listed in `reports/phase3_hindcast_results.md` §6 and in the manuscript §7.

**Git (local only, never pushed):** `f31b140` → `f44a752` → `ce70ea1` → `959dc72` → `fe4894c` → results commit
(recorded in the CHANGELOG once made).
