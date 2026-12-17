# Research readiness assessment — gate after Phase 0/1 (2026-12-17)

| Gate | Criterion | Evidence | Verdict |
|---|---|---|---|
| G0.1 References | Supplied references exist and are correctly cited | 23/23 DOIs verified; 7 truncated titles corrected; R24 web page not reviewed | **PASS** |
| G0.2 Novelty | At least one defensible contribution survives the audit | Phenomenon (greenness–moisture divergence) already reported; fusion crowded; censoring-aware forecasting + spatially calibrated selective forecasting + Karnataka benchmark not found (abstract level) | **CONDITIONAL PASS** — narrowed framing (D-006); depends on full-text checks (B-3) |
| G0.3 Terminology | Claims match what will be demonstrated | "Digital twin" withheld; "spectral recovery" wording enforced (CLAUDE.md) | **PASS (by policy)** |
| G1.1 Data access | Core data obtainable without cost | CHIRPS v3, Landsat C2 L2, S2, S1, MODIS, WorldCover, DEM accessible anonymously; GEE and HLS 2013–2019 blocked (B-1, B-6) | **PASS** (via Planetary Computer) |
| G1.2 Event count | ≥ ~6 regionally independent drought episodes with follow-up | 2013–2025: ~4–5 synchronous episodes (~3 usable); 2000–2025: ~9 | **FAIL for 2013–2025 scope; PASS if extended to 2000–2025** |
| G1.3 Observation density | Enough clear observations to time recovery at monthly resolution | Dry season fully covered; Jul–Aug largely missing (scene level); pixel-level pilot: see feasibility_report §4 | **PASS with interval censoring** — pilot: 72–86 % of months usable 2013–2025, 46–61 % in 2000–2012; Jun–Sep mostly missing |
| G1.5 Baseline stationarity | Reference climatology not biased by sensor change/trend | Pilot shows a level shift between the Landsat 7 and 8 eras (sensor and/or trend) | **OPEN** — harmonisation + trend-aware reference required (R-MET-5) |
| G1.4 Vegetation population | Sufficient tree-covered land | 181–2,220 km² tree cover per district, but plantations/orchards mixed in; shrub-scrub important | **CONDITIONAL** — needs natural-vs-plantation stratification and a PI scope decision (B-5a) |
| G2 Protocol | Provisional protocol written and leakage controls coded/tested | `manuscripts/experimental_protocol.md` v0.1; 30 unit tests incl. leakage tests | **PASS (provisional, not frozen)** |

## Recommendation
**Do not start Phase 2 at full scale on the 2013–2025 HLS design.** Proceed with a revised design, pending
PI confirmation (B-5c):

1. **Primary benchmark: Landsat Collection 2 L2 (TM/ETM+/OLI), 30 m, 2000–2025**, giving ~9 regional
   drought episodes, with cross-sensor harmonisation from a verified published method. Temporal test:
   the 2023–24 episode, plus leave-one-episode-out cross-validation across all episodes.
2. **Densification 2016/2020–2025:** Sentinel-2 L2A and HLS (from 2020) for observation density, and
   Sentinel-1 for the fusion ablation (H2) only where S1 exists (≥ 2015).
3. **Coarse-scale replication:** MODIS MOD09A1 500 m NDVI/NDMI 2000–2025 as an independent check that
   the discordance findings are not artefacts of sparse Landsat sampling.
4. **Geography:** keep the four pilot districts. Add the Western Ghats as the external shift test.
   Consider more semi-arid Deccan districts if the event × block count stays small after sampling.

Next executable milestone (no PI input needed): implement the Phase-2 sampling + monthly composite
extraction for a small Kolar–Chikkaballapura subset with Landsat C2 L2, then compute the H1a descriptive
discordance statistics on real data, labelled as pilot.

## Phase-2 gate update (2026-12-17)
| criterion | status |
|---|---|
| Independent drought episodes (2000–2025, pilot region) | 6 (CHIRPS), of which 3 are confirmed by IMD; 5 used in the pilot, 1 reserved. **Marginal**: supports episode-wise description, not broad temporal generalisation |
| Leakage-safe predictors available | yes (IMD 1951–2000 reference; tested) |
| Cross-sensor consistency | NDVI yes; NDMI residual −0.011 to −0.017 (documented, sensitivity-bracketed) |
| Historical eligibility without survivorship | yes (GLCLUC epochs); natural vs planted **not identifiable** |
| Usable paired trajectories | 9,505 woody pixel-episodes in 12 blocks × 5 episodes |
| H1a descriptive signal | heterogeneous, two-directional, modestly above noise; **direction not robust** |
| **Readiness for forecasting** | **Not yet.** Needs (1) a noise-aware recovery target, (2) the sensor-era NDMI check, (3) the strategist's decision on scale-up |
