# Revised H1a results (Phase 2B): EXPLORATORY, development regions only

> **Status of the evidence.**
> - Real Landsat observations, analysed in **development** regions: Eastern Dry (Kolar, Chikkaballapura), Central
>   Dry (Tumakuru, Chitradurga) and North-Eastern Dry (Ballari, Koppal, Kalaburagi).
> - These results are **exploratory**, and none of them is independently validated.
> - The locked regions (Northern Dry, Raichur, Davanagere, Western Ghats) and all outcomes from 2023-06 onward were
>   not extracted or inspected.
> - "Recovery" means **spectral recovery** of standardised NDVI/NDMI anomalies relative to an 8-year pre-onset
>   baseline. It is not ecological recovery.
>
> **Reproduce:**
>
> ```
> python scripts/revised_h1a_analysis.py --blocks all --draws 100 --jobs 10   # about 5 h on 10 cores
> python scripts/summarise_revised_h1a.py
> ```
>
> **Tables:** `reports/benchmark_v2/h1a_v2_*.csv`. **Figure:** `figures/revised_h1a_asymmetry.png`.
> **Outcomes (primary variant):** `data/processed/benchmark_v2/outcomes_v2_primary.parquet`.

## 1. Question and estimands
- **Revised question (strategist §3):** can measurement-aware, censoring-aware modelling distinguish genuine
  differences in spectral recovery from sensor bias, observation noise and irregular sampling?
- **Estimands** are per unit (block × episode window), then averaged over units:
  - π⁺_k = P(moisture lag ≥ k), π⁻_k = P(greenness lag ≥ k), and asymmetry **A_k = π⁺_k − π⁻_k**;
  - denominator: P1 pixels (woody, baseline available, both indices impacted);
  - lag D = T_NDMI − T_NDVI, with A > 0 meaning moisture recovers later.
- **Methods:**
  - M0: threshold intervals, reported as **Manski bounds**;
  - M1: median-3 smoothing, then M0;
  - M2 and M3: univariate and bivariate state-space models, reported as posterior means.
- **Uncertainty:** block, cluster and **pigeonhole (block × drought-cluster) bootstrap**, 2,000 replicates.
  The pigeonhole interval is reported because it is the most conservative.
- The 10% prevalence marker and the "moisture later" assumption are retired (D-017/strategist §3).

## 2. Data and denominators
| | drought windows | placebo windows |
|---|---|---|
| blocks × windows analysed | 31 blocks; 13 episodes in 9 regional clusters | 30 blocks; 17 placebo windows in 11 years |
| all pixels in windows | 219,136 | 206,848 |
| P0: woody with baseline | 144,600 | 115,250 |
| impacted, NDVI | 71,271 (49.3% of P0) | 19,440 (16.9%) |
| impacted, NDMI | 54,349 (37.6%) | 20,154 (17.5%) |
| **P1: both impacted** | **44,750 (30.9%)** | **11,301 (9.8%)** |
| P2: both recovered within follow-up | 40,061 | 9,647 |
| P1 with any right-censoring | 11,760 (26% of P1) | 3,479 (31%) |
| converted (GLCLUC) by the next epoch | 4,048 (2.8% of P0) | 2,297 (2.0%) |
| analysis set: units with ≥ 10 P1 pixels and ≥ 12 months of follow-up (M0) | 127 units, 40,878 P1 | 95 units, 11,124 P1 |

- **Positive control:**
  - Rainfall-defined drought windows produce **3.2× the joint-impact rate** of placebo windows (30.9% vs 9.8%).
  - The impact definition therefore responds to meteorological drought.
- **Negative control:**
  - About 10% of woody pixels are still "jointly impacted" in non-drought windows.
  - One placebo window, Eastern Dry P200409, has > 50% joint impact in 9 of 14 blocks.
    - Candidate explanation, untested: carry-over from the 2002–03 drought.
    - It is kept, as the placebo protocol requires.
  - This is the **false-disturbance rate** of the z ≤ −1 rule. Every drought-window prevalence must be read against it.
- **Skipped state-space fits:** 333 block × window × variant combinations had no pixel with ≥ 12 reference
  observations. 44 of these are in the primary variant (`reports/benchmark_v2/ssm_skipped_windows.csv`), mostly
  pre-2000 windows and ETM+-only matched series.
  - In those combinations the state-space methods have fewer units than M0. The denominators are reported per
    method.

## 3. Overall asymmetry (primary variant: Jensen + calibration offset; k = 2 months)
| method | kind | units / clusters | P1 pixels | π⁺₂ | π⁻₂ | **A₂** | 95% pigeonhole CI |
|---|---|---|---|---|---|---|---|
| M0 | drought | 127 / 9 | 40,878 | [0.143, 0.335] | [0.236, 0.442] | **[−0.299, +0.099]** (bounds) | — |
| M0 | placebo | 95 / 11 | 11,124 | [0.142, 0.409] | [0.208, 0.488] | [−0.346, +0.201] (bounds) | — |
| M2 | drought | 75 / 9 | 17,559 | 0.279 | 0.351 | **−0.072** | [−0.163, +0.025] |
| M2 | placebo | 56 / 10 | 5,527 | 0.271 | 0.337 | −0.066 | [−0.172, +0.052] |
| M3 | drought | 95 / 9 | 26,658 | 0.140 | 0.262 | **−0.122** | [−0.242, −0.013] |
| M3 | placebo | 87 / 11 | 9,856 | 0.178 | 0.238 | −0.061 | [−0.189, +0.061] |

At k = 1 and k = 3 the pattern is the same:
- M0 A₁ bounds [−0.327, +0.088], A₃ [−0.265, +0.098];
- M2 −0.092 / −0.056;
- M3 −0.168 / −0.101.

**Findings:**
1. **No method supports "moisture recovers later" at the population level.** All point estimates are ≤ 0. The M0
   identification bounds include 0 but lie mostly below it.
2. **Drought windows are not distinguishable from placebo windows:**
   - drought minus placebo: M2 −0.006; M3 −0.061;
   - the confidence intervals overlap almost completely.
   - The mild "greenness later" tendency is therefore **not drought-specific**. It is a property of how the two
     indices revert after any excursion below −1 z.
3. **The M3 interval excludes 0 for drought** ([−0.242, −0.013]). Its directional estimate is nevertheless **not
   interpretable**: the synthetic realistic scenario shows that M3 cannot recover A under these fitted dynamics
   (`reports/synthetic_recovery_validation.md` §3).
4. **M2 should be biased towards "moisture later"**, because the NDVI signal share (0.36) is below the NDMI share
   (0.49) in the 31-block fits. Its negative estimate is therefore, if anything, conservative.
5. **Robustness to leaving one drought cluster out:**
   - M2 A₂ stays within [−0.083, −0.063] and M3 within [−0.137, −0.106];
   - no single drought cluster drives the result.

## 4. Sensor and harmonisation controls (k = 2, drought windows)
| variant | M0 bounds | M3 A₂ [95% CI] | units / clusters |
|---|---|---|---|
| Jensen + offset (primary) | [−0.299, +0.099] | −0.122 [−0.243, −0.021] | 95 / 9 |
| Jensen (published) | [−0.276, +0.124] | −0.104 [−0.232, −0.005] | 95 / 9 |
| raw, unharmonised (M0 only) | [−0.253, +0.138] | — | 126 / 9 |
| ETM+-only | [−0.441, +0.288] | −0.122 [−0.244, −0.028] | 85 / 7 |
| OLI-only | [−0.434, +0.202] | −0.102 [−0.216, +0.000] | 51 / 2 |
| ETM+-only, sampling-matched | [−0.535, +0.337] | −0.030 [−0.161, +0.119] | 19 / 3 |
| OLI-only, sampling-matched | [−0.601, +0.528] | −0.102 [−0.260, +0.124] | 20 / 2 |

- **Single-sensor series give the same sign** as the merged series. The merged result is not an artefact of the
  ETM+→OLI transition.
- In the sampling-matched 2016+ comparison, the ETM+ series is closer to 0 (−0.03) than the OLI series (−0.10).
  - The difference lies within the uncertainty.
  - It involves 2–3 clusters only, so it cannot be resolved.
- **The harmonisation choice moves the directional estimate:**
  - raw → Jensen → Jensen + offset shifts the M0 lower and upper bounds by about −0.04 each;
  - the M3 estimate shifts by −0.02 between Jensen and Jensen + offset.
  - Jensen and Jensen + offset differ only by calibration offsets on TM/ETM+ (NDMI −0.0105, NDVI +0.0040 index
    units). Index-level corrections of that size therefore move A by about 0.02.
  - **A directional asymmetry smaller than about 0.05 cannot be attributed to vegetation** without better
    harmonisation.

## 5. Heterogeneity (k = 2)
**By region, drought windows:**

| region | M0 bounds | M2 | M3 [95% CI] |
|---|---|---|---|
| Central Dry | [−0.278, +0.180] | −0.001 | −0.004 [−0.147, +0.108] |
| Eastern Dry | [−0.264, +0.011] | −0.069 | −0.139 [−0.301, +0.020] |
| North-Eastern Dry | [−0.374, +0.204] | −0.135 | −0.173 [−0.341, −0.049] |

**By observable vegetation stratum, drought windows (placebo in brackets):**

| stratum | P1 pixels | M0 bounds | M3 A₂ [95% CI] |
|---|---|---|---|
| tall_tree | 11,970 | [−0.154, +0.217] ([−0.389, +0.221]) | +0.047 [−0.053, +0.159] (placebo +0.017) |
| dry_season_green_woody | 2,704 | [−0.144, +0.270] ([−0.250, +0.399]) | +0.056 [−0.052, +0.158] (placebo +0.053) |
| uncertain_mixed | 24,598 | [−0.308, +0.094] ([−0.348, +0.181]) | −0.124 [−0.242, −0.025] (placebo −0.068) |
| **probable_short_woody** (open short vegetation; exploratory scrub) | 1,232 | **[−0.524, −0.194]** ([−0.594, −0.036]) | **−0.358 [−0.585, −0.158]** (placebo −0.365) |
| other_tree | 25 | not interpretable | — |

- The only **identified** directional result is in **open short vegetation**: greenness recovers later than the
  moisture index.
  - The M0 bounds exclude 0, and M2 (−0.324) and M3 agree.
  - **It appears equally in placebo windows** (M0 bounds [−0.594, −0.036]; M3 −0.365).
  - So it describes how NDVI and NDMI behave in sparse, soil-influenced canopies after any anomaly, not a
    drought-recovery property.
  - Soil-background effects on NDVI vs NDMI and grass phenology are candidate explanations. **Not tested.**
- **Tree-dominated strata** (tall tree, dry-season-green woody) lean slightly towards "moisture later" (+0.05).
  - The bounds and CIs include 0.
  - Placebo windows show a similar value for dry-season-green woody (+0.053).
  - This is not evidence of a moisture-later recovery in trees.
- The overall negative A is largely a composition effect: uncertain_mixed (60% of P1) plus open short vegetation.

**By episode (M0 bounds, drought):**
- 2 of 13 episodes have bounds entirely below 0: Eastern Dry E200208 [−0.309, −0.046] and E201809 [−0.220, −0.047].
- None has bounds entirely above 0.
- Placebo windows show the same mix: 4 of 17 entirely below 0 and 1 entirely above (NE Dry P200908 [+0.130, +0.590]).
- Episode-level directions are not more extreme than placebo directions.

**By episode class:**
- consensus (CHIRPS + IMD): M3 −0.100 [−0.248, +0.037];
- CHIRPS-only: −0.149 [−0.283, −0.005].
- The two event definitions do not lead to different conclusions.
- IMD-only episodes contribute no unit with ≥ 12 months of follow-up in these blocks.

## 6. Method agreement and relapse
- **Identical "moisture lag ≥ 2" pixel class:**
  - M0 vs M1 0.98, M2 vs M3 0.89, M0 vs M3 0.81.
  - Most disagreement is M0 calling definite lags that M3 calls indeterminate. This is consistent with M0's
    synthetic false-positive rate of about 0.20.
- **Relapse after recovery (M0):**
  - original single-observation flag: 66% (NDVI) and 64% (NDMI) of recovered pixels in drought windows, and 73%
    in placebo windows;
  - persistent rule (D-021): 32% / 31% in drought and 33% / 38% in placebo.
  - The single-observation flag was mostly noise.
  - The persistent rule still gives placebo rates **at or above** drought rates. "Relapse" is therefore not a
    drought-specific phenomenon at this observation density.

## 7. Comparison with Phase 2 (pilot, threshold method)
- Phase 2 reported "moisture lag ≥ 2" in [21%, 35%] vs "greenness lag ≥ 2" in [19%, 33%] of both-impacted woody
  pixels, and called the direction "not robust".
- The expanded benchmark with population estimands confirms:
  - **no moisture-later pattern**;
  - a weak greenness-later tendency that also appears in placebo windows.
- The Phase-2 per-pixel "definite lag" counts should be treated as **mostly noise**. The synthetic M0
  false-positive rate is about 0.20 per direction.

## 8. Answer to the revised question (exploratory)
- **Sensor bias:**
  - can be bounded: single-sensor series agree in sign;
  - cannot be removed below about 0.05 in A, because the harmonisation choice moves A by about that much.
- **Observation noise and irregular sampling:**
  - the population-level M0 bounds and the placebo contrast handle them transparently;
  - the AR(1) state-space models do not separate them from real dynamics under the fitted parameters.
- **Genuine differences:**
  - after these controls, **no drought-specific recovery asymmetry is detectable** in the development regions;
  - the one identified asymmetry (open short vegetation, greenness later) also occurs without drought.
- **H1a (directional, moisture later) is not supported.**
  - The reformulated question gets a qualified "partly":
    - the measurement-aware *framework* (bounds, placebo, single-sensor, synthetic identifiability) works;
    - the current *latent-state models* are not adequate to estimate drought-specific asymmetry.
