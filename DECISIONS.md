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
