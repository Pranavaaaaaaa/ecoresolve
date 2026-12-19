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

## Phase 2 — Tier-A historical benchmark + descriptive H1a (authorised 2026-12-17)
- [x] Initial local git commit after the audit (`9d67b57`); not pushed
- [x] SPI audit: retrospective vs forecast-origin-safe SPI; IMD 1951–2000 reference; tests → `research/spi_reference_audit.md`
- [x] Regional episodes 2000–2025 + sensitivity + IMD agreement + LOREO design → `research/event_independence_report.md`
- [x] GLCLUC 2000–2020 historical strata, transitions, survivorship → `research/historical_land_cover_audit.md`
- [x] Landsat QA/harmonisation module + one-day pair diagnostics → `research/sensor_harmonization_report.md`
- [x] Paired interval-censoring module + tests → `research/recovery_interval_methodology.md`
- [x] Pilot block sample (12 blocks) + per-scene extraction 1994–2023-10 → `research/benchmark_data_card.md`
- [x] Pilot outcomes (11 variants), placebo, synthetic gap experiment, H1a bounds → `reports/h1a_preliminary_analysis.md`
- [x] Updated novelty assessment (4 new refs, Valappil correction, Jensen) → `research/updated_novelty_assessment.md`
- [x] Revised protocol v0.2 → `research/revised_experimental_protocol.md`
- [ ] Read full texts (B-3): Valappil 2026 first
- [x] Noise-aware latent recovery model (M2/M3, Phase 2B); found misspecified under real dynamics, see D-024
- [ ] Hansen annual loss-year to date conversions; MODIS burned area for fire confounding
- [ ] OSM / FSI layers for planted vs natural trees (B-8)
- [ ] Scale the benchmark to all eligible blocks in pilot_east (after strategist review)

## Phase 2B — geographical expansion + measurement-aware modelling (authorised 2026-12-18)
- [x] ACZ region roles, locks and buffers → `configs/expansion_regions.json`, `research/geographical_expansion_plan.md`
- [x] Regional feasibility audit (CHIRPS/IMD episodes, GLCLUC, Landsat density) → `reports/expanded_region_feasibility.md`
- [x] Event independence: clusters, N_eff, CHIRPS vs IMD, origin audit → `research/regional_event_independence_audit.md`
- [x] Revised hypothesis → `research/revised_research_hypothesis.md`; placebo protocol → `research/placebo_protocol.md`
- [x] NDMI harmonisation validation (L7-only vs L8-only, 4 corrections) → `research/ndmi_harmonization_validation.md`
- [x] Expansion sample (19 blocks) + extraction; strata audit → `research/vegetation_strata_audit.md`
- [x] Measurement models M0–M3 + SYNTHETIC validation → `reports/synthetic_recovery_validation.md`, `reports/measurement_model_comparison.md`
- [x] Revised H1a on 31 blocks → `reports/revised_h1a_results.md`
- [x] Literature + novelty update (11 new works) → `research/updated_novelty_assessment.md`
- [x] Global benchmark design + 48-cell screen → `research/global_benchmark_design.md` (awaiting approval, B-14)
- [~] (B-13) Taluk-level ACZ mapping done from Revenue/KSNDMC Table 1 (Phase 2C); official polygons pending. (B-6) Roy et al. 1985–2005 LULC for a plantation class
- [x] Bounded recovery-trajectory experiment (Phase 2C, one frozen pass) → `reports/phase2c_trajectory_scorecard.md`
- [x] Full-resolution rainfall screening of the 17 undetermined global cells (Option A, Phase 2C)

## Phase 2C — reconciliation + bounded experiments (authorised 2026-12-19)
- [x] Frozen protocol + split manifest before modelling (`research/phase2c_protocol.md`, `configs/phase2c_split_manifest.json`; commit 109b103)
- [x] Lock-integrity audit (metadata only) → `reports/phase2c/lock_*.csv`
- [x] §1 reconciliation → `reports/phase2c_reconciliation.md`, `research/phase2c_data_dictionary.md`
- [x] Conditional hindcast (preconditions, forward chain, LOCO) → `reports/phase2c_hindcast_pilot.md`
- [x] Trajectory experiment scorecard + real placebo check → `reports/phase2c_trajectory_scorecard.md`
- [x] Global Option A re-screen + planning audit → `research/global_benchmark_design.md` §4.6
- [x] Taluk / zone crosswalk → `reports/phase2c/block_taluk_zone.csv`
- [x] Methods-paper claim/evidence/limitation table → `research/methods_paper_evidence_table.md`
- [ ] Decide (strategist): methods paper vs impact-occurrence forecasting vs stop (RESEARCH_HANDOVER §11)

## Phase 3+ (not started; order per docs/master_prompt.md §23)
- [ ] Baselines (seasonal, persistence, KM, Cox, RSF, discrete-time hazard GBM)
- [ ] Fusion ablation (S1), calibration/conformal/abstention, decision analysis, agroforestry layer,
      iterative forecasting system, dashboard, manuscript

## Phase 3: methods manuscript + international development hindcast (2026-12-19)
- [x] Protocol, manifest, feature availability, cell roles and lock tests frozen before outcomes (`f31b140`)
- [x] Block sample: 88 tall-tree + 6 descriptive blocks; shortfalls recorded (`f44a752`)
- [x] Technical check, one cell per biome (`ce70ea1`); feasibility notes in protocol §8
- [x] Extraction of 94 blocks (Landsat, MCD64A1 fire, rainfall; ERA5 fallback pre-declared in `959dc72`) (`fe4894c`)
- [x] Hindcast: labels, M0–M4, forward chronology, cluster and cell deletion, sensitivities, calibration, cutoff
      invariance
- [x] Methods manuscript draft with figures, tables and number provenance
- [x] Phase-2C wording errata (rule-6 margin; TM non-recovery; C1)
- [x] Strategist: decided — held-out confirmation authorised (Phase 4)
- [ ] Full texts for the manuscript's related work (B-3), author list, dataset citations
- [~] Re-run rainfall for the 7 fallback cells with CHIRPS (Phase 4: download 78.5%, stopped; optional to finish)

## Phase 4: one geographic confirmation + manuscript corrections (2026-12-19)
- [x] §1 development audit reproduces Phase 3 exactly; errata; decomposition; label-semantics tests (`87d4a7a`)
- [x] Freeze before any held-out access: protocol, manifest/allowlist guard, decision code, hash ledger (`9fe4866`)
- [x] Held-out block draw (frame only): both Mediterranean cells have 0 eligible blocks, so coverage fails (`d5da4b4`)
- [x] Strategist Option 1: 10 cells sealed; verdict INCONCLUSIVE (coverage failure); access audit; CCI vs GLCLUC note
- [x] One bounded CHIRPS check (available)
- [~] Development rainfall sensitivity: stopped at 78.5% download (>30 min remaining); cache preserved; no result (`reports/phase4_rain_sensitivity.md`)
- [x] Manuscript draft 2 + change log; JSTARS framing; contribution checklist; AI-use statement draft
- [x] Legal full-text attempts and access log (`research/phase4_literature_access.md`)
- [x] Diagnostics ZIP (`reports/phase4/phase4_diagnostics.zip`); handover; progress files
- [ ] (B-17) Strategist: any future geographic test requires a new protocol (not authorised)
- [ ] (B-18) PI: authorship, venue, APC, AI-use statement, submission approval
- [ ] (B-3) PI: institutional full texts (Anwer, De Vos, Yan, Kahveci, Kladny)

## Phase 5: survey prioritisation under land-cover map disagreement (2026-12-19)
- [x] Preflight: WorldCover 2020/2021 windows (31 footprints, guarded, 109 s), GLCLUC registration, 1 m modal aggregation, locks, prior exposures
- [x] Freeze before any score: protocol, config, planning library, mock-raster tests, fingerprints (`0ab5db3`)
- [x] Design: scores, exact minimax (k = 3/5/8), baselines, random, taluk rerun; frozen lists hashed and committed (`d7e6aad`)
- [x] WorldCover 2021 stress test (INCOMPLETE: bounds only); monitoring context; maps, field cards, blank form, record v1
- [x] Draft blinded validation design; positioning (GROW/ISRO/FAO; time-boxed)
- [x] Amendments: Phase-4 audit A1/A2; manuscript draft 2.1 (§2, §4.2, Appendix C)
- [x] Verdict, results, lock audit, diagnostics ZIP, handover (Phase-4 handover preserved)
- [ ] (B-19) Strategist/PI: accept or close the planning prototype; any fieldwork needs approval, ethics and consent
- [ ] (B-18) PI: confirm Appendix-C acknowledgement facts (incl. ChatGPT/Codex via briefs), authors, APC, submission

## Phase 6: landscape-state engine, temporal replay, bounded replanning (2026-12-19)
- [x] Part A: ZIP integrity, independent enumeration, exact box regret bounds (proof and brute-force tests), corrected tables (both universes, 4 rules, k = 3/5/8, both radii), pairwise re-check, top-k identification, lineage v2, card links, taluk note; dated errata and Phase-5 amendment notes
- [x] Freeze: protocol, config, evidence schema, input fingerprints, libraries and tests (`b9c1b01`)
- [x] State engine (SQLite, append-only, stages, quarantine, snapshots, CLI, export with schema)
- [x] Streams: maps, monitoring 2020–2022 (real cached Landsat), decisions and corrections, retrospective labels, late arrival
- [x] Replay demonstrations; Part C stage A reproduction; 111 alternatives; latest-map comparison; SYNTHETIC sandbox
- [x] Validation design v2 (paper only); manuscript draft 2.2 (Appendix C); verdict, results, access audit, commands, test report, ZIP, handover
- [x] Strategist: errata accepted; six-loss criterion kept; Phase 7 authorised (2026-12-19)
- [ ] (B-19) PI: field-validation design choice (ethics, permissions and costs first)
- [ ] (B-18) PI: Appendix-C facts (OpenAI product and model versions, Phase 0–3 brief origin, authors' checks), authors, APC, submission
- [ ] Optional: verified release dates for GLCLUC 2020, WorldCover 2020 and 2021 (map stages currently replay conventions)

## Phase 7: decision-support application (2026-12-19)
- [x] Input audit with hashes (all §1 checks; 39/39 order, 38/38 cutoff; separation; dates) and errata addendum P7-E1 to P7-E5
- [x] App data build from the Phase-6 evidence through the state engine; overlay grids verified; manifest
- [x] Loopback server, web app (Decision, Compare plans, Block evidence, Replay & sources), CSV, printable brief
- [x] Windows launchers, setup command, distribution; launch tests (spaces, busy port, restart, corrupt data)
- [x] Tests: pytest parity (14 new; 259 passed, 1 skipped), browser 64/64 offline, screenshots inspected and fixed
- [x] Demo script, test report, UI parity values, diagnostics ZIP, verdict, handover, records (D-049 to D-051)
- [ ] Strategist: accept errata P7-E1 to P7-E5 and the app scope; distribution form (Python launcher vs executable); Phase 8
- [ ] (B-18, B-19) unchanged: PI decisions on Appendix C, authorship and APC; Design B review only if authorised

## Phase 8: final evaluation and local release (2026-12-19)
- [x] Acceptance plan and initial hashes; reproduction of every brief defect on 7.0.0 (35/95)
- [x] Map projection repair with geometry and pixel proof; usability fixes (picker, overlay name/legend/states, zoom, wrapping, focus)
- [x] Single resolved view state (screen, map, CSV, brief); unit-named CSV columns; SIMULATED carried; per-stage print
- [x] Stage-loading generation guard; CSV/print blocked while loading; print pauses playback
- [x] Values verification (46/46); release 7.0.1 built separately; launch 11/11, regressions 95/95, Phase-7 suite 64/64, demo 11/11; pytest 266/1 skipped
- [x] Engineering report, corrected demo, manuscript draft 3 + changelog + evidence table, final project summary, PI checklist, contribution log
- [x] Diagnostics ZIP verified after extraction; handover (Phase-7 handover archived); records (D-052 to D-054, gate G8)
- [ ] PI: manuscript checklist (`reports/phase8_pi_checklist.md`); accept 7.0.1; confirm removal of the three Phase-7 ZIP copies
- [ ] No Phase 9 planned
