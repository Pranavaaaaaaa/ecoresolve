# NDMI (and NDVI) cross-sensor harmonisation validation: ETM+ vs OLI (Phase 2B)

**Status:** Part A (near-coincident pairs) is complete. Part B (single-sensor reconstructions of the benchmark
episodes) is in §6, with results in `reports/revised_h1a_results.md`.
**Code:** `scripts/ndmi_harmonization_validation.py`.
**Outputs:**
- `data/processed/harmonization_v2/` (candidates, residual strata, pair-level bias, calibration-only fits);
- `figures/ndmi_harmonization_validation.png`.
Pixel pairs are cached, git-ignored, in `data/intermediate/harmonization_v2/`.
**Reference:** Jensen et al. 2026, doi:10.1088/1748-9326/aec6b3, Table 1 (read in Phase 2).

## 1. Design (fixed before fitting; DECISIONS D-018)
- **Data:**
  - one-day side-lap ETM+/OLI pairs, scene cloud ≤ 40%, 2014–2022, development regions only;
  - 30 pairs drawn per region, of which 85 were usable (Eastern Dry 29, Central Dry 28, North-Eastern Dry 28);
  - 762,867 pixel pairs after 3 × 3 thinning (90 m). Both pixels are clear, unsaturated, with SR in (0, 1].
- **Per pixel:** red/NIR/SWIR1 surface reflectance for both sensors, raw and Jensen-harmonised indices, location,
  a cross-track view-angle proxy for each sensor, and both scene sun elevations.
- **Pair seasons:**
  - mostly dry and post-monsoon: Jan–May 56 pairs, Oct–Dec 22, Jun–Sep 7;
  - monsoon behaviour is therefore weakly constrained.
- **Split:**
  - CALIBRATION = Eastern + Central Dry, odd years;
  - validation sets: **T** (same regions, even years: temporal transfer), **G** (North-Eastern Dry, odd years:
    geographic transfer), **GT** (North-Eastern Dry, even years: both).
- **Candidates:**
  - raw;
  - Jensen (NDVI I-P3; NDMI from band-P3 NIR/SWIR1);
  - local index-level linear fit on raw ETM+;
  - Jensen + a local constant offset;
  - local reflectance-level linear fits per band, then the index.
  - Local fits use calibration pixels only. No recovery outcome was consulted.
- **Assessment unit:** the pair (cluster). Mean pair-level bias (OLI − corrected ETM+) with a pair-bootstrap 95% CI.

## 2. Results: bias by validation set (mean pair-level OLI − corrected ETM+; 95% CI)
| candidate | NDMI calibration | NDMI T | NDMI G | NDMI GT | NDVI T | NDVI G | NDVI GT |
|---|---|---|---|---|---|---|---|
| raw | +0.019 [0.013, 0.025] | +0.013 [0.004, 0.022] | +0.024 [0.018, 0.030] | +0.014 [0.006, 0.023] | +0.050 | +0.056 | +0.053 |
| **Jensen 2026** | **−0.011** [−0.016, −0.005] | **−0.015** [−0.025, −0.006] | −0.004 [−0.011, 0.003] | **−0.013** [−0.022, −0.005] | +0.007 | +0.015 | +0.013 |
| local index-level linear | 0.000 | −0.005 [−0.015, 0.004] | +0.007 [0.000, 0.013] | −0.002 [−0.011, 0.006] | +0.005 | +0.011 | +0.008 |
| **Jensen + local offset (−0.0105 NDMI, +0.0040 NDVI)** | 0.000 | −0.005 [−0.014, 0.004] | +0.007 [−0.000, 0.013] | −0.002 [−0.011, 0.006] | +0.002 | +0.011 | +0.008 |
| local reflectance-level linear | +0.004 | −0.000 [−0.011, 0.010] | +0.010 [−0.002, 0.020] | −0.003 [−0.016, 0.008] | +0.009 | +0.008 | −0.002 |

Pixel RMSE of NDMI is 0.039–0.055 for every candidate. Most of it is pixel-level scatter: one-day surface change,
registration and BRDF. It is not bias.

- **The Jensen NDMI over-correction is replicated** in three of four sets, on new pairs and in new regions:
  harmonised ETM+ NDMI is 0.011–0.015 too high relative to OLI. This confirms the Phase-2 finding
  (−0.011 pairs; −0.017 in same-month benchmark composites).
- **A calibration-only constant offset on top of Jensen removes most of the bias.** Its residuals in T, G and GT
  (−0.005, +0.007, −0.002) have 95% CIs that include 0 or touch it.
  - The index-level linear fit performs the same.
  - The reflectance-level fit has the smallest mean bias in T but the widest CIs and the largest pixel scatter
    (pixel MAD 0.039 vs 0.031).
- **Selection rule, stated before any recovery analysis used it:**
  - minimise the maximum |bias| across T/G/GT, provided pixel RMSE is not worse than Jensen's;
  - ties go to the simpler correction;
  - result: **Jensen + local offset** (max |bias| 0.0069; index-linear 0.0068 is a tie; reflectance-level 0.0096).
  - Recorded in DECISIONS D-018. **It is the Phase-2B primary data variant.**

## 3. Residual bias is not a constant (why one offset is not enough)
Validation pixels; pair-mean bias of NDMI after correction.

| stratum | Jensen | Jensen + offset | reflectance-level |
|---|---|---|---|
| NDMI (mean of both sensors) ≤ −0.2 (very dry) | −0.018 | −0.007 | −0.025 |
| −0.2 … −0.1 | −0.017 | −0.006 | −0.012 |
| −0.1 … 0 | −0.016 | −0.006 | −0.006 |
| 0 … 0.1 | −0.005 | +0.005 | +0.016 |
| 0.1 … 0.2 | +0.012 | +0.022 | +0.045 |
| > 0.2 (wet / dense canopy) | +0.031 | +0.042 | +0.078 |
| dry season Jan–May | −0.016 | −0.006 | −0.008 |
| post-monsoon Oct–Dec | −0.005 | +0.006 | +0.020 |
| 2013–2016 | −0.003 | +0.007 | +0.011 |
| **2017–2022 (ETM+ orbit drift)** | **−0.018** | −0.008 | −0.005 |
| sun elevation OLI − ETM+ > 4° | −0.027 | −0.016 | −0.017 |

Points to note:
1. **Magnitude dependence.** After any constant correction, residual bias changes sign along the NDMI gradient:
   negative for dry or sparse surfaces, positive for wet or dense canopies.
   - Bins use the mean of both sensors to limit regression-to-the-mean. Some attenuation from errors in variables
     remains, so the slope of this dependence is partly a statistical artefact.
   - The sign change itself appears in all candidates.
   - Drought troughs (low NDMI) and recovered states (higher NDMI) therefore carry **different** residual biases.
     A merged ETM+/OLI series can shift apparent recovery timing even after correction.
2. **Era and geometry dependence.**
   - The over-correction is concentrated in 2017–2022 (Jensen −0.018 vs −0.003 in 2013–2016).
   - In those years ETM+ drifted to earlier overpass times: the median sun-elevation difference OLI − ETM+ is
     +0.7° after 2017, against −0.1° before, and the largest differences reach 20°.
   - The 2016–17 and 2018–19 episodes recover in exactly this period.
3. **Season.** Jun–Sep has only 7 pairs, so monsoon harmonisation is essentially unvalidated.

## 4. Limitations of applying published coefficients here
- **Jensen et al. calibration domain:** CONUS, 3.26 M growing-season pairs, coefficients for ETM+ → OLI.
- **Our domain:** semi-arid India, dominated by the dry season.
- NDMI was not a published index correction. We build it from the published NIR and SWIR1 band corrections, so
  errors in both bands propagate into the ratio.
- TM is assumed to behave like ETM+. Phase-2 TM-vs-ETM+ pairs showed +0.003 NDMI, so this is reasonable but not
  validated against OLI directly.
- OLI-2 ≈ OLI (Phase 2: −0.003).

## 5. Decision: what the merged series may and may not be used for
- **Allowed:** descriptive recovery outcomes on the merged series using the **Jensen + offset** variant, with the
  Jensen and raw variants as sensitivity brackets. The residual-bias uncertainty is ±0.01 NDMI, about ±0.2–0.4 z
  at typical spreads.
- **Not allowed without single-sensor confirmation:** any **directional** claim about NDMI-vs-NDVI timing in
  episodes whose baseline and recovery span different sensors, i.e. the 2016–17 and 2018–19 episodes, where the
  baseline is ETM+/OLI and recovery is OLI/ETM+-drift.
  - For those episodes, comparative analyses are restricted to **single-sensor** series (ETM+-only, OLI-only), and
    to their **sampling-matched** versions, which keep only months observed by both sensors.
  - This follows the strategist's fallback rule. It reflects that the merged series is not homogeneous enough for
    directional inference at the 0.01 level.
- **Propagation:** recovery outcomes are reported for every variant. The spread across variants is part of the
  reported uncertainty (`reports/revised_h1a_results.md`).

## 6. Part B: single-sensor reconstructions (benchmark episodes)
- **Variants:** `etm_only`, `oli_only` (OLI + OLI-2), and their `_matched` versions. Each variant has its own
  baselines (same rule: 8 years before onset; ≥ 4 values per pooled calendar month), its own z, and its own
  state-space parameters.
- **Restrictions:**
  - OLI-only is evaluated for episodes with onset ≥ 2016, because it needs about 3 years of OLI baseline.
  - ETM+-only for onsets ≥ 2003.
- **Sampling:** single-sensor series differ in observation density. ETM+ SLC-off gives about 22% fewer valid
  pixels and an 8-day phase offset. The matched variants control for this at the cost of power.
- **Results:** `reports/revised_h1a_results.md` §4.
