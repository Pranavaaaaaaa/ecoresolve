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
