# RESEARCH HANDOVER: Phase 2 (Tier-A historical benchmark + preliminary H1a)

Date: 2026-12-17/18. Prepared for the independent research strategist. Status: **stopped at the authorised phase
boundary.** No predictive modelling, fusion, optimisation, digital twin or application work was started.
All results are **exploratory pilot** results. "Recovery" always means **spectral** recovery.

## 1. Work completed
| strategist item | deliverable | status |
|---|---|---|
| §1 git commit after audit, no push | commit `9d67b57` (Phase 0–1) and the Phase-2 commit (§14) | done, local only |
| §3 SPI reference | `research/spi_reference_audit.md`; `spi_origin_safe`, `spi_rolling_origin_safe`, `forecast_origin` + 3 tests; IMD 1951–2024 obtained | done |
| §4 Tier A / Tier B | Tier A built for the pilot; Tier B deferred; rule in CLAUDE.md | Tier A pilot done |
| §5 harmonisation | `research/sensor_harmonization_report.md`; `src/ecoresolve/landsat/`; one-day pair diagnostics; figure | done |
| §6 historical land cover | `research/historical_land_cover_audit.md`; GLCLUC 2000–2020 strata and transitions | done (natural vs planted not identifiable) |
| §7 revised H1a | `reports/h1a_preliminary_analysis.md` | done (exploratory) |
| §8 interval censoring | `src/ecoresolve/recovery/intervals.py` + 11 tests; `research/recovery_interval_methodology.md` | done; bounds, no NPMLE |
| §9 sampling and event independence | `research/event_independence_report.md`; 12-block stratified pilot; episode table; sensitivity; LOREO design; reservations | done |
| §10 diagnostics | sensor-transition, baseline, detrending, threshold, persistence, missing-observation, monsoon, placebo, stratum, evergreen/irrigation, termination-leakage and SYNTHETIC gap experiment | done (one gap: §10) |
| §11 literature | `research/updated_novelty_assessment.md`; novelty matrix 38 works; bib 54 entries | done at abstract level |
| §12 deliverables | all 10 files listed by the strategist exist | done |

## 2. Actual data coverage
- **Landsat C2 L2** (Planetary Computer, anonymous), 12 blocks, 1994-01 to 2023-10:
  - 10,423 block-scene reads of 1,892 unique scenes; 8,400 with ≥ 1 clear pixel; 0 read errors;
  - by sensor: TM 1,627, ETM+ 3,762, OLI 2,575, OLI-2 436.
  - Clear scenes per block-year: **6.8 (1994–99), 18.1 (2000–12), 39.1 (2013–23)**.
  - The pre-2000 TM archive is thin: the 2002 episode's baselines are weaker, and two of three placebo windows
    are unusable.
- **CHIRPS v3** 1981–2025 (0.05°, 275 cells in the pilot).
- **IMD 0.25°** 1951–2024 (11 cells in the pilot).
- **GLCLUC** 2000/05/10/15/20.
- **WorldCover 2021** (descriptive only).
- **Monsoon:** June–September has few clear observations; recoveries dated September–December are exactly
  identified only 21–52% of the time.

## 3. Regional drought-event counts (Kolar + Chikkaballapura)
- Primary rule (SPI-6 < −1 on ≥ 50% of cells, merge gap 2, ≥ 2 months) gives **6 episodes, 2000–2025**:
  - E200208 (19 months) — **robust**;
  - E200610 — partial;
  - E200910 — CHIRPS only;
  - E201610 (min regional SPI −3.0) — **robust**;
  - E201809 — **robust**;
  - E202311 — CHIRPS only, **reserved**.
- Robust means confirmed by IMD.
- Sensitivity range over SPI-3/6/12, threshold, area fraction and gap: **2–11 episodes**. Episodes in 2002,
  2016 and 2018 appear under every definition.
- IMD confirms 3 of 6. The reference period does not matter (the same 3 under 1951–2000 and 1981–2010 references);
  the rainfall product does.

## 4. Usable and unusable recovery trajectories (woody strata, 5 pilot episodes)
- 21,149 pixel-episodes:
  - no baseline: 108;
  - **eligible: 21,041**;
  - **both indices impacted (usable for D): 9,505**;
  - both recovered: 9,267;
  - both exactly identified: 5,446.
- Unusable for D: 11,644. Of these, 11,536 are eligible but not impacted in both indices (greenness only 16.3%,
  moisture only 5.9%, neither 32.7% of eligible) and 108 have no baseline.
- Usable share by episode: E200208 77%, E200610 59%, E201809 52%, E201610 36%, E200910 3%.

## 5. Sensor harmonisation results
- **Raw differences:**
  - OLI − ETM+ NDVI **+0.042** (one-day pairs; +0.041 same-month benchmark composites);
  - TM ≈ ETM+ (−0.001);
  - OLI-2 ≈ OLI (−0.004).
- **After Jensen et al. 2026 I-P3:** NDVI −0.002 (fixed).
- **NDMI** (band-P3): raw +0.013 to +0.017, after correction −0.011 (pairs) and **−0.017** (benchmark; dry season
  −0.020). It is **over-corrected**, and a local offset did not generalise across years.
- **Kept:** the external coefficients (no leakage), with `no_harmonisation` as a sensitivity variant.
- Roy 2016 full text was not accessible.

## 6. Historical vegetation eligibility results
- **GLCLUC 2000 tree ≥ 5 m:** 5.4% (Kolar), 3.6% (Chikkaballapura). 96–98% of it persists to 2020.
- **Open short vegetation (scrub candidate):** about 1% of area. Only 50–63% persists to 2020; 11–18% became built-up.
- **Dense short vegetation:** 56–61% of area. It is ambiguous and probably includes unmapped rainfed cropland.
  15–21% became cropland by 2020.
- **WorldCover 2021 "shrub"** (19–26% of area) **does not correspond** to GLCLUC open short vegetation. Scrub is
  therefore not a well-defined historical stratum here.
- **Natural woodland, plantation, orchard and managed agricultural trees** are **not identifiable**, and none was
  labelled (B-8).
- **Survivorship control:**
  - the sample was drawn from the 2000 map;
  - cohorts use the epoch ≤ onset − 1;
  - 227 woody pixel-episodes convert by the next epoch, and they are kept and reported.

## 7. Censoring and missingness statistics (woody, impacted trajectories)
- **Right-censored:** NDVI 457 of 12,935 impacted (3.5%), NDMI 167 of 10,741 (1.6%).
- **Exactly identified (L = U):** 5,446 of 9,267 completed pairs (59%).
- **Median width** of the D interval: 0 months with > 16 valid observations; 1–2 months with ≤ 16.
- **Open lag classes** (indeterminate or unresolved): 10% with > 16 observations, 34% with ≤ 8.
- **Measurement noise:** 0.55 (NDVI) and 0.53 (NDMI) z-units month to month.

## 8. Preliminary H1a results (exploratory)
- **Pooled woody result** (shares of both-impacted pixel-episodes, n = 9,505):
  - **moisture lag ≥ 2 months: bounds [21.3%, 34.8%]**;
  - **greenness lag ≥ 2 months: [19.0%, 32.7%]**;
  - median D bounds [0, 0];
  - sign shares: moisture later 30.0%, greenness later 26.9%, simultaneous 30.4%, ambiguous 12.7%.
- **Uncertainty:**
  - block × episode bootstrap 95% CI of the moisture lower bound [9.9%, 34.4%];
  - noise-only SYNTHETIC reference about 16% in each direction.
- **Over all eligible pixels (P0):** moisture lag ≥ 2 is [9.6%, 15.7%], which straddles the provisional 10% marker.
- **Heterogeneity is large and is the main descriptive finding:**
  - tall tree cover leans moisture-later (30.7% vs 25.0%);
  - evergreen-like woody pixels lean moisture-later (45.6% vs 17.8%);
  - open short vegetation is strongly greenness-later (67.7% vs 15.3%);
  - E201610 is moisture-later (42.0% vs 9.3%); E200610 is greenness-later (13.5% vs 38.0%);
  - Kolar leans moisture-later, Chikkaballapura greenness-later;
  - robust episodes only: 36.0% moisture-later vs 23.2% greenness-later.
- **Verdict:**
  - recovery-timing differences exist and vary across strata and episodes, which is consistent with the revised H1a;
  - the pooled magnitude is only modestly above noise;
  - no general moisture-lag direction is supported.

## 9. Contradictory findings
1. The direction reverses under three definition variants: detrended baseline, persistence 3, single-observation impact.
2. The two-block test run (B00–B01) showed a strong moisture-later imbalance that disappeared across 12 blocks.
3. The moisture-later lean concentrates in evergreen-like pixels, a possible irrigation or plantation confound.
4. Harmonised OLI NDMI is biased low (−0.017). This could inflate moisture lags in the OLI-era episodes, which are
   exactly the ones that lean moisture-later. The raw-NDMI variant gives similar pooled bounds, but the
   episode-level check is outstanding.
5. The single-observation impact rule failed the placebo test (36% of pixels "impacted" in a non-drought window);
   it was replaced (D-012).
6. The relapse flag (single observation) fires for 63–72% of recoveries, so it is noise-dominated (defect).
7. E200910 (CHIRPS only) shows near-placebo vegetation impact (14% / 6%). This supports the IMD view that it was a weak episode.
8. Scrub definitions conflict between WorldCover and GLCLUC.

## 10. Test results
- `python -m pytest`: **59 passed** (30 carried over + 29 new: landsat 6, origin-safe SPI 3, intervals 11,
  baselines 4, regional 4, provenance 1).
- All scripts ran end to end on real data. Run logs are in `reports/benchmark/*.log` and `reports/harmonization/run.log`
  (git-ignored as *.log).
- **Not done:** the episode-level OLI-only vs ETM+-only reconstruction (diagnostic for §9.4). It is the first next step.

## 11. Scientific limitations
- 5 pilot episodes (3 robust).
- 1 informative placebo window.
- 12 blocks from a purposive (not area-representative) sample.
- Threshold-based recovery under about 0.55 z noise. "Definite" means definite given the measured anomalies.
- Natural vs planted trees are not identifiable; scrub is poorly defined.
- NDMI harmonisation residual.
- Coarse 5-year conversion timing.
- Retrospective rainfall archives (CHIRPS v3, IMD).
- Literature novelty is still at abstract level (Valappil 2026 is unread).

## 12. Decisions required from the strategist
1. **Recovery target:** approve replacing threshold-crossing recovery times with a **noise-aware latent recovery
   model** (per-index observation noise) as the forecasting target, keeping interval bounds as a descriptive check.
2. **H1a framing:** accept that the pilot supports *heterogeneous, two-directional* discordance and **retire the
   "≥ 10% with lag ≥ 2 months" marker**, replacing it with noise-referenced and asymmetry quantities.
3. **Scale-up:** authorise extraction of all eligible blocks in pilot_east (still exploratory), or go directly to
   pilot_central as a second exploratory region. The reserved regions and episodes stay untouched either way.
4. **Scrub stratum:** given the WorldCover/GLCLUC conflict, choose between (a) GLCLUC open short vegetation (small,
   historically defined), (b) a time-appropriate scrub map to be sourced, or (c) dropping scrub as a primary stratum.
5. **Placebos:** permit a pre-specified relaxed placebo rule to obtain more non-drought windows.
6. **NDMI harmonisation:** accept the external Jensen correction with its known residual, or authorise a
   held-out-year local NDMI calibration.
7. Human actions: B-3 full texts (Valappil 2026 first), B-7 IMD data terms, B-8 natural vs planted map, B-2 field partners.

## 13. Relevant file locations
- **Methods and audits:** `research/spi_reference_audit.md`, `event_independence_report.md`,
  `historical_land_cover_audit.md`, `sensor_harmonization_report.md`, `recovery_interval_methodology.md`,
  `benchmark_data_card.md`, `updated_novelty_assessment.md`, `revised_experimental_protocol.md`.
- **Results:** `reports/benchmark_pilot_results.md`, `reports/h1a_preliminary_analysis.md`, `reports/benchmark/*.csv|json`.
- **Data:**
  - `data/processed/drought/` (episodes, sensitivity, IMD comparison);
  - `data/processed/land_cover/`;
  - `data/processed/harmonization/`;
  - `data/processed/benchmark/` (blocks, scene inventory, primary outcomes parquet).
  - Raw and intermediate data are git-ignored and regenerable.
- **Figures:** `figures/pilot_regional_episodes.png`, `harmonization_etm_oli_pairs.png`,
  `benchmark_episode_trajectories.png`, `h1a_pilot_bounds.png`.
- **Code:**
  - `src/ecoresolve/landsat/`;
  - `src/ecoresolve/recovery/{intervals,baseline}.py`;
  - `src/ecoresolve/drought/{spi,events,regional}.py`;
  - scripts listed in the data card §3, with commands in order.
- **Progress:** PROJECT_STATUS.md, TASKS.md, DECISIONS.md (D-009…D-016), BLOCKERS.md (B-7, B-8 new), CHANGELOG.md.

## 14. Git commit identifiers (local only; nothing pushed)
- `9d67b57`: Phase 0–1 (novelty audit, feasibility pilot, core library).
- `a286035`: Phase 2 (Tier-A pilot benchmark, origin-safe SPI, harmonisation, interval-censored H1a, all Phase-2 documents).
- The follow-up commit records this identifier.
