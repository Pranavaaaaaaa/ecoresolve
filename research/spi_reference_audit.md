# SPI reference-period audit (Phase 2, strategist correction §3)

Status: implemented and tested 2026-12-17. Files: `src/ecoresolve/drought/spi.py`,
`src/ecoresolve/drought/events.py::forecast_origin`, `tests/test_drought.py`,
`scripts/fetch_imd_rainfall.py`, `scripts/event_independence.py`.

## 1. The problem
Phase 1 fitted the SPI gamma parameters on a fixed 1981–2010 reference (CHIRPS). For any forecast
issued before 2011, those parameters depend on rainfall that had not yet fallen. That is look-ahead
leakage for a **predictor**. It is harmless for a **retrospective description** of which months were dry.

## 2. Two explicitly separated uses (now enforced in code)

| Use | Purpose | Reference | Code | Allowed in forecast features? |
|---|---|---|---|---|
| **A. Retrospective characterisation** | define regional drought episodes as experimental units; describe severity | CHIRPS v3, fixed 1981–2010 (WMO-style 30-yr normal) | `spi(...)` | **No** |
| **B. Forecast-origin-safe predictors** | rainfall-deficit features known at the forecast origin | fixed reference ending **before** origin (`spi_origin_safe`, raises `LookAheadError` otherwise), or a rolling 30-year reference ending the month before origin (`spi_rolling_origin_safe`) | `spi_origin_safe`, `spi_rolling_origin_safe` | **Yes** |

Forecast origin for an episode (`forecast_origin`): termination is only *confirmed* after
`end_persistence` non-drought months, and the monthly rainfall arrives about one month late. So:
origin = termination + (end_persistence − 1) + latency. For regional episodes it is
end + merge_gap + 2 months (`scripts/event_independence.py`). Features for a forecast use data ≤ origin
only. The H1a descriptive analysis uses the retrospective episode end as its clock origin t0. It is
descriptive and is **not** a forecast.

### Tests added (all passing)
- `test_origin_safe_rejects_reference_beyond_origin`: a 1981–2010 reference for a 2005 origin raises `LookAheadError`.
- `test_rolling_reference_cannot_see_post_origin_or_origin_month`: multiplying all post-origin rainfall
  by 5 leaves every returned SPI value unchanged; changing the origin month's own rainfall leaves
  all earlier SPI values unchanged (the parameters are fitted strictly before the origin).
- `test_forecast_origin_after_confirmation_and_latency`: termination 1981-05 gives origin 1981-07; a
  right-censored event (no termination) has no origin.

## 3. Search for a longer, pre-2000 precipitation archive
| Candidate | Period | Resolution | Access (verified 2026-12-17) | Outcome |
|---|---|---|---|---|
| **IMD 0.25° daily gridded rainfall** (Pai et al. 2014, *MAUSAM* 65:1–18; metadata from the IMD page, paper not re-read) | 1901–2024 (page lists data to 2025) | 0.25° (~27 km) | public form at `imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html`, POST `RF25=<year>`, NetCDF-3 | **Downloaded 1951–2024**, aggregated to monthly totals (`data/intermediate/imd_rf25_monthly_bbox.npz`, git-ignored; not redistributed) |
| TerraClimate (Planetary Computer) | 1958– | ~4 km, monthly | anonymous STAC | not used: precipitation is climatologically aided interpolation anchored to WorldClim normals; kept as an alternative |
| ERA5 / ERA5-Land | 1940– / 1950– | 0.25° / 0.1° | Planetary Computer (era5-pds) | not used now: reanalysis precipitation, weaker in the tropics |
| CHIRPS v3 | 1981– | 0.05° | CHC HTTP | too short for a pre-2000 30-year reference |

**Decision (D-010):**
- Forecast-safe rainfall predictors are built from IMD with the fixed **1951–2000** reference. It ends before
  every Tier-A forecast origin (2001+), keeps a 50-year calibration period and does not shorten it.
- A rolling 30-year reference ending at origin − 1 is the alternative and is tested.
- CHIRPS 1981–2010 remains the retrospective episode definition. Its higher resolution (0.05° vs 0.25°)
  suits district-scale footprints.
- **The calibration period was not shortened.**

### Native-resolution honesty
- IMD has 11 grid cells over Kolar + Chikkaballapura, compared with 275 CHIRPS cells.
- Neither product is fine-scale. Predictors are attached to 30 m pixels by containment only and carry
  `native_resolution` metadata.

## 4. Does the reference matter? Empirical check (`data/processed/drought/imd_vs_chirps_episodes.csv`)
- Regional-mean SPI-6, 2000–2024: CHIRPS (1981–2010 reference) vs IMD (1951–2000 reference), correlation **r = 0.815**.
- With the primary episode rule (SPI-6 < −1 on ≥ 50% of cells, merge gap 2, ≥ 2 months), IMD gives the
  **same 3 episodes whichever reference it uses** (1951–2000 or 1981–2010). The reference period therefore
  does not drive episode identification here.
- What differs is the **rainfall product**. CHIRPS finds 6 episodes; IMD confirms 3 (2002–04, 2016–17,
  2018–19). It gives partial support to 2006–07 (peak dry-cell fraction 0.73 but not a 2-month run),
  weak support to 2009–10 (0.45) and none to 2023–24 (0.18).
- Every episode now carries a `product_agreement` label in `pilot_regional_episodes.csv`. H1a results are
  reported for all CHIRPS episodes and for the robust subset.

## 5. Retrospective nature of CHIRPS v3
- CHIRPS v3.0 (released 2025) is a **reprocessed archive**. Every value from 1981 to the present was
  produced in 2025 with the current algorithm, station holdings and climatology.
- A forecaster in, say, 2004 could not have had these numbers. Their errors may also differ from those
  of the real-time products of that time.
- Consequence: CHIRPS-based quantities are **retrospective covariates and event labels**. They are not a
  reproduction of information that was available in real time. The same caveat applies to the IMD
  gridded archive, whose station network changes over time.
- The forecast-origin rule above blocks *temporal* look-ahead in the reference statistics. It cannot
  undo the fact that both archives were reprocessed. This is stated as a limitation in the protocol.
  CHC documentation on v3 station inputs and latency was not re-read in this session; that is to be
  verified before manuscript use.

## 6. Remaining issues
- SPEI (TerraClimate PET) is not yet built. It is a sensitivity analysis only.
- IMD 2025 data were not downloaded (the archive analysed here ends in 2024).
- The IMD cell masks use cell centres (0.25°), so district footprints are coarse.
