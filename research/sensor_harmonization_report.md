# Landsat cross-sensor harmonisation report (Phase 2, §5)

Code: `src/ecoresolve/landsat/{qa,harmonize,extract}.py` (tests: `tests/test_landsat.py`).
Diagnostics: `scripts/harmonization_diagnostics.py` produces `reports/harmonization/harmonization_summary.json`,
`data/processed/harmonization/{pairs.csv,etm_oli_pair_means.csv}` and
`figures/harmonization_etm_oli_pairs.png`. The same-month L8-vs-L7 check per benchmark block is in
`reports/benchmark/sensor_same_month_L8_vs_L7.csv`.

## 1. Verified product facts (Collection 2 Level-2 SR)
Source: Planetary Computer STAC item metadata (`raster:bands`, `classification:bitfields`) for LT05, LE07,
LC08 and LC09 items, read 2026-12-17. The USGS C2 SR web page returned an empty HTTP 202 to our fetcher,
so the values come from the distributor's metadata, not the USGS page. This is to be cross-checked against
the USGS Product Guide when it is accessible.

| item | value |
|---|---|
| scale / offset | SR = DN × 2.75e-5 − 0.2; nodata DN = 0 (uint16) |
| valid range used | 0 < SR ≤ 1.0 (USGS valid DN 7273–43636). Values outside it are masked. *Finding:* without this mask, 147 ETM+ pixels with SWIR1 > 1 made the cubic band harmonisation diverge (NDMI ≈ −8) |
| red / NIR / SWIR1 | TM & ETM+: B3 / B4 / B5; OLI & OLI-2: B4 / B5 / B6 |
| QA_PIXEL bits masked | 0 fill (includes ETM+ SLC-off gaps), 1 dilated cloud, 2 cirrus, 3 cloud, 4 cloud shadow, 5 snow, 7 water |
| QA_RADSAT | bit (band − 1) for the band in use; 11 = terrain occlusion. Saturated red/NIR/SWIR1 is masked |
| SLC-off (L7 after 2003-05-31) | the gaps are fill, so they are masked as missing; **never interpolated** |

## 2. Harmonisation source
- Jensen et al. (2026), *Environ. Res. Lett.* 21:234033, doi:10.1088/1748-9326/aec6b3 (CC BY 4.0). Table 1 was read
  and transcribed verbatim into `harmonize.py`. It was cross-checked against the Climate Engine harmonisation page
  (same third-order coefficients; Climate Engine also applies the ETM+ coefficients to TM).
- Roy et al. (2016), doi:10.1016/j.rse.2015.12.024, was **not read in full**: PMC served a reCAPTCHA, NCBI efetch
  returned front matter only and Europe PMC returned HTTP 500. Its coefficients target pre-Collection-2
  products and were not used. Access level: metadata/front matter. To retry via institutional access (B-3).
- Jensen et al. facts that constrain our use:
  - fitted on CONUS ETM+/OLI pixel pairs one day apart, April–October 2013–2021;
  - the authors intend the coefficients for growing-season CONUS use and recommend local validation;
  - no NDMI coefficients; TM and OLI-2 not evaluated.

**Policy:**
- NDVI uses index-level cubic (I-P3), which has the lowest error in their Table 1.
- NDMI is computed from band-level cubic (B-P3) corrected NIR and SWIR1.
- The corrections apply to TM and ETM+; OLI and OLI-2 are left unchanged.

## 3. Regional evaluation (Kolar–Chikkaballapura, our data)
- **Design:**
  - one-day-apart acquisitions in the side-lap of WRS-2 paths 143/144;
  - both pixels clear and unsaturated with SR in 0–1;
  - thinned to every third row and column (90 m);
  - 25 randomly drawn pairs per sensor combination from all qualifying pairs: 480 ETM+/OLI, 229 TM/ETM+, 201 OLI/OLI-2;
  - pairs with < 50 common clear pixels are dropped.
- Differences are later sensor minus earlier sensor. The table gives pixel-level mean / median / RMSE; n = pixels.

| comparison | pairs | pixels | NDVI raw | NDVI Jensen I-P3 | NDVI Jensen I-Lin | NDMI raw | NDMI Jensen B-P3 | NDMI Jensen B-Lin |
|---|---|---|---|---|---|---|---|---|
| OLI − ETM+ | 24 | 202,391 | **+0.042** / +0.038 / 0.069 | **−0.002** / −0.005 / 0.055 | +0.007 / +0.001 / 0.056 | **+0.017** / +0.018 / 0.057 | **−0.011** / −0.013 / 0.054 | −0.010 / −0.012 / 0.054 |
| ETM+ − TM | 22 | 216,245 | −0.001 / −0.003 / 0.047 | (TM and ETM+ get the same correction: −0.001) | | +0.003 / +0.002 / 0.053 | | |
| OLI-2 − OLI | 25 | 372,469 | −0.004 / −0.003 / 0.061 | (identity) | | −0.003 / −0.002 / 0.057 | | |

Pair-level (cluster) view, median of per-pair medians [IQR]:
- ETM+→OLI NDVI raw +0.040 [0.032, 0.062];
- ETM+→OLI NDMI raw +0.019 [0.007, 0.027];
- TM→ETM+ NDVI −0.001 [−0.012, 0.004];
- OLI→OLI-2 NDVI −0.004 [−0.014, 0.002].
- After I-P3 the pair-mean NDVI difference has a 95% bootstrap CI over pairs of [−0.005, +0.019].

Dry season (Jan–May; most clear pairs fall here):
- NDVI raw +0.036 becomes −0.007 after correction;
- NDMI raw +0.020 becomes −0.013.

Independent check on the benchmark blocks (same-month L8 vs L7 monthly composites, 2013-04 to 2022-12;
block B00, 35,696 pixel-months):
- NDVI L8 − L7 median raw **+0.045**, harmonised **+0.003**;
- NDMI raw **+0.017**, harmonised **−0.008**.
- **All 12 blocks** (549,112 pixel-months; median of block medians): NDVI raw +0.041 → harmonised −0.002;
  NDMI raw +0.013 → harmonised **−0.017** (dry season −0.020, wet season −0.003). The NDMI over-correction is
  larger in the benchmark than in the pair test. It is a candidate artefact for apparent post-2013 NDMI delays
  (`reports/h1a_preliminary_analysis.md` §4.5).

### Findings
1. **ETM+ vs OLI is the only material sensor discontinuity.**
   - In the raw data OLI NDVI is about +0.04 higher. This has the same order of magnitude as the published CONUS
     difference: Jensen et al. report a mean difference of −0.0314 for uncorrected NDVI, which we read as ETM+ − OLI.
     The sign convention is to be confirmed when the full text is re-read.
   - Jensen I-P3 removes it to within ±0.005 in our region.
2. **TM ≈ ETM+ and OLI ≈ OLI-2** to within 0.005 in both indices. Applying the ETM+ coefficients to TM
   (the Climate Engine practice) is supported locally for NDVI and NDMI.
3. **NDMI is over-corrected by the band-level coefficients.**
   - The residual is about −0.011, against a raw bias of +0.017.
   - A **local** additive offset, fitted on odd-year calibration pairs (median of pair medians +0.024), did no
     better on even-year evaluation pairs (−0.010): the offset varies between pairs.
   - Across pairs the 95% CI of the raw NDMI pair-mean difference is [−0.021, +0.022].
   - **Decision (D-009):** keep the published Jensen B-P3 NDMI correction as primary, because it has no local
     fitting and therefore no leakage. Run uncorrected NDMI as a sensitivity variant (`no_harmonisation`). A residual
     NDMI level error of about 0.01 across the 2013 transition is documented. That is roughly 0.2 baseline
     standard deviations, and the anomaly spread floor is 0.02.
4. **Temporal variation is preserved.**
   - The cubic transforms are strictly monotone over the valid range (unit test), so within-sensor rankings and
     the timing of threshold crossings are unaffected apart from the level shift.
   - The OLI/ETM+ dispersion ratio for NDVI is 1.066 raw and 1.055 after I-P3, so variance is not compressed.
5. **Leakage control.**
   - No locally fitted coefficient is used in the benchmark.
   - The local fit was a diagnostic only, with calibration and evaluation separated by year parity.
   - Because the published coefficients are external, no held-out data enter them.

## 4. How the residual discontinuity is handled downstream
- Anomalies are computed against **event-specific pre-onset baselines** (8 years).
- For E201610 and E201809 the baseline (2008–2016 / 2010–2018) straddles the April 2013 OLI start, so any
  residual level error enters the baseline median:
  - the baseline mixes ETM+ (harmonised) with OLI;
  - the recovery period is OLI-dominated (with L7 until 2022).
- The `no_harmonisation` variant brackets this effect, and both variants are reported in the H1a sensitivity table.
- Monthly composites take the median of all clear observations across sensors. Per month, the block-level sensor mix
  is recorded (`reports/benchmark/observation_availability.parquet`).
- After 2017, L7's drifting orbit moved its acquisition time later. That is a further unmodelled source of L7–L8
  difference, documented but not corrected.

## 5. Limitations
- Only 25 pairs per combination were evaluated, all from 2 WRS paths. Clear pairs are concentrated in the
  dry season (23 of 24 used ETM+/OLI pairs fall in October–May, 13 in January–May; only one is from the monsoon, August).
- Two ETM+/OLI pairs (2023-04-01, 2018-11-29) show large differences (NDVI +0.15 / +0.13), consistent with
  residual haze or surface change. They are retained; the medians are robust to them.
- The coefficients were fitted on CONUS land cover. Semi-arid Indian scrub and plantations are outside their
  training distribution, and this local evaluation is the only evidence of transferability.
- Sentinel-2 harmonisation for Tier B is not addressed (Tier B is deferred).
