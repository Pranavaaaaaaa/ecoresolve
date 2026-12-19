# When can Landsat time paired greenness and moisture-index recovery after meteorological drought? Evidence and limits from semi-arid woody landscapes of Karnataka, India

*Working manuscript, draft 1, 2026-12-19. Not submitted.*

**Scope.** Every number comes from a saved result. The provenance table in Appendix A gives the file and commit for
each one.

**Not included.** The international development hindcast (Phase 3) is a separate study. It is reported in
`reports/phase3_hindcast_results.md` and is not part of this paper.

**Status.** Exploratory development-sample evidence. Authors and affiliations are to be added by the PI.

---

## Abstract
Multispectral indices are often read as separate windows on canopy greenness (NDVI) and canopy or soil moisture (the
normalised difference moisture index, NDMI). That makes the timing of their recovery after drought an attractive target
for monitoring and forecasting. We asked a narrower, prior question: under real Landsat sampling, can the order of
post-drought NDVI and NDMI spectral recovery be resolved at all, and is any ordering specific to drought?

**Data and design.**
- 31 development blocks of 1.92 km in three semi-arid agro-climatic groups of Karnataka, India.
- Landsat Collection 2 surface reflectance, 1994–2023, harmonised to OLI.
- Drought windows defined only from meteorological SPI.
- Three recovery-timing estimators:
  - a threshold-crossing interval method (M0);
  - a univariate state-space method (M2);
  - a bivariate state-space method (M3).
- Simulations on the real observation masks; drought windows matched to non-drought (placebo) windows; a frozen
  block-mean trajectory experiment; and a small forward hindcast.

**Results.**
- **Simulations.** The pixel-level methods struggled with short paired lags under the sampled masks and noise regimes:
  - for M0, 45–64% of pixels whose realised lag was below two months still received a false lag call;
  - the noise-free recovery month fell inside its intervals for only 37–40% of pixels;
  - the state-space methods avoided false calls mainly by losing sensitivity.
- **Real data, drought minus placebo.** For the share of pixels with NDMI recovering ≥ 2 months later, the
  event-balanced contrast was close to zero for all methods:
  - M0 −0.045 (bootstrap 95% −0.122 to +0.015; identification range −0.473 to +0.401);
  - M2 +0.018 (−0.163 to +0.137);
  - M3 −0.021 (−0.119 to +0.053).
  - No clear drought-specific direction was detected.
- **Impact occurrence differed.** With equal exposure and observation counts, 21.7% of pixels in drought windows met a
  joint NDVI + NDMI impact rule, against 5.8% in matched non-drought windows (event-balanced).
- **Block-mean trajectory model.** It passed all frozen simulation and placebo rules but abstained on 74% of real
  drought block-windows, because real block-mean deficits were far smaller than simulated.
- **Six-month recovery hindcast.** It favoured a regularised model by the pre-declared rule (absolute error 0.208 vs
  0.286), but the ordering reversed when one synchronised drought cluster was deleted.

**Conclusion.** In this sample, monthly Landsat time series support statements about whether drought-window spectral
impacts occur. They do not support pixel-level statements about which spectral index recovers first. Replication
across independent drought events, not pixel count, limits inference.

**Keywords:** Landsat; NDVI; NDMI; drought; spectral recovery; identifiability; interval censoring; placebo control;
Karnataka.

---

## 1. Introduction
**Recovery as a monitoring target.** Recovery after drought is widely tracked with satellite vegetation indices.
- Recovery time is typically defined as the time for an index anomaly to return to a reference state.
- Its drivers include soil moisture and the severity of the preceding drought [R07; Anwer et al. 2026].
- Different spectral and structural indicators can recover at different speeds after drought. In tropical rainforest,
  woody components recovered more slowly than upper-canopy and leaf signals [Dou et al. 2024].
- This has motivated the idea that greenness (NDVI) and moisture-sensitive (NDMI) indices carry complementary recovery
  information.
- Spectral recovery is a proxy throughout this paper. We never interpret it as ecological, physiological or
  restoration recovery.

**The prior question: identifiability.** Using a timing difference between two indices requires that it be
*identifiable* from the observations. In monsoon-climate semi-arid landscapes three features undermine this:
- **Missing observations.** Landsat revisits every 8–16 days, but cloud removes most monsoon observations, so monthly
  composites are irregular and gappy.
- **Sensor changes.** The record spans TM, ETM+ (with scan-line-corrector-off gaps), OLI and OLI-2. Cross-sensor
  differences in Collection 2 indices change environmental inference [Jensen et al. 2026], and changing instruments
  alter the noise properties that resilience indicators depend on [Smith et al. 2023].
- **Shared bands.** NDVI and NDMI share the NIR band, so their measurement errors are correlated.

Under these conditions a "lag" between two threshold crossings can arise from sampling alone.

**Our question.** We therefore ask a methodological question before any forecasting one: *when can Landsat resolve
paired NDVI vs NDMI recovery times after meteorological drought, and is any ordering specific to drought?*

**Contributions** (none claimed as first or universal):
1. A censoring-aware representation of paired recovery times as intervals, with explicit denominators.
2. A simulation that uses the real cloud and sensor masks to show what the estimators can and cannot resolve.
3. A matched drought-vs-placebo design separating drought-specific timing from measurement artefacts.
4. A frozen, pre-specified test of one block-mean trajectory model.
5. An exploratory forward hindcast, with all its exclusions disclosed.

The evidence is from a development sample. No geographically or temporally held-out data were opened.

## 2. Related work and access levels
**Access levels.** We record what we actually read: full text, abstract, or metadata only
(`research/reference_verification.csv`, `research/novelty_matrix.csv`). Absence of a topic in an abstract is not
evidence of its absence from the paper.

**Indicator-specific recovery after meteorological drought.**
- *Woody components, tropical rainforest.* Dou et al. (2024) reported slower satellite-observed recovery of woody
  components than of upper-canopy and leaf components after the 2015–16 drought (abstract read). This is the closest
  precedent for *differences between indicators*. It concerns tropical rainforest and multi-sensor products, not paired
  Landsat indices at 30 m in semi-arid woodland.
- *Recovery order in drylands.* Anwer, Hu and Batunacun (2026) studied the recovery order of indicators across the
  Mongolian plateau and reported a baseline-related artefact in recovery ordering (abstract read). That artefact is
  directly relevant: our baselines use a robust, floored spread for this reason.
- *Recovery-time definitions and drivers.* Yao et al. (2023) define recovery time and relate it to soil moisture
  (abstract read). Schwalm et al. (2017) provide the canonical global framing (title only).

**Recovery after mortality events, not meteorological drought.** Yan et al. (2025, *Nature Plants*) report a recent
decline in global forest recovery rate after **tree-mortality events**. We had metadata only; the landing page was
behind a login and no abstract text was available.
- Their disturbance is observed mortality. Ours is meteorological drought exposure, defined from rainfall alone.
- Their estimand is a recovery *rate*. Ours is the *identifiability of paired timing* between two indices.
- We do not compare results beyond what the title and metadata state.

**Forecasting index states.** De Vos et al. (2025, *Remote Sensing of Environment*) forecast below-average NDVI
anomalies as a proxy for agricultural drought impact in Africa, up to three months ahead. They used machine learning on
Earth-observation, meteorological-forecast and static predictors. We read an abstract reconstructed from an OpenAlex
index; the publisher page was not readable.
- Their aim (operational forecasting of an NDVI state) differs from ours (whether paired recovery timing is resolvable).
- Their study is the closest antecedent of the *separate* Phase-3 international hindcast, not of this paper.
- Kladny et al. (2024) predict vegetation response to extreme drought with deep learning (abstract read).

**Measurement and censoring.**
- *Sensor harmonisation.* Jensen et al. (2026) provide ETM+ → OLI harmonisation coefficients and show that
  cross-sensor differences alter inference (full text read: Table 1). They publish no NDMI coefficients, so we derive
  NDMI from harmonised bands.
- *Multi-instrument noise.* Smith et al. (2023) show that multi-instrument time series bias variance- and
  autocorrelation-based resilience indicators (abstract read).
- *Censored persistence times.* Khalil (2026) models doubly censored burn-scar persistence with a robust Weibull
  approach (abstract read).
- *Phenological artefacts.* Wang and Zhang (2026) show that phenology contaminates raw-NDVI recovery metrics in
  agricultural drought assessment (abstract read).

**Karnataka.** Manjunatha et al. (2026) built a composite drought index for the North-Eastern Dry Zone of Karnataka
(abstract read). Kahveci et al. (2026) studied greening–moisture spectral decoupling from three multi-year summer
composites in Türkiye (metadata only), not drought-specific recovery timing.

**Position.** We found no study, within the limits of these access levels, that tests the identifiability of paired
NDVI/NDMI recovery timing under real Landsat masks and against matched non-drought windows. This is a provisional
statement, not a priority claim.

## 3. Data and methods

### 3.1 Region, blocks and cohorts
**Blocks.** 31 development blocks of 64 × 64 Landsat pixels (1.92 km). Analysis used every second pixel, giving 1,024
pixels per block.
- **Pilot:** 12 blocks (B00–B11) in Kolar and Chikkaballapura.
- **Expansion:** 19 blocks (X00–X18) in Tumakuru/Chitradurga, Ballari/Koppal and Kalaburagi, drawn by stratified random
  sampling with ≥ 8 km separation.

**Official agro-climatic zones** (Revenue Department / KSNDMC Table 1; taluk working assignments for six post-2018
taluk names): 16 Eastern Dry, 6 Central Dry, 4 Northern Dry, 3 North-Eastern Dry, 2 North-Eastern Transition. Excluding
the five blocks with assumed parent taluks changes the zone counts but leaves the matched M0 contrast near zero
(−0.072) and the hindcast ordering unchanged (`reports/phase3/taluk_sensitivity.csv`).

**Locked areas.** Northern Dry (Bijapur, Bagalkot, Gadag), Raichur, Davanagere, the Western Ghats and Mysuru /
Chamarajanagar were locked, as were all outcomes from 2023-06 onward. None were opened.

**Vegetation cohorts.**
- Defined from the GLAD GLCLUC epoch at or before the year before drought onset.
- Tall tree means classes of trees ≥ 5 m.
- Natural vs planted trees are not identifiable and are not labelled.
- One placebo window (P199807) uses a map dated after its onset. It is flagged; dropping it changes the main contrast by
  < 0.001.

### 3.2 Landsat processing
- Landsat Collection 2 Level-2 surface reflectance; QA masks for fill, cloud, shadow, snow, water and saturation.
- ETM+ and TM harmonised to OLI with the published Jensen et al. (2026) coefficients:
  - NDVI: index cubic;
  - NDMI: from cubic-harmonised NIR and SWIR1.
- A local constant NDMI offset (−0.0105) was fitted on 2013–2022 one-day ETM+/OLI pairs in development blocks. Without
  it, harmonised ETM+ NDMI was 0.011–0.015 higher than OLI. Because the offset uses pairs from after early drought
  windows, it is a retrospective correction. The published-coefficient variant gave the same conclusions.
- Monthly median composites. Pixel seasonal baselines: calendar month ± 1 median and 1.4826·MAD over the 8 years before
  onset, with a spread floor.

### 3.3 Drought clocks (two distinct clocks)
| clock | product and reference | purpose | issue or analysis time |
|---|---|---|---|
| descriptive | CHIRPS v3, SPI-6, reference 1981–2010 (retrospective) | regional drought windows for the recovery estimands | t₀ = episode end + 1 month; follow-up to the next onset |
| hindcast | IMD 0.25° gridded rainfall, SPI-6, reference 1951–2000 (precedes every issue) | trigger and predictor for the forward hindcast | issue = episode end + 4 months |

**Cluster counts.** Three different counts appear in this paper:
- **9 descriptive clusters:** synchronised CHIRPS episodes across the three groups.
- **5 IMD clusters:** in the hindcast.
- **3 scored forward clusters:** with both models scored.

The spatial effective sample size of rainfall forcing is a different statistic. Bretherton N_eff of regional SPI-6 is
1.35–1.41 for the three Karnataka groups; it is not an event count.

### 3.4 Recovery intervals and denominators
For each pixel and index, impact is two consecutive valid observations ≤ −1 z within [onset, t₀ + 6]. Recovery is two
consecutive valid observations ≥ −0.5 z, with gaps ≤ 3 months. Recovery time is the interval [L, U]: L is the last month
known not recovered, U the first confirmed recovery month, and U = ∞ if right-censored.

The paired lag D = T_NDMI − T_NDVI has identification bounds [L_M − U_G, U_M − L_G].

**Denominators** (drought analysis windows):

| set | definition | pixels |
|---|---|---|
| P0 | eligible | 112,432 |
| P1 | jointly impacted | 40,907 |
| P2 | both recovered | 39,064 |

**Paired final states within P1** (sum = P1, tested):

| state | pixels |
|---|---|
| both recovered | 39,064 |
| NDVI recovered, NDMI censored | 445 |
| NDVI censored, NDMI recovered | 757 |
| both censored | 641 |

**Correction of a published count.** A count of 11,760 "right-censored" pixels published in Phase 2B was taken over P0
in all windows, including pixels impacted in one index only. The count within P1 is 4,689 (all windows).

### 3.5 Estimators
- **M0 (threshold intervals).** The intervals above, with Manski-type bounds on prevalences.
- **M2 (univariate state space).** Kalman smoothing of each index with quality-dependent measurement variance; recovery
  time from the smoothed state.
- **M3 (bivariate state space).** A joint NDVI/NDMI state with correlated measurement errors.

Retrospective smoothing is used for labels only, never for forecast features.

### 3.6 Simulation on real masks (SYNTHETIC)
**Design.** Pixel trajectories with known NDVI and NDMI recovery months were drawn and then sampled through the real
monthly observation masks of the development blocks.
- Nominal lags: −4 … +4 months.
- Noise: AR(1) process noise plus Gaussian measurement noise.

**Twelve scenarios** varied:
- disturbance depth;
- noise level and autocorrelation;
- correlated cross-index noise;
- an NDMI sensor bias;
- halved observations;
- repeated disturbance;
- short reversals;
- slow recovery.

**What is reported.** Errors are reported against the *realised* noise-free lag, since sampling makes it differ from
the nominal one. We report:
- the false-call rate among pixels with realised |D| < 2;
- the false-discovery proportion among calls with |D| ≥ 2;
- interval coverage of the noise-free recovery month.

The lag definitions are exactly those of the simulator (`src/ecoresolve/recovery/synthetic.py`). Results include a
generator off-by-one fix made in Phase 2B, which changed results by ≤ 0.02.

### 3.7 Matched drought–placebo design
**Placebo windows.** Non-drought windows defined from rainfall criteria alone. Each drought block-window was matched to
placebo windows of the same block with similar:
- season;
- sensor era;
- follow-up length;
- observation count.

Placebos were not chosen by their results.

**Estimand.** A₂ is the share of P1 pixels with NDMI later by ≥ 2 months. The contrast is drought A₂ minus the mean of
its matched placebos' A₂:
- averaged per drought block-window (unit), then per event (event-balanced);
- uncertainty from a cluster × block bootstrap;
- leave-one-event-out and leave-one-placebo-out ranges;
- for M0, the identification range from the interval bounds.

**Impact occurrence.** Compared over an equal 8-month exposure from onset, restricted to 4–8 valid observations, and
event-balanced.

### 3.8 Bounded block-mean trajectory experiment (frozen)
**Model (TM).** A partially pooled parametric mean path μ(t) = −A[r + (1 − r)e^{−t/τ}] per block and index, with an
event-level fit and penalised block fits.
- T* is the first month with μ ≥ −0.5 z; ΔT* = T*_M − T*_G.
- Uncertainty from an AR(1) parametric bootstrap (B = 200; 90% intervals).
- The model abstains if:
  - the fit fails;
  - the deficit is < 0.75 z;
  - T* is infinite in > 50% of refits;
  - the interval is wider than 12 months.

**Comparator (C0).** A threshold rule on the block mean.

**Freeze.** Six acceptance rules were frozen before fitting (`research/phase2c_protocol.md` §3.3):
- false alarms ≤ 0.10;
- sensitivity ≥ 0.50 at ±4 months and ≥ 0.25 at ±2 months;
- coverage ≥ 0.80;
- abstention ≤ 0.40;
- |bias| ≤ 1 month;
- real matched-placebo call rate ≤ 0.10.

One simulation pass (14 scenarios × 5 repetitions × 60 blocks), then one real pass.

### 3.9 Exploratory six-month recovery hindcast
**Target.** For tall-tree pixels at risk at issue (jointly impacted, not yet jointly recovered), the block fraction
confirmed jointly recovered within 6 months.
- Lower, upper and midpoint fractions bound the unresolved share.
- **Models:** H0 is the training rate; H1 is ridge logistic regression on issue-time NDVI/NDMI anomalies and IMD SPI-6.
- **Evaluation:** forward chaining over clusters; leave-one-cluster-out as a secondary check.
- **Pre-declared stability rule:** the ordering is stable if it agrees across labels and survives deleting any single
  test *event*.

**Disclosed future-based choices.** These are retrospective conveniences, not forecast inputs:
1. Two North-Eastern Dry events were excluded because the next IMD onset fell within the horizon.
2. Pixels with a later-epoch cropland or built-up label were removed as competing conversion.
3. The local NDMI offset was estimated on 2013–2022 pairs.
4. The cutoff-invariance rebuild truncated Landsat scenes only. The episode table, land-cover maps, offset and these
   exclusions were held fixed.

## 4. Results

### 4.1 What the estimators can resolve under real masks (SYNTHETIC; Fig. 1, Table 4)
**M0, base scenario:**
- Among pixels whose realised noise-free lag was below two months, M0 called a lag of ≥ 2 months in either direction
  for 45–64%.
- Of all its ≥ 2-month calls, 28–41% were false discoveries.
- M0 intervals contained the noise-free recovery month for only 37% (NDVI) and 40% (NDMI) of pixels.
- Of pairs with zero-width intervals, only 8% were exact.
- In real data, 65.7% (NDVI) and 65.4% (NDMI) of M0 intervals had zero width. These widths reflect when observations
  happened to fall; they do not indicate precision.

**State-space methods (M2, M3):**
- False-call rates of 0–0.04 and false-discovery proportions of 0–0.10.
- Achieved largely by losing sensitivity. In a realistic-persistence scenario, M3 had a false-call rate ≈ 0 with
  sensitivity ≈ 0 (`reports/measurement_model_comparison.md`).
- A low discordance estimate from these methods is therefore not evidence of synchrony.

**Reading.** The tested methods struggled with short lags under the sampled masks and noise regimes. Larger lags were
also often missed. We do not claim a universal resolution limit: the limit depends on the masks, the noise and the
recovery margin.

### 4.2 No clear drought-specific timing direction (Fig. 2, Table 5)
**Sample.** 193 matched pairs: 99 drought block-windows, 13 events, 9 descriptive clusters.

| method | contrast | bootstrap 95% | other ranges |
|---|---|---|---|
| M0 | −0.045 | −0.122 to +0.015 | identification range −0.473 to +0.401; leave-one-event-out −0.055 to −0.027; leave-one-placebo-out −0.072 to −0.015 |
| M2 | +0.018 | −0.163 to +0.137 | — |
| M3 | −0.021 | −0.119 to +0.053 | leave-one-event-out −0.043 to −0.003 |

**Reading.** No clear drought-specific direction was detected.
- This is not evidence of equivalence: the intervals are wide.
- It is not evidence that biological timing is identical in drought and non-drought conditions.
- The negative M3 drought A₂ reported in Phase 2B (−0.12) also appeared in matched placebo windows (−0.06 to −0.14).
  It is therefore not a drought effect.

**Common sample.** On the common sample of pixels jointly impacted under all three methods (18,440 pixels, 67
block-window units), the ordering of the methods was unchanged: M0 [−0.273, +0.133], M2 −0.083, M3 −0.116 (Table 3).

### 4.3 Impact occurrence is drought-specific (Fig. 3, Table 6)
| exposure definition | drought windows | placebo windows |
|---|---|---|
| Phase 2B, as published (onset … end + 6, pixel-pooled) | 30.9% | 9.8% |
| equal 8-month exposure, 4–8 valid observations, event-balanced | **21.7%** | **5.8%** |

- Event-level ranges were 0–69% (drought) and 0–51% (placebo; the maximum is P200409).
- The difference persists when exposure length and observation opportunity are equalised.
- This is a descriptive contrast of spectral impact flags. It does not attribute individual flags to drought.

### 4.4 A block-mean trajectory model passes its frozen rules but rarely applies (Fig. 4, Table 7)
**Simulation (SYNTHETIC):**

| metric | TM | C0 |
|---|---|---|
| false-alarm rate, no-lag scenarios | 0.007–0.050 | 0.11–0.14 |
| sensitivity at ±4 / ±2 months | 0.66, 0.65 / 0.35, 0.29 | 0.31–0.33 / 0.17–0.21 |
| 90% coverage, core scenarios | 0.93–1.00 | 0.22–0.71 |
| wrong-direction calls | none | 1–3% |

- **Verdict under the frozen rules:** TM accepted, C0 failed.
- **Real matched placebos:** TM call rate 8/90 = 0.089 against the ≤ 0.10 rule. Nine calls (0.100) would also have
  passed; failure starts at 10/90.

**Real data:**
- TM abstained on 74% of 139 drought block-windows, mainly because the block-mean deficit was below 0.75 z.
- Real fitted deficits had medians of 0.92 z (NDVI) and 0.49 z (NDMI). The simulator assumed 2.5 z.
- The simulator also assumed a higher NDVI–NDMI residual correlation (≈ 0.93) than real pre-onset block means show
  (median ≈ 0.70). Its false-alarm rates are therefore probably optimistic.
- All real calls were greenness-later: 4 of 139 drought windows and 8 of 90 matched placebos.

**Two distinct limits.**
- The model's *fitted unrecovered fraction* r is estimable.
- But blocks that do not recover cannot be *timed*. The frozen rules abstain on 99–100% of non-recovering simulated
  blocks.

TM was not refitted after these findings.

### 4.5 Six-month recovery hindcast: exploratory and inconclusive (Fig. 5, Table 8)
**Sample.** Tall tree: 111 candidate block-events gave 36 usable block-events (11 events, 5 IMD clusters; 7,403 risk
pixels).
- Six-month status: 5,470 confirmed, 1,410 observed non-recovery, 523 unresolved (7.1%).
- Main loss: pixels not impacted in both indices before issue.

**Pre-declared result.**
- Forward chain over 22 block-events, 7 events and 3 scored clusters: event-balanced absolute error (midpoint) H0 0.286
  vs H1 0.208.
- The ordering is the same under lower, upper and midpoint labels, and survives deleting any single test event. It is
  therefore stable by the pre-declared rule.
- Leave-one-cluster-out: H0 0.292, H1 0.272.

**Post-hoc checks (labelled as such):**
- Deleting the whole 2016–17 cluster flips the ordering (+0.008).
- A pixel-weighted training rate without features scores 0.229. Most of H1's gain is weighting, not features.
- Coefficients change sign between folds.
- 2016+ events have ≈ 0% unresolved and fractions of 0.91–0.96, against 0.0–0.8 before 2008. The base rate is
  confounded with sensor era.

**Verdict.** Inconclusive. Recovery forecasting remains a future question.

## 5. Limitations
1. **Development sample only.** 31 blocks, 3 groups and 9 descriptive clusters. Nothing here is validated on
   geographically or temporally held-out data.
2. **Simulators are models.** The pixel simulator (AR(1) process, Gaussian noise, exponential paths) and the TM
   simulator (amplitude 2.5 z; cross-correlation 0.93) are simplifications. The TM simulator was mis-calibrated in
   amplitude relative to real block means. The resolution results apply to the sampled masks and noise regimes only.
3. **Placebos are not truth.** They control for measurement and sampling under non-drought rainfall, not for every
   confounder. Sensor-era matching used two eras.
4. **Harmonisation.** The published coefficients were fitted in CONUS. The local NDMI offset uses post-2013 pairs.
   Directional NDMI-vs-NDVI claims would need single-sensor confirmation; we make none.
5. **Land cover.** GLCLUC epochs are retrospective products, 5 years apart. Planted vs natural trees cannot be
   separated. Conversion within an epoch is unobserved.
6. **Rainfall products.** CHIRPS and IMD disagree on event identity. CHIRPS v3 is retrospective.
7. **Earlier inspected values.** Phase-1 site medians and Phase-2 sensor pairs from the locked period were inspected
   earlier in development footprints. They are quarantined from any future temporal test. We do not claim a pristine
   archive.
8. **Access levels.** Several closest studies were read at abstract or metadata level only (Section 2).

## 6. Discussion
**Two questions that are easy to conflate.**
- *Does drought change whether spectral impacts occur?* In this sample, yes, robustly (21.7% vs 5.8%).
- *Does drought change which index recovers first?* Here no clear drought-specific direction was detected. The
  pixel-level estimators could not reliably resolve the short lags that would matter.

**Why the M0 numbers mislead without this design.** Read on its own, a 20–30% "definite lag" prevalence from M0 looks
like a finding. The simulation on real masks shows it is largely what sampling produces without any lag. The matched
placebo shows the same prevalence outside droughts.

**State-space smoothing helps, with a cost.** It cuts false calls but loses sensitivity. A near-zero discordance from a
smoother cannot be read as synchrony.

**Block-mean timing is feasible only where block means move.** Most real drought windows in these blocks do not move
block means enough. A frozen trajectory model can be well behaved in simulation yet rarely applicable. That gap is
itself informative for designing monitoring products.

**Implications for monitoring and forecasting design:**
- (i) Prefer impact-occurrence targets over paired-timing targets at Landsat sampling in monsoon regions.
- (ii) Report denominators, unresolved shares and identification ranges, not only point prevalences.
- (iii) Pair every drought estimate with matched non-drought windows.
- (iv) Count replication in independent drought events and clusters, not pixels.

**What would change the conclusion.**
- Denser observations (Sentinel-2, SAR) or multi-sensor fusion.
- Larger, deeper droughts.
- Event replication across independent regions.

Each of these is a separate study.

## 7. Reproducibility
**Code and environment.** All code is in `src/ecoresolve` and `scripts/` (Python 3.13; package versions in each JSON
manifest).

**Data.** Raw and intermediate data are regenerated from public sources:
- Landsat C2 L2 via the Microsoft Planetary Computer STAC;
- CHIRPS v3 via CHC HTTP;
- IMD gridded rainfall, under its terms;
- GLAD GLCLUC.

No credentials or paid services were used.

**Commands** (repository root, `.venv`):
```
python scripts/phase2c_reconcile.py --recompute && python scripts/phase2c_reconcile.py   # Sections 3.4, 4.1-4.3
python scripts/phase2c_trajectory_experiment.py --stage all --jobs 8                     # Section 4.4
python scripts/phase2c_hindcast.py && python scripts/phase2c_hindcast.py --variant jensen # Section 4.5
python scripts/phase3_taluk_sensitivity.py                                               # Section 3.1
python scripts/manuscript_figures.py                                                     # figures and tables
python -m pytest                                                                         # unit tests
```

**Locks.** Results were computed under the frozen protocols `research/phase2c_protocol.md` (commit 109b103) and
`research/phase3_protocol.md` (commit f31b140). Lock audits are in `reports/phase2c/lock_*.csv` and
`data/processed/phase3/lock_lists.json`.

## Figures
- **Fig. 1** (`manuscripts/figures/fig1_synthetic_identifiability.png`). SYNTHETIC, base scenario on real masks.
  (a) False-call rate among pixels with realised |D| < 2 by nominal lag. (b) False-discovery proportion of ≥ 2-month
  calls. Methods M0, M2, M3.
- **Fig. 2** (`fig2_matched_drought_minus_placebo.png`). Drought minus matched placebo A₂ by method:
  - point estimate and bootstrap 95% interval;
  - thin line: leave-one-event/placebo-out range;
  - dotted line: M0 identification range.
- **Fig. 3** (`fig3_impact_occurrence.png`). Joint impact occurrence in drought and matched non-drought windows under
  three exposure definitions.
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
| T8 / T8b | pilot hindcast events and summary |

`provenance.csv` maps each table and figure to its source file and commit.

## References (identifiers verified as recorded in `research/reference_verification.csv` and `research/novelty_matrix.csv`; access level in brackets)
- Anwer, Hu & Batunacun (2026). Root-zone moisture governs vegetation recovery after drought across the Mongolian
  plateau. *Ecological Indicators*. doi:10.1016/j.ecolind.2026.115683 [abstract]
- De Vos, K., Gebruers, S., Degerickx, J., et al. (2025). Predicting below-average NDVI anomalies for agricultural
  drought impact forecasting. *Remote Sensing of Environment* 330:114980. doi:10.1016/j.rse.2025.114980 [abstract
  reconstructed from OpenAlex; not verbatim]
- Dou et al. (2024). Satellite observations indicate slower recovery of woody components compared to upper-canopy and
  leaves in tropical rainforests after drought. *Communications Earth & Environment*. doi:10.1038/s43247-024-01892-9
  [abstract]
- Jensen, E.R., et al. (2026). Cross-sensor differences in Landsat Collection 2 spectral vegetation indices alter
  environmental inference. *Environmental Research Letters* 21:234033. doi:10.1088/1748-9326/aec6b3 [full text,
  Table 1]
- Kahveci et al. (2026). Topographic modulation of Landsat-derived greening and moisture-related spectral decoupling in
  semiarid transition forests of the Kelkit Basin, Türkiye. *Environ. Monit. Assess.* (PubMed 43149855) [metadata]
- Khalil (2026). Robust doubly censored Weibull modelling of NDVI-based burn-scar persistence in satellite time series.
  *Adv. Stat. Clim. Meteorol. Oceanogr.* 12:111. doi:10.5194/ascmo-12-111-2026 [abstract]
- Kladny et al. (2024). [exact title to be copied from the registered record; topic: deep-learning prediction of
  vegetation response to extreme drought] *Ecological Informatics*. doi:10.1016/j.ecoinf.2024.102474 [abstract]
- Manjunatha et al. (2026). A PCA-based composite drought index integrating meteorological and vegetation indicators in
  the North-Eastern Dry Zone of Karnataka, India. *Discover Geoscience*. doi:10.1007/s44288-026-00810-0 [abstract]
- Schwalm, C.R., et al. (2017). Global patterns of drought recovery. *Nature* (OpenAlex W2486852991) [title only]
- Smith et al. (2023). Reliability of resilience estimation based on multi-instrument time series. *Earth System
  Dynamics* 14:173. doi:10.5194/esd-14-173-2023 [abstract]
- Wang & Zhang (2026). Phenological artifacts in satellite-based agricultural drought assessment: limitations of
  detrended and deseasonalized NDVI metrics for crop stress evaluation. *Remote Sensing* 18:4118.
  doi:10.3390/rs18234118 [abstract]
- Yan, Y., Hong, S., Chen, A., Peñuelas, J., Allen, C.D., Hammond, W.M., Munson, S.M., Myneni, R.B., Piao, S. (2025).
  Satellite-based evidence of recent decline in global forest recovery rate from tree mortality events. *Nature
  Plants* 11:731–742. doi:10.1038/s41477-025-01948-4 [metadata only]
- [R07] Yao, Y., Liu, Y., Zhou, S., et al. (2023). Soil moisture determines the recovery time of ecosystems from
  drought. *Global Change Biology*. doi:10.1111/gcb.16620 [abstract]

*To complete before submission:* full texts of Dou 2024, Yan 2025, De Vos 2025, Kahveci 2026 and Anwer 2026; the full
author lists; datasets (Landsat C2, CHIRPS v3, IMD, GLCLUC) with their recommended citations.

---

## Appendix A. Number provenance (every number in the text)
| number(s) | source file | commit |
|---|---|---|
| 31 blocks, zones, taluk sensitivity | `reports/phase2c/block_taluk_zone.csv`, `reports/phase3/taluk_sensitivity.csv` | 2cf2726; Phase-3 commit (see handover) |
| P0/P1/P2, paired states, 11,760 / 4,689 | `reports/phase2c/denominators_reconciled.csv`, `reconciliation_log.json` | 2cf2726 |
| 9 / 5 / 3 clusters | `reports/phase2c/cluster_reconciliation.csv`, `hindcast_summary.json` | 2cf2726 |
| N_eff 1.35–1.41 | `research/regional_event_independence_audit.md` | 75f9cee |
| NDMI bias 0.011–0.015; offset −0.0105 | `research/ndmi_harmonization_validation.md` | 75f9cee |
| FPR 0.45–0.64, FDP 0.28–0.41, coverage 37/40%, 8% exact | `reports/phase2c/synthetic_fpr_fdp_realised_lag.csv` | 2cf2726 |
| M2/M3 FPR 0–0.04, FDP 0–0.10 | same | 2cf2726 |
| M3 FPR ≈ 0, sensitivity ≈ 0 (realistic) | `reports/measurement_model_comparison.md` | 89f250d |
| zero-width 65.7 / 65.4% | `reports/phase2c_reconciliation.md` §10 | 2cf2726 |
| matched contrasts, ranges, 193 / 99 / 13 / 9 | `reports/phase2c/matched_drought_minus_placebo.csv` | 2cf2726 |
| common sample 18,440 / 67; method ordering | `reports/phase2c/methods_on_common_sample.csv` | 2cf2726 |
| 30.9 / 9.8%, 21.7 / 5.8%, event ranges | `reports/phase2c/impact_contrast_comparable_exposure.csv` | 2cf2726 |
| TM / C0 scorecard; 8/90; 74%; A medians; 4/139 | `reports/phase2c/trajectory_scorecard.csv`, `trajectory_acceptance.json`, `trajectory_real_calls.csv` | 2cf2726 |
| residual cross-correlation 0.70 vs 0.93 | `reports/phase2c_trajectory_scorecard.md` §4 | 2cf2726 |
| hindcast 111 / 36 / 7,403 / 5,470 / 1,410 / 523; 0.286 / 0.208; 0.292 / 0.272; 0.229; +0.008 | `reports/phase2c/hindcast_summary.json`, `hindcast_event_scores_tall_tree.csv`, `reports/phase2c_hindcast_pilot.md` | 2cf2726 |
| corrections (rule-6 margin; TM non-recovery; C1 wording) | `reports/phase2c_trajectory_scorecard.md` (erratum), DECISIONS D-035 | Phase-3 commit |
