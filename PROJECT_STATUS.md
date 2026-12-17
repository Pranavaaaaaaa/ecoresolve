# Project status: 2026-12-17 (end of session 2, Phase 2)

**Phase:** 2 (Tier-A historical benchmark + descriptive H1a) is **complete at pilot scale** and stopped at the
phase boundary. Awaiting the strategist's review (see `RESEARCH_HANDOVER.md`).

## Where we are
- Phase 0/1 accepted provisionally with corrections; the strategist's decisions are recorded in DECISIONS D-009…D-016.
- **SPI leakage fixed:**
  - retrospective (CHIRPS 1981–2010) and forecast-origin-safe (IMD 1951–2000, rolling) SPI are separated in code and tested;
  - the IMD 0.25° archive 1951–2024 is obtained.
- **Episodes:**
  - 6 regional episodes in 2000–2025 for Kolar + Chikkaballapura; 3 are confirmed by IMD;
  - E202311 and later are reserved;
  - the count is 2–11 depending on definition.
- **Harmonisation:**
  - Jensen et al. 2026 coefficients validated regionally: NDVI is fixed (+0.041 → −0.002);
  - NDMI is over-corrected (−0.011 to −0.017);
  - TM ≈ ETM+ and OLI ≈ OLI-2.
- **Historical land cover:**
  - GLCLUC 2000–2020 strata; natural vs planted is not identifiable;
  - scrub is poorly defined. WorldCover's shrubland mostly corresponds to GLCLUC dense short vegetation;
  - open short vegetation lost 37–50% of its pixels by 2020, which is the survivorship risk.
- **Benchmark:**
  - 12 blocks × 1,024 pixels, 1994–2023 Landsat, 5 episodes, 11 definition variants;
  - 9,505 woody pixel-episodes with paired interval-censored recovery.
- **H1a (exploratory):**
  - discordance in both directions, of similar magnitude: moisture lag ≥ 2 mo [21%, 35%] vs greenness lag ≥ 2 mo
    [19%, 33%] of both-impacted woody pixels;
  - only modestly above a SYNTHETIC noise-only rate of about 16%;
  - strongly stratum-, episode- and district-specific; the direction is not robust to definitions.
- **Key methodological finding:** measurement noise (about 0.55 z) makes threshold-based recovery lags unreliable.
  A noise-aware latent recovery model is needed before forecasting.

## Code and tests
- `src/ecoresolve`: drought (SPI incl. origin-safe, events, regional episodes), landsat (QA, harmonisation,
  extraction), recovery (targets, intervals, baselines), preprocessing, models, evaluation, geospatial, provenance.
- **59 unit tests pass** (30 from session 1 + 29 new).

## Waiting on humans
- B-3 full texts (Valappil 2026 first).
- B-7 IMD data terms.
- B-8 natural vs planted tree map.
- B-2 field partners.
- B-1/B-6 are unchanged and not needed now.
