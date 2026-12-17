# H1a: preliminary descriptive analysis (EXPLORATORY; not confirmatory)

**H1a (revised by the strategist):** post-drought greenness and moisture-related spectral recovery show measurable
differences in recovery timing across woody vegetation categories, drought episodes and environmental conditions.
**Quantity:** D = T_NDMI − T_NDVI (months), from paired interval-censored recovery times. **Data:**
Kolar + Chikkaballapura pilot, 12 blocks, 5 regional episodes (2002–2019). Methods are in
`research/recovery_interval_methodology.md`; tables in `reports/benchmark/h1a_*.csv`; figures
`figures/h1a_pilot_bounds.png` and `figures/benchmark_episode_trajectories.png`.

These are pilot results from a purposive sample. They are not area-representative, and nothing here is a
confirmed finding.

## 1. Denominators
| population | woody strata (tree ≥ 5 m, tree 3–4 m, open short vegetation), pixel-episodes |
|---|---|
| P0 eligible (baselines + impact-window data) | **21,041** |
| P1 both indices impacted (D bounds defined) | **9,505** (45 %) |
| P2 both recovered (finite intervals) | 9,267 |
| P3 both exactly identified | 5,446 |
| impact pattern within P0 | both 45.2 %, greenness only 16.3 %, moisture only 5.9 %, neither 32.7 % |

Clusters: 12 spatial blocks × 5 episodes. CIs are percentile intervals from 1,000 cluster-bootstrap replicates.

## 2. Main result: woody strata, pooled episodes, primary definition
| quantity | point bounds | block bootstrap 95 % CI of lower; of upper | block × episode bootstrap 95 % CI of lower; of upper |
|---|---|---|---|
| moisture lag ≥ 2 mo (share of P1) | **[0.213, 0.348]** | [0.136, 0.288]; [0.253, 0.431] | [0.099, 0.344]; [0.221, 0.474] |
| greenness lag ≥ 2 mo (D ≤ −2; share of P1) | **[0.190, 0.327]** | [0.138, 0.255]; [0.231, 0.441] | [0.089, 0.271]; [0.155, 0.485] |
| moisture lag ≥ 1 mo (P1) | [0.300, 0.426] | | |
| greenness lag ≥ 1 mo (P1) | [0.269, 0.396] | | |
| moisture lag ≥ 3 mo (P1) | [0.178, 0.301] | | |
| greenness lag ≥ 3 mo (P1) | [0.159, 0.289] | | |
| moisture lag ≥ 2 mo, **share of all eligible (P0)** | **[0.096, 0.157]** | | |
| greenness lag ≥ 2 mo, share of P0 | [0.086, 0.148] | | |
| median D (bounds from quantiles of D_min, D_max) | **[0, 0]** | | |
| IQR of D | Q25 ∈ [−4, −1], Q75 ∈ [1, 4] | | |
| exactly identified pairs (P3; selected subset) | median 0, IQR [0, 0] | | |
| sign of D in P1 | moisture later 30.0 %, greenness later 26.9 %, simultaneous 30.4 %, ambiguous 12.7 % | | |

**Noise reference (SYNTHETIC, D_true = 0, real observation masks, empirical noise SD 0.55 / 0.53).** The interval
method labels **15.6%** of pairs as a definite moisture lag ≥ 2 and **16.1%** as a definite greenness lag ≥ 2.
The intervals contain the true D = 0 in only 49% of synthetic pairs. With noise SD 0.30 the rates are 4.6% and 4.2%.

**Reading:**
1. Both lag directions exceed the noise-only rate. The pooled lower bounds (21% and 19%) sit about 3–6 percentage
   points above about 16%. The block × episode CIs of the lower bounds (moisture 0.10–0.34, greenness 0.09–0.27)
   overlap the noise-only rate. So **timing discordance beyond measurement noise is plausible but not
   established** at the pooled level.
2. **There is no pooled directional imbalance.** Moisture-later and greenness-later shares are similar
   (30.0% vs 26.9%), and the median lag is 0 months.
3. **The provisional practical marker** ("≥ 10% of locations with lag ≥ 2 months"). Over the eligible population
   P0 the bounds are [9.6%, 15.7%], which straddle the marker. Over P1 they are [21.3%, 34.8%], above it, but the
   noise-only rate alone (15.6%) would also exceed the marker. **The marker does not discriminate** and should be
   dropped in favour of noise-referenced and asymmetry-referenced quantities.

## 3. Heterogeneity (where measurable differences appear)
| split | P1 | moisture lag ≥ 2 | greenness lag ≥ 2 | moisture-later / greenness-later |
|---|---|---|---|---|
| **tree ≥ 5 m** | 9,021 | [0.219, 0.358] | [0.171, 0.312] | 0.307 / 0.250 |
| **open short vegetation (scrub candidate)** | 439 | [0.109, 0.148] | **[0.585, 0.645]** | 0.153 / **0.677** |
| dense short vegetation (ambiguous; not pooled) | 13,299 | [0.162, 0.271] | [0.245, 0.362] | 0.241 / 0.344 |
| cropland (contrast) | 943 | [0.131, 0.198] | [0.288, 0.363] | 0.187 / 0.406 |
| woody, evergreen-like (dry-season NDVI ≥ 0.5) | 2,100 | **[0.320, 0.480]** | [0.116, 0.240] | **0.456** / 0.178 |
| woody, not evergreen-like | 7,405 | [0.183, 0.311] | [0.211, 0.352] | 0.255 / 0.295 |
| woody, WorldCover-2021 tree (descriptive) | 5,051 | [0.244, 0.403] | [0.171, 0.326] | 0.337 / 0.246 |
| woody, WorldCover-2021 shrub (descriptive) | 3,933 | [0.184, 0.299] | [0.182, 0.304] | 0.266 / 0.261 |
| Kolar | 4,529 | [0.263, 0.347] | [0.148, 0.201] | 0.377 / 0.209 |
| Chikkaballapura | 4,976 | [0.168, 0.350] | [0.229, 0.442] | 0.229 / 0.324 |
| E200208 (robust) | 3,129 | [0.226, 0.390] | [0.255, 0.400] | 0.305 / 0.314 |
| E200610 (partial) | 2,457 | [0.096, 0.249] | [0.228, 0.446] | 0.135 / 0.380 |
| E200910 (CHIRPS only; weak response) | 132 | [0.152, 0.576] | [0.121, 0.538] | 0.212 / 0.174 |
| E201610 (robust; most severe SPI) | 1,557 | **[0.323, 0.351]** | [0.074, 0.099] | **0.420** / 0.093 |
| E201809 (robust) | 2,230 | [0.251, 0.385] | [0.144, 0.241] | 0.395 / 0.213 |
| robust episodes only (E200208, E201610, E201809) | 6,916 | [0.256, 0.379] | [0.178, 0.281] | 0.360 / 0.232 |

Leave-one-episode-out pooled moisture-lag ≥ 2 bounds range from [0.192, 0.348] to [0.254, 0.383], so no single
episode drives the pooled bounds. The direction of the pooled imbalance does change when E201610 is left out
(0.276 vs 0.304).

**Preliminary descriptive answer to H1a:**
- Greenness and moisture-index recovery timing **do differ measurably between strata and between episodes**.
  - Tall tree cover, evergreen-like woody pixels, Kolar, and the 2016–17 and 2018–19 episodes lean towards NDMI
    recovering later.
  - Open short vegetation and the 2006–07 episode lean strongly towards NDVI recovering later.
- Pooled over everything, the two directions roughly cancel, and the median lag is 0.
- This is consistent with H1a as revised (differences "across woody vegetation categories, drought episodes and
  conditions"). It does **not** support the stronger original idea that moisture recovery generally lags
  greenness recovery.

## 4. Contradictory and cautionary findings (reported, not removed)
1. **Direction depends on definitions.** The detrended baseline, persistence 3 and the single-observation impact
   rule all reverse the pooled imbalance (§5 of the pilot results). Persistence 1 strengthens the moisture-later lean.
2. **Early two-block result did not replicate.** A test run on blocks B00–B01 (both Kolar tree blocks) suggested a
   strong moisture-later imbalance (definite moisture lag ≥ 2 in 37–49% vs greenness in 10–17%). This did not hold
   across all 12 blocks. Block-level heterogeneity is large; that is why blocks, not pixels, are the units of inference.
3. **The evergreen-like confound.** The moisture-later lean is strongest in pixels that stay green through the dry
   season: irrigated orchards, plantations and riparian trees. It may reflect management or water access rather
   than drought physiology. Natural vs planted cannot be separated with the current data (B-8).
4. **Open-scrub reversal.** Greenness recovers later in open short vegetation. This could be genuine (herbaceous
   cover responds through NDMI to the first rains) or an artefact: low, near-zero NDMI baselines, against which the
   spread floor matters, and bright soil effects. It is unresolved.
5. **NDMI harmonisation bias.** Harmonised L8 NDMI sits 0.017 below same-month L7 (dry season −0.020).
   - The recovery periods of E201610 and E201809 are OLI-dominated, with baselines partly from ETM+. A downward
     NDMI shift after 2013 would *delay* NDMI recovery relative to an ETM+ baseline, mimicking a moisture lag in
     exactly the two episodes that lean moisture-later.
   - The `no_harmonisation` variant (raw NDMI higher by +0.013 on L8) gives nearly the same pooled bounds, which
     argues against a large effect. The episode-level check is still to be done: the next diagnostic is an
     OLI-only vs ETM+-only re-run for 2016–2021.
6. **Relapse flag is noise-dominated** (63–72%); see the pilot results §6.
7. **Placebo.** Only one usable placebo window (P202010; 40 both-impacted pixel-episodes, too few for a lag
   comparison). Its low impact rate (0.07 / 0.03) supports the impact screen, but a placebo lag distribution
   cannot be estimated.

## 5. Missing observations and selection bias
- **Missing observations:**
  - D-interval width falls as observation density rises: median 1–2 months at ≤ 12 valid observations, 0 at > 16;
  - the share of open (indeterminate or unresolved) moisture-lag classes falls from 34% (≤ 8 observations) to 10% (> 16).
- **Monsoon:** recoveries dated September–December are exact only 21–52% of the time, against 68–99% for
  January–July. Monsoon cloud cover is the main source of interval censoring.
- **SYNTHETIC gap experiment:**
  - with noise-free curves, gaps never produce a definite lag: the intervals always contain the truth (unit test, 300 trials);
  - with realistic noise, gaps combined with threshold crossing produce about 16% definite lags in each direction.
  So **gaps alone do not create discordance, but gaps plus noise do.** The naive method (first observed crossing
  treated as exact) gives lower false-lag rates at this noise level (6.3% for lag ≥ 2), because it has no
  persistence requirement. Its intervals are not honest, though: they claim exactness they do not have.
- **Complete-case selection:**
  - incomplete pairs (P1 − P2, n = 238) contain fewer tall trees (72% vs 95%), have deeper troughs and fewer
    observations (13.2 vs 17.9);
  - they are only 2.5% of P1, so complete-case bounds (P2: [0.211, 0.341]) are close to P1 bounds;
  - the **exact-only subset P3 is selected**: E200208 makes up 25% of it vs 33% of P1, and it has more
    observations. It should not be used alone.
- **Eligibility vs impact:**
  - 54.8% of eligible woody pixel-episodes are not impacted in both indices;
  - the impacted share varies from 3% (E200910) to 77% (E200208).
  Prevalence statements depend strongly on whether P0 or P1 is the denominator, and both are reported.

## 6. What this means for the next phase (requires strategist authorisation)
1. Replace threshold-crossing targets with a **noise-aware latent recovery model**, for example a state-space model
   with per-index observation noise. At the current noise level threshold-based lags are a weak target.
2. Before any directional claim, run the **sensor-era diagnostic**: OLI-only vs ETM+-only reconstructions for 2016–2021.
3. Keep "joint greenness–moisture forecasting" as the target, but treat the *direction* of discordance as
   **stratum- and episode-specific**. Do not present it as a general moisture-lag phenomenon.
4. Redefine the relapse flag with persistence.
5. Add placebo windows by relaxing the 12-month separation rule. This must be pre-specified and is a decision for the strategist.
