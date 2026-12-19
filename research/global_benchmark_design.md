# Global benchmark design: PROPOSED FOR INDEPENDENT APPROVAL (scope amendment 2026-12-18)

> **Status:** design and coarse screening only.
> - No 30 m Landsat time series were extracted outside Karnataka.
> - No vegetation outcome was computed for any candidate cell.
> - The candidate cells are **proposals**. They become study areas only after the strategist approves this document
>   (BLOCKERS B-14; DECISIONS D-022).
>
> **Code:** `scripts/global_design_screen.py`. **Outputs:** `data/processed/global_design/`.

## 1. What "globally applicable" means here
- ECORESOLVE is a *framework* that runs on any 30 m Landsat landscape with a meteorological drought record:
  - origin-safe SPI episodes;
  - historical land-cover cohorts;
  - harmonised Landsat C2 L2;
  - measurement-aware paired recovery estimands;
  - placebo and sensor controls;
  - blocked, event-aware evaluation.
- Karnataka stays the development and debugging region.
- A global *benchmark* tests three things:
  - (i) whether the estimands are identifiable outside semi-arid monsoon India;
  - (ii) cross-biome generalisation and geographic distribution shift;
  - (iii) the number of genuinely independent drought events. Karnataka has only N_eff ≈ 1.4 for rainfall
    (`research/regional_event_independence_audit.md`).

## 2. Global data inventory (checked 2026-12-18; all free and anonymous unless stated)
| need | product | coverage | native resolution | access | licence | caveats |
|---|---|---|---|---|---|---|
| optical time series | Landsat C2 L2 (TM, ETM+, OLI, OLI-2) | global land, 1982– | 30 m | Planetary Computer STAC (anonymous) | USGS public domain | tropical cloud gaps; boreal snow, low sun and short season; ETM+ SLC-off; ETM+ orbit drift after 2017 |
| harmonisation | Jensen et al. 2026 coefficients | CONUS-calibrated | — | paper | — | NDMI over-corrects in Karnataka. Regional validation with one-day ETM+/OLI pairs is required per biome (the code exists) |
| rainfall, 50° S–50° N | CHIRPS v3 monthly | 60° S–60° N land, 1981– | 0.05° (≈ 5 km) | CHC HTTP COGs | CC BY 4.0 | retrospective product, gauge density varies; read via overviews for screening |
| rainfall, boreal / high latitude | ERA5 (Planetary Computer `era5-pds`, 1979–) or ERA5-Land (Copernicus CDS, needs a free account) | global | 0.25° / 0.1° | anonymous (ERA5 on PC) / account (CDS) | Copernicus licence | reanalysis precipitation is model-based; snow-season SPI is ambiguous; boreal drought → SPEI preferred |
| climatic water balance | TerraClimate (`terraclimate`, 1958–2021) | global | ≈ 4 km (interpolated from coarser) | Planetary Computer | CC0 / public | ends 2021 (as listed); downscaled, not fine-scale |
| long reference periods | GPCC or CRU (1901–) | global | 0.5°–1° | DWD / CEDA (not checked) | open (to verify) | needed for origin-safe SPI references before the forecast period (like IMD 1951–2000 in India) |
| historical land cover | GLAD GLCLUC 2000–2020 v2 | global | 30 m, 5-year epochs | GCS HTTP | CC BY 4.0 | same product as Karnataka; validated globally by GLAD |
| alternative land cover | ESA CCI / C3S LC (`esa-cci-lc`, 1992–2020) | global | 300 m, annual | Planetary Computer | ESA CCI / C3S terms | coarse; useful for pre-2000 cohorts and cross-checks only |
| contemporary label | ESA WorldCover 2020/2021 | global | 10 m | Planetary Computer | CC BY 4.0 | descriptive only (no historical cohorts) |
| fire confounding | MODIS MCD64A1 burned area (`modis-64A1-061`, 2000-11–) | global | 500 m | Planetary Computer | NASA open | needed in savanna, Mediterranean and boreal: fire recovery ≠ drought recovery |
| snow masking | Landsat QA snow bit; MODIS snow (`modis-10A1-061`) | global | 30 m / 500 m | — | — | boreal and temperate winter months excluded from baselines and recovery tests |
| biome strata | RESOLVE Ecoregions 2017 (Dinerstein et al. 2017, doi:10.1093/biosci/bix014) | global | vector | GCS HTTP | CC BY 4.0 | biome boundaries are approximate; ecoregion ≠ climate regime |

Not used: Google Earth Engine (CLAUDE.md), and paid or registration-only services unless the PI approves (ERA5-Land CDS, HLS Earthdata).

## 3. Sampling design (proposed; seed 20261218)
1. **Frame:**
   - 1° × 1° land cells, 60° S–70° N, whose centre falls in one of six biome groups;
   - groups (RESOLVE biome numbers): tropical moist broadleaf (1), tropical dry broadleaf (2), tropical/subtropical
     grassland-savanna-shrubland (7), Mediterranean (12), temperate broadleaf/mixed + conifer (4 + 5), boreal (6);
   - semi-arid woodlands sit within groups 2 and 7, plus 12 for Mediterranean scrub;
   - **8,454 frame cells**, Karnataka excluded.
2. **Strata:** biome group × biogeographic realm. 24 of 29 strata have ≥ 10 frame cells.
3. **Stage 1 (screening, done):**
   - 2 random cells per stratum with ≥ 10 frame cells, giving **48 candidate cells**;
   - inclusion probability 2 / N_stratum, recorded.
   - Each candidate was screened with coarse or metadata-only information:
     - CHIRPS-overview SPI-6 regional episodes 2000–2023;
     - ESA CCI 2000/2020 tree, shrub and crop fractions;
     - Landsat scene metadata for clear-observation density and the longest low-observation season.
4. **Stage 2 (proposed, needs approval):** keep candidates that pass pre-specified feasibility rules, fixed before
   any vegetation outcome:
   - (a) ≥ 3 rainfall-defined regional episodes in 2000–2023 with ≥ 12 months of follow-up;
   - (b) ESA CCI 2000 woody (tree + shrub) fraction ≥ 0.15;
   - (c) median ≥ 8 expected clear Landsat observations per year in 2013–2022;
   - (d) the longest run of calendar months with < 1 expected clear observation is ≤ 5 months.
   - Rule (d) is relaxed to ≤ 7 months for boreal cells, whose winter is masked anyway.
   - Failed candidates are reported, not replaced silently. The failure *rates* are themselves a feasibility
     result per biome.
5. **Stage 3 (proposed):**
   - within each retained cell, 8 blocks of 64 × 64 px stratified by GLCLUC 2000: 4 tall tree, 2 short or open
     vegetation, 2 mixed. Same rules and ≥ 8 km separation as in Karnataka.
6. **Held-out design, fixed before any outcome:**
   - (i) **Realm hold-out:** for each biome group, all cells of one realm are locked for final testing.
     Proposed: Australasia for savanna, Mediterranean and tropical rainforest; Nearctic for temperate and boreal;
     Neotropic for tropical dry forest.
   - (ii) **Temporal hold-out:** all outcomes from 2023-06 onward are locked worldwide, as in Karnataka.
   - (iii) **Leave-one-biome-out** is an *evaluation* protocol on development cells. It is not a locked set.
7. **Effective independence:** episode clusters will be formed across cells, as in Karnataka, using a ±2-month
   overlap within each realm. Global teleconnections (ENSO) can synchronise droughts across continents (e.g. 2015–16),
   so clusters may span realms. Bretherton N_eff will be reported per biome and globally.

## 4. Screening results (48 candidates; coarse data, NOT vegetation outcomes)

### 4.1 How the screen was made
- **Frame:** 8,454 cells. Boreal 2,492; temperate 1,895; savanna 1,805; tropical rainforest 1,621; Mediterranean 324;
  tropical dry forest 317.
- **Strata:** 24 biome × realm strata had ≥ 10 cells, giving 48 candidates.
  - Savanna is represented in 3 realms only: Indomalayan, Nearctic and Oceania have < 10 savanna cells.
  - Boreal is represented in 2 realms (Nearctic, Palearctic).
- **Rainfall:**
  - CHIRPS v3 COG overviews at 0.4° inside a 2° × 2° window around each cell, SPI-6 with a 1981–2010 reference,
    regional-episode rule as in Karnataka.
  - **Data-quality finding:** the CHIRPS v3 COG overviews were built without a nodata flag. Ocean fill (−9999) is
    averaged into coastal overview pixels, and the overviews are smoothed. For example, the Eyre Peninsula,
    Jan-2020, reads 97 mm in the overview against 26 mm at full resolution.
  - Overview pixels within 2 overview pixels (≈ 0.8°) of any ocean or nodata cell are therefore masked.
  - After masking, overview means agree with full-resolution means: r = 0.992 over 24 cell-months, median ratio 0.98.
    2015 annual totals for 4 cells are within 3–15%.
  - Coastal and island cells cannot be screened at this scale. They are marked *undetermined*, not failed. Their
    rainfall needs full-resolution reads if they are approved.
- **Woody cover:** ESA CCI 2000 (300 m), tree + shrub fraction in the 1° cell.
- **Landsat:** STAC metadata only, at the cell centre.

### 4.2 Stage-2 outcome (pre-specified rules a–d)
**19 pass, 17 undetermined, 12 fail.**

| biome | candidates (realms) | pass | undetermined | fail: (a) events | fail: (b) woody | fail: (d) low-observation season | median clear obs/yr 2013–22 (2000–12) |
|---|---|---|---|---|---|---|---|
| tropical rainforest | 10 (5) | 7 | 0 | 0 | 0 | **3** (Congo ×2, Central America: 10–12-month runs with < 1 clear obs) | 16 (13) |
| tropical dry forest | 8 (4) | 3 | 2 | 0 | 3 | 0 | 24 (15) |
| savanna | 6 (3) | 3 | 2 | 0 | 1 | 0 | 28 (20) |
| Mediterranean | 10 (5) | 1 | 8 | 0 | 1 | 0 | 55 (34) |
| temperate forest | 10 (5) | 4 | 2 | **3** (W Himalaya ×2, Magellanic: < 3 usable episodes) | 1 | 0 | 36 (21) |
| boreal | 4 (2) | 1 | 3 (no CHIRPS > 60° N, or coastal) | 0 | 0 | 0 | 39 (13) |

No candidate failed rule (c), ≥ 8 expected clear observations per year in 2013–22.

### 4.3 Readings (design-level, not results)
1. **Tropical rainforest is partly infeasible for monthly recovery timing.**
   - In 3 of 10 candidates (Congo basin, Caribbean Central America) there are 10–12-month runs with < 1 expected
     clear Landsat observation per month.
   - In 2000–2012, several cells have only 4–5 clear observations per year.
   - This is the expected negative feasibility result. Monthly paired recovery timing is not observable there with
     Landsat alone, which is a Tier-B (SAR) problem.
2. **Drought-event counts are similar across biomes:** a median of 6–10 regional episodes in 2000–2023 and 3–8 with
   ≥ 12 months of follow-up. **Independent replication is therefore available globally.** Each cell has as many
   episodes as all of Karnataka, and cells in different realms are largely asynchronous (to be quantified with
   N_eff at Stage 3).
3. **Woody cover at 1° is low in Mediterranean, savanna and tropical dry forest cells** (median tree fraction
   0.03–0.12; shrub up to 0.85). Stage-3 blocks must be placed with GLCLUC at 30 m, not chosen from 1° fractions.
4. **Boreal and most Mediterranean cells need a different rainfall source:**
   - ERA5 or TerraClimate above 60° N;
   - full-resolution CHIRPS for coastal Mediterranean landscapes.
   - Seasonality (winter rain) must also be respected.
5. **The pre-2013 Landsat density is a global constraint:**
   - 13–34 vs 16–55 clear obs/yr;
   - it is worst in boreal (13 vs 39) and tropical (13 vs 16) cells;
   - pre-2013 recovery timing will be less precise everywhere, as in Karnataka.

### 4.4 Candidate cells (proposals; inclusion probability recorded in the CSV)
| biome | realm | cell (lon, lat) | ecoregion | woody 2000 (tree + shrub) | clear obs/yr 2013–22 (2000–12) | longest low-obs run (months) | regional episodes / with ≥ 12-month follow-up | Stage 2 |
|---|---|---|---|---|---|---|---|---|
| boreal | Nearctic | -66.5, 55.5 | Eastern Canadian Shield taiga | 0.77 (0.75 + 0.03) | 22 (13) | 4 | 10 / 3 | **pass** |
| boreal | Nearctic | -75.5, 56.5 | Eastern Canadian Shield taiga | 0.46 (0.45 + 0.01) | 40 (26) | 2 | coastal/island: not screenable at 0.4° | **undetermined** |
| boreal | Palearctic | 126.5, 65.5 | Northeast Siberian taiga | 0.98 (0.92 + 0.05) | 38 (13) | 4 | no CHIRPS (> 60° N) | **undetermined** |
| boreal | Palearctic | 158.5, 68.5 | Northeast Siberian taiga | 0.65 (0.63 + 0.02) | 53 (13) | 4 | no CHIRPS (> 60° N) | **undetermined** |
| mediterranean | Afrotropic | 20.5, -32.5 | Renosterveld shrubland | 0.85 (0.00 + 0.85) | 57 (25) | 0 | 8 / 8 | **pass** |
| mediterranean | Afrotropic | 22.5, -33.5 | Albany thickets | 0.75 (0.12 + 0.64) | 53 (21) | 0 | coastal/island: not screenable at 0.4° | **undetermined** |
| mediterranean | Australasia | 135.5, -33.5 | Eyre and York mallee | 0.36 (0.19 + 0.16) | 51 (37) | 0 | coastal/island: not screenable at 0.4° | **undetermined** |
| mediterranean | Australasia | 115.5, -27.5 | Southwest Australia savanna | 0.21 (0.03 + 0.18) | 66 (47) | 0 | coastal/island: not screenable at 0.4° | **undetermined** |
| mediterranean | Nearctic | -122.5, 39.5 | California interior chaparral and woodlands | 0.45 (0.27 + 0.18) | 85 (75) | 0 | coastal/island: not screenable at 0.4° | **undetermined** |
| mediterranean | Nearctic | -120.5, 36.5 | California interior chaparral and woodlands | 0.19 (0.02 + 0.17) | 33 (28) | 0 | coastal/island: not screenable at 0.4° | **undetermined** |
| mediterranean | Neotropic | -71.5, -31.5 | Chilean Matorral | 0.26 (0.00 + 0.26) | 22 (18) | 0 | coastal/island: not screenable at 0.4° | **undetermined** |
| mediterranean | Neotropic | -70.5, -28.5 | Chilean Matorral | 0.40 (0.00 + 0.40) | 28 (31) | 0 | coastal/island: not screenable at 0.4° | **undetermined** |
| mediterranean | Palearctic | 39.5, 37.5 | Eastern Mediterranean conifer-broadleaf forests | 0.00 (0.00 + 0.00) | 58 (44) | 0 | 8 / 5 | **fail** |
| mediterranean | Palearctic | -5.5, 32.5 | Mediterranean woodlands and forests | 0.23 (0.13 + 0.10) | 84 (48) | 0 | coastal/island: not screenable at 0.4° | **undetermined** |
| savanna | Afrotropic | 36.5, -1.5 | Northern Acacia-Commiphora bushlands and thickets | 0.45 (0.05 + 0.40) | 22 (6) | 4 | 8 / 7 | **pass** |
| savanna | Afrotropic | -10.5, 17.5 | Sahelian Acacia savanna | 0.01 (0.00 + 0.01) | 68 (22) | 0 | coastal/island: not screenable at 0.4° | **fail** |
| savanna | Australasia | 131.5, -13.5 | Arnhem Land tropical savanna | 0.99 (0.07 + 0.92) | 31 (23) | 0 | coastal/island: not screenable at 0.4° | **undetermined** |
| savanna | Australasia | 140.5, -8.5 | Trans Fly savanna and grasslands | 0.34 (0.33 + 0.01) | 17 (12) | 3 | coastal/island: not screenable at 0.4° | **undetermined** |
| savanna | Neotropic | -56.5, -22.5 | Humid Chaco | 0.70 (0.36 + 0.34) | 74 (66) | 0 | 9 / 6 | **pass** |
| savanna | Neotropic | -44.5, -7.5 | Cerrado | 0.91 (0.07 + 0.84) | 24 (18) | 2 | 9 / 7 | **pass** |
| temperate_forest | Australasia | 176.5, -40.5 | New Zealand North Island temperate forests | 0.06 (0.03 + 0.03) | 38 (22) | 0 | coastal/island: not screenable at 0.4° | **fail** |
| temperate_forest | Australasia | 148.5, -36.5 | Eastern Australian temperate forests | 0.84 (0.69 + 0.15) | 59 (36) | 0 | 8 / 3 | **pass** |
| temperate_forest | Indomalayan | 74.5, 34.5 | Western Himalayan broadleaf forests | 0.45 (0.45 + 0.00) | 25 (12) | 0 | 2 / 1 | **fail** |
| temperate_forest | Indomalayan | 76.5, 32.5 | Western Himalayan subalpine conifer forests | 0.38 (0.38 + 0.00) | 76 (37) | 0 | 3 / 2 | **fail** |
| temperate_forest | Nearctic | -82.5, 37.5 | Appalachian mixed mesophytic forests | 0.93 (0.93 + 0.00) | 37 (36) | 0 | 6 / 3 | **pass** |
| temperate_forest | Nearctic | -128.5, 54.5 | British Columbia coastal conifer forests | 0.76 (0.74 + 0.02) | 22 (13) | 2 | 6 / 4 | **pass** |
| temperate_forest | Neotropic | -72.5, -51.5 | Magellanic subpolar forests | 0.45 (0.39 + 0.06) | 16 (8) | 3 | 4 / 2 | **fail** |
| temperate_forest | Neotropic | -71.5, -44.5 | Valdivian temperate forests | 0.58 (0.48 + 0.11) | 35 (22) | 0 | 10 / 5 | **pass** |
| temperate_forest | Palearctic | 17.5, 54.5 | Baltic mixed forests | 0.39 (0.39 + 0.00) | 29 (20) | 3 | coastal/island: not screenable at 0.4° | **undetermined** |
| temperate_forest | Palearctic | 16.5, 53.5 | Baltic mixed forests | 0.56 (0.56 + 0.00) | 37 (20) | 2 | coastal/island: not screenable at 0.4° | **undetermined** |
| tropical_dry_forest | Afrotropic | 47.5, -15.5 | Madagascar dry deciduous forests | 0.50 (0.49 + 0.01) | 28 (12) | 0 | coastal/island: not screenable at 0.4° | **undetermined** |
| tropical_dry_forest | Afrotropic | 46.5, -17.5 | Madagascar dry deciduous forests | 0.06 (0.06 + 0.00) | 29 (13) | 1 | 8 / 7 | **fail** |
| tropical_dry_forest | Australasia | 126.5, -8.5 | Timor and Wetar deciduous forests | 0.04 (0.04 + 0.00) | 25 (19) | 0 | coastal/island: not screenable at 0.4° | **fail** |
| tropical_dry_forest | Australasia | 122.5, -8.5 | Lesser Sundas deciduous forests | 0.09 (0.09 + 0.00) | 28 (20) | 0 | coastal/island: not screenable at 0.4° | **fail** |
| tropical_dry_forest | Indomalayan | 103.5, 14.5 | Central Indochina dry forests | 0.18 (0.16 + 0.02) | 22 (14) | 3 | 4 / 4 | **pass** |
| tropical_dry_forest | Indomalayan | 108.5, 13.5 | Southeast Indochina dry evergreen forests | 0.35 (0.27 + 0.08) | 19 (11) | 4 | coastal/island: not screenable at 0.4° | **undetermined** |
| tropical_dry_forest | Neotropic | -36.5, -7.5 | Caatinga | 0.44 (0.06 + 0.38) | 24 (15) | 0 | 7 / 5 | **pass** |
| tropical_dry_forest | Neotropic | -64.5, -18.5 | Bolivian montane dry forests | 0.68 (0.51 + 0.17) | 23 (18) | 0 | 9 / 4 | **pass** |
| tropical_rainforest | Afrotropic | 21.5, -2.5 | Central Congolian lowland forests | 0.99 (0.99 + 0.00) | 16 (4) | 10 | 12 / 5 | **fail** |
| tropical_rainforest | Afrotropic | 21.5, -1.5 | Central Congolian lowland forests | 0.99 (0.99 + 0.00) | 15 (4) | 12 | 11 / 7 | **fail** |
| tropical_rainforest | Australasia | 143.5, -6.5 | Central Range Papuan montane rain forests | 0.90 (0.90 + 0.00) | 29 (15) | 0 | 6 / 4 | **pass** |
| tropical_rainforest | Australasia | 137.5, -2.5 | Northern New Guinea montane rain forests | 0.97 (0.97 + 0.00) | 16 (8) | 5 | 5 / 4 | **pass** |
| tropical_rainforest | Indomalayan | 103.5, 20.5 | Northern Indochina subtropical forests | 0.94 (0.64 + 0.30) | 15 (13) | 4 | 6 / 5 | **pass** |
| tropical_rainforest | Indomalayan | 81.5, 19.5 | East Deccan moist deciduous forests | 0.44 (0.43 + 0.01) | 51 (32) | 1 | 8 / 7 | **pass** |
| tropical_rainforest | Neotropic | -49.5, -26.5 | Araucaria moist forests | 0.82 (0.82 + 0.01) | 39 (25) | 0 | 9 / 6 | **pass** |
| tropical_rainforest | Neotropic | -84.5, 14.5 | Central American Atlantic moist forests | 0.92 (0.92 + 0.00) | 16 (5) | 10 | 9 / 6 | **fail** |
| tropical_rainforest | Palearctic | 102.5, 25.5 | Yunnan Plateau subtropical evergreen forests | 0.54 (0.53 + 0.01) | 50 (33) | 0 | 9 / 5 | **pass** |
| tropical_rainforest | Palearctic | 110.5, 30.5 | Guizhou Plateau broadleaf and mixed forests | 0.84 (0.83 + 0.00) | 14 (13) | 1 | 9 / 6 | **pass** |

### 4.5 Consequences for the proposed held-out realms (§3.6), flagged for the strategist
The hold-out proposal was written before screening. The screening outcomes per held-out realm are:

| biome | proposed held-out realm | pass / undetermined / fail there | development realms left with ≥ 1 pass |
|---|---|---|---|
| tropical rainforest | Australasia | 2 / 0 / 0 | Indomalayan, Neotropic, Palearctic |
| savanna | Australasia | **0 / 2 / 0** | Afrotropic, Neotropic |
| Mediterranean | Australasia | **0 / 2 / 0** | Afrotropic only (1 cell) |
| temperate forest | Nearctic | 2 / 0 / 0 | Australasia, Neotropic |
| boreal | Nearctic | 1 / 1 / 0 | **none**: both Palearctic cells are undetermined (> 60° N or coastal) |
| tropical dry forest | Neotropic | 2 / 0 / 0 | Indomalayan (1 cell) |

- The held-out realms are **not** changed here, because swapping them after screening would be a data-dependent
  choice.
- The strategist is asked instead to choose one of two options:
  - (A) keep the realms and approve full-resolution CHIRPS (Australasia) and ERA5 (boreal) screening for the
    undetermined cells, before Stage 2 is closed;
  - (B) for boreal and Mediterranean, use a **within-realm longitudinal hold-out**, because these biomes have too few
    screenable realms for a realm-level split.
- Option (A) costs about 1 h of compute and no money.

### 4.6 Phase-2C completion under Option A (strategist decision; screening only, 2026-12-19)
**Code and outputs.**
- **Script:** `scripts/phase2c_global_rescreen.py`.
- **Outputs:**
  - `data/processed/global_design/phase2c_rescreen.csv`, the **revised screening manifest table**: every original
    column is kept and the new columns are added;
  - `phase2c_planning_audit.csv`;
  - `phase2c_dependence.json`;
  - `phase2c_native_vs_overview_check.csv`;
  - the manifest `phase2c_screening_manifest.json`.

**Unchanged:** the six biome groups, the original draw (seed 20261218), the Stage-2 rules a–d and the held-out realms.

**Reconciliation of §4.2/§4.4 (no silent replacement).**
- **"Coastal/island" vs undetermined.** 19 cells carry "coastal/island: not screenable at 0.4°". 4 of them were
  **fail** on other rules: woody cover < 0.15 for the Sahel savanna, the NZ temperate cell and two Lesser-Sunda dry
  forests. So 15 coastal cells were *undetermined*. Add the 2 boreal cells above 60° N (no CHIRPS) for **17
  undetermined**.
- **Boreal holdout.** The Nearctic holdout already had a passing cell at (−66.5, 55.5). The Nearctic cell at
  (−75.5, 56.5) and **both Palearctic development candidates** were undetermined.

**Re-screen.**
- **Non-boreal cells:** CHIRPS v3 at native 0.05° in the same 2° × 2° window. Land-only native pixels (valid in every
  month) are averaged to 0.25° cells (≥ 13 of 25 land pixels), giving 39–64 cells per window.
- **Boreal cells, all 4:** ERA5 daily precipitation (Open-Meteo archive, model `era5`; anonymous; only coordinates
  sent) on a 3 × 3 land-point grid, summed to months. The rule is the same: SPI-6 with a 1981–2010 reference,
  ≥ 50% of cells < −1, merge gap 2, ≥ 2 months.
- The two Nearctic boreal cells were also screened with native CHIRPS, as a data-source sensitivity.
- **These are screening rainfall products, not origin-safe forecast features**; origin-safe feature design is a later,
  separate task.

**Results: all 17 undetermined cells pass Stage 2.** Stage 2 is now **36 pass and 12 fail**. No originally passing or
failing cell changed.

| biome | pass in held-out realm | development realms with ≥ 1 pass |
|---|---|---|
| tropical rainforest | Australasia 2 | Indomalayan, Neotropic, Palearctic |
| savanna | Australasia 2 (**both were undetermined**) | Afrotropic, Neotropic |
| Mediterranean | Australasia 2 (**both were undetermined**) | Afrotropic, Nearctic, Neotropic, Palearctic |
| temperate forest | Nearctic 2 | Australasia, Neotropic, Palearctic |
| boreal | Nearctic 2 | **Palearctic 2** (ERA5 only) |
| tropical dry forest | Neotropic 2 | Afrotropic, Indomalayan |

**Every Option-A realm split is now feasible at the screening stage.** No transfer test is marked infeasible.

**Data-source sensitivity (flagged, not resolved).**
- **Native vs overview CHIRPS** on one originally passing cell per biome (`phase2c_native_vs_overview_check.csv`):
  - ≥ 12-month-follow-up episode counts (overview vs native) differ by 0–2: Mediterranean Afrotropic 8 vs 6,
    savanna Afrotropic 7 vs 6, temperate Australasia 3 vs 4, tropical dry Indomalayan 4 vs 3, rainforest
    Australasia 4 vs 4;
  - onset dates shift by a few months.
  - Stage-2 outcomes do not change, but the two resolutions are **not interchangeable** for event identity.
- **Boreal, ERA5 vs CHIRPS:**
  - (−66.5, 55.5): ERA5 3 episodes (3 with follow-up), CHIRPS 10 episodes (3); all 3 ERA5 onsets fall within
    2 months of a CHIRPS onset.
  - (−75.5, 56.5): ERA5 9 (6), CHIRPS 11 (4); 4 of 9 ERA5 onsets matched.
  - As with CHIRPS vs IMD in Karnataka, **event identity depends on the product**. Boreal analyses should be run on
    both and on consensus events.

**Dependence.**
- Regional SPI-6 (2000–2023) across the 36 passing cells: mean |r| 0.13, mean r 0.09 within a realm and −0.01 across
  realms.
- Bretherton N_eff ≈ **18 of 36**, against 1.35–1.41 for the three Karnataka regions.
- The maximum pairwise r is 0.94, between neighbouring cells of one stratum.
- Global sampling therefore buys genuinely more independent forcing than expansion within Karnataka. Pairs of cells
  in the same stratum are not independent.

**Planning audit for 8 blocks per feasible cell** (a planning target only; nothing extracted):
- **Tall-tree feasibility.** Windows of about 1.8 km at ESA CCI 2000 (300 m) with ≥ 50% tree classes, at least 8 km
  apart, greedy count:
  - **33 of 36 cells can host 4 "tree-proxy" blocks**;
  - the 3 that cannot are shrub-dominated Mediterranean cells: Renosterveld (20.5, −32.5) and Chilean Matorral ×2.
    These must be planned with shrub strata only, or marked tall-tree-infeasible.
  - The full 4 tree + 2 short/open + 2 mixed allocation is possible in 21 cells. Rainforest and some
    temperate/boreal cells lack open short vegetation.
  - CCI tree classes are only a proxy for GLCLUC tall tree at 30 m. Stage 3 must place blocks with GLCLUC.
- **Sampling weights.** Cell inclusion probabilities are 2 / N_stratum (§3). Block inclusion probabilities within a
  cell will be recorded at Stage 3, as in Karnataka.
- **Fire** (MODIS MCD64A1 burned share of the 1° cell in 2008 and 2018):
  - **Arnhem Land savanna (Australasia holdout): 52% burned in both years**, so annual fire dominates;
  - Cerrado 6–14%; Madagascar dry forest 10–11%; Albany thicket 0–10%; Trans-Fly 0–9%; Humid Chaco 4–6%;
    Indochina dry forests 1–6%; NE Siberian taiga (126.5, 65.5) 0–2%;
  - all others < 1%.
  - Fire-affected cells need fire masking and a fire-recovery estimand separate from drought. In the Arnhem cell,
    drought recovery may not be separable from fire.
  - One boreal cell (158.5, 68.5) has no MCD64A1 coverage read (NaN).
- **Snow and low sun.** Months with < 1 expected clear observation (2013–2022): 2–4 in boreal cells, 2 in Baltic and
  British Columbia cells, 0–4 elsewhere. Boreal winter months must be excluded from baselines and recovery tests.
- **Six-month follow-up observability.** At the screening threshold (≥ 2 expected clear observations in the 6 months
  after each episode end), every cell passes for every episode. **This metric is not discriminating.**
  - The binding constraint is the monthly gap structure, already in rule (d).
  - Stage 3 should use the Karnataka confirmation rule (2 consecutive valid months, gap ≤ 3) on real masks.
- **Shortfalls:**
  - tall-tree infeasibility in 3 Mediterranean cells;
  - fire dominance in 1 savanna holdout cell;
  - boreal event identity dependent on the product;
  - and the realm holdouts rely on 2 cells each, from one stratum draw.

## 5. Computational requirements (estimated from measured Karnataka rates)
| item | measured in Karnataka | global proposal |
|---|---|---|
| Landsat reads per block, 1994–2023 | 450–590 scenes | tropics: more scenes (more overpasses kept at ≤ 80% cloud) but fewer clear; boreal: about 40% fewer usable (snow, darkness) |
| wall time per block (16 threads, home connection) | 5–9 min, network-bound | 6 biomes × ~6 retained cells × 8 blocks ≈ **290 blocks ≈ 25–45 h** of STAC reads; can run unattended in batches |
| storage per block (float16 indices, 4 layers) | ≈ 12 MB | ≈ 3.5 GB, git-ignored, regenerable |
| state-space analysis per block (all variants, 10 processes) | ≈ 10–15 CPU-min | ≈ 50–70 CPU-h ≈ 6–8 h wall time on 10 cores |
| harmonisation validation pairs per biome | 85 pairs ≈ 1.5 h | 6 biomes × 30 pairs ≈ 4 h |
| rainfall | CHIRPS overview stack ≈ 30–60 min once | plus ERA5 monthly for boreal (≈ 1 h) |
| cost | 0 (anonymous public endpoints) | 0, unless ERA5-Land CDS or an Earthdata account is approved (both free, but registration with personal details needs PI consent) |

A planet-wide 30 m extraction is neither needed nor proposed. The benchmark is about 290 blocks (≈ 1,100 km²),
chosen by a reproducible probability design.

## 6. Biome-specific scientific risks (to be tested, not assumed)
- **Tropical rainforest:**
  - persistent cloud means monthly composites are mostly missing;
  - NDVI saturates at high LAI;
  - drought signal amplitude is small relative to noise.
  - Expected result: recovery lags are not identifiable at 30 m. A negative feasibility result is a legitimate
    outcome.
- **Savanna and Mediterranean:**
  - fire confounding (MCD64A1 masks or a competing-risk "burned" outcome);
  - grass-dominated phenology dominates the greenness signal;
  - winter-rainfall seasonality in Mediterranean systems, so SPI windows must follow the local wet season.
- **Temperate:** drought is often a hot summer (SPEI/VPD rather than SPI). Management (harvest) is a competing
  outcome, which GLCLUC loss and Hansen-type loss layers can flag.
- **Boreal:**
  - the snow season, low sun and short growing season;
  - drought is weakly precipitation-defined, so SPEI from ERA5 or TerraClimate is needed;
  - fire is the dominant disturbance.
- **All biomes:** the ETM+/OLI NDMI bias must be validated per biome. Directional claims need single-sensor periods.

## 7. Decisions requested from the strategist
1. Approve, amend or reject the six biome groups and the biome × realm stratification.
2. Approve the Stage-2 feasibility rules (a)–(d) and the Stage-3 block allocation.
3. Approve the held-out realms and the global temporal lock from 2023-06. Choose option A or B in §4.5 for savanna,
   Mediterranean and boreal.
4. Decide whether a free registration (ERA5-Land CDS; NASA Earthdata) may be created for boreal rainfall and
   SPEI predictors. It would use the PI's or an institutional identity, never the RA's personal email without consent.
5. Confirm that, in the next phase, Karnataka results remain "development" and that the global benchmark is the first
   genuinely out-of-region test.
