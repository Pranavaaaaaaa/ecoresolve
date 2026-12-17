# Feasibility report — data and event availability (Phase 1, pilot)

Date: 2026-12-17. All numbers below are produced by the scripts named and can be regenerated;
manifests with source URLs, access dates, parameters and output hashes are in `reports/feasibility/`.

## 1. Data access (verified by actual requests, not by documentation)
| Dataset | Route used | Verified coverage over pilot bbox | Native resolution | Status |
|---|---|---|---|---|
| CHIRPS v3.0 monthly | CHC HTTP COGs (anonymous) | 1981-01 → 2026-11 (v2.0 path returned 404) | 0.05° (~5.5 km) | ✅ used |
| Landsat C2 L2 (L5/L7/L8/L9) | Planetary Computer STAC (anonymous) | L8/9 2013-04 → 2025-12 (2,913 scenes); L5/L7 present in 2000s (e.g. 31 + 17 scenes in 2005 at one point) | 30 m | ✅ |
| HLS v2 L30 / S30 | Planetary Computer | L30 sporadic 2017-08 → 2018, complete from 2020; S30 from 2020-01 | 30 m | ⚠️ 2013–2019 needs NASA Earthdata (B-6) |
| Sentinel-2 L2A | Planetary Computer | 2015-10 → 2025-12 (11,809 scene-tiles) | 10–20 m | ✅ |
| Sentinel-1 GRD / RTC | Planetary Computer | 2015-02 → 2025-12 (2,253 / 2,150) | 10 m (RTC) | ✅ |
| MODIS MOD09A1 v061 | Planetary Computer | ≥ 2012-12 in the 2013–2025 query; archive from 2000 | 500 m, 8-day | ✅ (fallback for long record) |
| ESA WorldCover 2021 v200 | Planetary Computer | 2021 map | 10 m | ✅ used |
| geoBoundaries IND ADM2 | geoboundaries.org (ODbL) | 2021 districts | vector | ✅ used |
| SoilGrids v2 | ISRIC REST API | HTTP 200 on a test query | 250 m | ✅ reachable, not yet used |
| Farmland Trees of India (Zenodo 11393984) | Zenodo API | record metadata HTTP 200 | — | reachable, licence/content not yet reviewed |
| Dynamic World, Cloud Score+ | GEE only | not tested | 10 m | ⛔ B-1 (GEE authorisation) |
| Hansen GFC | public GCS HTTP tiles | not tested yet | 30 m | planned |
| ERA5-Land monthly | GEE / CDS; Planetary Computer `era5-pds` (ERA5, not Land) | not tested | ~9 km | planned |
| Bhuvan GROW | portal | not tested (interactive portal) | — | manual review needed |

## 2. Meteorological drought events (CHIRPS v3.0, SPI, reference 1981–2010)
Script: `scripts/feasibility_chirps_drought.py`. Event definition: onset SPI < −1; end after 2 months
SPI ≥ 0; min duration 2 months. Figure: `figures/feasibility_spi_districts.png`.

**District-mean SPI-6 events with onset 2013–2025:** Kolar 5, Chikkaballapura 5, Tumakuru 4,
Chitradurga 4; Western Ghats districts 4–6 (3 right-censored in late 2025).

**Regional synchrony (cell-level SPI-6 events clustered by onset ±2 months):** the events are
not independent across districts. Episodes affecting ≥ 25 % of CHIRPS cells:
* pilot_east (275 cells): 2014-03, 2016-09, 2018-09, 2020-03, 2023-07/2023-10/2024-01 (one 2023–24 sequence)
* pilot_central (638 cells): 2013-10/2014-01, 2015-10, 2016-08, 2018-09, 2023-04/2023-07
* Western Ghats (996 cells): 2014, 2015-06 (long 2015–17 deficit), 2018, 2023, 2025 (censored)

**Effective number of independent regional drought episodes 2013–2025: about 4–5**
(2014, 2016–17 [2015–17 in the Ghats], 2018–19, 2023–24, and a weak 2020 episode in the east), shared
by all regions. These match well-known Karnataka drought years, which supports the face
validity of the SPI pipeline (to be checked against official drought declarations).

**Extending to 2000–2012 (same CHIRPS data):** 43 additional district events; regionally shared
episodes in 2000–02 (the severe 2001–03 drought), 2006, 2009, 2011–12. Total ≈ 9 regional episodes
for 2000–2025.

### Consequence for the design
* With the HLS/Landsat-8 era alone (2013–2025), a pre-drought reference needs ≥ 3 years of data per
  calendar month, so the 2014 episode has no usable reference. That leaves **~3 major episodes
  (2016–17, 2018–19, 2023–24)**, and a temporal test set (t₀ ≥ 2021) would contain **one episode**.
  Event-level temporal generalisation cannot be established from one test episode.
* This triggers the pre-registered pivot criterion in `research_gap.md` (< ~6 independent episodes).

## 3. Optical observation availability
Scene-level (cloud ≤ 20 %), share of months 2016–2025 with ≥ 1 such scene over the pilot bbox:
Jan–May and Oct–Dec: 1.0 for Landsat, HLS and S2; **Jul: 0.17 (HLS L30/S30), 0.30 (S2), 0.50 (Landsat);
Aug: 0.14–0.33 (HLS), 0.80 (S2), 0.70 (Landsat)**; Jun 0.80–0.90; Sep 0.50–0.80. Monsoon months will
mostly be missing or interval-censored at the pixel level (quantified in §4).

## 4. Pixel-level Landsat pilot (4 tree-dense sites)
Script: `scripts/feasibility_landsat_pilot.py`; figure: `figures/feasibility_landsat_pilot.png`.
One 1.5 km × 1.5 km window per pilot district, chosen as the block with the highest WorldCover-2021 tree
fraction (0.79–0.96). Landsat C2 L2 scenes with scene cloud ≤ 90 %, 2000–2025: 2,736 scenes read, 1 read error.
"Usable" = ≥ 50 % of the window clear per QA_PIXEL.

| Site | Share of months with ≥ 1 usable obs, 2000–2012 | 2013–2025 | Jul / Aug share (all years) | Longest gap (months) |
|---|---|---|---|---|
| KOLA1 (Kolar) | 0.61 | 0.86 | 0.42 / 0.58 | 6 |
| CHIK1 (Chikkaballapura) | 0.55 | 0.72 | 0.12 / 0.15 | 7 |
| TUMK1 (Tumakuru) | 0.53 | 0.74 | 0.23 / 0.23 | 7 |
| CHIT1 (Chitradurga) | 0.46 | 0.74 | 0.08 / 0.08 | 8 |

Observations (pilot-level; n = 4 sites, not representative):
1. **Monthly resolution is achievable outside the monsoon**: 73–92 % of Dec–May months have a usable
   observation. Jun–Sep is mostly missing, so recovery times that cross the monsoon will be
   interval-censored over 3–5 months. Landsat-only density in 2000–2012 (46–61 % of months) is lower
   than after 2013 (72–86 %); Sentinel-2 would densify after 2016.
2. **Landsat 5 is nearly absent at CHIT1** (2 usable TM scenes in 2000–2012); there the 2000s rely on
   Landsat 7 SLC-off data. Archive gaps over India in the TM era vary by path/row and must be mapped.
3. **Two vegetation behaviours.** KOLA1 and CHIK1 show strong seasonal cycles (dry-season NDMI ≈ −0.2,
   consistent with deciduous/scrub vegetation). CHIT1 and TUMK1 are smooth, with high NDMI all year
   (≈ 0.3), which is *consistent with* evergreen plantations or orchards (possibly irrigated). This was not
   verified on the ground or with high-resolution imagery. It supports risk R-DATA-4: "tree cover"
   must be stratified (e.g. by seasonal amplitude and dry-season NDMI) before drought-response analysis.
4. **Apparent level shift between the Landsat 7 (≤ 2012) and Landsat 8/9 eras** at several sites (e.g.
   KOLA1 NDVI and NDMI higher after ~2016). This could be a cross-sensor bias (no harmonisation was
   applied), a real greening trend, or both. A frozen early-period reference would then label all
   later months as "recovered". **Sensor harmonisation and a non-stationary (trend-aware or rolling)
   reference are prerequisites** of the benchmark (new risk R-MET-5).

## 5. Tree cover in the pilot districts (WorldCover 2021, ~80 m decimated count)
| District | Tree | Shrub | Crop | Tree area (km², approx.) |
|---|---|---|---|---|
| Chikkaballapura | 4.3 % | 19.1 % | 70.4 % | ~181 |
| Kolar | 6.2 % | 21.3 % | 65.8 % | ~256 |
| Chitradurga | 10.1 % | 25.9 % | 57.4 % | ~861 |
| Tumakuru | 20.8 % | 22.3 % | 49.7 % | ~2,220 |
Tree pixels are plentiful in absolute terms (≥ 2 × 10⁵ 30 m pixels even in Chikkaballapura). However:
(i) the pilot landscape is crop- and shrub-dominated; (ii) WorldCover "tree" includes eucalyptus
and orchards (coconut/arecanut — extensive in Tumakuru), some irrigated, which will damp or remove the
drought response; (iii) the shrub class (≈20–26 %) contains much of the dry-deciduous scrub forest of
the region, which may be ecologically more relevant than "tree" for drought recovery (PI decision B-5a).

## 5b. Feasibility verdict
See `research_readiness.md`.
