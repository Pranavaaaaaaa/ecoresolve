# Geographical expansion plan (Phase 2B)

**Status:** the Karnataka expansion is executed at the size of an exploratory development benchmark. The global
design (`research/global_benchmark_design.md`) is **proposed for approval only**; no global vegetation data were
extracted.
Region roles were fixed **before** any vegetation outcome outside the pilot was inspected
(`configs/expansion_regions.json`; DECISIONS D-017).

## 1. Region roles
| region id | districts | agro-climatic zone (ACZ) | role | what was done |
|---|---|---|---|---|
| dev_eastern_dry | Kolar, Chikkaballapura | Eastern Dry (5) | development; pilot outcomes already inspected | 12 pilot blocks + 2 new mixed blocks |
| dev_central_dry | Tumakuru, Chitradurga | Central Dry (4); Tumakuru taluks also in zones 5 and 6 | **development**, reassigned from final test by the strategist | 8 blocks |
| dev_ne_dry | Ballari, Koppal, Kalaburagi, Yadgir | North-Eastern Dry (3) | development (new) | 9 blocks; Yadgir received none (see §3) |
| later_southern_dry | Mysuru, Chamarajanagar | Southern Dry (6) | subsequent expansion | rainfall + land cover + Landsat metadata screening only |
| holdout_northern_dry | Vijayapura, Bagalkot, Gadag | Northern Dry (2) | **LOCKED final test** (transfer to another zone) | rainfall and land-cover screening only; no Landsat outcomes |
| holdout_ne_dry_raichur | Raichur | North-Eastern Dry (3) | **LOCKED final test** (spatial transfer within a zone) | as above |
| holdout_central_dry_davanagere | Davanagere | Central Dry (4) | **LOCKED final test** (spatial transfer within a zone) | as above |
| external_western_ghats | Kodagu, Chikkamagaluru, Shivamogga, Uttara Kannada | Hill / transition | **LOCKED external ecological transfer** | rainfall screening only |

- **Temporal lock:** every Landsat outcome from 2023-06 onward is locked in **all** regions. New extractions end on
  2023-05-31. The pilot cache, which runs to 2023-10, is kept unchanged, and E202311 stays reserved.
- **Spatial buffer:** development blocks must be ≥ 10 km from held-out region boundaries when they are used for
  evaluation. A held-out region is never described as validation once it has been inspected.
- **Language rule:** Central Dry and North-Eastern Dry are *development* regions. Results from them are exploratory
  and will never be reported as independent validation.
- **ACZ boundaries:** the official zones are taluk-based. Neither the UAS Bangalore nor the Sujala pages provide a
  GIS layer; Sujala timed out twice, and UAS Dharwad and UAS Raichur list no taluks.
  - District-level zones follow Table 1 of Vidya & Jeganathan 2024 (MAUSAM 75(2), doi:10.54302/mausam.v75i2.6323).
  - Tumakuru is split across three zones in the UASB taluk list.
  - Taluk polygons (geoBoundaries IND ADM3, ODbL) are downloaded. They would allow a taluk-level zone map once an
    authoritative taluk–zone table for all zones is obtained. This is new blocker B-13.

## 2. Feasibility audit, before extraction
Full numbers: `reports/expanded_region_feasibility.md`.

| criterion | finding | consequence |
|---|---|---|
| independent regional events | development clusters rise from 5 to 11 (CHIRPS) / 3 to 6 (IMD); 8 clusters with ≥ 12 months of usable follow-up | expansion is worth it, mainly for 2004–05, 2011–12 and 2012–13 |
| synchronisation | SPI-6 r ≈ 0.78 between development regions; Bretherton N_eff = 1.35 | temporal replicates remain clusters, not districts |
| CHIRPS vs IMD | consensus in only 3 of 6 to 7 of 10 episodes per region | report consensus, CHIRPS-defined and CHIRPS-only results separately |
| historical tree cover (GLCLUC 2000) | Central Dry 5–11% tall tree; North-Eastern Dry 0.1–1.6% (Kalaburagi 0.9%, Koppal 0.1%, Yadgir 0.2%) | North-Eastern Dry adds scrub and mixed short vegetation, not woodland: only 72 eligible tree blocks |
| observation density and missingness | 2.2–3.3 expected clear observations per month in Jan–May, 0.4–1.0 in July; 2000–12 has one-third to one-half of the 2013–23 density (feasibility report §3) | monsoon recovery months are interval-censored in every region; North-Eastern Dry is not better observed than the pilot |
| compute | pilot rate ≈ 9 min and 12 MB per 64 × 64 block (STAC reads) | 19 blocks ≈ 3 h; a full district census is unnecessary and was not attempted |

## 3. Sampling design (pre-specified; seed 20261218)
- **Frame:** every 1.92 × 1.92 km block (64 × 64 pixels at 30 m) on the fixed UTM 43N grid whose centre lies in a
  development district. North-Eastern Dry has 7,412 frame blocks, Central Dry 4,675 and Eastern Dry 2,000.
- **Screening attributes:** GLCLUC **2000** fractions (tall tree, open short vegetation, dense short vegetation,
  cropland) on a systematic 240 m lattice of 8 × 8 points per block.
  - The 2000 epoch is used so that eligibility does not depend on later conversion (no survivorship selection).
- **Design strata and eligibility rules:**
  - *tree* if tall-tree fraction ≥ 0.25;
  - *scrub* if open short vegetation ≥ 0.10;
  - *mixed* if dense short vegetation ≥ 0.5 and tree < 0.05.
- **Allocation:** fixed in advance, deliberately small.

  | region | tree | scrub | mixed |
  |---|---|---|---|
  | Central Dry | 4 | 2 | 2 |
  | North-Eastern Dry | 3 | 4 | 2 |
  | Eastern Dry | — | — | 2 |

  - Eastern Dry gets only *mixed* blocks, because the pilot's 12 blocks already cover tree and scrub.
- **Draw:**
  - simple random draw within each stratum, without replacement;
  - minimum separation of 8 km between blocks, pilot blocks included;
  - approximate inclusion probability = allocated / eligible. It is approximate because the separation constraint
    is applied sequentially.
- **Result:** 19 blocks, X00–X18 (`data/processed/benchmark_v2/expansion_blocks.csv`,
  `expansion_sampling_summary.csv`).
  - The North-Eastern Dry tree stratum had only **72** eligible blocks, so inclusion probability is 0.042, against
    0.001–0.009 elsewhere. All three drawn blocks lie in Kalaburagi or Ballari.
  - Yadgir received no blocks: none of its frame blocks was drawn, and its tree cover is under 0.5%.
- **Weights:** estimates that pool regions use inverse inclusion-probability weights by design stratum. Unweighted
  results are labelled as such. In this phase they are descriptive, not population totals.

## 4. Why not more blocks
- The goal is to cover temporal events and ecological diversity, not to maximise pixel counts.
  - Each block yields about 1,000 pixels after 2 × 2 thinning.
  - Pixels within a block are strongly dependent, so the inferential units are blocks × clusters.
- Adding blocks inside a cluster that is already covered shrinks spatial CIs but cannot add temporal replicates.
  N_eff ≈ 1.35 sets that limit.
- Doubling the blocks would be the next step only if the block-level bootstrap CIs for the population estimands
  remain uninformatively wide (`reports/revised_h1a_results.md` §7).

## 5. Global scope
Karnataka remains the development and debugging region. The global framework design is in
`research/global_benchmark_design.md`; it is awaiting approval and no data has been extracted.
