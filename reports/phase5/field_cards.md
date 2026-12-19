# Phase 5 field cards: k = 5 minimax shortlist (planning prototype; NOT field-validated)

Frozen shortlist SHA-256 `86ad8e90e8a8a36be3e5de3ef8cfce86d4d275a2d6e378a436c5666d5c139fee`. Development blocks only.

**Mapped crop-tree proximity** is cropland within 60 m or 120 m of a mapped tree in the same map. It is a reason to look, not agroforestry, suitability, damage, benefit or a planting recommendation.

- No site has been visited and no person contacted. Field verification status: **unknown**.
- Maps show 1.92 km sampling blocks, never parcels or farms.

## B03 (Kolar, dev_eastern_dry)

![B03 planning map](maps/B03_map.png)

**Footprint.**
- UTM 43N origin x0 = 862080 m, y1 = 1472640 m (64 × 64 × 30 m).
- lon 78.3411–78.3590, lat 13.2815–13.2991.

**Source dates.**
- GLCLUC 2020 map (cropland epoch 2016-2019).
- WorldCover 2020 v100.
- Stress test only: WorldCover 2021 v200.

**Selection reason.**
- Member of the exact minimax-regret set for k = 5 over 4 design scenarios (maximum regret 0.044).
- Rank among 27 eligible blocks: glcluc_60m: 2, glcluc_120m: 3, wc2020_60m: 3, wc2020_120m: 3.

**Mapped crop-tree proximity (ha, scored interior).**
- GLCLUC: 6.21 at 60 m / 15.84 at 120 m.
- WorldCover 2020: 13.23 / 37.08.
- WorldCover 2021 (bounds): 31.77–32.13 / 68.49–69.12.

**Agreement.**
- Pixel-level Jaccard of the two maps' 60 m opportunity: 0.03 (7 of 209 pixels). At 120 m: 0.10.
- Cropland share of support: GLCLUC 0.10, WorldCover 0.47.
- Tree share: GLCLUC (≥ 5 m) 0.352, WorldCover 0.068.

**Disputed cells.**
- GLCLUC crop that WorldCover calls tree / shrub / grass: 7 / 30 / 0 px.
- WorldCover crop that GLCLUC calls tree (≥ 5 m) / short vegetation: 162 / 1016 px.

**Missingness.**
- Common support 0.965 of the interior; 9.9 ha lost to unknown (tie) labels near the focal pixel.
- WorldCover 2021 undetermined pixels: 4 at 60 m, 7 at 120 m.

**Historical monitoring context (not used for selection).**
- Observed NDVI/NDMI joint flags of the tall-tree cohort; threshold method M0; development episodes.
- 5 episode rows; shares reported for 4 (≥ 10 pixels impacted in both indices); the rest show counts only.
- Cohort and period differ by episode (GLCLUC epoch ≤ onset − 1).
- Episodes with reported shares (impacted in both, both recovered, unresolved):
  - E200208 (2002-08 to 2004-02, follow-up to 2006-03): impacted in both 275 of cohort 313; both recovered 0.94; unresolved 0.06
  - E200610 (2006-10 to 2007-03, follow-up to 2009-04): impacted in both 203 of cohort 289; both recovered 1.00; unresolved 0.00
  - E200910 (2009-10 to 2010-03, follow-up to 2012-04): impacted in both 12 of cohort 289; both recovered 0.08; unresolved 0.92
  - E201809 (2018-09 to 2019-03, follow-up to 2021-04): impacted in both 14 of cohort 162; both recovered 1.00; unresolved 0.00

**Caveats.**
- The two maps define trees differently.
- GLCLUC cropland means "cropped in any year 2016-2019".
- Proximity does not show deliberate management, consent, tenure or irrigation.
- WorldCover 2021 shares lineage with v100, and its algorithm changed.

## X05 (Chitradurga, dev_central_dry)

![X05 planning map](maps/X05_map.png)

**Footprint.**
- UTM 43N origin x0 = 670080 m, y1 = 1570560 m (64 × 64 × 30 m).
- lon 76.5760–76.5939, lat 14.1838–14.2013.

**Source dates.**
- GLCLUC 2020 map (cropland epoch 2016-2019).
- WorldCover 2020 v100.
- Stress test only: WorldCover 2021 v200.

**Selection reason.**
- Member of the exact minimax-regret set for k = 5 over 4 design scenarios (maximum regret 0.044).
- Rank among 27 eligible blocks: glcluc_60m: 5, glcluc_120m: 6, wc2020_60m: 4, wc2020_120m: 4.

**Mapped crop-tree proximity (ha, scored interior).**
- GLCLUC: 3.51 at 60 m / 11.16 at 120 m.
- WorldCover 2020: 12.96 / 35.91.
- WorldCover 2021 (bounds): 17.91–19.98 / 43.74–49.95.

**Agreement.**
- Pixel-level Jaccard of the two maps' 60 m opportunity: 0.09 (15 of 168 pixels). At 120 m: 0.23.
- Cropland share of support: GLCLUC 0.18, WorldCover 0.52.
- Tree share: GLCLUC (≥ 5 m) 0.011, WorldCover 0.023.

**Disputed cells.**
- GLCLUC crop that WorldCover calls tree / shrub / grass: 10 / 55 / 1 px.
- WorldCover crop that GLCLUC calls tree (≥ 5 m) / short vegetation: 5 / 954 px.

**Missingness.**
- Common support 0.937 of the interior; 17.82 ha lost to unknown (tie) labels near the focal pixel.
- WorldCover 2021 undetermined pixels: 23 at 60 m, 69 at 120 m.

**Historical monitoring context (not used for selection).**
- Observed NDVI/NDMI joint flags of the tall-tree cohort; threshold method M0; development episodes.
- 9 episode rows; shares reported for 0 (≥ 10 pixels impacted in both indices); the rest show counts only.
- Cohort and period differ by episode (GLCLUC epoch ≤ onset − 1).
- Episodes with reported shares (impacted in both, both recovered, unresolved):
  - none reportable

**Caveats.**
- The two maps define trees differently.
- GLCLUC cropland means "cropped in any year 2016-2019".
- Proximity does not show deliberate management, consent, tenure or irrigation.
- WorldCover 2021 shares lineage with v100, and its algorithm changed.

## X06 (Tumkur, dev_central_dry)

![X06 planning map](maps/X06_map.png)

**Footprint.**
- UTM 43N origin x0 = 731520 m, y1 = 1489920 m (64 × 64 × 30 m).
- lon 77.1385–77.1563, lat 13.4507–13.4682.

**Source dates.**
- GLCLUC 2020 map (cropland epoch 2016-2019).
- WorldCover 2020 v100.
- Stress test only: WorldCover 2021 v200.

**Selection reason.**
- Member of the exact minimax-regret set for k = 5 over 4 design scenarios (maximum regret 0.044).
- Rank among 27 eligible blocks: glcluc_60m: 1, glcluc_120m: 1, wc2020_60m: 2, wc2020_120m: 2.

**Mapped crop-tree proximity (ha, scored interior).**
- GLCLUC: 7.92 at 60 m / 28.89 at 120 m.
- WorldCover 2020: 37.53 / 76.59.
- WorldCover 2021 (bounds): 37.35–39.87 / 74.07–80.46.

**Agreement.**
- Pixel-level Jaccard of the two maps' 60 m opportunity: 0.11 (49 of 456 pixels). At 120 m: 0.25.
- Cropland share of support: GLCLUC 0.19, WorldCover 0.54.
- Tree share: GLCLUC (≥ 5 m) 0.090, WorldCover 0.093.

**Disputed cells.**
- GLCLUC crop that WorldCover calls tree / shrub / grass: 15 / 11 / 1 px.
- WorldCover crop that GLCLUC calls tree (≥ 5 m) / short vegetation: 48 / 1024 px.

**Missingness.**
- Common support 0.969 of the interior; 8.82 ha lost to unknown (tie) labels near the focal pixel.
- WorldCover 2021 undetermined pixels: 28 at 60 m, 71 at 120 m.

**Historical monitoring context (not used for selection).**
- Observed NDVI/NDMI joint flags of the tall-tree cohort; threshold method M0; development episodes.
- 9 episode rows; shares reported for 3 (≥ 10 pixels impacted in both indices); the rest show counts only.
- Cohort and period differ by episode (GLCLUC epoch ≤ onset − 1).
- Episodes with reported shares (impacted in both, both recovered, unresolved):
  - E201110 (2011-10 to 2012-02, follow-up to 2012-07): impacted in both 11 of cohort 81; both recovered 0.00; unresolved 1.00
  - E201609 (2016-09 to 2017-04, follow-up to 2018-08): impacted in both 36 of cohort 87; both recovered 0.97; unresolved 0.03
  - E201811 (2018-11 to 2019-03, follow-up to 2021-04): impacted in both 32 of cohort 87; both recovered 0.97; unresolved 0.03

**Caveats.**
- The two maps define trees differently.
- GLCLUC cropland means "cropped in any year 2016-2019".
- Proximity does not show deliberate management, consent, tenure or irrigation.
- WorldCover 2021 shares lineage with v100, and its algorithm changed.

## X07 (Tumkur, dev_central_dry)

![X07 planning map](maps/X07_map.png)

**Footprint.**
- UTM 43N origin x0 = 687360 m, y1 = 1518720 m (64 × 64 × 30 m).
- lon 76.7326–76.7505, lat 13.7142–13.7316.

**Source dates.**
- GLCLUC 2020 map (cropland epoch 2016-2019).
- WorldCover 2020 v100.
- Stress test only: WorldCover 2021 v200.

**Selection reason.**
- Member of the exact minimax-regret set for k = 5 over 4 design scenarios (maximum regret 0.044).
- Rank among 27 eligible blocks: glcluc_60m: 4, glcluc_120m: 2, wc2020_60m: 1, wc2020_120m: 1.

**Mapped crop-tree proximity (ha, scored interior).**
- GLCLUC: 4.14 at 60 m / 16.02 at 120 m.
- WorldCover 2020: 38.97 / 84.06.
- WorldCover 2021 (bounds): 40.68–42.39 / 80.19–87.21.

**Agreement.**
- Pixel-level Jaccard of the two maps' 60 m opportunity: 0.05 (24 of 455 pixels). At 120 m: 0.13.
- Cropland share of support: GLCLUC 0.37, WorldCover 0.65.
- Tree share: GLCLUC (≥ 5 m) 0.020, WorldCover 0.069.

**Disputed cells.**
- GLCLUC crop that WorldCover calls tree / shrub / grass: 30 / 76 / 7 px.
- WorldCover crop that GLCLUC calls tree (≥ 5 m) / short vegetation: 11 / 916 px.

**Missingness.**
- Common support 0.955 of the interior; 12.69 ha lost to unknown (tie) labels near the focal pixel.
- WorldCover 2021 undetermined pixels: 19 at 60 m, 78 at 120 m.

**Historical monitoring context (not used for selection).**
- Observed NDVI/NDMI joint flags of the tall-tree cohort; threshold method M0; development episodes.
- 9 episode rows; shares reported for 1 (≥ 10 pixels impacted in both indices); the rest show counts only.
- Cohort and period differ by episode (GLCLUC epoch ≤ onset − 1).
- Episodes with reported shares (impacted in both, both recovered, unresolved):
  - E201609 (2016-09 to 2017-04, follow-up to 2018-08): impacted in both 10 of cohort 13; both recovered 0.80; unresolved 0.20

**Caveats.**
- The two maps define trees differently.
- GLCLUC cropland means "cropped in any year 2016-2019".
- Proximity does not show deliberate management, consent, tenure or irrigation.
- WorldCover 2021 shares lineage with v100, and its algorithm changed.

## X17 (Chikkaballapura, dev_eastern_dry)

![X17 planning map](maps/X17_map.png)

**Footprint.**
- UTM 43N origin x0 = 821760 m, y1 = 1482240 m (64 × 64 × 30 m).
- lon 77.9704–77.9884, lat 13.3728–13.3904.

**Source dates.**
- GLCLUC 2020 map (cropland epoch 2016-2019).
- WorldCover 2020 v100.
- Stress test only: WorldCover 2021 v200.

**Selection reason.**
- Member of the exact minimax-regret set for k = 5 over 4 design scenarios (maximum regret 0.044).
- Rank among 27 eligible blocks: glcluc_60m: 3, glcluc_120m: 4, wc2020_60m: 6, wc2020_120m: 8.

**Mapped crop-tree proximity (ha, scored interior).**
- GLCLUC: 4.32 at 60 m / 14.85 at 120 m.
- WorldCover 2020: 6.84 / 18.0.
- WorldCover 2021 (bounds): 25.56–26.01 / 60.21–60.75.

**Agreement.**
- Pixel-level Jaccard of the two maps' 60 m opportunity: 0.09 (10 of 114 pixels). At 120 m: 0.18.
- Cropland share of support: GLCLUC 0.47, WorldCover 0.77.
- Tree share: GLCLUC (≥ 5 m) 0.021, WorldCover 0.008.

**Disputed cells.**
- GLCLUC crop that WorldCover calls tree / shrub / grass: 2 / 13 / 3 px.
- WorldCover crop that GLCLUC calls tree (≥ 5 m) / short vegetation: 27 / 757 px.

**Missingness.**
- Common support 0.955 of the interior; 12.6 ha lost to unknown (tie) labels near the focal pixel.
- WorldCover 2021 undetermined pixels: 5 at 60 m, 6 at 120 m.

**Historical monitoring context (not used for selection).**
- Observed NDVI/NDMI joint flags of the tall-tree cohort; threshold method M0; development episodes.
- 5 episode rows; shares reported for 2 (≥ 10 pixels impacted in both indices); the rest show counts only.
- Cohort and period differ by episode (GLCLUC epoch ≤ onset − 1).
- Episodes with reported shares (impacted in both, both recovered, unresolved):
  - E201610 (2016-10 to 2017-03, follow-up to 2018-06): impacted in both 11 of cohort 18; both recovered 1.00; unresolved 0.00
  - E201809 (2018-09 to 2019-03, follow-up to 2021-04): impacted in both 12 of cohort 18; both recovered 1.00; unresolved 0.00

**Caveats.**
- The two maps define trees differently.
- GLCLUC cropland means "cropped in any year 2016-2019".
- Proximity does not show deliberate management, consent, tenure or irrigation.
- WorldCover 2021 shares lineage with v100, and its algorithm changed.
