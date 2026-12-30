# Decisions log

Format: ID · date · decision · rationale · alternatives considered · reversible?

**D-001 · 2026-12-17 · Isolated Python 3.13 venv (`.venv`) + editable package `src/ecoresolve`.**
Reproducibility and isolation from the global interpreter. Docker deferred until the pipeline is stable. Reversible.

**D-002 · 2026-12-17 · Do not use Google Earth Engine yet; use Microsoft Planetary Computer STAC + CHC HTTP.**
gcloud credentials exist on this machine (an existing project), but EE use on a Cloud project
not registered as non-commercial can be billed. The brief forbids incurring costs without authorisation.
Planetary Computer provides HLS v2 (L30/S30), S2 L2A, S1 GRD/RTC, Landsat C2 L2, MODIS 09A1/13Q1,
ESA WorldCover, Copernicus DEM, TerraClimate, ERA5 anonymously. Not available there: Dynamic World,
Cloud Score+, Hansen GFC (Hansen is downloadable from its public Google Cloud Storage HTTP tiles).
Reversible once the PI confirms EE registration.

**D-003 · 2026-12-17 · CHIRPS v3.0 (released 2025-01) instead of v2.0 for precipitation/SPI.**
The CHIRPS-2.0 global_monthly path returned HTTP 404 on 2026-12-17; v3.0 monthly COGs (1981-01 →
2026-11) are available, with more stations and gauge-undercatch correction. Note: v3 is "wetter"
than v2, and the GEE catalogue id in the brief (`UCSB-CHG/CHIRPS/DAILY`) refers to v2. Reversible.

**D-004 · 2026-12-17 · Drought events from SPI-6 (CHIRPS), run theory (onset < −1, end after 2 months ≥ 0, min 2 months).**
Independent of the vegetation response (avoids circularity); standard thresholds (McKee 1993). SPI-3/12
and SPEI are sensitivity analyses. Reversible; pre-registered in the protocol.

**D-005 · 2026-12-17 · Recovery definition: robust seasonal anomaly ≥ −0.5, persistence 2 valid obs, max gap 2 months, 24-month follow-up; right + interval censoring.**
Persistence avoids false recovery from single clear-sky spikes; censoring avoids mislabelling incomplete
follow-up as non-recovery. Thresholds are provisional and subject to sensitivity analysis (protocol §3).

**D-006 · 2026-12-17 · Narrow the headline contribution after the novelty audit.**
Greenness–moisture divergence is already reported (literature_review §2.2) and quality-aware fusion is
crowded (§2.5). Headline = censoring-aware, calibrated forecasting of greenness vs moisture-index
recovery + Karnataka benchmark; fusion is ablation-tested; decision analysis is proxy-evaluated; the
term "digital twin" is withheld until sequential state estimation is demonstrated. Reversible if full-text
checks (BLOCKERS B-3) show the gap is wider than estimated.

**D-007 · 2026-12-17 · District boundaries from geoBoundaries IND ADM2 (2021, ODbL-1.0, simplified geometry).**
Open licence, reproducible download. Spellings: Tumkur (=Tumakuru), Chikmagalur, Shimoga. Boundaries are
used only to define study areas; they are not presented as authoritative administrative boundaries.

**D-008 · 2026-12-17 · Interval-censored trajectories in discrete-time expansion keep only certainly-at-risk rows.**
Conservative and simple; documented bias (risk R-MET-4). To be replaced by an interval-censored
likelihood or event-month imputation before final experiments.

## Phase 2 (strategist review "REVISE AND PROCEED", 2026-12-17)

**D-009 · 2026-12-17 · Landsat harmonisation: Jensen et al. 2026 Table 1 (NDVI index-P3; NDMI from band-P3 NIR/SWIR1), applied to TM and ETM+; OLI/OLI-2 unchanged; SR valid range 0–1 masked.**
In the regional one-day pair test, NDVI OLI−ETM+ +0.042 drops to −0.002. TM≈ETM+ and OLI≈OLI-2 (|Δ| < 0.005).
NDMI is over-corrected (+0.017 → −0.011). A local offset did not generalise across years, so the external
coefficients are kept to avoid leakage, and uncorrected NDMI is a sensitivity variant. Reversible.
See `research/sensor_harmonization_report.md`.

**D-010 · 2026-12-17 · Rainfall predictors for forecasting: IMD 0.25° with a fixed 1951–2000 SPI reference (origin-safe for all 2001+ origins); CHIRPS 1981–2010 kept for retrospective episode definition only.**
The calibration period is not shortened. `spi_origin_safe` raises when a reference reaches the origin.

**D-011 · 2026-12-17 · Regional episode rule: SPI-6 < −1 on ≥ 50% of pilot CHIRPS cells, merge gap 2, ≥ 2 months.**
Gives 6 episodes for 2000–2025 (3 product-robust with IMD). The sensitivity grid is reported (2–11 episodes).

**D-012 · 2026-12-17 · Impact requires 2 consecutive valid observations with z ≤ −1 (symmetric with the recovery persistence rule).**
Trigger: a one-block test showed the single-observation rule marked 36% (NDVI) of pixels as "impacted" in a
non-drought placebo window, against 3% with persistence. Adopted before any full-pilot lag summaries were
computed. The single-observation rule is retained as the `impact_single_obs` sensitivity variant.

**D-013 · 2026-12-17 · Reserve regional episode E202311 (and later) plus pilot_central and the Western Ghats for final evaluation; extract the pilot only to 2023-10.**
Recovery outcomes for reserved data were neither extracted nor inspected.

**D-014 · 2026-12-17 · Pilot sample: 12 blocks of 64×64 px stratified only by GLCLUC 2000 (8 tree ≥ 25% tree cover, 4 open short vegetation ≥ 10%), random (seed 20261217), ≥ 8 km apart; every second pixel analysed.**
Avoids survivorship bias from contemporary maps. Blocks are the clusters for bootstrap inference.

**D-015 · 2026-12-17 · Report H1a as identification bounds (definite / open / ruled out) with block and block × episode cluster bootstrap; no bivariate NPMLE or imputation yet.**
The strategist's instruction allows bounds when an estimator is not justified. Noise-only false-positive rates from
a SYNTHETIC experiment at the empirical noise level are reported alongside.

**D-016 · 2026-12-17 · Placebo windows: Oct–Mar with regional dry fraction ≤ 0.15 over Oct–Sep, ≥ 12 months after the previous episode, ≥ 12 months of follow-up.**
Only P202010 has usable baselines (the 1999 and 2000 windows lack 8-year Landsat baselines).

## Phase 2B (strategist review "REVISE AND PROCEED" + global scope amendment, 2026-12-18)

**D-017 · 2026-12-18 · Region roles, temporal lock and event-reporting sets (fixed before any non-pilot vegetation outcome was inspected).**
- Development regions:
  - Eastern Dry (Kolar, Chikkaballapura);
  - Central Dry (Tumakuru, Chitradurga), reassigned from final test by the strategist;
  - North-Eastern Dry (Ballari, Koppal, Kalaburagi, Yadgir).
- Later expansion: Southern Dry (Mysuru, Chamarajanagar).
- LOCKED final test: Northern Dry (Vijayapura, Bagalkot, Gadag), Raichur, Davanagere.
- LOCKED external transfer: the Western Ghats.
- Lock: every Landsat outcome from 2023-06 onward, in all regions. New extractions end 2023-05-31.
- Rainfall-event reporting sets: consensus (CHIRPS and IMD), CHIRPS-defined (the analysis frame), CHIRPS-only
  (sensitivity).
- The 1951–2000 IMD reference remains origin-safe for every origin ≥ 2001-01. The single earlier development origin
  (Central Dry E200005, origin 2000-10) is excluded from strict forecast evaluation. IMD 1901–1950 is the sensitivity
  and fallback reference.
- See `configs/expansion_regions.json` and `research/regional_event_independence_audit.md`.

**D-018 · 2026-12-18 · NDMI/NDVI harmonisation: Jensen 2026 + calibration-only constant offset (NDMI −0.0105, NDVI +0.0040 on TM/ETM+) is the Phase-2B primary variant.**
- Rule stated before any recovery outcome was computed: minimise the maximum |pair-mean bias| over the temporal,
  geographic and geographic+temporal validation sets; ties go to the simpler correction.
- Jensen, raw, ETM+-only, OLI-only and sampling-matched single-sensor variants are always reported alongside.
- Directional NDMI-vs-NDVI claims for episodes that span sensors require single-sensor confirmation.
- See `research/ndmi_harmonization_validation.md`.

**D-019 · 2026-12-18 · Expansion sample: 19 blocks (X00–X18) stratified by GLCLUC 2000 within regions.**
- Allocation: Central Dry tree 4 / scrub 2 / mixed 2; North-Eastern Dry tree 3 / scrub 4 / mixed 2; Eastern Dry
  mixed 2.
- Seed 20261218; ≥ 8 km separation including pilot blocks; approximate inclusion probabilities recorded.
- See `research/geographical_expansion_plan.md`.

**D-020 · 2026-12-18 · Measurement models: a small fixed candidate set M0 (threshold, baseline), M1 (median-3 smoothing), M2 (univariate AR(1) state-space), M3 (bivariate with correlated errors).**
- Fitting: ML on each block × episode reference window.
- Labels: 100 FFBS posterior draws, retrospective only.
- Pixel classes: definite at P ≥ 0.9, ruled out at P ≤ 0.1.
- Primary estimands are population-level: posterior-mean prevalence π⁺_k, π⁻_k and asymmetry A_k. Per-pixel lag
  classes are secondary.
- The Kalman filter (not the smoother) is the only state estimate allowed as a forecast feature.
- See `research/measurement_model_methodology.md`.

**D-021 · 2026-12-18 · Placebo protocol (relaxed, pre-specified) and persistent relapse rule.**
- Placebo: season-matched, median-duration windows with regional dry fraction ≤ 0.25, isolated from real episodes,
  ≥ 12 months of follow-up; all qualifying windows used.
- Relapse: ≥ 2 consecutive valid observations ≤ −1 after recovery (gap ≤ 3). The original single-observation flag is
  kept for comparison.
- See `research/placebo_protocol.md`.

**D-022 · 2026-12-18 · Global scope: design only.**
- RESOLVE-2017 biome × realm stratified frame of 1° cells; 2 candidate cells per stratum (≥ 10 frame cells),
  seed 20261218.
- Screened for rainfall-defined episodes, woody cover and Landsat density using metadata and coarse products only.
- No 30 m extraction outside Karnataka until the strategist approves `research/global_benchmark_design.md`.

**D-023 · 2026-12-19 · Post-hoc synthetic scenario "realistic_phi0.35_procrho0.9" added after the real state-space fits.**
- It is labelled post hoc in code and reports.
- It tests identifiability under the fitted dynamics. It was not chosen to favour a result, and no
  method setting changed as a consequence.

**D-024 · 2026-12-19 · Measurement-model rule outcome.**
- The pre-specified rule selects M2: it is the simplest model with FP ≤ 0.05 and coverage ≥ 0.85.
- Under real-data-like dynamics, M2 is attenuated and biased towards "moisture later", and M3 is uninformative.
- Therefore:
  - the population-level **M0 Manski bounds stay the primary reported estimand**;
  - M2 and M3 are secondary and reported with this caveat;
  - the rule is not rewritten.
- A structural recovery-trajectory model is proposed for the next phase, not built in this one.

**D-025 · 2026-12-19 · Vegetation strata for population estimands.**
- Strata: tall_tree, other_tree (41 pixels, reported but not interpreted), dry_season_green_woody (pre-2013 Feb–Apr NDVI ≥ 0.5),
  probable_short_woody (exploratory scrub) and uncertain_mixed.
- WorldCover disagreement is recorded but never used to drop pixels.
- See `research/vegetation_strata_audit.md`.

**D-026 · 2026-12-19 · Global held-out realms unchanged after screening.**
- Savanna, Mediterranean and boreal held-out realms have no passing candidate yet.
- Options A and B are put to the strategist (`research/global_benchmark_design.md` §4.5) rather than
  re-chosen by the RA.

**D-027 · 2026-12-19 · Phase-2C protocol and split manifest frozen before any Phase-2C modelling.**
- Files: `research/phase2c_protocol.md`, `configs/phase2c_split_manifest.json`.
- Moisture-later hypothesis closed as unsupported (development sample); paired lag is not forecast.
- Mysore and Chamarajanagar are now LOCKED.
- Global vegetation-outcome seal from 2023-06-01.
- Hindcast trigger: IMD 1951–2000 regional SPI-6 episodes; issue = end + 4 months; 11 eligible events in 5
  clusters; 4 forward-chain test clusters.
- One trajectory-model family, one fitting pass, with acceptance and failure rules fixed in protocol §3.3.
- Global: Option A, as chosen by the strategist.

**D-028 · 2026-12-19 · Denominator labels corrected; estimates unchanged.**
- The Phase-2B `right_censored_any` was counted over P0 rows and all windows. It is renamed, and
  `censored_any_within_P1` (= P1 − P2) is added.
- M0 recomputed with full interval fields reproduces Phase 2B row for row.
- Wording corrected:
  - "false-positive rate" is not the share of false calls (the false-discovery proportion is reported separately);
  - "false disturbance" becomes "impact flags in non-drought windows".

**D-029 · 2026-12-19 · One follow-up clock per purpose.**
- Retrospective description uses t0 = end + 1.
- Forecasting uses issue = end + 4 (IMD).
- The "8 vs 9 clusters" difference was the audit's end + 2 clock (E201508).
- Placebo P199807 uses a post-onset cohort map (2000). It is flagged and excluded from any confirmatory use.

**D-030 · 2026-12-19 · Hindcast verdict: inconclusive.**
- By the pre-declared rule, H1 > H0 is stable.
- But a post-hoc cluster-level deletion flips the tall-tree ordering, and a pixel-weighted historical rate recovers
  most of H1's advantage.
- No claim of skill. The sensor-era confound in the base rate is recorded.

**D-031 · 2026-12-19 · Zone mapping.**
- Blocks were mapped to official agro-climatic zones (Revenue/KSNDMC Table 1 × geoBoundaries ADM3), using
  parent-taluk crosswalks for post-2018 taluks (flagged uncertain).
- Development group names are historical IDs, not zones.
- Northern Dry, NE Dry and Central Dry share zones with locked districts, so no independent zone-transfer claim is
  possible for those zones.
- X11 is inside the 10 km buffer of Raichur (4.9 km): Raichur pixels within 10 km of X11 are excluded from final
  testing.

**D-032 · 2026-12-19 · Global Option A completion.**
- The 17 undetermined cells were re-screened (native CHIRPS 0.05° → 0.25°; ERA5 via Open-Meteo for boreal); all pass.
- Original outcomes are retained as columns, and the data source is flagged per cell.
- Holdout realms unchanged.

**D-033 · 2026-12-19 · Trajectory experiment verdict.**
- The frozen rules accept TM for a future phase; C0 fails and is archived.
- TM is **not** carried into forecasting:
  - its simulator amplitude (2.5 z) far exceeds real block-mean deficits (0.9 z NDVI, 0.5 z NDMI), so 74% of real
    drought block-windows abstain;
  - the real placebo rule passed by a margin of one call;
  - no moisture-later call was made, and greenness-later calls are not drought-specific.
- Any further TM work needs a new, separately frozen simulator calibrated to real amplitudes and cross-correlations.
- Evidence: `reports/phase2c_trajectory_scorecard.md`.

**D-034 · 2026-12-19 · Phase-3 protocol freeze (before any international outcome).**
- **Frozen artefacts:** `research/phase3_protocol.md`, `configs/phase3_manifest.json`,
  `research/phase3_feature_availability.csv`, `data/processed/phase3/{cells_phase3.csv, lock_lists.json}`.
- **Cells:** 24 development and 12 held-out, locked by biome × realm. All hashes match the screening manifests.
- **Extraction:** only in the 24 development cells, 2002-06 … 2022-12.
- **Target:** new joint NDVI+NDMI stress in six months, issued at fixed half-years from 2011.
- **Models and decision rule:** fixed, with no model search.
- **Karnataka:** debug only.
- **Prior state:** previous commit 3c3ff0c; earlier manifests unchanged.

**D-035 · 2026-12-19 · Phase-2C wording corrections (no result changed).**
- **Trajectory rule 6:** 9/90 = 0.10 would still pass, so failure starts at 10/90 and the margin is two calls, not one.
- **TM:** the fitted unrecovered fraction is estimable, but non-recovering blocks cannot be timed under the frozen call
  rules.
- **Evidence-table C1:** no universal four-month cut-off. The tested methods struggled with short lags under the sampled
  masks and noise regimes.
- **Where recorded:** errata appended to `reports/phase2c_trajectory_scorecard.md`; the evidence table was updated in
  place, marked "corrected in Phase 3".

**D-036 · 2026-12-19 · Phase-3 feasibility record and rainfall fallback (before labels).**
- **Shortfalls and calendars.** Recorded in protocol §8 and in commits `ce70ea1`, `959dc72` and `fe4894c`:
  - two Mediterranean cells have no tall-tree frame;
  - boreal uses a growing-season calendar;
  - harmonised ETM+ NDMI exceeds OLI in the Mediterranean check cell.
- **Rainfall fallback.** The CHIRPS server was unreachable, so the 7 affected cells use ERA5 (Open-Meteo, 1981–2010
  SPI reference). The rule was declared and committed before any label. A sensitivity on the frozen source only is
  added.

**D-037 · 2026-12-19 · Phase-3 hindcast verdict: positive by the frozen rule; small and fragile.**
- **Frozen rule components:** all four met. M4 − M3 = −0.0052 on midpoint labels; −0.0029 / −0.0072 on lower / upper
  labels.
- **Caveats:**
  - the worst-case label range is −0.0156 to +0.0055;
  - the OLI-only check is uninformative;
  - 84% of the skill over the intercept is observation opportunity;
  - boreal shows no gain.
- **Recommendation:** no forecasting expansion. Either a single frozen held-out confirmation, with a worst-case-label
  criterion, or the monitoring-only fallback. The strategist decides (B-16).

**D-038 · 2026-12-19 · Phase-3 reporting errata (Phase 4 §1; decision unchanged).**
- **Reproduced exactly from row-level files:** M3 0.1508553, M4 0.1456981, worst case [−0.0156492, +0.0055255].
- **Corrections** (`reports/phase4_errata_phase3.md`):
  - calendar counts;
  - the unresolved-share definitions;
  - observation share 84% → 82.97%, with the causal reading withdrawn;
  - OLI-only marked inconclusive;
  - rainfall split by stratum;
  - period labels vs issue months;
  - era grouping.
- **Added:** the decomposition, in which nearly fully observed rows carry −0.004737 of −0.005157.
- **Commit:** `87d4a7a`.

**D-039 · 2026-12-19 · Phase-4 confirmation frozen before any held-out access.**
- **Frozen artefacts:** protocol, manifest (allowlist of 12 cells, sources, dates ≤ 2022-12-31, 25 forbidden boxes),
  decision rule in library code, prediction hash ledger, and freeze hashes over code and data.
- **Commit:** `9fe4866`.

**D-040 · 2026-12-19 · Phase-4 verdict INCONCLUSIVE (pre-specified coverage failure); held-out cells kept sealed.**
- **Finding.** The frozen block draw read only the GLCLUC 2000 frame. Both Mediterranean held-out cells have 0 eligible
  tall-tree blocks (max block share 0.016 and 0.219, against the ≥ 0.25 rule). Check 5 (all 6 biomes) therefore cannot
  pass. Recorded in `d5da4b4`, before any held-out Landsat request.
- **Cause.** The planning screen used ESA CCI 300 m tree-cover classes; the frame uses GLCLUC 30 m trees ≥ 5 m. The two
  agree for 33 of 36 cells; all 3 disagreements are Mediterranean (`research/phase4_eligibility_discrepancy.md`).
- **Strategist decision: Option 1.**
  - The 10 cells with drawn blocks stay **sealed**: no Landsat, fire, rainfall, label or score.
  - No substitution, no relaxed criterion.
  - Forecasting is not extended for this version; the recommendation is monitoring.
- **Holdouts.** None consumed. Sealed list: `data/processed/phase4/sealed_holdouts.json`, enforced by
  `tests/test_phase4_locks.py`.

**D-041 · 2026-12-19 · Manuscript draft 2 (reporting corrections only).**
- **Corrections:**
  - A₂ is the **signed** π⁺ − π⁻ (draft 1 called it one-sided);
  - −0.045 etc. are drought-minus-placebo contrasts;
  - impact occurrence is **not** pair-matched;
  - L = 1 + the last non-recovered month (zero width = adjacent observations);
  - 18,440 vs 15,015 / 67 units;
  - 3 sampling groups vs 5 official zones;
  - taluk sensitivity for all methods (M2 +0.0177 → −0.0821), labelled post hoc;
  - archive wording ("not untouched");
  - "previously reported";
  - literature access levels (Dou full text; Kahveci & Malkoçoğlu, SAVI + NDMI, abstract).
- **Venue.** Provisional JSTARS. Authors and approval unassigned; Appendices B and C are for the PI.
- **Files.** Draft 1 is preserved; the change log is `manuscripts/draft2_changelog.md`.

**D-042 · 2026-12-19 · Development rainfall sensitivity stopped incomplete (no result).**
- **What happened.** CHIRPS was available on the single bounded check. The download for the 7 ERA5-fallback
  development cells reached 2,770 of 3,528 windows (through 2013-10) at about 3.6 months/min, server-bound.
- **Decision.** Following the strategist's instruction, the run was stopped gracefully, because completion was not
  expected within 30 minutes. The cache was validated (0 invalid parts) and preserved; nothing was restarted.
- **No partial analysis.** The missing months span the whole 2014–2022 scoring period.
- **What still stands.** The Phase-3 "fallback cells removed" sensitivity (−0.0065).
- **Report:** `reports/phase4_rain_sensitivity.md`.

**D-043 · 2026-12-19 · Phase 5 protocol FREEZE (survey prioritisation under map disagreement).**
- **Accepted.** Phase-4 verdict INCONCLUSIVE; forecasting closed for this version; all holdouts and quarantines kept.
- **Frozen before any proximity score.**
  - Files: `research/phase5_protocol.md`, `configs/phase5_config.json`, `scripts/phase5_run.py`,
    `src/ecoresolve/planning/`, `tests/test_phase5_planning.py`, `data/processed/phase5/input_fingerprints.json`.
  - Target: mapped crop-tree proximity at 60 and 120 m in GLCLUC 2020 and WorldCover 2020 v100.
  - Exact minimax regret, k = 5 (3 and 8 as sensitivities).
  - Support ≥ 0.90 of the 120 m-edge interior.
  - WorldCover 2021 v200 as a hashed, later stress test.
- **Preflight facts.**
  - The GLCLUC 2020 cropland class comes from the 2016-2019 four-year epoch.
  - The 1 m modal aggregation replaced 3 m sampling before scoring (tie quantisation).
  - 3 of 31 blocks are below 0.90 support.
- **Freeze commit.** The id is recorded in the next commit (CHANGELOG).

**D-044 · 2026-12-19 · Phase 5 design run: frozen shortlists hashed before the stress test (one deviation).**
- **Freeze commit.** `0ab5db3`.
- **Design stage.** Wrote all scores, selections, baselines and random draws, then `frozen_shortlists.json`
  (SHA-256 86ad8e90…5c139fee).
- **Deviation.** The run then failed while writing the provenance manifest (output paths were passed as dicts, a
  bug).
  - Only the manifest call was fixed (`scripts/phase5_run.py design_manifest`), which writes the manifest from the
    existing files after verifying the hash.
  - No selection was recomputed; the design stage refuses to run twice.
- **Order.** The lists and hash are committed before any WorldCover 2021 score.

**D-045 · 2026-12-19 · Phase 5 boundary: shortlist exists; stress test incomplete (bounds); prototype, not validated.**
- **Shortlist.** The k = 5 exact minimax list is B03, X05, X06, X07, X17 (regret 0.044; 27 eligible).
- **Stress test.** WorldCover 2021 is INCOMPLETE because of tie cells, so pre-specified bounds were used. At k = 8 the
  WorldCover-2020 list beats minimax under 2021.
- **Taluk rerun.** k = 3 and 5 unchanged; k = 8 keeps 6 of 8.
- **Amendments.**
  - Phase-4 access audit A1: the "no file after the freeze" sentence was inaccurate as committed. The post-freeze cache
    is the development-only CHIRPS for the 7 Phase-3 fallback development cells. No breach is evidenced.
  - A2: Mysuru/Chamarajanagar were locked by D-027 through the hashed lock list. The Phase-4 narrative omitted them or
    misattributed the reason.
- **Manuscript draft 2.1.**
  - Anwer cadence and survival notes and the De Vos temporal-validation note, both marked externally supplied.
  - §4.2: M0 193/99, M2 83/46, M3 150/71.
  - Appendix C: IEEE acknowledgements proposal.
- **Phase 6.** Not started.

**D-046 · 2026-12-19 · Phase 6 freeze before any Phase-6 result.**
- **Committed at `b9c1b01`, before any comparison, monitoring summary or replanning result:** protocol, config, evidence
  schema, input fingerprints (87 files), the state engine, the interval-regret and replanning libraries, and SYNTHETIC
  tests.
- **The only real-data operation before the freeze:** the Phase-5 ZIP integrity check.
- **Map stages are explicit replay stages.** Release dates are not verified, so `availability_known = 0` and the maps
  are placed after the monitoring window.
- **Monitoring rules:** GLCLUC-2015 tall-tree cohort; published Jensen path; past-only 2012–2019 reference; at least 10
  valid pixels.

**D-047 · 2026-12-19 · Phase-5 regret interpretation corrected (dated errata; run unchanged).**
- **Relabelled.** The Phase-5 WorldCover-2021 "bounds" are all-low / all-high scenarios.
- **Added.** Exact conservative box bounds: post hoc, not confidence intervals.
- **Re-checked.** Ordering claims, by pairwise comparison under a shared completion. All hold in the main universe. Taluk
  k = 8: minimax vs mean-normalised is undetermined at 120 m.
- **Identified.** The 2021 top five, for v200 only; the cause is unidentified and the status stays INCOMPLETE.
- **Corrected.** Lineage (planning record v2), card links (Phase-6 ZIP) and the taluk "mechanical limit" statement.
- **Cross-check.** The strategist's audit CSV agrees 48/48, compared only after the independent computation.

**D-048 · 2026-12-19 · Phase 6 boundary.**
- **State engine.** Works locally (historical replay; not an operational digital twin).
- **Stage B.** Under the frozen six-loss rule, the conservative replanning choice after WorldCover 2021 is **no change**
  (12.49 % vs 15.58 % for the latest-map list). This is a preference, not a probability or cost.
- **Validation design v2.** Paper only: the permutation interval is withdrawn, and a restricted design and a
  probability design are specified. Neither is authorised.
- **Manuscript draft 2.2.** Appendix C only; scientific text unchanged.
- **Phase 7.** Not started.

**D-049 · 2026-12-19 · Phase 7 input audit and errata addendum (old files kept).**
- **Audit.** Every brief §1 check passes in isolated temporary stores, and the 48 protected inputs are byte-identical
  before and after (`reports/phase7_input_audit.md`).
- **Errata P7-E1 to P7-E5** (`reports/phase7_errata_addendum.md`):
  - 8,209 → 8,202 rows;
  - four zero-cohort blocks plus X12 insufficient (180 = 144 + 36; 114 suppressed);
  - `months_since_last_reportable` counts back to the previous reportable month; a derived inclusive age is added;
  - post-hoc separation 649/4276 vs 259/2074 (2.6898 pp), comparator X05 → X16, distinct from the runner-up X05 → X13;
  - the four kinds of date are kept separate.
- **Pointers.** Dated pointers were appended to `reports/phase6_results.md`, `reports/phase6_verdict.md` and
  `RESEARCH_HANDOVER_phase6.md`.

**D-050 · 2026-12-19 · Brief §4 decisions recorded only.**
- **Design B.** Preferred for any future feasibility, ethics and cost review: 5 shortlisted blocks + 6 comparators, 2
  per stratum, targeting all 22 non-shortlisted eligible blocks. Design A stays a restricted alternative. Nothing is
  authorised; no fieldwork, contacts, selection of points or participants, costs or administration.
- **Appendix C.** May name OpenAI ChatGPT/Codex for the confirmed Phase 4–6 brief roles, review of results,
  diagnostic recalculations, manuscript corrections and primary-source notes; the assistant also produced the Phase-7
  brief. Phase-7 engineering stays outside the article unless incorporated. Model versions, the authors' checks and
  Phase 0–3 provenance are not inferred. No manuscript rewrite this phase; authorship, fees and submission stay with
  the PI.

**D-051 · 2026-12-19 · Phase 7 boundary: application delivered.**
- **Delivered.** A local, read-only, stage-gated decision-support app (`app/`; launchers `ECORESOLVE.cmd` and
  `ECORESOLVE_setup.cmd`; distribution script). The data bundle is built from the Phase-6 evidence through the existing
  state engine.
- **Constraints.** Loopback only; strict CSP; integrity-checked; no runtime network; no new data.
- **Verified.** In headless Chrome (64/64), by launch tests (7/7) and by pytest parity tests.
- **Not built.** No stand-alone executable is built or claimed.
- **Phase 8.** Not started.

**D-052 · 2026-12-19 · Phase 8 settled decisions recorded (from the brief).**
- P7-E1 to P7-E5 accepted with their qualifications. Six-loss rule, tie breaks and exact arithmetic kept; 27 of 31
  eligible; plan B03 X05 X06 X07 X17 retained; scientific inputs frozen; selection not rerun.
- Local read-only replay and the Windows Python launcher accepted; no signed executable, redesign, new model,
  integration, field module, extra scenario or live feed. X05-unavailable stays the only simulation.
- All geographic and temporal locks preserved; no download, rainfall work or holdout access. Design B stays a paper
  proposal. Authorship, funding, disclosures and submission stay with the PI.

**D-053 · 2026-12-19 · Application release 7.0.1 (data 7.0.0 unchanged).**
- Map world transform corrected to `translate(w/2 − cx·k, hh/2 + cy·k)` with one projection for screen and print.
- `resolveView` is the single state for every view and export; CSV columns carry their unit; a hidden comparator is
  stated, never replaced.
- Stage loading uses a generation guard; failed requests are evicted; CSV and print are disabled while loading; print
  pauses playback.
- Built by `scripts/phase8_package_app.py` as `dist/ECORESOLVE-7.0.1.zip`, separately from 7.0.0 (untouched).
- Verdict: READY FOR LOCAL RESEARCH DEMONSTRATION (`reports/phase8_verdict.md`).

**D-054 · 2026-12-19 · Manuscript draft 3 and final handover.**
- Draft 3 is a clean review copy from draft 2.2: workflow narration removed; signed matched contrast separated from
  the unmatched 21.7% vs 5.8% comparison; limited resolution distinguished from zero lag; abstract recounted (240
  words); unread externally supplied notes removed from claims; M2 weighting-dependent sign and M2/M3 level intervals
  added from the source files. No analysis rerun. Status: ready for PI review, not for submission.
- Appendix C stays provisional; the OpenAI assistant's Phase-7 review and Phase-8 brief are recorded in
  `reports/phase8_contribution_log.md`, separately from article drafting.
- Phase 8 is the final planned phase; no Phase 9 is started.

**D-055 · 2026-12-30 · Repository pushed to a private GitHub remote (user instruction).**
- The user asked for the whole repository to be pushed to their GitHub. A **private** repository
  `github.com/Pranavaaaaaaa/ecoresolve` was created through the user's signed-in browser session and added as `origin`.
- Visibility stays private: the repository holds unpublished manuscript drafts and IMD-derived summaries whose
  publication terms are unconfirmed (B-7). Making it public, or adding collaborators, needs PI approval.
- Git-ignored material (raw and intermediate data, `dist/`, `.venv`, `app/e2e/node_modules`, full-text PDFs) is not
  pushed. The untracked `reports/phase3/karnataka_debug_summary.zip` is not pushed.
- `CLAUDE.md` updated: pushes go only to this private `origin`.

**D-056 · 2026-12-30 · Commit history rewritten to remove the Claude co-author line (user instruction).**
- At the user's request, the `Co-Authored-By: Claude …` line was removed from all 34 commit messages, and the history
  was force-pushed to the private `origin`. Nothing else changed: each rewritten commit has the same file tree, author,
  committer and dates as the original (checked pair by pair).
- **Every commit ID changed.** Commit IDs cited in earlier documents (handovers, decisions, changelog, manuscript
  evidence tables) are the *original* IDs and were deliberately left unedited. Translate them with
  `docs/commit_id_map.csv` (old → new, full and short IDs).
- A full backup of the original history is kept outside the repository as
  `C:\Users\prana\ecoresolve_history_before_rewrite_2026-12-30.bundle`.
- Future commits and PRs carry no Claude attribution line.
