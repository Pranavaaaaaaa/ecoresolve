# Project status — 2026-12-17 (end of session 1)

**Phase:** 0 (novelty audit) complete at abstract level; 1 (data feasibility) pilot complete.
**Gate verdict:** see `research/research_readiness.md`. The 2013–2025 scope fails the event-count
criterion; a 2000–2025 Landsat-based design is recommended and awaits PI confirmation.

## Verified so far
- All 23 supplied DOIs are real and match their papers (7 titles were truncated).
- The greenness–moisture divergence phenomenon is already reported. ECORESOLVE's defensible novelty
  is narrower: censoring-aware *forecasting*, calibrated under geographic shift, and a Karnataka benchmark.
- CHIRPS v3 SPI-6: ~4–5 regionally synchronous drought episodes in 2013–2025 (2014, 2016–17, 2018–19,
  2023–24, weak 2020); ~9 when extended to 2000.
- Planetary Computer gives anonymous access to Landsat C2 L2 (2000s onward), S2, S1, MODIS and WorldCover.
  HLS is complete there only from 2020.
- Tree cover in the pilot districts: 4–21 % (WorldCover 2021), including plantations and orchards.
- Landsat pixel pilot (4 sites): 72–86 % of months usable in 2013–2025 (46–61 % in 2000–2012); Jun–Sep
  mostly missing. Two sites look like evergreen plantations/orchards; there is a level shift between the L7 and L8 eras
  (sensor bias and/or trend), so harmonisation and a trend-aware reference are required.

## Code
`src/ecoresolve`: drought (SPI, events), preprocessing (anomalies), recovery (targets, censoring,
discordance), models (discrete-time hazard utilities), evaluation (spatial/temporal splits), geospatial
(AOIs), provenance. 30 unit tests pass.

## Waiting on PI
B-1 GEE authorisation · B-3 full texts · B-5 scope decisions (shrub scope, discordance threshold,
temporal pivot) · B-6 Earthdata (optional).
