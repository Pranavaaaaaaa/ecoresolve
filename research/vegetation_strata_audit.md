# Vegetation strata audit (Phase 2B §8)

> **Real data, exploratory.** These are 31 development blocks: 12 pilot blocks plus 19 expansion blocks.
> **Pixels:** 31,744 (each block thinned 2× to 32 × 32).
> **Reproduce:** `python scripts/vegetation_strata_audit.py`.
> **Outputs:** `data/processed/strata_v2/`.
> **Sample caveat:** blocks were drawn with tree-cover stratification
> (`research/geographical_expansion_plan.md`). Shares below describe the *sample*, not the districts.

## 1. Products compared
| product | years | native resolution | how it is used here |
|---|---|---|---|
| GLAD GLCLUC (Potapov et al.) | 2000, 2005, 2010, 2015, 2020 | 30 m | **primary historical cohort definition** (epoch ≤ onset − 1) |
| ESA CCI Land Cover v2 (Planetary Computer `esa-cci-lc`) | annual 1992–2020 | 300 m | historical cross-check, nearest neighbour to 30 m. Mixed pixels are expected. |
| ESA WorldCover 2021 | 2021 | 10 m | descriptive only. Mode-aggregated to 30 m. Never used for cohorts (D-011). |
| Landsat dry-season NDVI (Feb–Apr median, ≤ 2012) | 1994–2012 | 30 m | observable, pre-2013 "dry-season-green woody" indicator |

**Other products investigated, not ingested:**
- **Roy et al. (2016)**, *Decadal Land Use and Land Cover Classifications across India, 1985, 1995, 2005*, ORNL
  DAAC, doi:10.3334/ORNLDAAC/1336 (metadata verified via DataCite; data not downloaded).
  - It needs a NASA Earthdata login (B-6) and has a coarser legend.
  - Its forest classes (deciduous, scrub, plantation) are the only historical source that names plantations.
  - **Candidate for the next phase**, if the PI provides an Earthdata account.
- **Impact Observatory annual LULC** (`io-lulc-annual-v02`, 2017+). Not historical, so excluded under the
  temporal-cohort rule.
- **Forest Survey of India forest cover maps.** Not openly licensed as GIS layers (B-8).

## 2. Agreement between products
- **GLCLUC 2020 → WorldCover 2021** (row %, all 31 blocks):

  | GLCLUC 2020 | WC tree | WC shrubland | WC cropland | WC grassland | WC bare | WC built |
  |---|---|---|---|---|---|---|
  | tree_tall (≥ 5 m) | **0.58** | 0.41 | 0.01 | 0.00 | 0.00 | 0.00 |
  | tree_short | 0.30 | 0.70 | 0 | 0 | 0 | 0 |
  | shortveg_dense | 0.08 | **0.52** | 0.32 | 0.07 | 0.00 | 0.00 |
  | shortveg_open | 0.00 | 0.18 | 0.36 | 0.19 | 0.26 | 0.01 |
  | cropland | 0.03 | 0.05 | **0.91** | 0.01 | 0.00 | 0.00 |

  - In reverse, 72% of WorldCover tree pixels are GLCLUC tree_tall.
  - Only 3.4% of WorldCover shrubland pixels are GLCLUC shortveg_open; most are shortveg_dense or tree_tall.
- **GLCLUC 2000 → ESA CCI 2000** (row %):
  - tree_tall → CCI tree 0.69, CCI crop or mosaic 0.24;
  - shortveg_dense → CCI crop or mosaic **0.70**, CCI tree 0.23;
  - shortveg_open → CCI crop or mosaic 0.80, CCI grassland 0.18.
- **GLCLUC 2000 → 2020 stability:**
  - tree_tall stays tree_tall in 99% of pixels;
  - tree_short becomes tree_tall in 36%;
  - shortveg_open stays shortveg_open in 84%;
  - shortveg_dense loses 8% to cropland and 3% to built.

**Reading.**
1. "Tall tree" is the only category the products broadly agree on. Even so, 41% of it is "shrubland" in WorldCover.
   That is consistent with open, short-statured canopies at the 5 m height threshold.
2. **"Scrub" has no agreed definition.**
   - GLCLUC's short vegetation splits between WorldCover shrubland, cropland and grassland.
   - The CCI calls most of it cropland or mosaic.
   - Scrub therefore stays an **exploratory** stratum (D-020), as the strategist required.
3. GLCLUC shortveg_dense is mostly "cropland/mosaic" in CCI and 32% cropland in WorldCover. It is labelled
   *uncertain mixed vegetation*, not scrub.

## 3. Observable strata (Phase-2B definitions, from GLCLUC epoch ≤ onset − 1 plus pre-2013 dry-season NDVI)
| stratum | rule | central dry | eastern dry | NE dry | all |
|---|---|---|---|---|---|
| tall_tree | GLCLUC tree_tall, dry-season NDVI < 0.5 | 1,241 | 3,142 | 1,705 | 6,088 |
| dry_season_green_woody | woody (tree_tall, tree_short or shortveg_open) **and** dry-season NDVI ≥ 0.5 | 278 | 511 | 2 | 791 |
| other_tree | GLCLUC tree_short | 19 | 8 | 14 | 41 |
| probable_short_woody | GLCLUC shortveg_open | 431 | 539 | 1,247 | 2,217 |
| uncertain_mixed | GLCLUC shortveg_dense | 5,272 | 8,677 | 3,533 | 17,482 |
| not eligible | cropland, built, water, other | 951 | 1,459 | 2,715 | 5,125 |

- **Dry-season-green share of woody pixels** at thresholds 0.45 / 0.50 / 0.55 is 0.052 / 0.030 / 0.012. The
  category is **threshold-sensitive and small**.
  - It is concentrated in the Eastern and Central Dry zones.
  - It is almost absent in the North-Eastern Dry zone (2 pixels).
- **Dry-season NDVI medians by GLCLUC 2000 class:**
  - tree_tall 0.355 (10th–90th percentile 0.29–0.51);
  - tree_short 0.318; shortveg_dense 0.276; cropland 0.240; shortveg_open 0.199.
  - tree_tall is the only class with a substantial tail above 0.5.
- **Interpretation limit.**
  - Dry-season greenness distinguishes evergreen-leaning or irrigated woody cover from deciduous cover.
  - It **cannot** separate natural evergreen vegetation from irrigated orchards or coconut/areca plantations,
    which are common in Kolar, Chikkaballapura and Tumakuru.
  - The category is therefore named by what is observed ("dry-season-green woody"), and **no natural-vs-planted
    label is given** (D-012).
- **Other tree is too small to analyse** (41 pixels in 31 blocks; 25 P1 pixels in drought windows). It is kept as
  its own stratum in the tables, but is not interpreted.

## 4. Decisions
1. Population estimands are reported for: tall_tree, other_tree (not interpreted), dry_season_green_woody, probable_short_woody
   and uncertain_mixed. Each is labelled with its rule. Scrub-related results are exploratory.
2. WorldCover disagreement is recorded per pixel (`data/intermediate/strata_v2_pixels.parquet`) and is available as
   an "agreement" covariate. It is **not** used to drop pixels: that would use a 2021 product to select a historical
   cohort.
3. The Roy et al. 1985/1995/2005 maps are the only route to an explicit plantation class. Acquiring them needs an
   Earthdata login (decision for the PI, B-6). Until then, the programme does not wait for a natural-vs-planted
   classification (strategist §8).
