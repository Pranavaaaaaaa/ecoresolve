# Regional drought-event independence audit (Phase 2B, Karnataka)

- **Code:** `scripts/regional_feasibility.py --stage rain`.
- **Outputs:** `data/processed/expansion/`, specifically:
  - `regional_episodes_by_product.csv`;
  - `episode_clusters_<product>.csv`;
  - `episode_synchronisation.csv` (cluster counts and effective N by scope);
  - `chirps_imd_agreement.csv`, `local_event_counts.csv`;
  - `spi_reference_origin_audit.json`;
  - `drought_fraction_by_unit.parquet`, `mean_spi6_by_unit.parquet`;
  - `rain_manifest.json`.
- **Status:** EXPLORATORY rainfall screening. No vegetation outcome was used.
  - Locked periods were excluded from every count below: episodes with onset ≥ 2023-06 (E202306, E202310, E202311,
    E202511).

## 1. Rules (unchanged from Phase 2; DECISIONS D-011)
- **Regional episode:** SPI-6 < −1 on ≥ 50% of the region's grid cells, months merged across gaps of ≤ 2, duration
  ≥ 2 months, onset 2000-01 to 2023-05.
- **Products:**
  - CHIRPS v3 0.05° with the 1981–2010 reference (retrospective definition; every 2nd cell);
  - IMD 0.25° with three references: 1901–1950, 1951–2000 and 1981–2010.
- **Units:** the regions in `configs/expansion_regions.json` (district unions within agro-climatic zones; see
  `research/geographical_expansion_plan.md`) and each district individually.
- **Cross-region clustering:** episodes from different regions belong to one **cluster** when their
  [onset, end] intervals overlap within ±2 months (union-find).
  - Clusters, not regional episodes, are the candidate independent temporal replicates.
  - The rule can chain: CHIRPS merges 2002-04…2004-02 into one cluster, and IMD 2001…2003.
- **Bretherton effective N:** computed from the eigenvalues of the regions' SPI-6 correlation matrix,
  N_eff = (Σλ)² / Σλ².
  - It measures how many independent rainfall series the regions represent; it does **not** count events.

## 2. Does expansion add independent drought events?
Clusters 2000-01 to 2023-05, locked periods excluded.

| product | eastern dry only (pilot) | all development (3 regions) | + southern dry | all 8 screened | SPI-6 N_eff (development) | mean pairwise r |
|---|---|---|---|---|---|---|
| CHIRPS 1981–2010 | 5 | **11** | 12 | 14 | **1.35** | 0.78 |
| IMD 1901–1950 | 5 | 6 | 8 | 11 | 1.38 | 0.76 |
| IMD 1951–2000 | 3 | 6 | 7 | 9 | 1.40 | 0.76 |
| IMD 1981–2010 | 3 | 5 | 6 | 9 | 1.41 | 0.75 |

- **Clusters:** expansion to Central Dry and North-Eastern Dry roughly **doubles the number of distinct episode
  clusters** (CHIRPS 5 → 11; IMD 3 → 6).
  - Added: 2000 and 2001 (pre-monsoon and monsoon failure), 2004–05, 2011–12, 2012–13 and 2015–16 (North-Eastern
    Dry only).
  - Large regional droughts (2002–04, 2016–17, 2018–19) occur in every region and add **no** new temporal
    replicates. They add only spatial replicates of the same event.
- **Synchronisation:**
  - Development regions' SPI-6 series correlate at r ≈ 0.75–0.78, so N_eff is only 1.35–1.41.
  - Including all eight screened regions, including the Western Ghats, raises N_eff only to about 2.
  - Karnataka's dry zones share one monsoon. Geographic expansion inside the state buys ecological diversity and
    region-specific minor episodes, not independent climate forcing.
- **Usable recovery windows:** follow-up ≥ 12 months before the next episode or the 2023-05 cutoff.
  - Under CHIRPS: Eastern Dry 5 of 5 episodes, Central Dry 4 of 9, North-Eastern Dry 4 of 8.
  - Most short follow-ups come from back-to-back years: 2000/2001/2002–04 and 2011/2012.
  - **8 distinct clusters** have at least one usable window in a development region, against 5 in the pilot:
    2002–04, 2004–05, 2006–07, 2009–10, 2011–12, 2012–13, 2016–17, 2018–19.
- **Local (cell-level) events** outnumber regional ones. Median per cell, 2000–2023, CHIRPS:
  - Eastern 8, Central 11, North-Eastern 11.
  - Local events are spatially nested within regional clusters and are not independent replicates.

## 3. CHIRPS vs IMD disagreement (a scientific uncertainty, not an error to resolve)
Episodes matched within ±3 months of onset, 2000–2023 (locked included for the description only):

| region | consensus | CHIRPS only | IMD only | SPI-6 r (CHIRPS vs IMD) |
|---|---|---|---|---|
| dev_eastern_dry | 3 | 3 | 0 | 0.82 |
| dev_central_dry | 3 | 7 | 1 | 0.86 |
| dev_ne_dry | 7 | 2 | 1 | 0.81 |
| later_southern_dry | 3 | 5 | 2 | 0.73 |
| holdout_northern_dry | 8 | 2 | 2 | 0.79 |
| holdout_ne_dry_raichur | 8 | 3 | 1 | 0.78 |
| holdout_central_dry_davanagere | 5 | 5 | 0 | 0.81 |
| external_western_ghats | 4 | 8 | 1 | 0.69 |

- CHIRPS defines more episodes than IMD in most regions, especially in Central Dry and the Western Ghats.
- Several CHIRPS-only episodes are short (2–5 months) and sit near the 50% area threshold.
- Agreement is best in the North-Eastern Dry zone, which is the most uniformly semi-arid.
- **Reporting rule (DECISIONS D-017):** every vegetation result is reported for three sets:
  - consensus episodes;
  - CHIRPS-defined episodes (all CHIRPS, which is the analysis frame);
  - CHIRPS-only episodes as a sensitivity subset.
  - IMD-only episodes (2006-08/10 in Central Dry and North-Eastern Dry) have no CHIRPS window in the current
    analysis frame. They are listed as a coverage gap, not analysed separately (too few).

## 4. Reference period and forecast-origin audit
- **Strategist requirement:** the 1951–2000 IMD reference must strictly precede every relevant forecast origin.
- **Finding (`spi_reference_origin_audit.json`):** the **earliest development forecast origin is 2000-10**,
  for Central Dry E200005 (onset 2000-05; origin = end + merge gap + 2).
  - It precedes the end of the 1951–2000 reference (2000-12), so **the audit fails for one episode**.
  - All other development origins are ≥ 2001-12.
- **Resolution (D-017), keeping the method consistent:**
  - The **1951–2000 reference remains the primary forecast-origin-safe reference**.
  - Strict forecast evaluation in later phases admits only origins ≥ 2001-01. This drops E200005, which is also
    unusable for recovery (follow-up 9 months before the next episode).
  - The 1901–1950 reference is now available (`fetch_imd_rainfall.py`, 1901–2024). It is the **sensitivity
    reference** and the fallback for any origin before 2001.
  - Episode counts are similar across references: 16/13/13 regional episodes and 6/6/5 development clusters for
    1901–1950, 1951–2000 and 1981–2010.
  - Long-term drying or wetting trends shift the drought threshold. 1901–1950 gives more Eastern Dry episodes
    (5 vs 3), with 2006 and 2014 appearing.
- **CHIRPS 1981–2010 SPI** remains **retrospective episode definition only**. It is never used as a forecast
  predictor before 2011 (Phase-2 rule, unchanged).

## 5. IMD licensing (actual terms found)
- The IMD Pune gridded-data page asks users to cite Pai et al. (2014). It carries a liability disclaimer.
- The site-wide disclaimer says content "should not be reproduced anywhere without prior permission".
- No explicit open licence and no NDSAP statement was found on the pages checked.
- **Handling:**
  - Raw IMD files are git-ignored and never redistributed. Only derived summaries are committed: episode tables,
    regional SPI series and counts.
  - BLOCKERS B-7 records that permission should be confirmed before publishing any derived gridded product.

## 6. Conclusions for the design
1. Inside Karnataka the binding constraint is **temporal**, not spatial. About 8–11 independent drought clusters
   exist in 2000–2023 (8 with usable follow-up). Leave-one-cluster-out is the strongest temporal validation
   available, and claims of temporal generalisation must remain modest.
2. Expansion to Central Dry and North-Eastern Dry is justified by:
   - +3 usable clusters;
   - new vegetation strata (scrub, mixed short vegetation; see `research/vegetation_strata_audit.md`);
   - a wider rainfall gradient.
   It is not justified by any increase in climate independence (N_eff about 1.4).
3. Simultaneous district droughts are **one** event. The bootstrap unit for temporal inference is the cluster, and
   blocks are nested within clusters.
4. Event-definition uncertainty is large: only 3 of 6 Eastern Dry CHIRPS episodes have IMD support. The consensus,
   CHIRPS and CHIRPS-only split is mandatory.
5. More independent events need **other climates**. This motivates the global design
   (`research/global_benchmark_design.md`), where different monsoon systems and hemispheres give genuinely
   independent forcing.
