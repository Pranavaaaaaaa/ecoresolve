# Changelog

## 2026-12-17 — Session 1 (Phase 0 + Phase 1 feasibility)
- Repository initialised (git, venv, `pyproject.toml`, `CLAUDE.md`, progress files).
- Library: SPI with frozen reference; run-theory drought events; leakage-safe seasonal anomalies;
  persistence-based recovery targets with right/interval censoring and confounder truncation; joint
  recovery and discordance; discrete-time hazard expansion and horizon-consistent probabilities;
  buffered spatial block CV and straddle-excluding temporal split; provenance manifests; AOI utilities.
- Tests: 27 unit tests (all passing).
- Literature: 23/23 DOIs verified; OpenAlex corpus of 1,002 works; novelty matrix; review; bibliography
  generated from DOIs with title guards (one DOI typed from memory was wrong and was caught by the
  guard, then corrected).
- Feasibility: CHIRPS v3 SPI events for 8 districts (2000–2025); Planetary Computer inventory; WorldCover
  tree fractions; Landsat pixel-level pilot.
- Fix: PROJ/GDAL data now point at rasterio's bundled copies (machine PROJ_LIB points at an older PostGIS proj.db).

## 2026-12-17 — Session 2 (Phase 2: Tier-A pilot benchmark + descriptive H1a)
- Git: initial local commit `9d67b57` after a credentials, licence and cache audit (not pushed).
- New modules:
  - `landsat/` (C2 L2 scaling, QA_PIXEL / QA_RADSAT masks, SR valid range, Jensen 2026 harmonisation, fixed-grid extraction);
  - `recovery/intervals.py` (paired interval-censored recovery, lag bounds and classes, prevalence bounds);
  - `recovery/baseline.py` (monthly composites, origin-safe event baselines, detrending);
  - `drought/regional.py` (regional episodes);
  - origin-safe SPI and `forecast_origin`.
- Provenance manifests now store repo-relative paths.
- Data:
  - IMD 0.25° rainfall 1951–2024 (origin-safe reference);
  - GLCLUC 2000–2020 pilot strata;
  - 12-block Landsat extraction 1994–2023-10;
  - one-day side-lap harmonisation pairs (71 pairs).
- Findings: ETM+/OLI NDVI offset +0.042 → −0.002 after harmonisation, NDMI over-corrected (−0.011); 6 CHIRPS
  regional episodes of which IMD confirms 3; the single-observation impact rule fails the placebo test, so
  persistence-based impact was adopted (D-012); a SYNTHETIC experiment shows measurement noise creates spurious "definite" lags.
- Docs: SPI audit, event independence, land-cover audit, harmonisation report, interval methodology, data card,
  novelty update, revised protocol v0.2, pilot and H1a reports, RESEARCH_HANDOVER.md.
