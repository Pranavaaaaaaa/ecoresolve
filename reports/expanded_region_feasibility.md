# Expanded-region feasibility (Phase 2B, Karnataka): EXPLORATORY SCREENING

- **Scope:** rainfall, land cover and Landsat metadata only, in 8 regions and 22 districts.
- **No vegetation outcome was computed** for the later-expansion, held-out or external regions. Landsat metadata
  (scene footprints and cloud cover) is not an outcome.
- **Reproduce:**

  ```
  python scripts/fetch_imd_rainfall.py --start 1901 --end 2024 --bbox 73.9 11.4 78.8 18.6 --out data/raw/imd/imd_rf25_monthly_karnataka.npz
  python scripts/regional_feasibility.py --stage rain        # about 20 min
  python scripts/regional_feasibility.py --stage landcover   # about 10 min
  python scripts/regional_feasibility.py --stage landsat     # about 40 min (STAC metadata, cached per district)
  ```

- **Outputs:** `data/processed/expansion/` (manifests included).

## 1. Drought events
Details in `research/regional_event_independence_audit.md`. CHIRPS v3, 1981–2010 reference, 2000-01 to 2023-05,
locked periods excluded.

| region | regional episodes | of which ≥ 12-month follow-up | consensus with IMD | local events per cell (median) |
|---|---|---|---|---|
| dev_eastern_dry (pilot) | 5 | 5 | 3 | 8 |
| dev_central_dry | 9 | 4 | 3 | 11 |
| dev_ne_dry | 8 | 4 | 7 | 11 |
| later_southern_dry | 6 | — (screening only) | 3 | 10 |
| holdout_northern_dry | 9 | locked | 8 | 11 |
| holdout_ne_dry_raichur | 10 | locked | 8 | 11 |
| holdout_central_dry_davanagere | 9 | locked | 5 | 11 |
| external_western_ghats | 11 | locked | 4 | 11 |

- Expansion to all development regions raises the number of distinct episode **clusters** from 5 to 11 (CHIRPS) and
  from 3 to 6 (IMD 1951–2000). Clusters with usable follow-up rise from 5 to 8.
- SPI-6 correlation between development regions is about 0.78, giving **N_eff = 1.35**.
- **Does expansion improve independent event coverage?**
  - It does modestly: +3 usable clusters (2004–05, 2011–12, 2012–13).
  - It does not by an order of magnitude. The large droughts (2002–04, 2016–17, 2018–19) are shared statewide.

## 2. Historical tree cover and woody strata (GLCLUC, 240 m systematic sample, fraction of district area)
| district | tall tree 2000 → 2020 | open short vegetation 2000 → 2020 | dense short vegetation 2000 → 2020 | cropland 2000 → 2020 |
|---|---|---|---|---|
| Kolar | 5.3% → 6.1% | 0.8% → 0.5% | 61.6% → 47.0% | 25.7% → 34.2% |
| Chikkaballapura | 3.6% → 4.1% | 1.3% → 1.0% | 56.3% → 47.4% | 34.2% → 38.9% |
| Tumakuru | 11.2% → 13.2% | 1.1% → 1.1% | 60.3% → 53.0% | 21.6% → 23.8% |
| Chitradurga | 5.3% → 6.7% | 3.4% → 3.2% | 56.7% → 49.1% | 30.1% → 35.5% |
| Ballari | 1.6% → 1.7% | 4.0% → 3.9% | 47.4% → 35.6% | 42.0% → 52.1% |
| Koppal | 0.1% → 0.2% | 7.4% → 6.0% | 43.2% → 29.9% | 43.0% → 55.7% |
| Kalaburagi | 0.9% → 0.9% | 2.4% → 1.7% | 17.8% → 15.5% | 75.4% → 76.5% |
| Yadgir | 0.2% → 0.3% | 4.8% → 1.5% | 37.2% → 22.8% | 52.9% → 69.0% |
| Mysuru (later) | 23.1% → 23.9% | 0.0% → 0.0% | 33.7% → 17.5% | 34.8% → 46.5% |
| Chamarajanagar (later) | 48.0% → 48.2% | 0.0% → 0.0% | 29.6% → 21.0% | 19.2% → 25.7% |

The full table, all epochs and districts, is in `data/processed/expansion/glcluc_strata_by_district_karnataka.csv`.
Cropland expands in every district.

**Consequences:**
- North-Eastern Dry contributes **scrub and mixed short vegetation**, not woodland. Only 72 blocks (1.92 km) in its
  7,412-block frame have ≥ 25% tall tree cover.
- Central Dry (Tumakuru) is the richest development source of tree cover.
- The best-wooded dry landscapes (Mysuru, Chamarajanagar; Southern Dry) are the strongest candidates for the next
  expansion step.

## 3. Satellite observation density and seasonal missingness
Landsat C2 L2 STAC metadata at 12 random points per district, seed 20261218.
- **Expected clear observations** = Σ (1 − scene cloud cover) × 0.78 for ETM+ after SLC failure.
- This is a scene-level cloud proxy. Pixel-level clear fractions in the pilot were 10–20% lower in the monsoon.

**Expected clear observations per point per year:**

| district | 2000–2012 | 2013–2023 |
|---|---|---|
| Kolar | 17.0 | 34.0 |
| Chikkaballapura | 14.1 | 32.0 |
| Tumakuru | 12.1 | 26.1 |
| Chitradurga | 8.4 | 27.8 |
| Ballari | 8.6 | 27.2 |
| Kalaburagi | 10.5 | 26.0 |
| Koppal | 9.5 | 26.4 |
| Yadgir | 12.6 | 43.4 |
| Davanagere (locked) | 6.6 | 24.0 |
| Raichur (locked) | 10.3 | 26.4 |
| Vijayapura / Bagalkot / Gadag (locked) | 13.6 / 11.3 / 11.1 | 39.7 / 27.4 / 39.7 |
| Mysuru / Chamarajanagar (later) | 8.5 / 8.4 | 33.1 / 22.0 |

**Expected clear observations per point per calendar month** (mean over 2000–2023):

| region | Jan | Mar | May | Jun | Jul | Aug | Sep | Oct | Dec |
|---|---|---|---|---|---|---|---|---|---|
| dev_eastern_dry | 3.0 | 3.1 | 2.6 | 1.4 | **1.0** | 1.1 | 1.4 | 2.1 | 2.5 |
| dev_central_dry | 2.8 | 2.8 | 2.2 | 0.9 | **0.5** | 0.6 | 1.1 | 1.8 | 2.2 |
| dev_ne_dry | 2.8 | 2.8 | 2.3 | 1.1 | **0.4** | 0.6 | 1.1 | 2.0 | 2.3 |
| later_southern_dry | 2.5 | 2.3 | 1.8 | 0.9 | 0.7 | 0.8 | 1.2 | 1.5 | 1.8 |

**Seasonal missingness:**
- In Central Dry and North-Eastern Dry, **July–August has fewer than one expected clear observation per month**.
  June and September are about 1.
- Eastern Dry is slightly better: it gets northeast-monsoon rain later, and the southwest-monsoon cloud is less
  persistent.
- Recovery months that fall in the monsoon are therefore often interval-censored over 2–3 months in every region.
  This is the main source of the wide posterior intervals in the synthetic study.
- The pre-2013 era (TM + SLC-off ETM+) has **one-third to one-half** of the post-2013 density, so recovery timing
  in the 2002–2012 episodes is less precise.
- Correction to an earlier expectation: North-Eastern Dry is **not** better observed than the pilot region, despite
  being drier. Its July density is the lowest of the development regions.

## 4. Sensor coverage
- TM: 1994–2011 in practice (Landsat 5 ends 2011-11; few Indian acquisitions late in the record).
- ETM+: 1999–2023, SLC-off from 2003-05-31; orbit drift after about 2017 changes overpass time and sun elevation.
- OLI: 2013–. OLI-2: 2021–.
- Every development region has the same sensor sequence, so the NDMI cross-sensor issue
  (`research/ndmi_harmonization_validation.md`) affects all regions equally:
  - the 2016–17 and 2018–19 episodes have ETM+/OLI-mixed baselines;
  - the 2002–04 to 2011–12 episodes are TM/ETM+-only.

## 5. Expected recovery observability (pilot-based, before expansion outcomes)
- In the pilot, 60–96% of eligible pixels were jointly impacted in the large episodes, but 1–15% in the minor ones.
- Recovery was observed within the follow-up for > 95% of impacted pixels under the state-space models.
- Recovery windows are cut short by back-to-back episodes (Central Dry 2000/2001/2002; 2011/2012), which removes
  5 of 17 development windows from the primary analysis set (follow-up < 12 months).

## 6. Computational requirements (measured)
| task | measured |
|---|---|
| Landsat extraction | 160–490 s of reads per 64 × 64 block (16 threads; 540–630 scenes, 1994–2023-05) plus a 1–5 min STAC search. Transient `IncompleteRead` errors needed retries |
| cache size | 7.5–9 MB per block (float16, 4 index layers); 19 expansion blocks about 160 MB |
| state-space analysis | about 15 CPU-min per block with 50 posterior draws over all 7 variants; about 25–45 min wall time per block with 100 draws when 10 run in parallel |
| rainfall stage | CHIRPS Karnataka stack (cached) + IMD 1901–2024 (0.25°; about 1 h download) |
| cost | 0 (anonymous public endpoints) |

## 7. Recommendation for expansion beyond this phase
1. Next Karnataka step: **Southern Dry (Mysuru, Chamarajanagar)**, for woodland diversity. Its rainfall regime is
   partly northeast-monsoon, which may give partly independent forcing (SPI-6 r = 0.73 with CHIRPS vs IMD).
2. Do **not** add more blocks in North-Eastern Dry beyond the current scrub and mixed sample. Its tree stratum is
   nearly empty.
3. Event independence cannot be increased much inside Karnataka. Further temporal replication requires the global
   design (`research/global_benchmark_design.md`).
