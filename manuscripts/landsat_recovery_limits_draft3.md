# When can Landsat time paired greenness and moisture-index recovery after meteorological drought? Evidence and limits from semi-arid woody landscapes of Karnataka, India

*Review copy, draft 3 (2026-12-19). Not submitted. Authors, affiliations, funding and venue are unassigned and are for
the PI to decide. Changes from draft 2.2: `manuscripts/draft3_changelog.md`. Source of every number, figure, table and
citation: `manuscripts/draft3_evidence_table.md`. Open items for the PI: `reports/phase8_pi_checklist.md`.*

---

## Abstract

Satellite greenness and moisture-sensitive vegetation indices are often read as complementary views of canopy
condition, which makes the timing of their recovery after drought an attractive monitoring target. We asked a prior
question: under real Landsat sampling, can the order of post-drought greenness and moisture-index spectral recovery be
resolved, and is any ordering specific to drought? We used 31 development blocks in semi-arid Karnataka, India,
Landsat surface reflectance harmonised across sensors, and drought windows defined from rainfall alone. Three
recovery-timing estimators were compared: interval-censored threshold crossing, and univariate and bivariate state-space
smoothing. Simulations through the real observation masks showed that the threshold method assigned a lag of two months
or more to 45–64% of pixels whose noise-free lag was shorter, while the smoothers avoided false calls mainly by losing
sensitivity. On real data, the signed difference between the shares of pixels with moisture-index-later and
greenness-later recovery of two months or more was compared between drought windows and matched non-drought windows.
This drought-minus-non-drought contrast was close to zero for all three estimators, with wide uncertainty. Because short
lags could not be resolved, this is not evidence that the two indices recover at the same time. Separately, in an
unmatched comparison over an equal eight-month exposure, joint spectral impact flags occurred in 21.7% of pixels in
drought windows and 5.8% in non-drought windows. In this sample, monthly Landsat series supported statements about
whether spectral impacts occurred, not about which index recovered first.

*(Abstract word count: see `manuscripts/draft3_evidence_table.md`, row "abstract", counted by script.)*

**Keywords:** Landsat; NDVI; NDMI; drought; spectral recovery; identifiability; interval censoring; placebo control;
Karnataka.

---

## 1. Introduction
**Recovery as a monitoring target.** Recovery after drought is widely tracked with satellite vegetation indices.
Recovery time is typically defined as the time an index anomaly takes to return to a reference state, and its drivers
include soil moisture and the severity of the preceding drought [Yao et al. 2023; Anwer et al. 2026]. Different spectral
and structural indicators can recover at different speeds: in tropical rainforest, woody components recovered more
slowly than upper-canopy and leaf signals [Dou et al. 2024]. This has motivated the idea that greenness (NDVI) and
moisture-sensitive (NDMI) indices carry complementary recovery information. Throughout, spectral recovery is a proxy; we
never interpret it as ecological, physiological or restoration recovery.

**The prior question: identifiability.** Using a timing difference between two indices requires that it be
identifiable from the observations. In monsoon-climate semi-arid landscapes three features undermine this:
- **Missing observations.** Landsat revisits every 8–16 days, but cloud removes most monsoon observations, so monthly
  composites are irregular and gappy.
- **Sensor changes.** The record spans TM, ETM+ (with scan-line-corrector-off gaps), OLI and OLI-2. Cross-sensor
  differences in Collection 2 indices change environmental inference [Jensen et al. 2026], and changing instruments
  alter the noise properties that resilience indicators depend on [Smith et al. 2023].
- **Shared bands.** NDVI and NDMI share the near-infrared band, so their measurement errors are correlated.

Under these conditions a lag between two threshold crossings can arise from sampling alone.

**Our question.** *When can Landsat resolve paired NDVI vs NDMI recovery times after meteorological drought, and is any
ordering specific to drought?*

**Contributions** (none claimed as first or universal):
1. A censoring-aware representation of paired recovery times as intervals, with explicit denominators.
2. A simulation that uses the real cloud and sensor masks to show what three estimators can and cannot resolve.
3. A matched drought-vs-non-drought (placebo) design separating drought-specific timing from measurement artefacts.
4. A frozen, pre-specified test of one block-mean trajectory model.
5. An exploratory forward hindcast of six-month recovery, with all its exclusions disclosed.

All evidence comes from a development sample. No outcome from the geographic regions or the period (June 2023 onward)
reserved for later testing was used in any result. The archive was not untouched: some values in development footprints
were inspected during earlier exploratory work and are excluded from any future temporal test (Limitation 7).

## 2. Related work
Statements about prior work are limited to what we could read. Where only an abstract or metadata was accessible, we
state nothing beyond it (access levels are listed in the supplementary evidence table).

**Indicator-specific recovery after meteorological drought.**
- *Woody components, tropical rainforest.* Dou et al. (2024) compared recovery times of woody components (L-band
  vegetation optical depth), the upper canopy (X-band vegetation optical depth) and leaves (MODIS leaf area index) in
  tropical rainforests, using monthly 0.25° data for 2010–2022, deseasonalised and detrended anomalies, an impact
  threshold of −0.5 standard deviations, and drought onset requiring both SPEI-3 < −1 and a vegetation response. They
  reported slower recovery of the woody component. This is the closest precedent for differences between indicators.
  It differs from this study in using passive-microwave and MODIS products at 0.25° rather than paired Landsat indices
  at 30 m, in conditioning drought onset partly on the vegetation response, in detrending, and in having no interval or
  right censoring and no non-drought control windows.
- *Recovery order in drylands.* Anwer, Hu and Batunacun (2026) studied the recovery order of indicators across the
  Mongolian plateau. According to the abstract, a baseline-screening test found that 57% of driest-quartile
  fluorescence events had near-zero pre-drought baselines, and that screening them out reduced an apparent +80-day
  greenness-first reversal to +8 days. We could not read the full text, so we make no claim about their treatment of
  observation cadence or censoring, and we do not claim cadence handling, recovery ordering or censoring, individually,
  as new. Our baseline handling is a different operation: we floor the spread of a robust seasonal baseline and add a
  matched non-drought control. Flooring a scale estimate keeps every event and limits standardised anomalies; screening
  out events removes them. Neither substitutes for the other.
- *Recovery-time definitions and drivers.* Yao et al. (2023) define recovery time and relate it to soil moisture.
  Schwalm et al. (2017) provide the global framing.

**Recovery after mortality events.** Yan et al. (2025) report a recent decline in global forest recovery rate after
tree-mortality events. Their disturbance is observed mortality and their estimand a recovery rate; ours are
meteorological drought exposure, defined from rainfall alone, and the identifiability of paired timing. We compare
nothing beyond the title and bibliographic record.

**Forecasting index states.** De Vos et al. (2025) forecast below-average NDVI anomalies up to three months ahead as a
proxy for agricultural drought impact in Africa, using machine learning on Earth-observation, meteorological-forecast and
static predictors. Their aim, operational forecasting of an index state, differs from ours. Kladny et al. (2024) predict
vegetation responses to extreme drought with deep learning on Earth-observation data.

**Measurement and censoring.**
- *Sensor harmonisation.* Jensen et al. (2026) provide ETM+ → OLI harmonisation coefficients and show that
  cross-sensor differences alter inference. They publish no NDMI coefficients, so we derive NDMI from harmonised bands.
- *Multi-instrument noise.* Smith et al. (2023) show that multi-instrument time series bias variance- and
  autocorrelation-based resilience indicators.
- *Censored persistence times.* Khalil (2026) models doubly censored burn-scar persistence with a robust Weibull
  approach.
- *Phenological artefacts.* Wang and Zhang (2026) show that phenology contaminates raw-NDVI recovery metrics in
  agricultural drought assessment.

**Karnataka and Türkiye.** Manjunatha et al. (2026) built a composite drought index for the North-Eastern Dry Zone of
Karnataka. Kahveci and Malkoçoğlu (2026) studied topographic modulation of change in SAVI (a soil-adjusted greenness
index) and NDMI between three 3-year summer composites (1984–86, 2004–06, 2023–25) in the Kelkit Basin, Türkiye, with
local spatial autocorrelation and spatial error models. That is decadal change between composites, not a continuous
series, not drought-event-specific, and it does not time recovery.

**Position.** Within the limits of these access levels, we found no study that tests the identifiability of paired
NDVI/NDMI recovery timing under real Landsat masks and against matched non-drought windows. This is a provisional
statement, not a priority claim.

## 3. Data and methods

### 3.1 Region, blocks and cohorts
**Blocks.** 31 development blocks of 64 × 64 Landsat pixels (1.92 km side). Analysis used every second pixel, giving
1,024 pixels per block.
- **Pilot:** 12 blocks (B00–B11) in Kolar and Chikkaballapura.
- **Expansion:** 19 blocks (X00–X18) in Tumakuru/Chitradurga, Ballari/Koppal and Kalaburagi, drawn by stratified random
  sampling with ≥ 8 km separation.

**Sampling groups vs official zones.** The blocks were drawn in three sampling groups (Eastern Dry pilot, Central Dry
expansion and North-Eastern Dry expansion). These are the drought-event regions, not official zones. Mapped afterwards
to the official agro-climatic zones of Karnataka (Revenue Department / KSNDMC Table 1), they fall in five zones:

| zone | all 31 blocks | excluding 5 ambiguous |
|---|---|---|
| Eastern Dry | 16 | 15 |
| Central Dry | 6 | 6 |
| Northern Dry | 4 | 1 |
| North-Eastern Dry | 3 | 2 |
| North-Eastern Transition | 2 | 2 |

**Working taluk links (not certified boundaries).** Six post-2018 taluk names were linked to parent taluks as working
assumptions, affecting five blocks: KGF → Bangarapet; Kamalapur → Kalaburagi; Kurugodu → Ballari; Kanakagiri →
Gangavathi; Karatagi → Gangavathi; Kukunoor → Yelburga.

**Post-hoc sensitivity** (computed after the results, not pre-specified): excluding the five blocks.

| result | all blocks | excluding 5 blocks |
|---|---|---|
| matched contrast M0 | −0.0449 (99 units, 13 events) | −0.072 (77 units, 13 events) |
| matched contrast M2 | +0.0177 (46 units, 13 events) | −0.0821 (31 units, 10 events) |
| matched contrast M3 | −0.0205 (71 units, 13 events) | −0.0316 (56 units, 11 events) |
| hindcast absolute error H0 / H1 | 0.286 / 0.208 (22 block-events) | 0.282 / 0.207 (20 block-events) |

The M2 contrast changes sign when three events drop out. This shows how few events carry each estimate; it is not
evidence of a direction.

**Reserved areas and period.** Northern Dry (Bijapur, Bagalkot, Gadag), Raichur, Davanagere, the Western Ghats and
Mysuru/Chamarajanagar were reserved for later testing, as were all outcomes from June 2023 onward. No outcome from them
enters any result.

**Vegetation cohorts.** Defined from the GLAD GLCLUC epoch at or before the year before drought onset; tall tree means
classes of trees ≥ 5 m. Natural and planted trees are not identifiable and are not labelled. One placebo window
(P199807) uses a map dated after its onset; it is flagged, and dropping it changes the main contrast by < 0.001.

### 3.2 Landsat processing
- Landsat Collection 2 Level-2 surface reflectance, 1994–2023 (outcomes used only through May 2023); QA masks for fill,
  cloud, shadow, snow, water and saturation.
- ETM+ and TM harmonised to OLI with the published coefficients of Jensen et al. (2026): NDVI by the index cubic; NDMI
  from cubic-harmonised NIR and SWIR1.
- A local constant NDMI offset (−0.0105) fitted on 2013–2022 one-day ETM+/OLI pairs in development blocks. Without it,
  harmonised ETM+ NDMI was 0.011–0.015 higher than OLI. Because the offset uses pairs from after the early drought
  windows, it is a retrospective correction. The published-coefficient variant gave the same conclusions.
- Monthly median composites. Pixel seasonal baselines: calendar month ± 1, median and 1.4826·MAD over the 8 years
  before onset, with a floor on the spread.

### 3.3 Drought clocks
| clock | product and reference | purpose | analysis or issue time |
|---|---|---|---|
| descriptive | CHIRPS v3, SPI-6, reference 1981–2010 (retrospective) | regional drought windows for the recovery estimands | t₀ = episode end + 1 month; follow-up to the next onset |
| hindcast | IMD 0.25° gridded rainfall, SPI-6, reference 1951–2000 (precedes every issue) | trigger and predictor for the forward hindcast | issue = episode end + 4 months |

**Cluster counts.** Three counts appear: 9 descriptive clusters (synchronised CHIRPS episodes across the three groups);
5 IMD clusters in the hindcast; and 3 scored forward clusters with both models scored. The spatial effective sample
size of rainfall forcing is a different statistic: the Bretherton N_eff of regional SPI-6 is 1.35–1.41 for the three
groups, which is not an event count.

### 3.4 Recovery intervals and denominators
**Impact and recovery.** For each pixel and index, impact is two consecutive valid observations ≤ −1 z within
[onset, t₀ + 6]. Recovery is two consecutive valid observations ≥ −0.5 z, with gaps ≤ 3 months.

**Interval convention (discrete monthly endpoints).** Recovery time is the interval [L, U] in integer months:
L = 1 + the month of the last valid observation known not to be recovered; U = the month of the first observation of
the confirmed recovery run; U = ∞ if no confirmed run is observed before follow-up ends (right-censored). The true
recovery month T satisfies L ≤ T ≤ U. If the last non-recovered observation is in month t and the confirmed run starts
in month t + 1, then L = U = t + 1, an interval of zero width. Zero width means only that the two observations were
adjacent; it does not mean that the crossing is known more precisely than the monthly grid allows, nor that the estimate
is unbiased (§4.1).

**Paired lag.** D = T_NDMI − T_NDVI has identification bounds [D_min, D_max] = [L_M − U_G, U_M − L_G]. A pixel is a
definite NDMI-later lag of ≥ 2 months if D_min ≥ 2, a definite NDVI-later lag of ≥ 2 months if D_max ≤ −2, and
otherwise undetermined at that threshold, or censored.

**Denominators** (drought analysis windows):

| set | definition | pixels |
|---|---|---|
| P0 | eligible | 112,432 |
| P1 | jointly impacted | 40,907 |
| P2 | both recovered | 39,064 |

**Paired final states within P1** (sum = P1):

| state | pixels |
|---|---|
| both recovered | 39,064 |
| NDVI recovered, NDMI censored | 445 |
| NDVI censored, NDMI recovered | 757 |
| both censored | 641 |

Over all 22 drought windows (not only the 14 analysis windows), 4,689 jointly impacted pixels are censored in at least
one index.

**Units, pixels and windows.** The same pixel can appear in several windows, so pixel-windows, unique pixels and units
differ:

| set | pixel-windows (P1) | units (block × window, ≥ 10 P1 pixels) | unique pixels |
|---|---|---|---|
| drought, M0 / M2 / M3 (method-specific) | 40,907 / 17,621 / 26,716 | 127 / 75 / 95 (the A₂ rows use 40,878 / 17,559 / 26,658 pixel-windows in these units) | — |
| placebo, M0 / M2 / M3 (method-specific) | 11,301 / 5,662 / 10,002 | 95 / 56 / 87 | — |
| common to all three methods, before the unit filter | 18,440 (15,079 drought + 3,361 placebo) | — | — |
| common sample, drought, after the unit filter | 15,015 | 67 (21 blocks, 9 clusters) | 9,516 |
| common sample, placebo, after the unit filter | 3,204 | 36 (17 blocks) | 2,769 |

### 3.5 Estimators
- **M0 (threshold intervals).** The intervals above, with Manski-type bounds on prevalences.
- **M2 (univariate state space).** Kalman smoothing of each index with quality-dependent measurement variance; recovery
  time from the smoothed state.
- **M3 (bivariate state space).** A joint NDVI/NDMI state with correlated measurement errors.

Retrospective smoothing is used for labels only, never for forecast features.

### 3.6 Simulation on real masks (SYNTHETIC)
Pixel trajectories with known NDVI and NDMI recovery months were drawn and sampled through the real monthly observation
masks of the development blocks. Nominal lags were −4 … +4 months; noise was AR(1) process noise plus Gaussian
measurement noise. Twelve scenarios varied disturbance depth, noise level and autocorrelation, correlated cross-index
noise, an NDMI sensor bias, halved observations, repeated disturbance, short reversals and slow recovery. Because
sampling makes the realised noise-free lag differ from the nominal one, errors are reported against the realised lag:
the false-call rate among pixels with realised |D| < 2, the false-discovery proportion among calls with |D| ≥ 2, and
interval coverage of the noise-free recovery month.

### 3.7 Matched drought–placebo design
**Placebo windows.** Non-drought windows defined from rainfall criteria alone. Each drought block-window was matched to
every placebo window of the same block with the same sensor era (onset before 2013 vs 2013 or later), the same onset
season, follow-up ≥ 12 months, and a median number of valid observations in the first 12 follow-up months within a
factor 1.5 of the drought window's. Placebos were not chosen by their results.

**Estimand.** For each unit u (a block × window with ≥ 10 P1 pixels), π⁺_u is the share of its P1 pixels with a definite
NDMI-later lag (D_min ≥ 2) and π⁻_u the share with a definite NDVI-later lag (D_max ≤ −2). The signed asymmetry is
A₂,u = π⁺_u − π⁻_u, from −1 to +1; positive means NDMI-later is the more frequent direction. M0 counts only definite
pixels (undetermined pixels contribute 0 to both shares) and has the identification range [π⁺ − π⁻_hi, π⁺_hi − π⁻],
where π⁺_hi and π⁻_hi also count every pixel whose interval allows that direction. M2 and M3 use posterior
probabilities of each direction in place of definite counts.

**Contrast.** For each drought unit, its A₂ minus the mean A₂ of its matched placebo units; averaged per unit, then per
event (event-balanced). Uncertainty: a cluster × block (pigeonhole) bootstrap 95% interval; leave-one-event-out and
leave-one-placebo-out ranges; and, for M0, the identification range.

**Impact occurrence: a separate, unmatched comparison.** This answers a different question with a different estimand
and is not part of the matched design:
- **Exposure.** The 8 monthly composites from onset to onset + 7, for drought and placebo windows alike.
- **Pixels.** P0 pixels with 4–8 valid composites in that exposure.
- **Flag.** The joint impact rule is met in both indices.
- **Weighting.** Event-balanced: the mean of per-window rates, a window being a region × episode (20 drought and 18
  placebo windows).
- **No matching.** Windows were not pair-matched. All eligible windows of each kind were used; the two rates are not
  differences within matched pairs and carry no bootstrap interval.
- **Observation-count check.** The placebo rate was also re-weighted to the drought distribution of valid-observation
  counts.

### 3.8 Bounded block-mean trajectory experiment (frozen)
**Model (TM).** A partially pooled parametric mean path μ(t) = −A[r + (1 − r)e^{−t/τ}] per block and index, with an
event-level fit and penalised block fits. T* is the first month with μ ≥ −0.5 z, and ΔT* = T*_M − T*_G. Uncertainty
comes from an AR(1) parametric bootstrap (B = 200; 90% intervals). The model abstains if the fit fails, the deficit is
< 0.75 z, T* is infinite in > 50% of refits, or the interval is wider than 12 months. **Comparator (C0):** a threshold
rule on the block mean.

**Freeze.** Six acceptance rules were frozen before fitting: false alarms ≤ 0.10; sensitivity ≥ 0.50 at ±4 months and
≥ 0.25 at ±2 months; coverage ≥ 0.80; abstention ≤ 0.40; |bias| ≤ 1 month; and a real matched-placebo call rate
≤ 0.10. One simulation pass (14 scenarios × 5 repetitions × 60 blocks) was followed by one real pass.

### 3.9 Exploratory six-month recovery hindcast
**Target.** For tall-tree pixels at risk at issue (jointly impacted, not yet jointly recovered), the block fraction
confirmed jointly recovered within 6 months; lower, upper and midpoint fractions bound the unresolved share.
**Models:** H0 is the training rate; H1 is ridge logistic regression on issue-time NDVI/NDMI anomalies and IMD SPI-6.
**Evaluation:** forward chaining over clusters, with leave-one-cluster-out as a secondary check. **Pre-declared
stability rule:** the ordering is stable if it agrees across labels and survives deleting any single test event.

**Disclosed future-based choices** (retrospective conveniences, not forecast inputs): (1) two North-Eastern Dry events
were excluded because the next IMD onset fell within the horizon; (2) pixels with a later-epoch cropland or built-up
label were removed as competing conversion; (3) the local NDMI offset was estimated on 2013–2022 pairs; (4) the
cutoff-invariance rebuild truncated Landsat scenes only, with the episode table, land-cover maps, offset and these
exclusions held fixed.

## 4. Results

### 4.1 What the estimators can resolve under real masks (SYNTHETIC; Fig. 1, Table 4)
**M0, base scenario.** Among pixels whose realised noise-free lag was below two months, M0 called a lag of ≥ 2 months
in either direction for 45–64%. Of all its ≥ 2-month calls, 28–41% were false discoveries. M0 intervals contained the
noise-free recovery month for only 37% (NDVI) and 40% (NDMI) of pixels, and only 8% of zero-width pairs were exact. In
real data, 65.7% (NDVI) and 65.4% (NDMI) of M0 intervals had zero width; these widths reflect when observations
happened to fall, not precision.

**State-space methods (M2, M3).** False-call rates of 0–0.04 and false-discovery proportions of 0–0.10, achieved
largely by losing sensitivity. In a realistic-persistence scenario, M3 had a false-call rate ≈ 0 with sensitivity ≈ 0.

**Reading: limited resolution, not zero lag.** The tested methods could not reliably separate lags shorter than about
two months from no lag under the sampled masks and noise regimes, and larger lags were also often missed. These are
properties of these estimators under these conditions, not a universal limit of Landsat. A low discordance estimate
from a smoother, or a contrast near zero, is therefore uninformative about short lags: it is not evidence that greenness
and moisture-index recovery are synchronous, and it says nothing about biological or physiological timing.

### 4.2 Signed drought-minus-placebo contrast: no clear drought-specific direction (Fig. 2, Table 5)
**Sample (method-specific).** A matched pair needs a resolvable outcome under the method concerned, so matching was done
separately for each method: M0, 193 pairs and 99 drought units; M2, 83 pairs and 46 units; M3, 150 pairs and 71 units.
All three span 13 events and 9 descriptive clusters.

| method | event-balanced contrast | cluster × block bootstrap 95% | other ranges |
|---|---|---|---|
| M0 | −0.045 | −0.122 to +0.015 | identification range −0.473 to +0.401; leave-one-event-out −0.055 to −0.027; leave-one-placebo-out −0.072 to −0.015 |
| M2 | +0.018 | −0.163 to +0.137 | leave-one-event-out −0.007 to +0.050; leave-one-placebo-out +0.005 to +0.052 |
| M3 | −0.021 | −0.119 to +0.053 | leave-one-event-out −0.043 to −0.003; leave-one-placebo-out −0.035 to −0.003 |

**Signs depend on weighting for M2.** The unit-mean contrasts (every drought unit weighted equally) are M0 −0.050,
M2 −0.033 and M3 −0.049. M2 is positive when events are balanced and negative when units are; its sign is not
determined by these data.

**Reading.** No clear drought-specific direction was detected. Every bootstrap interval includes zero, and the M0
identification range spans −0.47 to +0.40. This is not evidence of equivalence (no equivalence margin was
pre-specified, and the intervals are wide), and, given §4.1, not evidence that the two indices recover at the same
time in drought or non-drought conditions.

**Drought-window levels and the common sample (Table 3).** These are A₂ levels, not contrasts. Brackets give the M0
identification range and, for M2 and M3, the cluster × block bootstrap 95% interval.

| sample | M0 | M2 | M3 |
|---|---|---|---|
| drought, native (own P1; units 127 / 75 / 95) | −0.092 [−0.299, +0.099] | −0.072 [−0.162, +0.028] | −0.122 [−0.240, −0.024] |
| drought, common (67 units, 15,015 pixel-windows) | −0.062 [−0.273, +0.133] | −0.083 [−0.180, +0.027] | −0.116 [−0.253, −0.013] |
| placebo, common (36 units, 3,204 pixel-windows) | −0.074 [−0.354, +0.192] | −0.066 [−0.206, +0.084] | −0.138 [−0.297, +0.018] |

All three methods give negative drought-window levels (NDVI-later more frequent than NDMI-later), and for M3 the
interval excludes zero. Placebo windows give levels of the same sign and similar size, which is why the contrasts are
near zero. A level that excludes zero is therefore not a drought-specific result.

### 4.3 Impact occurrence: an unmatched comparison (Fig. 3, Table 6)
This section reports a different estimand from §4.2: the share of eligible pixels flagged as jointly impacted, not the
timing of recovery. The windows were not matched.

| exposure definition | drought windows | placebo windows |
|---|---|---|
| impact window onset … end + 6, pixel-pooled | 30.9% | 9.8% |
| fixed 8 months from onset, pixel-pooled | 26.0% | 7.5% |
| fixed 8 months, 4–8 valid composites, pixel-pooled | 30.1% | 8.0% |
| same, placebo re-weighted to the drought observation-count distribution | — | 7.8% |
| fixed 8 months, 4–8 valid composites, event-balanced (20 / 18 windows) | **21.7%** | **5.8%** |

Per-window rates ranged 0–69% in drought windows (maximum E201609, Central Dry) and 0–51% in placebo windows (maximum
P200409, Eastern Dry). Drought-window flags were more frequent under every exposure definition tried. The comparison
equalises exposure length and restricts observation opportunity, but it does not pair-match windows, carries no
interval, and does not attribute any flag to drought causally.

### 4.4 A block-mean trajectory model passes its frozen rules but rarely applies (Fig. 4, Table 7)
**Simulation (SYNTHETIC):**

| metric | TM | C0 |
|---|---|---|
| false-alarm rate, no-lag scenarios | 0.007–0.050 | 0.11–0.14 |
| sensitivity at ±4 / ±2 months | 0.66, 0.65 / 0.35, 0.29 | 0.31–0.33 / 0.17–0.21 |
| 90% coverage, core scenarios | 0.93–1.00 | 0.22–0.71 |
| wrong-direction calls | none | 1–3% |

Under the frozen rules TM was accepted and C0 failed. On real matched placebos the TM call rate was 8/90 = 0.089
against the ≤ 0.10 rule; nine calls (0.100) would also have passed, and failure starts at 10/90.

**Real data.** TM abstained on 74% of 139 drought block-windows, mainly because the block-mean deficit was below
0.75 z. Real fitted deficits had medians of 0.92 z (NDVI) and 0.49 z (NDMI), whereas the simulator assumed 2.5 z. The
simulator also assumed a higher NDVI–NDMI residual correlation (≈ 0.93) than real pre-onset block means show (median
≈ 0.70), so its false-alarm rates are probably optimistic. All real calls were greenness-later: 4 of 139 drought windows
and 8 of 90 matched placebos. The fitted unrecovered fraction r is estimable, but blocks that do not recover cannot be
timed: the frozen rules abstain on 99–100% of non-recovering simulated blocks. TM was not refitted after these findings.

### 4.5 Six-month recovery hindcast: exploratory and inconclusive (Fig. 5, Table 8)
**Sample.** Tall tree: 111 candidate block-events gave 36 usable block-events (11 events, 5 IMD clusters; 7,403 risk
pixels). Six-month status: 5,470 confirmed, 1,410 observed non-recovery and 523 unresolved (7.1%). The main loss was
pixels not impacted in both indices before issue.

**Pre-declared result.** Forward chain over 22 block-events, 7 events and 3 scored clusters: event-balanced absolute
error (midpoint labels) H0 0.286 vs H1 0.208. The ordering is the same under lower, upper and midpoint labels and
survives deleting any single test event, so it is stable by the pre-declared rule. Leave-one-cluster-out: H0 0.292,
H1 0.272.

**Post-hoc checks.** Deleting the whole 2016–17 cluster flips the ordering (+0.008). A pixel-weighted training rate
without features scores 0.229, so most of H1's gain is weighting, not features. Coefficients change sign between folds.
Events from 2016 onward have ≈ 0% unresolved and fractions of 0.91–0.96, against 0.0–0.8 before 2008, so the base rate
is confounded with sensor era.

**Verdict.** Inconclusive. Recovery forecasting remains an open question.

## 5. Limitations
1. **Development sample only.** 31 blocks, 3 groups and 9 descriptive clusters. Nothing here is validated on
   geographically or temporally held-out data.
2. **Simulators are models.** The pixel simulator (AR(1) process, Gaussian noise, exponential paths) and the TM
   simulator (amplitude 2.5 z; cross-correlation 0.93) are simplifications; the TM simulator was mis-calibrated in
   amplitude relative to real block means. The resolution results apply to the sampled masks and noise regimes only.
3. **Limited resolution is not zero lag.** The estimators cannot resolve short lags reliably (§4.1), so near-zero
   contrasts leave short true lags, in either direction, undetected rather than excluded.
4. **Placebos are not truth.** They control for measurement and sampling under non-drought rainfall, not for every
   confounder. Sensor-era matching used two eras.
5. **Harmonisation.** The published coefficients were fitted in the conterminous United States, and the local NDMI
   offset uses post-2013 pairs. Directional NDMI-vs-NDVI claims would need single-sensor confirmation; we make none.
6. **Land cover.** GLCLUC epochs are retrospective products, 5 years apart. Planted and natural trees cannot be
   separated, and conversion within an epoch is unobserved.
7. **Rainfall products and earlier inspection.** CHIRPS and IMD disagree on event identity, and CHIRPS v3 is
   retrospective. Some site medians and sensor pairs from the reserved period (June 2023 onward) were inspected during
   earlier exploratory work in development footprints; they are excluded from any future temporal test and enter no
   result here.
8. **Access levels.** Several of the closest studies were available to us only as abstracts or metadata (Section 2).

## 6. Discussion
**Two questions that are easy to conflate.**
- *Are joint spectral impact flags more frequent in drought windows than in non-drought windows?* In this sample, yes,
  under every exposure definition tried (event-balanced 21.7% vs 5.8%, unmatched). This is a descriptive association
  between window type and flag frequency, not a causal attribution.
- *Does the recovery order of the two indices differ between drought and non-drought windows?* No clear drought-specific
  direction was detected in the matched, signed contrast, and the estimators could not reliably resolve the short lags
  that would matter. The answer is "not resolvable here", not "no difference".

**Why threshold prevalences mislead without this design.** Read on its own, a 20–30% definite-lag prevalence from M0
looks like a finding. The simulation on real masks shows that sampling produces it without any lag, and the matched
placebo shows the same prevalence outside droughts.

**State-space smoothing helps, with a cost.** It cuts false calls but loses sensitivity, so a near-zero discordance
from a smoother cannot be read as synchrony.

**Block-mean timing is feasible only where block means move.** Most real drought windows in these blocks do not move
block means enough. A frozen trajectory model can behave well in simulation yet rarely apply; that gap is itself
informative for designing monitoring products.

**Implications for monitoring and forecasting design.** (i) Prefer impact-occurrence targets over paired-timing targets
at Landsat sampling in monsoon regions. (ii) Report denominators, unresolved shares and identification ranges, not only
point prevalences. (iii) Pair every drought estimate with matched non-drought windows. (iv) Count replication in
independent drought events and clusters, not pixels.

**What would change the conclusion.** Denser observations (Sentinel-2, SAR) or multi-sensor fusion; larger, deeper
droughts; and event replication across independent regions. Each is a separate study.

## 7. Reproducibility
**Code and environment.** All code is in `src/ecoresolve` and `scripts/` (Python 3.13; package versions in each JSON
manifest).

**Data.** Raw and intermediate data are regenerated from public sources: Landsat C2 L2 via the Microsoft Planetary
Computer STAC; CHIRPS v3 via CHC HTTP; IMD gridded rainfall, under its terms; and GLAD GLCLUC. No credentials or paid
services were used. Regenerating the results requires these downloads (private local caches are not distributed).

**Commands** (repository root, `.venv`):
```
python scripts/phase2c_reconcile.py --recompute && python scripts/phase2c_reconcile.py   # Sections 3.4, 4.1-4.3
python scripts/phase2c_trajectory_experiment.py --stage all --jobs 8                     # Section 4.4
python scripts/phase2c_hindcast.py && python scripts/phase2c_hindcast.py --variant jensen # Section 4.5
python scripts/phase3_taluk_sensitivity.py                                               # Section 3.1 (post hoc)
python scripts/manuscript_figures.py                                                     # figures and tables
python -m pytest                                                                         # unit tests
```

**Pre-specification.** The matched contrast with its leave-one-event and leave-one-placebo ranges, the equal-exposure
impact comparison, the trajectory experiment with its six rules and the hindcast stability rule were specified in a
protocol committed before the results were computed (`research/phase2c_protocol.md`, commit 109b103). Post-hoc analyses
are labelled where they appear: the taluk sensitivity (§3.1), the hindcast cluster-deletion, weighting and coefficient
checks (§4.5), the placebo re-weighting by observation count (§4.3) and the unit-mean contrasts (§4.2).

## Figures
- **Fig. 1** (`manuscripts/figures/fig1_synthetic_identifiability.png`). SYNTHETIC, base scenario on real masks.
  (a) False-call rate among pixels with realised |D| < 2 by nominal lag. (b) False-discovery proportion of ≥ 2-month
  calls. Methods M0, M2, M3.
- **Fig. 2** (`fig2_matched_drought_minus_placebo.png`). Drought-minus-matched-placebo difference in the signed
  asymmetry A₂ = π⁺ − π⁻ by method: point estimate and cluster × block bootstrap 95% interval; thin line,
  leave-one-event/placebo-out range; dotted line, M0 identification range.
- **Fig. 3** (`fig3_impact_occurrence.png`). Joint impact occurrence in drought and non-drought windows under three
  exposure definitions. Unmatched comparison (§3.7); not a contrast of the Fig. 2 estimand.
- **Fig. 4** (`fig4_trajectory_scorecard.png`). (a) SYNTHETIC frozen scorecard: TM vs C0 false-alarm rate and
  sensitivity per scenario. (b) Real fitted block-mean deficits against the simulator amplitude and the 0.75 z
  abstention threshold.
- **Fig. 5** (`fig5_pilot_hindcast_events.png`). Per-event H1 − H0 absolute error, forward chain, tall tree.

## Tables (`manuscripts/tables/`)
| table | content |
|---|---|
| T1b | clusters (`table1b_clusters.csv`) |
| T2 | denominators (`table2_denominators.csv`) |
| T3 | methods on the common sample |
| T4 | synthetic base-scenario error rates |
| T5 | matched contrasts |
| T6 | impact occurrence |
| T7 | trajectory scorecard |
| T8 / T8b | hindcast events and summary |

## References
- Anwer, H.A., Hu, Y., Batunacun (2026). Root-zone moisture governs vegetation recovery after drought across the
  Mongolian plateau. *Ecological Indicators* 192:115683. doi:10.1016/j.ecolind.2026.115683
- De Vos, K., Gebruers, S., Degerickx, J., et al. (2025). Predicting below-average NDVI anomalies for agricultural
  drought impact forecasting. *Remote Sensing of Environment* 330:114980. doi:10.1016/j.rse.2025.114980
- Dou et al. (2024). Satellite observations indicate slower recovery of woody components compared to upper-canopy and
  leaves in tropical rainforests after drought. *Communications Earth & Environment* 5:725.
  doi:10.1038/s43247-024-01892-9
- Jensen, E.R., et al. (2026). Cross-sensor differences in Landsat Collection 2 spectral vegetation indices alter
  environmental inference. *Environmental Research Letters* 21:234033. doi:10.1088/1748-9326/aec6b3
- Kahveci, E., Malkoçoğlu, S. (2026). Topographic modulation of Landsat-derived greening and moisture-related spectral
  decoupling in semiarid transition forests of the Kelkit Basin, Türkiye. *Environmental Monitoring and Assessment*
  199(1):47. doi:10.1007/s10661-026-16279-w (PubMed 43149855)
- Khalil (2026). Robust doubly censored Weibull modelling of NDVI-based burn-scar persistence in satellite time series.
  *Advances in Statistical Climatology, Meteorology and Oceanography* 12:111. doi:10.5194/ascmo-12-111-2026
- Kladny, Milanta, Mraz, Hufkens & Stocker (2024). Enhanced prediction of vegetation responses to extreme drought using
  deep learning and Earth observation data. *Ecological Informatics* 80:102474. doi:10.1016/j.ecoinf.2024.102474
- Manjunatha et al. (2026). A PCA-based composite drought index integrating meteorological and vegetation indicators in
  the North-Eastern Dry Zone of Karnataka, India. *Discover Geoscience*. doi:10.1007/s44288-026-00810-0
- Schwalm, C.R., et al. (2017). Global patterns of drought recovery. *Nature* (OpenAlex W2486852991).
- Smith et al. (2023). Reliability of resilience estimation based on multi-instrument time series. *Earth System
  Dynamics* 14:173. doi:10.5194/esd-14-173-2023
- Wang & Zhang (2026). Phenological artifacts in satellite-based agricultural drought assessment: limitations of
  detrended and deseasonalized NDVI metrics for crop stress evaluation. *Remote Sensing* 18:4118.
  doi:10.3390/rs18234118
- Yan, Y., Hong, S., Chen, A., Peñuelas, J., Allen, C.D., Hammond, W.M., Munson, S.M., Myneni, R.B., Piao, S. (2025).
  Satellite-based evidence of recent decline in global forest recovery rate from tree mortality events. *Nature
  Plants* 11:731–742. doi:10.1038/s41477-025-01948-4
- Yao, Y., Liu, Y., Zhou, S., et al. (2023). Soil moisture determines the recovery time of ecosystems from drought.
  *Global Change Biology*. doi:10.1111/gcb.16620

*Incomplete reference details (full author lists, the Schwalm 2017 volume and pages, dataset citations, IEEE style)
are listed in `reports/phase8_pi_checklist.md`; none has been filled in from memory.*

---

## Appendix C (provisional, for PI review; not for submission in this form). Acknowledgements proposal for AI-generated content

*This appendix is unchanged in substance from draft 2.2 except for the row on draft-3 corrections. Its facts are
unconfirmed until the PI checks them; the project contribution log is `reports/phase8_contribution_log.md`.*

**Policy basis.** The IEEE Author Center "Submission and peer review policies" page, read on 2026-12-19, requires that
AI-generated content (text, figures, images and code) "shall be disclosed in the acknowledgments section", that "the AI
system used shall be identified", with the sections concerned and "a brief explanation regarding the level at which the
AI system was used". Use of AI only for editing and grammar is "generally outside the intent" of the policy. No AI
system is proposed as an author. The PI must re-read the policy before submission.

**Systems involved.**
1. **Anthropic Claude (model family "Claude Opus"), through the Claude Code command-line agent.** Wrote the code, ran
   the analyses and drafted the text, including this draft. Evidence: the repository commits co-authored "Claude".
2. **An OpenAI assistant (ChatGPT; exact product and model versions to be confirmed by the PI).** According to the
   phase briefs, it generated phase briefs, reviewed uploaded analyses, recalculated selected diagnostics and identified
   manuscript corrections. It did not run the repository and did not perform human verification. For this paper, its
   suggestions entered only through the briefs and were re-derived from saved files before inclusion: the signed A₂
   definition (§3.7), method-specific matched counts (§4.2), the all-method taluk sensitivity (§3.1) and, for draft 3,
   the requests to separate the signed contrast from the unmatched impact comparison, to distinguish limited resolution
   from zero lag and to recount the abstract. Its review of the application materials and its preparation of the
   Phase-8 brief concern the separate planning software, not this paper (`reports/phase8_contribution_log.md`).

**Not asserted here:** which parts of any brief were human-written; model versions; whether the Phase 0–3 briefs came
from the same assistant; and what the authors themselves checked. The human contribution checklist is in
`reports/phase8_pi_checklist.md`.

**Proposed acknowledgements text (to edit after the PI confirms the facts).**

> Portions of this work were produced with generative AI systems, used under the authors' direction.
> - **Anthropic Claude, via the Claude Code agent**, wrote the analysis software, executed the data processing and
>   analyses, generated all figures and tables, drafted the manuscript text in all sections, and searched and
>   summarised the literature at the access levels reported in the supplementary material.
> - **OpenAI [ChatGPT; model version to be confirmed]** was used [by the authors / by the PI's research strategist: to
>   be confirmed] to prepare project briefs, review analyses and recalculate selected diagnostics. It identified
>   corrections incorporated in §3.7, §4.2 and §4.3. It did not run the analysis software. Each incorporated suggestion
>   was re-derived from the analysis files before inclusion.
>
> All pre-specified protocols were committed before results were computed. The authors [to confirm: reviewed the
> protocols, re-ran and checked the analyses, verified every reported number against its source file and every
> statement about cited work], and take full responsibility for the content.
