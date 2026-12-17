# Historical land-cover eligibility audit (Phase 2, §6)

Script: `scripts/historical_land_cover.py`. Outputs: `data/processed/land_cover/glcluc_strata_by_district.csv`,
`glcluc_transitions_2000_2020.csv`, `glcluc_manifest.json`. Legend: `configs/glcluc_legend.csv`.

## 1. Why WorldCover 2020/2021 cannot define historical cohorts
- WorldCover describes conditions in 2020/2021.
- Using it to choose pixels for 2002–2019 droughts would (i) use information unavailable at the forecast
  origin and (ii) keep only pixels that *survived* as woody vegetation until 2021. That is survivorship
  bias, and it removes exactly the trajectories that ended in conversion.
- WorldCover 2021 is therefore kept only as a **descriptive label, attached after the fact** (`worldcover2021` column),
  never as an eligibility filter.

## 2. Source used: GLAD GLCLUC 2000–2020 v2
- Potapov et al. (2022), *Front. Remote Sens.* 3:856903, doi:10.3389/frsen.2022.856903, CC BY 4.0.
- Map epochs 2000, 2005, 2010, 2015 and 2020 at 0.00025° (~27 m); tile 20N_070E, read by HTTP windowed
  access from the public storage bucket (no Earth Engine).
- The legend was verified from the official `legend.xlsx`.
- Tree classes record canopy height in metres (3–25 m, > 25 m). GLAD's "forest" is ≥ 5 m.
- Cropland is a separate class. GLAD advises using the maps as a stratifier, not for direct area estimation.
  We follow that advice.

## 3. Strata (assigned per episode from the latest epoch ≤ onset year − 1; 2000 for onsets in 2000–2002)

| stratum | GLCLUC codes | interpretation | identifiable? |
|---|---|---|---|
| tree_tall | 27–48 (≥ 5 m) | tree-covered land: natural woodland, eucalyptus/acacia plantations, orchards, tree groves all possible | natural vs planted **not identifiable** |
| tree_short | 25–26 (3–4 m) | short tree cover, young plantations, tall scrub | not identifiable |
| shortveg_open | 2–18 (11–75 % short-vegetation cover) | **open scrub / savanna candidate** | scrub vs grass vs fallow not separable |
| shortveg_dense | 19–24 (79–100 %) | dense short vegetation: scrub, grassland **and probably rainfed crops not mapped as cropland** | ambiguous: reported separately, excluded from the pooled "woody" estimate |
| cropland | 244 | cropland | yes (GLAD cropland layer) |
| built / water / wetland / other | 250, 200–207, 100–148 | not eligible | — |

**Not fabricated:**
- No pixel is labelled natural woodland, plantation, orchard or managed agricultural tree cover. GLCLUC cannot
  tell them apart, and no time-appropriate independent layer was available in this phase.
- The required strata "natural woodland", "plantation/orchard" and "managed agricultural tree cover" are therefore
  reported as **not identifiable**. All tree pixels fall in one tree-covered stratum labelled `uncertain origin`.
- Candidate future sources:
  - Forest Survey of India recorded-forest boundaries (licence to be checked);
  - OSM `landuse=orchard|forest` (contemporary, crowd-sourced; the Overpass query failed with server
    errors on 2026-12-17 and was not retried);
  - field partners (B-2).

## 4. Pilot-district composition (fraction of district area)

| stratum | Kolar 2000 | Kolar 2020 | Chikkaballapura 2000 | Chikkaballapura 2020 |
|---|---|---|---|---|
| tree_tall | 5.4 % | 6.2 % | 3.6 % | 4.0 % |
| tree_short | 0.04 % | 0.01 % | 0.03 % | 0.02 % |
| shortveg_open | 0.8 % | 0.6 % | 1.2 % | 0.9 % |
| shortveg_dense | 61.4 % | 47.0 % | 56.4 % | 47.5 % |
| cropland | 25.8 % | 34.2 % | 34.2 % | 38.9 % |
| built | 4.8 % | 10.7 % | 3.2 % | 7.6 % |

Contradiction with Phase 1:
- WorldCover 2021 puts 19–26% of these districts in its "shrubland" class.
- GLCLUC's open short-vegetation class is only about 1%; most of that area sits in its *dense* short-vegetation class.
- The two maps disagree on what is scrub. "Scrub" is therefore not a well-defined historical stratum in this landscape.
- We sample open short vegetation as the scrub candidate and report dense short vegetation separately as ambiguous.

## 5. Transitions 2000 → 2020 (row %, pixels in each district)

| from (2000) | stays | → cropland | → built | → dense short veg | → tree_tall |
|---|---|---|---|---|---|
| tree_tall, Kolar | 95.6 | 2.1 | 1.7 | 0.4 | — |
| tree_tall, Chikkaballapura | 97.8 | 0.5 | 1.4 | 0.2 | — |
| shortveg_open, Kolar | 50.7 | 3.4 | **18.3** | 24.4 | 0.4 |
| shortveg_open, Chikkaballapura | 63.2 | 5.8 | **11.2** | 18.6 | 0.1 |
| shortveg_dense, Kolar | 71.2 | **21.0** | 6.4 | — | 1.1 |
| shortveg_dense, Chikkaballapura | 78.9 | **15.4** | 4.7 | — | 0.6 |

Persistence across all five epochs:
- tree_tall: 90.3% (Kolar), 96.5% (Chikkaballapura);
- shortveg_open: 50.0% and 62.7%;
- shortveg_dense: 69.8% and 77.5%.

**Survivorship implication:**
- Selecting scrub or short-vegetation pixels from a 2020 map would drop 37–50% of the open short-vegetation
  pixels that existed in 2000. Many of those became built-up land.
- Tree cover is far more stable, so survivorship bias is small for trees and large for scrub.

## 6. How eligibility is handled in the benchmark
1. **Sample selection** used only the GLCLUC 2000 map, which predates every analysed episode
   (`scripts/build_pilot_benchmark.py`).
2. **Cohort per episode:** each pixel's stratum comes from the latest epoch ≤ onset year − 1. Future maps are never used.
3. **Conversion:**
   - `converted_next_epoch` flags a woody or short-vegetation pixel whose next map epoch is cropland, built or water.
   - `converted_by_2020` flags the same against the 2020 map.
   - Conversion is a **subsequent event and competing outcome**, not an exclusion. Pixels stay in the
     denominator, and H1a reports results with and without them (`h1a_woody_by_conversion.csv`).
   - The epoch spacing is 5 years, so the conversion month is unknown. Conversion therefore cannot
     right-censor recovery at a specific month. This is stated as a limitation; Hansen loss-year (annual) is a
     candidate refinement.
4. **Evergreen / irrigation-like pixels:**
   - `evergreen_like` = baseline Feb–Apr NDVI ≥ 0.5. It flags trees that stay green through the dry season:
     irrigated orchards, plantations, riparian trees.
   - It is a descriptive confounder flag, not a management label.

## 7. Limitations
- GLCLUC is a global product with no local accuracy assessment for Karnataka in our hands.
- Its 2005, 2010 and 2015 epochs are reconstructions from the 2000–2020 time-series model.
- The 5-year epochs miss short-lived clearing and replanting cycles (e.g. eucalyptus rotations).
- The pixel grids differ (0.00025° vs 30 m UTM), so values are sampled at Landsat pixel centres
  (nearest neighbour).
