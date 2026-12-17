# Revised experimental protocol, v0.2 (Phase 2; supersedes `manuscripts/experimental_protocol.md` v0.1)

Status: **provisional, not frozen.** The freeze happens before any reserved test data are touched and is recorded
in DECISIONS.md. Phase boundary: this version covers the Tier-A benchmark and descriptive H1a. Forecasting
sections are specified but not executed.

## 1. Research question (narrowed, D-006 and Phase-2 review)
Censoring-aware, uncertainty-calibrated forecasting of joint greenness (NDVI) and moisture-index (NDMI)
**spectral** recovery after meteorologically defined droughts in semi-arid woody landscapes of Karnataka.
Deferred: digital twin, agroforestry recommendations, neural architectures, frontend.

## 2. Datasets
| tier | period | sensors / data | role |
|---|---|---|---|
| **A (priority)** | 1994–2023 extracted (baselines from 1994; episodes 2000–2025) | Landsat 5/7/8/9 C2 L2 SR, harmonised to OLI (Jensen et al. 2026); CHIRPS v3 (retrospective episodes); IMD 0.25° (origin-safe rainfall predictors, reference 1951–2000); GLAD GLCLUC 2000–2020 (cohorts); WorldCover 2021 (descriptive only) | historical benchmark: recovery timing, temporal analysis |
| B (later) | about 2017–2025 | Sentinel-1, Sentinel-2, Landsat 8/9 | fusion experiments only; no Tier-B-only feature enters Tier A |

## 3. Study design
- **Pilot region:** Kolar + Chikkaballapura (pilot_east).
- **Sample:**
  - 12 blocks of 64 × 64 Landsat pixels, stratified by GLCLUC 2000 only (8 tree, 4 open-short-vegetation/scrub);
  - random draw (seed 20261217) with centres ≥ 8 km apart;
  - every second pixel in each direction is analysed (60 m), giving 1,024 per block.
- **Reserved, untouched until the freeze:**
  - regional episode E202311 and anything later;
  - Tumakuru + Chitradurga (pilot_central);
  - the Western Ghats external region.
- **Units of inference:** spatial blocks × regional episodes. Pixels are repeated measures.

## 4. Drought episodes (retrospective; `event_independence_report.md`)
- **Rule:** SPI-6 (CHIRPS, 1981–2010 reference) < −1 on ≥ 50% of pilot cells, merge gap 2, ≥ 2 months, onset ≥ 2000.
- **Episodes:** 6, of which 5 are used in the pilot and 1 is reserved. Product agreement with IMD is recorded per episode.
- **Sensitivity:** SPI-3/6/12 × thresholds −1/−1.5 × area 0.25/0.5/0.75 × gap 0/2/4.
- **Forecast origin:** end + merge_gap + 2 months.

## 5. Benchmark outcomes (`recovery_interval_methodology.md`)
- **Anomalies:** composite median per month; event-specific 8-year pre-onset baseline excluding earlier episodes;
  ±1-month pooling; median and MAD; spread floor 0.02.
- **Impact:** 2 consecutive valid observations with z ≤ −1 in [onset, end + 6].
- **Recovery:** first 2 consecutive valid observations with z ≥ −0.5 after the trough. Interval [L, U]; right
  censoring at 24 months, the next onset or the data end.
- **Paired lag:** D = T_NDMI − T_NDVI ∈ [L_M − U_G, U_M − L_G]. Classes: definite, ruled out, indeterminate,
  unresolved, for k = 1, 2, 3 in both directions.
- **Populations:** P0, P1, P2, P3. Every prevalence states its denominator.

## 6. Descriptive H1a analysis (exploratory, this phase)
- **Primary quantities:**
  - bounds on the share of P1 (and P0) with moisture lag ≥ k and greenness lag ≥ k;
  - bounds on the median and IQR of D;
  - the sign shares.
  These are reported pooled over woody strata, by stratum, by episode and by robust-episode subset.
- **Uncertainty:** cluster bootstrap over blocks, and over blocks × episodes.
- **Interpretation guards:**
  1. Compare with the SYNTHETIC noise-only false-positive rate at the empirical noise level.
  2. Compare the asymmetry between moisture lag and greenness lag.
  3. Compare against the placebo window.
  4. Check selection bias: complete cases vs all impacted.
  5. Report the sensitivity variants: no harmonisation, baseline expanding/5-year/detrended, recovery threshold
     −1.0 and 0.0, persistence 1 and 3, spread floor 0.05, impact −1.5, single-observation impact.
- The practical benchmark "≥ 10% of locations with lag ≥ 2 months" is reported only as a provisional practical
  marker, with its denominator. It is **not** a success criterion.

## 7. Forecasting phase (specified only; not executed)
1. **Targets:** discrete-time hazards of NDVI and NDMI recovery from the forecast origin, giving cumulative
   probabilities at 3, 6 and 12 months that are monotone by construction. Joint modelling either through a
   bivariate discrete-time model or a copula on the marginal hazards.
2. **Features at origin:**
   - origin-safe IMD SPI (1951–2000 reference) at 3, 6 and 12 months;
   - pre-origin anomaly trajectories;
   - observation density;
   - stratum at the cohort epoch;
   - terrain;
   - the evergreen-like flag.
   No CHIRPS-reference SPI, no post-origin data, no future land cover.
3. **Validation:**
   - leave-one-regional-episode-out (5 folds), block-grouped;
   - spatial block-out (district two-fold, then buffered blocks at scale-up);
   - combined hold-out.
   The final test (reserved region and episode) is used once.
4. **Metrics:**
   - time-dependent Brier and integrated Brier, C-index;
   - calibration (reliability, ECE) per held-out episode and per region;
   - empirical interval coverage per held-out region. No conformal guarantee is claimed under dependence or shift.
5. **Baselines:**
   - climatological Kaplan–Meier per stratum;
   - persistence;
   - NDVI-only hazard (to test whether NDMI adds information);
   - Cox;
   - Random Survival Forest;
   - gradient-boosted discrete-time hazard.
6. **Noise-aware model (new requirement from Phase 2):** latent-state recovery with per-index observation noise,
   compared against threshold-based targets.

## 8. Leakage controls (tested where code exists)
| leakage path | control | test |
|---|---|---|
| SPI reference after origin | `spi_origin_safe` raises; rolling reference ends at origin − 1 | `test_origin_safe_*`, `test_rolling_reference_*` |
| baseline using onset or later | `episode_baseline` uses months < onset only | `test_baseline_cannot_see_onset_or_later` |
| harmonisation fitted on held-out data | published external coefficients; local fits are diagnostic only (year-parity split) | `harmonization_diagnostics.py` |
| future land cover | cohort epoch ≤ onset year − 1; WorldCover 2021 descriptive only | code review; `historical_land_cover_audit.md` |
| termination date as feature | forecast origin = end + gap + 2 | `test_forecast_origin_*` |
| straddling trajectories | `temporal_split` excludes them | `test_hazard_and_splits.py` |
| repeated tuning on test | reserved region and episode not extracted | extraction date range ends 2023-10 |

## 9. Known limitations carried forward
- Only 5 pilot episodes, 3 of them product-robust.
- 1 informative placebo window.
- GLCLUC cannot separate natural woodland from plantations.
- NDMI harmonisation residual about −0.01.
- Monsoon observation gaps.
- Measurement noise inflates threshold-based lag classifications.
- Both CHIRPS v3 and IMD are retrospective archives.
