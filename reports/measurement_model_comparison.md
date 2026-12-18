# Measurement-model comparison (Phase 2B §4–5)

> **Evidence types, labelled throughout:**
> - **[SYN]** synthetic experiments;
> - **[REAL-FIT]** parameters fitted on real Landsat reference windows;
> - **[REAL-OUT]** real recovery outcomes in development regions (exploratory).
>
> No result here is independently validated. The locked regions and episodes have not been touched.

**Candidate set**, fixed in `research/measurement_model_methodology.md` before any result:

| id | method |
|---|---|
| M0 | threshold-crossing intervals on observed z (Phase-2 primary; mandatory baseline) |
| M1 | running median of 3 valid observations, then M0 |
| M2 | univariate AR(1) state-space per index, quality-weighted variance, FFBS posterior |
| M3 | bivariate AR(1) state-space with correlated process and measurement errors, joint FFBS |

## 1. Pre-specified decision rule and its outcome [SYN]
- **Rule:** choose the simplest model whose base-scenario false-positive rate is ≤ 0.05 and whose interval coverage
  is ≥ 0.85, keeping the highest sensitivity among those.

  | | FP, moisture lag ≥ 2 | T coverage | sensitivity at +2 / +4 | passes rule |
  |---|---|---|---|---|
  | M0 | 0.20 | 0.38 | 0.54 / 0.62 | no |
  | M1 | 0.19 | 0.37 | 0.55 / 0.61 | no |
  | M2 | 0.005 | 0.93 | 0.17 / 0.22 | **yes (simplest)** |
  | M3 | 0.011 | 0.93 | 0.16 / 0.23 | yes |

- **By the rule, M2 is selected.** The rule was written for a correctly specified truth (φ = 0.7, independent
  processes).
- The post-hoc realistic scenario (§2) shows that **neither M2 nor M3 meets the rule's intent under data-like
  dynamics**:
  - M3's false-positive rate stays ≈ 0 only because its sensitivity is ≈ 0;
  - M2 attenuates the asymmetry and biases it towards "moisture later" (`reports/synthetic_recovery_validation.md` §3).
- This contradiction is reported as is. The rule is **not** rewritten after the fact.

## 2. What the real reference windows say about the model [REAL-FIT]
- **Source:** `reports/benchmark_v2/ssm_fitted_parameters.csv`, primary variant (Jensen + offset).
- **Fits:** 394 block × window fits on all 31 development blocks. The 12-pilot-block subset (128 fits) is shown in
  brackets where it differs.
- **M3** (median; IQR in brackets):
  - φ_G = 0.57 [0.29, 0.76], φ_M = 0.48 [0.23, 0.70];
  - process correlation ρ_q = 0.94 [0.76, 0.95]. **49% of fits sit at the 0.95 bound** (pilot 52%).
  - NDMI measurement variance at ≈ 0 (r_M < 0.01) in **23%** of fits (pilot 50%).
  - |ρ_r| ≥ 0.94 in **41%** of fits (pilot 59%).
  - converged: 97%.
- **M2:**
  - NDVI: φ = 0.52, q = 0.25, r = 0.93. **Signal share of anomaly variance 0.36** (pilot 0.14).
  - NDMI: φ = 0.50, q = 0.45, r = 0.71. Signal share 0.49 (pilot 0.58).
  - r < 0.01 in 24% (NDVI) and 37% (NDMI) of fits.
- **Reading:**
  1. Latent persistence is moderate (φ ≈ 0.5), below the φ = 0.7 of the main synthetic scenarios and above the
     realistic scenario's 0.35. The real data sit between the two synthetic regimes.
  2. The NDVI–NDMI process correlation is near 1. In practice the two indices share one latent environmental signal.
  3. The bivariate model is **weakly identified**: about half the fits put ρ_q at its bound, and many put a
     measurement variance or ρ_r at a boundary.
  4. NDVI is treated as noisier than NDMI (signal share 0.36 vs 0.49). In the synthetic realistic scenario this
     configuration makes M2 biased towards "moisture later" and makes M3 shrink the asymmetry towards 0.

## 3. Real-outcome comparison [REAL-OUT]
Full tables are in `reports/revised_h1a_results.md`. Development regions only, primary variant, k = 2:

| | M0 (bounds) | M1 (bounds) | M2 | M3 |
|---|---|---|---|---|
| drought A₂ | [−0.299, +0.099] | [−0.311, +0.106] | −0.072 [−0.163, +0.025] | −0.122 [−0.242, −0.013] |
| placebo A₂ | [−0.346, +0.201] | [−0.349, +0.215] | −0.066 [−0.172, +0.052] | −0.061 [−0.189, +0.061] |
| units (drought) | 127 | 127 | 75 | 95 |
| identical "moisture lag ≥ 2" class vs M0 | — | 0.98 | — | 0.81 |

- All four methods agree in sign: no moisture-later asymmetry.
- None separates drought from placebo windows.
- M2 and M3 lose units: M2 loses 52 drought units and M3 loses 32, because state-space fits need ≥ 12
  reference observations per pixel.
- The units retained by the state-space methods are therefore a non-random subset (more recent, better observed).
- **Expected under the synthetic results, given the real-fit regime** (direction, not magnitude):
  - M3 is shrunk towards 0;
  - M2 is shifted towards "moisture later".
  - Both real estimates are negative. A true "moisture-later" asymmetry is therefore unlikely to be hidden by the
    models. A modest "greenness-later" asymmetry cannot be excluded.
  - The drought–placebo contrast shows that this asymmetry is not drought-specific.

## 4. Conclusions for the measurement model (direct answers)
1. **Is the threshold method (M0) adequate?**
   - Not per pixel. About 20% of non-lagged pixels are called "definite ≥ 2-month lag" [SYN], and its zero-width
     intervals cover the truth 38% of the time.
   - Its **population-level Manski bounds** remain valid in every synthetic scenario without sensor bias: they
     contain the true A₂ in 57–100% of lags (86% in base, 5 of 7 lags in the realistic scenario). They are wide
     (0.16–0.58).
   - They are the most robust population summary currently available.
2. **Do the state-space models help?**
   - Yes, for per-pixel calibration under correct specification [SYN].
   - **No, for the directional population estimand under real-data-like dynamics** [SYN + REAL-FIT].
   - The real fits show the misspecification: boundary solutions, near-unit process correlation and low persistence.
3. **What would fix it?**
   - A structural recovery component, for example an episode-specific mean trajectory with index-specific timing
     parameters, estimated hierarchically across pixels.
   - Then the recovery timing is a model parameter rather than a threshold crossing of AR(1) noise.
   - This is a new model class. Per §12 it is **not** developed in this phase.
4. **Sensor bias.** No model in this set can absorb an uncorrected NDMI offset: +0.31 error in A₂ [SYN].
   Harmonisation and single-sensor contrasts remain necessary
   (`research/ndmi_harmonization_validation.md`).
