# Task hierarchy

Legend: [x] done (artefact exists) · [~] partial · [ ] open · (B-n) blocked, see BLOCKERS.md

## Phase 0 — literature & novelty
- [x] Verify 24 supplied references (Crossref/OpenAlex) → `research/reference_verification.csv`
- [x] Systematic OpenAlex search, 38 queries + forward tracing → `literature/search_results/corpus.jsonl`
- [x] Novelty matrix (33 works, abstract/metadata level) → `research/novelty_matrix.csv`
- [x] Literature review, research gap, competitor analysis, hypotheses, risk register
- [~] Backward citation tracing (references cached, not yet screened)
- [ ] (B-3) Full-text reading of Kahveci 2026, Krishnan 2026, Dou 2024, Qiu 2025, Zheng 2026, Yao 2023, Benson 2024
- [ ] (B-4) Repeat search on Scopus / WoS / IEEE Xplore
- [ ] Review NITI Aayog GROW report content (R24)

## Phase 1 — data feasibility
- [x] District AOIs (geoBoundaries) → `configs/study_regions.json`
- [x] CHIRPS v3 SPI drought-event counts 2013–2025 and 2000–2012 → `reports/feasibility/`
- [x] Planetary Computer scene inventory (Landsat, HLS, S2, S1, MODIS) for the pilot bbox
- [x] WorldCover 2021 tree/shrub fractions per pilot district
- [x] Pixel-level Landsat clear-sky pilot (4 sites, 2,736 scenes) → `reports/feasibility/landsat_pilot_summary.json`
- [ ] **PI decision (B-5c): temporal scope pivot** (Landsat 2000–2025 30 m vs MODIS 500 m vs HLS-only)
- [ ] Natural vs plantation/orchard tree discrimination (irrigated coconut/arecanut confounder)
- [ ] **Trend-aware / sensor-aware anomaly reference** (pilot shows L7→L8 level shift; R-MET-5)
- [ ] Verified cross-sensor harmonisation coefficients (TM/ETM+ → OLI; S2 → OLI); source paper to be read
- [ ] SPEI from TerraClimate PET (sensitivity), soil moisture (ERA5-Land) metadata
- [ ] Confounder layers: Hansen GFC loss year (HTTP tiles), MODIS MCD64A1 burned area
- [ ] (B-6) NASA Earthdata login for HLS 2013–2019 (optional if Landsat route adopted)

## Phase 2 — benchmark (next executable milestone)
- [ ] Sampling design: stratified 30 m sample within tree mask, ≥300 m spacing, per district
- [ ] Monthly composites (median of clear obs, n_valid) for NDVI/EVI/NDMI/NBR per sample
- [ ] Frozen-reference anomalies; event inheritance from CHIRPS cells; recovery outcomes; data card
- [ ] H1a descriptive analysis: censoring-aware discordance distribution (KM/Turnbull)

## Phase 3+ (not started; order per docs/master_prompt.md §23)
- [ ] Baselines (seasonal, persistence, KM, Cox, RSF, discrete-time hazard GBM)
- [ ] Fusion ablation (S1), calibration/conformal/abstention, decision analysis, agroforestry layer,
      iterative forecasting system, dashboard, manuscript
