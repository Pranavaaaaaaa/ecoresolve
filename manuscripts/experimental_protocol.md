# Experimental protocol — PROVISIONAL v0.1 (not frozen)

Date: 2026-12-17. Freezing requires: (1) feasibility gate passed, (2) PI review of §2–§5,
(3) a DECISIONS.md entry with the commit hash. Until then, no model may be evaluated on the
temporal/spatial test partitions defined in §5.

## 1. Study design
* Regions: pilot_east (Kolar, Chikkaballapura), pilot_central (Tumakuru, Chitradurga); external
  validation: Western Ghats districts (Kodagu, Chikkamagaluru, Shivamogga, Uttara Kannada) —
  subject to feasibility (`research/feasibility_report.md`).
* Period: 2013-01 to 2025-12 (HLS L30 from 2013-04, S30 from late 2015); SPI reference 1981–2010.
* Vegetation population: locations classified as tree cover in ESA WorldCover **2020** (the
  earliest map available, which still post-dates the start of the period; see §6 limitation L2),
  excluding cropland/built/water; stratified by WorldCover class and district.
* Sampling: a stratified random sample of 30 m HLS pixels (not all pixels), minimum spacing
  300 m, so that sample counts reflect independent information more honestly; the sample size is set
  by compute budget and reported.

## 2. Drought events (exposure)
* Index: SPI-6 from CHIRPS v3.0 monthly (0.05°), per CHIRPS cell; SPI-3 and SPI-12 for sensitivity.
  SPEI (TerraClimate/ERA5-Land PET) as a planned sensitivity analysis.
* Event: onset SPI < −1.0; end when SPI ≥ 0 for 2 consecutive months; min duration 2 months
  (`ecoresolve.drought.extract_events`). Recovery window t0 = termination month.
* Every 30 m sample inherits events from its CHIRPS cell (native 5 km resolution recorded; the
  exposure is explicitly coarse).
* Repeated droughts: a new onset within follow-up censors the current trajectory (`stop_at`).

## 3. Outcomes (spectral recovery proxies)
* Indices from HLS v2 surface reflectance with Fmask (cloud, shadow, adjacent, snow, water masked):
  NDVI, EVI (greenness), NDMI = (NIR − SWIR1)/(NIR + SWIR1) (moisture), NBR (sensitivity).
* Monthly composite: median of valid observations; months with 0 valid observations = missing.
  The number of valid observations per month is retained as a quality feature.
* Anomaly: robust (median/MAD) seasonal anomaly, **frozen reference** computed from
  observations ≤ the training cutoff only (`seasonal_anomaly(mode="frozen")`).
* Impact screen: an event-location counts as "impacted" for an index if its minimum anomaly
  between onset and t0 + 2 months is < −1.0. Non-impacted event-locations are reported, not
  silently dropped.
* Recovery: anomaly ≥ −0.5 for 2 consecutive valid observations with ≤ 2 missing months
  between them; follow-up 24 months; right- and interval-censored as in
  `ecoresolve.recovery.recovery_time`. Joint recovery and discordance as in `joint_outcome`.
* Confounder censoring: Hansen GFC loss year, MODIS MCD64A1 burned area, Dynamic World
  persistent class change (to be implemented).

## 4. Models (Phase 3 baselines first)
| Family | Model | Target |
|---|---|---|
| Naive | seasonal climatology; persistence of last anomaly | anomaly trajectory |
| Survival, non-parametric | Kaplan–Meier (per stratum) | recovery time per index |
| Survival, semi-parametric | Cox PH (lifelines) | recovery time |
| Survival, ML | Random Survival Forest (scikit-survival) | recovery time |
| Discrete-time hazard | logistic; gradient-boosted (XGBoost) on person-period data | interval hazard → 3/6/12-month cumulative probabilities |
| Greenness-only ablation | all the above without moisture features/targets | H1 |
Features at t0 only (no information after t0): pre-drought state (12-month anomaly means),
drought severity/duration/peak, antecedent exposure (24/48 months), anomaly at t0, valid-
observation counts, S1 VV/VH anomalies (H2), terrain (Copernicus DEM 30 m), soil (SoilGrids
250 m, flagged coarse), WorldCover class, climatology (CHIRPS mean annual rainfall).

## 5. Validation design
* **Spatial:** leave-one-district-out within pilot regions, plus buffered 10 km block CV
  (buffer 5 km) for tuning.
* **Temporal:** train on trajectories whose full follow-up ends before 2021-01; test on events
  with t0 ≥ 2021-01; straddling trajectories excluded (`temporal_split`).
* **Spatiotemporal holdout:** held-out region × post-2021 events = final test, touched once.
* **External:** Western Ghats (different climate) as distribution-shift test (if feasible).
* **Calibration set:** a separate block-held-out subset of training regions/years; never the test set.
* Metrics: integrated Brier score (IPCW), time-dependent Brier at 3/6/12 months, Harrell's and
  Uno's C, calibration curves at 3/6/12 months, ECE, PR-AUC for persistent stress (H1b),
  empirical coverage & width (H3), AURC (H3), decision utility at 5/10/20 % budgets (H4),
  runtime and memory.
* Uncertainty of metrics: spatial-block bootstrap (blocks = 10 km × event), 1,000 resamples.

## 6. Known limitations (to carry into the manuscript)
L1 Spectral recovery ≠ ecological recovery. L2 WorldCover 2020/2021 tree mask post-dates early
events (risk of conditioning on survival → bias toward recovering locations); a sensitivity
analysis will use Hansen 2000 tree cover ≥ 30 % instead. L3 CHIRPS exposure is 5 km. L4 Cloud
gaps cause interval censoring. L5 No field validation.
