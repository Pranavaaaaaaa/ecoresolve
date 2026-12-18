# Data card: ECORESOLVE Tier-A recovery benchmark: v0.1-pilot (Phase 2) and v0.2-expansion (Phase 2B)

## v0.2-expansion (Phase 2B, 2026-12-19): development regions only
- **Status:** exploratory, development regions only. It is **not** a validation set.
  - LOCKED and never extracted: Northern Dry, Raichur, Davanagere, the Western Ghats, and all outcomes from 2023-06.
- **Blocks:** the 12 pilot blocks plus 19 expansion blocks (X00–X18), 31 in total, each 64 × 64 px and thinned 2×.
  - Expansion allocation by region × design stratum:
    - Central Dry: tree 4, scrub 2, mixed 2;
    - North-Eastern Dry: tree 3, scrub 4, mixed 2;
    - Eastern Dry: mixed 2.
  - Seed 20261218; ≥ 8 km separation.
  - Approximate inclusion probabilities are in `data/processed/benchmark_v2/expansion_blocks.csv`
    (`incl_prob_approx`).
  - Yadgir has no eligible block.
- **Scenes (expansion):** 15,909 block-scene reads (4,640 unique scenes), 13,600 with clear pixels, 17 read errors.
  See `data/processed/benchmark_v2/expansion_scene_inventory.csv` (one row per block-scene
  read, with clear-pixel counts and errors).
- **Windows** (`reports/benchmark_v2/analysed_windows.csv`):
  - Eastern Dry: 5 drought + 6 placebo;
  - Central Dry: 9 + 8;
  - North-Eastern Dry: 8 + 6.
  - Analysis set: windows with ≥ 12 months of follow-up.
- **Variants:**
  - jensen_offset (primary), jensen, raw;
  - etm_only, oli_only;
  - etm_only_matched, oli_only_matched (sampling-matched, 2016+).
- **Methods:**
  - M0 and M1 on all variants;
  - M2 and M3 (100 FFBS draws, retrospective labels only) on every variant except raw.
- **Primary table:** `data/processed/benchmark_v2/outcomes_v2_primary.parquet` (git-ignored, regenerable).
  - All variants: `data/intermediate/revised_h1a_outcomes.parquet` (4.44 M rows).
  - One row per pixel × window × variant × method, with:
    - interval bounds (D_lo, D_hi);
    - lag classes and posterior probabilities for k = 1, 2, 3;
    - p_impact, p_recovered, P_relapse;
    - the stratum, the GLCLUC conversion flag and dry-season NDVI.
- **Denominators** (drought windows):
  - P0 144,600 woody pixel-windows with baseline;
  - P1 44,750 with both indices impacted;
  - P2 40,061 with both recovered;
  - 26% of P1 have some right-censoring.
  - Placebo: P0 115,250, P1 11,301. See `reports/benchmark_v2/denominators_by_window.csv`.
- **Strata:** observable strata per `research/vegetation_strata_audit.md`. Natural vs planted is not labelled.
- **Additional biases in v0.2:**
  - tree-stratified block selection, so shares describe the sample, not the districts;
  - state-space methods drop windows without 12 reference observations (pre-2000, ETM+-only matched);
  - the North-Eastern Dry tree pool is small (72 blocks).

---

# v0.1-pilot (Phase 2), retained unchanged below

**Status: EXPLORATORY PILOT.** It is not a final benchmark and is not for confirmatory inference.
Recovery here is **spectral** recovery (NDVI, NDMI), never ecological recovery.

## 1. Composition
- **Region:** Kolar and Chikkaballapura districts, Karnataka (geoBoundaries ADM2 2021, ODbL).
- **Sample:**
  - 12 spatial blocks of 64 × 64 Landsat pixels (1.92 km), ≥ 8 km apart;
  - every second pixel analysed (60 m spacing): 1,024 pixels per block, 12,288 pixels in total;
  - `data/processed/benchmark/pilot_blocks.csv` lists the blocks.
- **Episodes:**
  - 5 regional drought episodes (E200208, E200610, E200910, E201610, E201809);
  - 3 placebo windows (P199910, P200010, P202010; only P202010 has baselines);
  - E202311 is reserved.
- **Records:** one row per pixel × episode × variant (`pilot_outcomes_primary.parquet` holds the primary variant;
  all variants are in `data/intermediate/benchmark/pilot_outcomes_all_variants.parquet`, regenerable).

### Counts (primary variant)
- Scenes: 10,423 block-scene reads (1,892 unique scenes), 8,400 with clear pixels, 0 read errors.
- Clear scenes per block-year: 6.8 (1994–99), 18.1 (2000–12), 39.1 (2013–23).
- Woody drought pixel-episodes: 21,149, of which 108 have no baseline, 21,041 are eligible (P0), 9,505 have both
  indices impacted (P1), 9,267 have both recovered (P2) and 5,446 are exact (P3).
- All strata (drought episodes): 61,440 pixel-episodes.
- Full table: `data/processed/benchmark/pilot_outcomes_primary.parquet` (98,304 rows = 12,288 pixels × 8 windows).

## 2. Fields (primary table)
| field | meaning |
|---|---|
| block_id, pixel | spatial block id; pixel index within the thinned 32 × 32 grid (row-major) |
| design_stratum, district | block selection stratum (tree / scrub, from GLCLUC 2000); district |
| episode_id, kind | regional episode id (E…) or placebo (P…) |
| stratum, cohort_epoch | GLCLUC stratum at the latest epoch ≤ onset year − 1; that epoch |
| converted_next_epoch, converted_by_2020 | woody or short vegetation becomes cropland, built or water at the next epoch / by 2020 (competing outcome; not an exclusion) |
| worldcover2021 | ESA WorldCover 2021 class (**descriptive only**, contemporary) |
| t0, impact_start, follow_up_rel | clock origin (first month after episode end), impact-window start, follow-up end (months rel. t0) |
| G_*, M_* | NDVI (greenness) / NDMI (moisture index) recovery fields: `status` (recovered / right_censored / not_impacted / no_data / no_baseline), `trough_t`, `trough_value`, `L`, `U` (U = inf if censored), `exact`, `relapse`, `n_valid_followup`, `last_valid_t`, `baseline_months` |
| dry_season_baseline_ndvi | baseline Feb–Apr NDVI (evergreen / irrigation-like flag at ≥ 0.5) |

Derived in `scripts/h1a_summaries.py`: `D_min`, `D_max`, lag classes `mlag{k}` / `glag{k}`, population flags P0–P3.

## 3. Provenance and processing
- **Landsat:** Collection 2 Level-2 SR (USGS, public domain) via Microsoft Planetary Computer STAC (anonymous),
  scenes 1994-01 to 2023-10 with scene cloud cover ≤ 80%.
- **Masking:** QA_PIXEL (fill/SLC-off, dilated cloud, cirrus, cloud, shadow, snow, water), QA_RADSAT
  (red/NIR/SWIR1 saturation, occlusion), SR 0–1.
- **Harmonisation and grid:**
  - TM and ETM+ harmonised to OLI with Jensen et al. 2026 (D-009);
  - fixed EPSG:32643 30 m grid, nearest-neighbour warping (≤ 15 m geolocation shift between UTM zones).
- **Composites and anomalies:**
  - monthly median of clear observations, with the observation count;
  - event-specific 8-year pre-onset baselines (`recovery/baseline.py`).
- **Drought episodes:** CHIRPS v3 (CC BY 4.0) SPI-6, regional rule D-011; IMD agreement column.
- **Land cover:** GLAD GLCLUC 2000–2020 v2 (CC BY 4.0).
- **Manifests:** `data/processed/benchmark/*manifest.json`, `data/processed/drought/event_independence_manifest.json`,
  `data/processed/land_cover/glcluc_manifest.json`.

Commands to regenerate, in order:
```
python scripts/historical_land_cover.py
python scripts/fetch_imd_rainfall.py --start 1951 --end 2024
python scripts/event_independence.py
python scripts/harmonization_diagnostics.py --max-pairs-per-type 25
python scripts/build_pilot_benchmark.py --workers 16
python scripts/analyze_pilot_h1a.py
python scripts/h1a_summaries.py --boot 1000
```

## 4. Native resolution and quality metadata
| variable | native resolution | note |
|---|---|---|
| NDVI, NDMI | 30 m (Landsat) | analysed at 60 m spacing; monthly composite counts retained |
| SPI / episodes | 0.05° (CHIRPS), 0.25° (IMD) | regional, not pixel-level; attached by containment only |
| strata | 0.00025° (GLCLUC) | sampled at Landsat pixel centres |
| WorldCover | 10 m | mode to 30 m; descriptive only |

## 5. Known biases and limitations
- Purposive stratified sample (tree-rich and open-scrub blocks), so results are not area-representative of the districts.
- Natural vs planted vs orchard trees are not identifiable.
- Monsoon (June–September) observations are sparse, so recovery intervals that overlap the monsoon are wider.
- The ETM+ → OLI residual NDMI offset is about −0.01. L7 orbit drift after 2017 is not corrected.
- The pre-2000 TM archive is thin, so baselines for E200208 are weaker and the 1999/2000 placebos are unusable.
- Measurement noise of about 0.5–0.6 z-units inflates threshold-based lag classes (see the methodology §6).
- Conversion can only be dated to 5-year epochs.

## 6. Licences and redistribution
- Landsat: public domain.
- CHIRPS, GLCLUC, WorldCover: CC BY 4.0 (attribution in this card).
- IMD: terms unverified (B-7). Raw grids are not redistributed.
- geoBoundaries: ODbL.
- The benchmark tables contain derived values only.
