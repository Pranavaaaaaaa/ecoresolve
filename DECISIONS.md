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
