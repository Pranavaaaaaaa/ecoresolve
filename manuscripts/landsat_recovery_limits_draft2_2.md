# When can Landsat time paired greenness and moisture-index recovery after meteorological drought? Evidence and limits from semi-arid woody landscapes of Karnataka, India

*Working manuscript, draft 2.2, 2026-12-19 (dated amendment to draft 2.1 made during Phase 6: Appendix C only). Not
submitted. Drafts 1, 2 and 2.1 are kept unchanged at `manuscripts/landsat_recovery_limits.md`,
`manuscripts/landsat_recovery_limits_draft2.md` and `manuscripts/landsat_recovery_limits_draft2_1.md`. Every change is
listed in `manuscripts/draft2_changelog.md` (sections "Draft 2.1" and "Draft 2.2"). The survey-prioritisation and
state-engine work (Phases 5–6) is a separate planning study and is not part of this paper. In any later clean journal copy, this draft-history note, the changelog references and the
appendices for the PI are moved out of the scientific text.*

**Provisional venue (for PI decision).** IEEE Journal of Selected Topics in Applied Earth Observations and Remote
Sensing (JSTARS). The framing stresses measurement reliability and reproducible limits rather than a new ecological
finding.
- **Format.** The journal's author page asks for a single-paragraph abstract of 150–250 words, self-contained, without
  abbreviations or references; double-column format; IEEE reference style; ORCID for all authors.
- **Cost.** JSTARS is fully open access, with an article processing charge stated as US $1,800 for submissions from
  2025. Paying it is a funding decision for the PI; nothing has been submitted or paid.

**Scope.** Every number comes from a saved result. The provenance table in Appendix A gives the file and commit for
each one.

**Not included.** The international development hindcast (Phase 3) and the Phase-4 geographic replication attempt are
separate studies and are not part of this paper. The replication attempt ended INCONCLUSIVE on a pre-specified coverage
failure before any held-out outcome was read (`reports/phase4_verdict.md`).

**Status.** Exploratory development-sample evidence.
- Authors, author order, affiliations, funding and submission approval are **unassigned**, for the PI to decide.
- Appendix B is the human contribution checklist; Appendix C is a section-by-section acknowledgements proposal for AI-generated content (IEEE policy).

---

## Abstract
*(JSTARS form: one paragraph, 150–250 words, no abbreviations.)*

Satellite greenness and moisture-sensitive vegetation indices are often read as separate views of canopy condition. That
makes the timing of their recovery after drought an attractive monitoring target. We asked a prior question: under real
Landsat sampling, can the order of post-drought greenness and moisture-index spectral recovery be resolved, and is any
ordering specific to drought? We used 31 development blocks in semi-arid Karnataka, India, Landsat surface reflectance
harmonised across sensors, and drought windows defined only from rainfall. Three recovery-timing estimators were
compared: interval-censored threshold crossing, univariate state-space smoothing and bivariate state-space smoothing.
Simulations through the real observation masks showed that the threshold method assigned a lag of two months or more to
45–64% of pixels whose true lag was shorter. The smoothers avoided false calls mainly by losing sensitivity. On real
data, the signed difference between the shares of pixels with moisture-index-later and greenness-later recovery of two
months or more was compared between drought windows and matched non-drought windows. The drought-minus-non-drought
contrast was close to zero for all three estimators, with wide uncertainty. In contrast, an equal eight-month exposure
showed joint spectral impact flags in 21.7% of pixels in drought windows against 5.8% in non-drought windows. A frozen
block-mean trajectory model passed its simulation rules but abstained on most real drought windows. In this sample,
monthly Landsat series supported statements about whether spectral impacts occurred, but not about which index recovered
first.

*(Word count of the abstract paragraph: 233, counted by script.)*

**Structured summary** (for internal review; not part of the submission abstract):

**Data and design.**
- 31 development blocks of 1.92 km, drawn in three sampling groups. These map to five official agro-climatic zones of
  Karnataka, India (§3.1).
- Landsat Collection 2 surface reflectance, 1994–2023 (outcomes used only through May 2023), harmonised to OLI.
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
- **Real data, drought minus placebo.** The estimand is the signed asymmetry A₂ = π⁺ − π⁻ (§3.7):
  - π⁺ is the share of a unit's jointly impacted pixels with NDMI recovering ≥ 2 months *later* than NDVI;
  - π⁻ is the share with NDMI recovering ≥ 2 months *earlier*.

  The event-balanced drought-minus-matched-placebo contrast in A₂ was close to zero for all methods:
  - M0 −0.045 (bootstrap 95% −0.122 to +0.015; identification range −0.473 to +0.401);
  - M2 +0.018 (−0.163 to +0.137);
  - M3 −0.021 (−0.119 to +0.053).

  These are contrasts, not drought-window levels. The drought-window A₂ itself was negative for all methods
  (M0 −0.092, M2 −0.072, M3 −0.122), but similar values occurred in placebo windows. No clear drought-specific direction
  was detected.
- **Impact occurrence differed.** Over the same 8-month exposure from onset, restricted to pixels with 4–8 valid
  monthly composites, 21.7% of pixels in drought windows met a joint NDVI + NDMI impact rule, against 5.8% in
  non-drought windows. Both are means of per-window rates (event-balanced). These windows were **not** pair-matched:
  all eligible windows of each kind were used.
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

The evidence is from a development sample. No outcome from the locked geographic regions or from the locked period
(June 2023 onward) was used in any result. The archive was not untouched, however: some quantities in development
footprints were inspected earlier and are quarantined (Limitation 7).

## 2. Related work and access levels
**Access levels.** We record what we actually read: full text, abstract, or metadata only
(`research/reference_verification.csv`, `research/novelty_matrix.csv`). Absence of a topic in an abstract is not
evidence of its absence from the paper.

**Indicator-specific recovery after meteorological drought.**
- *Woody components, tropical rainforest.* Dou et al. (2024) compared recovery times of three indicators in tropical
  rainforests (full text read: Methods and Results, open access under CC BY-NC-ND 4.0):
  - woody components from L-band vegetation optical depth;
  - the upper canopy from X-band vegetation optical depth;
  - leaves from MODIS leaf area index.

  Their design:
  - monthly 0.25° data, 2010–2022;
  - deseasonalised and detrended anomalies;
  - impact when the anomaly falls below −0.5 standard deviations;
  - drought start requiring both SPEI-3 < −1 *and* the vegetation response;
  - recovery time counted from the anomaly minimum (or the drought end) until the anomaly returns above −0.5 standard
    deviations.

  They reported slower recovery of the woody component. This is the closest precedent for *differences between
  indicators*. It differs from ours in five ways:
  - passive-microwave and MODIS products at 0.25°, not paired Landsat reflectance indices at 30 m;
  - drought onset conditioned partly on the vegetation response, whereas ours uses rainfall alone;
  - detrending;
  - no interval or right censoring of recovery times;
  - no non-drought control windows.
- *Recovery order in drylands.* Anwer, Hu and Batunacun (2026) studied the recovery order of indicators across the
  Mongolian plateau. We read the abstract; the full text is not accessible to us (HTTP 403, rechecked 2026-12-19).
  - **Their baseline test, from the abstract.** A baseline-screening test found that 57% of driest-quartile fluorescence
    events had near-zero pre-drought baselines. Screening them out reduced an apparent +80-day greenness-first reversal
    to +8 days.
  - **Cadence and censoring (externally supplied notes, not read by us).** The research strategist's review supplied
    notes on their Methods and robustness sections, which we have not been able to verify against the text:
    - they compare 8-day GOSIF with a 16-day matched cadence, and the paired median GOSIF − NDVI recovery difference
      changes from −8 to +64 days;
    - this cadence effect is distinct from the dry-quartile baseline screen (+80 → +8 days);
    - they also use survival analyses.
  - **What this means for our claims.** On those notes, cadence handling, recovery ordering and censoring are each
    already present in the closest prior work. We therefore do **not** claim any of them, alone, as new.
  - **Our baseline handling is a different operation.** We floor the spread (scale) of a robust seasonal baseline and
    add a matched non-drought control. Screening out events with near-zero baselines, as Anwer et al. do, removes
    events. Flooring a scale estimate keeps every event and limits standardised anomalies. The two are not
    interchangeable, and neither substitutes for the other.
- *Recovery-time definitions and drivers.* Yao et al. (2023) define recovery time and relate it to soil moisture
  (abstract read). Schwalm et al. (2017) provide the canonical global framing (title only).

**Recovery after mortality events, not meteorological drought.** Yan et al. (2025, *Nature Plants*) report a recent
decline in global forest recovery rate after **tree-mortality events**. We had metadata only: the landing page required
a login, and no abstract text was available (rechecked 2026-12-19). A public USGS publication record exists
(pubs.usgs.gov/publication/70271426), but our automated request to it returned HTTP 403 on 2026-12-19, so it was not
read.
- Their disturbance is observed mortality. Ours is meteorological drought exposure, defined from rainfall alone.
- Their estimand is a recovery *rate*. Ours is the *identifiability of paired timing* between two indices.
- We do not compare results beyond what the title and metadata state.

**Forecasting index states.** De Vos et al. (2025, *Remote Sensing of Environment*) forecast below-average NDVI
anomalies as a proxy for agricultural drought impact in Africa, up to three months ahead. They used machine learning on
Earth-observation, meteorological-forecast and static predictors. We read an abstract reconstructed from an OpenAlex
index; the publisher page returned HTTP 403.
- Their aim (operational forecasting of an NDVI state) differs from ours (whether paired recovery timing is resolvable).
- Their study is the closest antecedent of the *separate* Phase-3 international hindcast, not of this paper.
- The strategist's notes (externally supplied, not read by us) say they used 2021-2022 for independent **temporal**
  validation. That is a temporal hold-out, distinct from the **geographic** confirmation attempted (and found
  inconclusive) in our separate Phase-4 study. The two should not be conflated.
- Kladny et al. (2024), "Enhanced prediction of vegetation responses to extreme drought using deep learning and Earth
  observation data", predict vegetation response to extreme drought with deep learning (abstract read). The university
  repository copy could not be opened (HTTP 500 and timeouts). The publisher route (ScienceDirect pii
  S1574954124000165) returned HTTP 403 to our request on 2026-12-19. Access level: abstract only.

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
(abstract read).

**Türkiye.** Kahveci and Malkoçoğlu (2026, *Environ. Monit. Assess.* 199:47) studied topographic modulation of change
in SAVI (a soil-adjusted greenness index) and NDMI in the Kelkit Basin, Türkiye (PubMed abstract read; the Springer
full text requires sign-in).
- **Data.** Changes between three 3-year summer composites (1984–86, 2004–06, 2023–25).
- **Models.** Local spatial autocorrelation (LISA) and spatial error models.
- **Difference from ours.** This is decadal change between composites. It is not a continuous series, not
  drought-event-specific and does not time recovery.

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

**Sampling groups vs official zones.** The 31 blocks were drawn in **three sampling groups**: Eastern Dry pilot,
Central Dry expansion and North-Eastern Dry expansion. These are the event-definition regions, not official zones.
Mapped afterwards to the **five official agro-climatic zones** (Revenue Department / KSNDMC Table 1) they fall in:

| zone | all 31 blocks | excluding 5 ambiguous |
|---|---|---|
| Eastern Dry | 16 | 15 |
| Central Dry | 6 | 6 |
| Northern Dry | 4 | 1 |
| North-Eastern Dry | 3 | 2 |
| North-Eastern Transition | 2 | 2 |

**Working taluk links (not certified boundaries).** Six post-2018 taluk names were linked to parent taluks as working
assumptions, affecting five blocks, pending official boundary evidence:
- KGF → Bangarapet;
- Kamalapur → Kalaburagi;
- Kurugodu → Ballari;
- Kanakagiri → Gangavathi and Karatagi → Gangavathi (linked separately);
- Kukunoor → Yelburga.

**Post-hoc sensitivity** (computed after the results, not pre-specified): excluding the five blocks.

| result | all blocks | excluding 5 blocks |
|---|---|---|
| matched contrast M0 | −0.0449 (99 units, 13 events) | −0.072 (77 units, 13 events) |
| matched contrast M2 | +0.0177 (46 units, 13 events) | **−0.0821** (31 units, 10 events) |
| matched contrast M3 | −0.0205 (71 units, 13 events) | −0.0316 (56 units, 11 events) |
| pilot hindcast, absolute error H0 / H1 | 0.286 / 0.208 (22 block-events) | 0.282 / 0.207 (20 block-events) |

Source: `reports/phase3/taluk_sensitivity.csv`.
- The M2 contrast changes sign when three events drop out. This shows how few events carry each method's estimate.
- It is not evidence of a direction.

**Locked areas.**
- **Regions.** Northern Dry (Bijapur, Bagalkot, Gadag), Raichur, Davanagere, the Western Ghats and Mysuru /
  Chamarajanagar were locked.
- **Period.** All outcomes from 2023-06 onward were locked.
- **What that means.** No outcome from them enters any result.
- **Earlier exposures.** Earlier exposures in development footprints are listed in Limitation 7.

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
**Impact and recovery.**
- **Impact.** For each pixel and index, impact is two consecutive valid observations ≤ −1 z within [onset, t₀ + 6].
- **Recovery.** Two consecutive valid observations ≥ −0.5 z, with gaps ≤ 3 months.

**Interval convention (discrete monthly endpoints).** Recovery time is the interval [L, U] in integer months:
- L = 1 + the month of the last valid observation known not to be recovered;
- U = the month of the first observation of the confirmed recovery run;
- U = ∞ if no confirmed run is observed before follow-up ends (right-censored).

The true recovery month T satisfies L ≤ T ≤ U.

*Example.* Suppose the last valid non-recovered observation is in month t and the confirmed run starts at the next
month, t + 1. Then L = U = t + 1, an interval of **zero width**. Zero width means only that the two observations were
adjacent. It does not mean the crossing is known more precisely than the monthly grid allows, and it does not mean the
estimate is unbiased (§4.1).

*Contrast with draft 1.* Draft 1 described L as "the last month known not recovered". That is one month earlier than
the convention in the code (`src/ecoresolve/recovery/intervals.py`), which is the one stated here.

**Paired lag.** D = T_NDMI − T_NDVI has identification bounds [D_min, D_max] = [L_M − U_G, U_M − L_G]. A pixel is:
- a definite NDMI-later lag of ≥ 2 months if D_min ≥ 2;
- a definite NDVI-later lag of ≥ 2 months if D_max ≤ −2;
- otherwise undetermined at that threshold, or censored.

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

**Correction of a previously reported count.** The Phase-2B report gave a count of 11,760 "right-censored" pixels.
That count was taken over P0 in all windows, including pixels impacted in one index only. The count within P1 is 4,689
(all windows).

**Units, pixels and windows.** The same pixel can appear in several windows, so pixel-windows, unique pixels and units
differ:

| set | pixel-windows (P1) | units (block × window, ≥ 10 P1 pixels) | unique pixels |
|---|---|---|---|
| drought, M0 / M2 / M3 (method-specific) | 40,907 / 17,621 / 26,716 | 127 / 75 / 95 (M0 / M2 / M3; A₂ rows use 40,878 / 17,559 / 26,658 pixel-windows in these units) | — |
| placebo, M0 / M2 / M3 (method-specific) | 11,301 / 5,662 / 10,002 | 95 / 56 / 87 | — |
| common to all three methods, before the unit filter | 18,440 (15,079 drought + 3,361 placebo) | — | — |
| common sample, drought, after the unit filter | **15,015** | **67** (21 blocks, 9 clusters) | 9,516 |
| common sample, placebo, after the unit filter | 3,204 | 36 (17 blocks) | 2,769 |

Draft 1 paired "18,440 pixels" with "67 units". The 18,440 counts pixel-windows before the unit filter, for drought
and placebo combined. The 67 units contain 15,015 drought pixel-windows.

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
every placebo window of the **same block** that satisfied all of these:
- the same sensor era (onset before 2013 vs 2013 or later);
- the same onset season (built into the placebo definition);
- follow-up ≥ 12 months;
- median valid observations in the first 12 follow-up months within a factor 1.5 of the drought window's.

Placebos were not chosen by their results.

**Estimand.** For each unit u (a block × window with ≥ 10 P1 pixels):
- π⁺_u is the share of its P1 pixels with a *definite NDMI-later* lag (D_min ≥ 2);
- π⁻_u is the share with a *definite NDVI-later* lag (D_max ≤ −2);
- the **signed** asymmetry is A₂,u = π⁺_u − π⁻_u, which ranges from −1 to +1. Positive means NDMI recovers later more
  often than NDVI.

*Draft 1 described A₂ as "the share of P1 pixels with NDMI later by ≥ 2 months" (π⁺ only). That was wrong: every A₂
value in drafts 1 and 2 is the signed difference.*

**How the methods enter.**
- **M0** counts only definite pixels. Undetermined pixels contribute 0 to both shares. Its identification range is
  [π⁺ − π⁻_hi, π⁺_hi − π⁻], where π⁺_hi and π⁻_hi also count every pixel whose interval allows that direction.
- **M2 and M3** use posterior probabilities of each direction in place of definite counts.

**Contrast.** For each drought unit, its A₂ minus the mean A₂ of its matched placebo units, then:
- averaged per drought block-window (unit), then per event (event-balanced);
- uncertainty from a cluster × block bootstrap;
- leave-one-event-out and leave-one-placebo-out ranges;
- for M0, the identification range from the interval bounds.

**Impact occurrence (a separate, unmatched comparison).**
- **Exposure.** The 8 monthly composites from onset to onset + 7, the same for drought and placebo windows.
- **Pixels.** P0 pixels with 4–8 valid composites in that exposure.
- **Impact flag.** The joint run rule is met in both indices.
- **Weighting.** Event-balanced means the mean of per-window rates, a window being a region × episode: 20 drought
  windows and 18 placebo windows.
- **No matching.** Windows were **not** pair-matched. All eligible windows of each kind were used, and the rates are
  not differences within matched pairs.
- **Observation-count check.** The placebo rate was also re-weighted to the drought distribution of valid-observation
  counts. The median number of valid composites was 6 for both kinds.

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

**Reading.** The tested methods struggled with short lags under the sampled masks and noise regimes, and larger lags
were also often missed. These are properties of these estimators under these simulated conditions. They are not a
universal resolution limit of Landsat: the limit depends on the masks, the noise model, the recovery margin and the
estimator.

### 4.2 No clear drought-specific timing direction (Fig. 2, Table 5)
**Sample (method-specific).** Matching is done separately for each method, because a pair needs a resolvable outcome
under that method:
- **M0:** 193 matched pairs, 99 drought block-windows;
- **M2:** 83 pairs, 46 units;
- **M3:** 150 pairs, 71 units.

All three span 13 events and 9 descriptive clusters (`reports/phase2c/matched_drought_minus_placebo.csv`). Draft 2
quoted the M0 counts without the label.

| method | contrast | bootstrap 95% | other ranges |
|---|---|---|---|
| M0 | −0.045 | −0.122 to +0.015 | identification range −0.473 to +0.401; leave-one-event-out −0.055 to −0.027; leave-one-placebo-out −0.072 to −0.015 |
| M2 | +0.018 | −0.163 to +0.137 | — |
| M3 | −0.021 | −0.119 to +0.053 | leave-one-event-out −0.043 to −0.003 |

**Leave-one-out ranges for M2.** Leave-one-event-out −0.007 to +0.050; leave-one-placebo-out +0.005 to +0.052. For M3,
leave-one-placebo-out −0.035 to −0.003.

**Reading.** No clear drought-specific direction was detected.
- This is not evidence of equivalence: the intervals are wide, and no equivalence margin was pre-specified.
- It is not evidence that biological timing is identical in drought and non-drought conditions.
- The negative M3 drought A₂ reported in Phase 2B (−0.12) also appeared in matched placebo windows (−0.06 to −0.14).
  It is therefore not specific to drought windows.

**Drought-window levels and the common sample (Table 3).** These are A₂ *levels* within drought windows, not
contrasts.

| sample | M0 | M2 | M3 |
|---|---|---|---|
| native: own P1 and units; drought units 127 / 75 / 95 | −0.092 [−0.299, +0.099] | −0.072 | −0.122 |
| common: P1 under all three methods, 67 drought units, 15,015 pixel-windows | −0.062 [−0.273, +0.133] | −0.083 | −0.116 |
| common placebo windows: 36 units, 3,204 pixel-windows | −0.074 [−0.354, +0.192] | −0.066 | −0.138 |

- M0 entries give the point estimate with its identification range in brackets.
- All three methods give negative drought-window levels; that is, NDVI-later was more frequent than NDMI-later.
- Placebo windows give levels of the same sign and size, which is why the contrasts above are near zero.

### 4.3 Joint impact flags are more frequent in drought windows (Fig. 3, Table 6)
| exposure definition | drought windows | placebo windows |
|---|---|---|
| Phase 2B as previously reported (onset … end + 6, pixel-pooled) | 30.9% | 9.8% |
| fixed 8 months from onset, pixel-pooled | 26.0% | 7.5% |
| fixed 8 months, 4–8 valid composites, pixel-pooled | 30.1% | 8.0% |
| same, placebo re-weighted to the drought observation-count distribution | — | 7.8% |
| fixed 8 months, 4–8 valid composites, event-balanced (20 / 18 windows) | **21.7%** | **5.8%** |

**Per-window ranges.**
- Drought: 0–69%, with the maximum in E201609 Central Dry.
- Placebo: 0–51%, with the maximum in P200409 Eastern Dry.

**How to read the table.**
- Drought-window flags were more frequent under every exposure definition tried.
- The comparison equalises exposure length and restricts observation opportunity. It does not pair-match windows.
- It is a descriptive difference in the frequency of spectral impact flags. It does not attribute any flag to drought
  causally, and it does not show that drought and non-drought windows are otherwise comparable.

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
7. **Earlier inspected values.** Phase-1 site medians and Phase-2 sensor pairs from the locked period (2023-06 onward)
   were inspected earlier in development footprints. They are quarantined from any future temporal test and enter no
   result here. We do not claim an untouched archive.
8. **Access levels.** Several closest studies were read at abstract or metadata level only (Section 2).

## 6. Discussion
**Two questions that are easy to conflate.**
- *Are joint spectral impact flags more frequent in drought windows than in non-drought windows?* In this sample, yes,
  under every exposure definition tried (event-balanced 21.7% vs 5.8%). This is a descriptive association between
  window type and flag frequency, not a causal attribution.
- *Does the recovery order of the two indices differ between drought and non-drought windows?* Here no clear
  drought-specific direction was detected, and the pixel-level estimators could not reliably resolve the short lags
  that would matter.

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
python scripts/phase3_taluk_sensitivity.py                                               # Section 3.1 (post hoc)
python scripts/manuscript_figures.py                                                     # figures and tables
python -m pytest                                                                         # unit tests
```

**Locks.** Results were computed under the frozen protocol `research/phase2c_protocol.md` (commit 109b103). The
Phase-3 lock lists (`research/phase3_protocol.md`, commit f31b140) and the Phase-4 access audit
(`reports/phase4_access_audit.md`) confirm that no locked outcome was used. Lock audits are in
`reports/phase2c/lock_*.csv` and `data/processed/phase3/lock_lists.json`.

**Prospective and post-hoc analyses.**
- **Pre-specified** in `research/phase2c_protocol.md` before the results were computed:
  - the matched contrast with its leave-one-event and leave-one-placebo ranges;
  - the equal-exposure impact comparison;
  - the trajectory experiment and its six rules;
  - the hindcast stability rule.
- **Post hoc, labelled where they appear:**
  - the taluk exclusion sensitivity (§3.1);
  - the hindcast cluster deletion, weighting and coefficient checks (§4.5);
  - the placebo re-weighting by observation count (§4.3).

## Figures
- **Fig. 1** (`manuscripts/figures/fig1_synthetic_identifiability.png`). SYNTHETIC, base scenario on real masks.
  (a) False-call rate among pixels with realised |D| < 2 by nominal lag. (b) False-discovery proportion of ≥ 2-month
  calls. Methods M0, M2, M3.
- **Fig. 2** (`fig2_matched_drought_minus_placebo.png`). Drought minus matched placebo difference in the signed
  asymmetry A₂ = π⁺ − π⁻ (share NDMI-later ≥ 2 months minus share NDVI-later ≥ 2 months) by method:
  - point estimate and bootstrap 95% interval;
  - thin line: leave-one-event/placebo-out range;
  - dotted line: M0 identification range.
- **Fig. 3** (`fig3_impact_occurrence.png`). Joint impact occurrence in drought and non-drought (placebo) windows
  under three exposure definitions. The windows are not pair-matched (§3.7).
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
- Anwer, H.A., Hu, Y., Batunacun (2026). Root-zone moisture governs vegetation recovery after drought across the
  Mongolian plateau. *Ecological Indicators* 192:115683. doi:10.1016/j.ecolind.2026.115683 [abstract; full text HTTP 403]
- De Vos, K., Gebruers, S., Degerickx, J., et al. (2025). Predicting below-average NDVI anomalies for agricultural
  drought impact forecasting. *Remote Sensing of Environment* 330:114980. doi:10.1016/j.rse.2025.114980 [abstract
  reconstructed from OpenAlex, not verbatim; full text HTTP 403]
- Dou et al. (2024). Satellite observations indicate slower recovery of woody components compared to upper-canopy and
  leaves in tropical rainforests after drought. *Communications Earth & Environment* 5:725.
  doi:10.1038/s43247-024-01892-9 [full text, open access CC BY-NC-ND 4.0: Methods and Results read]
- Jensen, E.R., et al. (2026). Cross-sensor differences in Landsat Collection 2 spectral vegetation indices alter
  environmental inference. *Environmental Research Letters* 21:234033. doi:10.1088/1748-9326/aec6b3 [full text,
  Table 1]
- Kahveci, E., Malkoçoğlu, S. (2026). Topographic modulation of Landsat-derived greening and moisture-related spectral
  decoupling in semiarid transition forests of the Kelkit Basin, Türkiye. *Environmental Monitoring and Assessment*
  199(1):47. doi:10.1007/s10661-026-16279-w (PubMed 43149855) [abstract (PubMed); full text behind sign-in]
- Khalil (2026). Robust doubly censored Weibull modelling of NDVI-based burn-scar persistence in satellite time series.
  *Adv. Stat. Clim. Meteorol. Oceanogr.* 12:111. doi:10.5194/ascmo-12-111-2026 [abstract]
- Kladny, Milanta, Mraz, Hufkens & Stocker (2024). Enhanced prediction of vegetation responses
  to extreme drought using deep learning and Earth observation data. *Ecological Informatics* 80:102474.
  doi:10.1016/j.ecoinf.2024.102474 [abstract; repository copy hdl 10900/154326 unreachable]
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
  Plants* 11:731–742. doi:10.1038/s41477-025-01948-4 [metadata only; login wall]
- [R07] Yao, Y., Liu, Y., Zhou, S., et al. (2023). Soil moisture determines the recovery time of ecosystems from
  drought. *Global Change Biology*. doi:10.1111/gcb.16620 [abstract]

*To complete before submission:*
- full texts of Yan 2025, De Vos 2025, Kahveci 2026, Anwer 2026 and Kladny 2024, via legal institutional access
  (see `research/phase4_literature_access.md`);
- the full author lists of the "et al." entries;
- the datasets (Landsat C2, CHIRPS v3, IMD, GLCLUC) with their recommended citations;
- conversion to IEEE reference style.

---

## Appendix A. Number provenance (every number in the text)
| number(s) | source file | commit |
|---|---|---|
| 31 blocks, zones | `reports/phase2c/block_taluk_zone.csv` | 2cf2726 |
| taluk sensitivity (all methods, hindcast) | `reports/phase3/taluk_sensitivity.csv` | f44a752 |
| P0/P1/P2, paired states, 11,760 / 4,689 | `reports/phase2c/denominators_reconciled.csv`, `reconciliation_log.json` | 2cf2726 |
| 9 / 5 / 3 clusters | `reports/phase2c/cluster_reconciliation.csv`, `hindcast_summary.json` | 2cf2726 |
| N_eff 1.35–1.41 | `research/regional_event_independence_audit.md` | 75f9cee |
| NDMI bias 0.011–0.015; offset −0.0105 | `research/ndmi_harmonization_validation.md` | 75f9cee |
| FPR 0.45–0.64, FDP 0.28–0.41, coverage 37/40%, 8% exact | `reports/phase2c/synthetic_fpr_fdp_realised_lag.csv` | 2cf2726 |
| M2/M3 FPR 0–0.04, FDP 0–0.10 | same | 2cf2726 |
| M3 FPR ≈ 0, sensitivity ≈ 0 (realistic) | `reports/measurement_model_comparison.md` | 89f250d |
| zero-width 65.7 / 65.4% | `reports/phase2c_reconciliation.md` §10 | 2cf2726 |
| matched contrasts, ranges, 193 / 99 / 13 / 9 | `reports/phase2c/matched_drought_minus_placebo.csv` | 2cf2726 |
| native and common-sample A₂ levels; 15,015 / 67 / 21 blocks; placebo 3,204 / 36; 18,440 = 15,079 + 3,361 | `reports/phase2c/methods_on_common_sample.csv`, `reports/phase2c_reconciliation.md` | 2cf2726 |
| signed A₂ definition | `scripts/phase2c_reconcile.py`, `src/ecoresolve/recovery/intervals.py` (`classify_lag`) | 2cf2726 |
| interval endpoint convention | `src/ecoresolve/recovery/intervals.py` | 2cf2726 |
| 30.9 / 9.8%, 26.0 / 7.5%, 30.1 / 8.0%, 7.8%, 21.7 / 5.8%, 20 / 18 windows, event ranges | `reports/phase2c/impact_contrast_comparable_exposure.csv` | 2cf2726 |
| TM / C0 scorecard; 8/90; 74%; A medians; 4/139 | `reports/phase2c/trajectory_scorecard.csv`, `trajectory_acceptance.json`, `trajectory_real_calls.csv` | 2cf2726 |
| residual cross-correlation 0.70 vs 0.93 | `reports/phase2c_trajectory_scorecard.md` §4 | 2cf2726 |
| hindcast 111 / 36 / 7,403 / 5,470 / 1,410 / 523; 0.286 / 0.208; 0.292 / 0.272; 0.229; +0.008 | `reports/phase2c/hindcast_summary.json`, `hindcast_event_scores_tall_tree.csv`, `reports/phase2c_hindcast_pilot.md` | 2cf2726 |
| corrections (rule-6 margin; TM non-recovery; C1 wording) | `reports/phase2c_trajectory_scorecard.md` (erratum), DECISIONS D-035 | f44a752 |
| JSTARS abstract limits, APC, format | GRSS JSTARS information-for-authors page (read 2026-12-19) | — |

---

## Appendix B. Human contribution checklist (for the PI; to be completed by people, not by the AI system)
Authorship follows the journal's and IEEE's criteria. Nothing below has been assigned. Tick the boxes and name the
people only after discussion.

| contribution | who (to be filled) | evidence |
|---|---|---|
| conceived the research question and the programme | | |
| approved each phase's scope, decisions and locks (the strategist reviews) | | DECISIONS.md, the phase prompts |
| designed or approved the pre-specified protocols before results were seen | | `research/phase2c_protocol.md`, `research/phase3_protocol.md` |
| checked the code and re-ran the analyses independently | | |
| checked every number in the manuscript against its source file (Appendix A) | | |
| read the cited full texts and confirmed every statement about prior work | | `research/phase4_literature_access.md` |
| interpreted the results and wrote or rewrote the text | | |
| decided author list, order, affiliations, funding statement, venue and submission | | |
| accepts responsibility for the integrity of the whole work | | |

**Open decisions:**
- author list and order;
- affiliations;
- funding and acknowledgements;
- the data and code availability statement (no data or code has been published);
- APC funding;
- whether and when to submit.

## Appendix C. Acknowledgements proposal: AI-generated content, section by section (for PI review; draft-2.2 version, replaces the draft-2.1 Appendix C)

**Policy basis.** The IEEE Author Center "Submission and peer review policies" page was read on 2026-12-19. Its key
requirements, quoted in short excerpts:
- AI-generated content (text, figures, images and code) "shall be disclosed in the acknowledgments section" of the
  article.
- "The AI system used shall be identified", together with the sections that use AI-generated content and "a brief
  explanation regarding the level at which the AI system was used".
- Use of AI only for editing and grammar is "generally outside the intent" of the policy; there, "disclosure ... is not
  required, but recommended".

The page's AI section states nothing about AI authorship. No AI system is proposed as an author. Before submission the
PI must re-read the policy, because policies change.

**What this appendix can and cannot assert.**
- **Recorded:** what the AI coding agent produced, as shown by the repository, the commit history and the phase
  records.
- **Not asserted:** any human action that is not documented, such as who reviewed which protocol, who checked which
  number, or who edited which paragraph. Those cells are left for the people concerned (Appendix B).

**Systems involved.**
1. **Anthropic Claude (model family "Claude Opus"), through the Claude Code command-line agent.** It wrote the code,
   ran the analyses and drafted the text. Evidence: commits co-authored "Claude", and every script under `scripts/` and
   `src/ecoresolve/`.
2. **An OpenAI assistant (ChatGPT; exact product and model versions to be confirmed by the PI).** The Phase-6 brief
   states that this assistant:
   - generated the Phase-4 and Phase-5 briefs, and the Phase-6 brief;
   - reviewed uploaded analyses and independently recalculated selected diagnostics;
   - identified manuscript errors, including the signed definition of A₂ (§3.7);
   - supplied the Anwer and De Vos notes used in §2;
   - audited the Phase-5 survey-prioritisation tables (outside this paper);
   - did **not** run the repository and did **not** perform human verification.

   Material from this route reached the paper only through the briefs. **Incorporated and supported** means the advice
   was acted on and the result was re-derived from the repository by Claude Code, with a saved file:
   - §2: the Anwer and De Vos notes, marked as externally supplied and not read by us;
   - §3.7: the signed A₂ = π⁺ − π⁻ correction;
   - §4.2: method-specific matched counts;
   - the taluk sensitivity covering every method.

   **Not stated here, for the PI:** whether the Phase 0–3 briefs also came from this assistant; which parts of any brief
   were human-written; model versions; and what the authors themselves checked. The strategist is the PI's reviewer, so
   the text must not imply a separate human methodological reviewer unless that is documented.

**Analyses outside this manuscript.** The Phase-5 survey prioritisation, the Phase-6 correction of its WorldCover-2021
regret interpretation (identified by the OpenAI assistant's audit and independently recomputed in the repository) and the
Phase-6 state engine belong to a separate planning study. They are not disclosed as content of this paper.

**Use by section, figure and code.** Status: frozen = pre-specified and committed before results; exploratory = not
pre-specified; post hoc = computed after seeing results.

| Part of the paper | Claude Code (level of use) | OpenAI assistant via strategist briefs (as stated in the Phase-6 brief; PI to confirm) | Status of the analysis |
|---|---|---|---|
| Abstract, §1 Introduction, §6 Discussion | drafted the full text | framing and scope decisions in the briefs (for example the identifiability narrowing) | not applicable |
| §2 Related work | literature searches; summaries at recorded access levels; full-text reading only where open (Dou 2024, Jensen 2026) | supplied notes on Anwer 2026 and De Vos 2025, marked "externally supplied" — **incorporated, supported** (access levels recorded) | not applicable |
| §3.1–3.5 Data, cohorts, Landsat processing, intervals, estimators | designed and wrote all code (`src/ecoresolve/landsat`, `recovery`, `drought`) and the text | protocol corrections in the briefs (SPI reference split, interval censoring, cohort epochs) | frozen for 2C (`research/phase2c_protocol.md`, commit 109b103); earlier phases exploratory |
| §3.6 / §4.1 simulation on real masks (SYNTHETIC) | wrote the generator and validation code; ran it; drafted the text | requested scenario list (Phase 2B brief) | frozen scorecard rules (2C) |
| §3.7 / §4.2 matched drought–placebo | wrote and ran the matching and the bootstrap code | placebo design requirements; identified the signed-A₂ error (§3.7) and asked for method-specific matched counts (§4.2) — **incorporated, supported** by re-derivation | frozen (2C); corrections dated |
| §4.3 impact flags | code and text | — | exploratory (not pair-matched; stated) |
| §3.8 / §4.4 trajectory experiment | code, runs, text | acceptance-rule framing | frozen (2C) |
| §3.9 / §4.5 hindcast | code, runs, text | — | exploratory; post-hoc checks labelled |
| Taluk sensitivity (§3.1, Table) | code and text | asked for all-method coverage (Phase 4 brief) — **incorporated, supported** | post hoc |
| Figures 1–5, Tables 1–9 | generated by code it wrote | — | as for the corresponding section |
| Appendix A provenance | compiled | — | not applicable |
| Corrections in draft 2 / 2.1 | made the edits | identified and listed the corrections in the Phase-4 and Phase-5 briefs (re-checked against saved files before each edit) | not applicable |
| Code and data release (§7) | all code | — | not applicable |

**Proposed acknowledgements text (to edit after the PI confirms the facts above).**

> Portions of this work were produced with generative AI systems, used under the authors' direction.
> - **Anthropic Claude, via the Claude Code agent**, wrote the analysis software, executed the data processing and the
>   analyses, generated all figures and tables, drafted the manuscript text in all sections, and searched and
>   summarised the literature at the access levels reported in the supplementary access log.
> - **OpenAI [ChatGPT; model version to be confirmed]** was used [by the authors / by the PI's research strategist: to be
>   confirmed] to generate phase briefs, review analyses and recalculate selected diagnostics. It identified errors that
>   were corrected in §3.7 (definition of the signed asymmetry) and §4.2 (matched counts), and supplied notes on two
>   publications discussed in §2. It did not run the analysis software. Each incorporated suggestion was re-derived from
>   the analysis files before inclusion.
>
> All pre-specified protocols were committed before results were computed. The authors [to confirm: reviewed the
> protocols, re-ran and checked the analyses, verified every reported number against its source file and every
> statement about cited work], and take full responsibility for the content.

*Notes for the PI.*
- Each bracket needs a documented human action before it is kept.
- Language editing by AI (if any is done later) is recommended for disclosure, not required.
- The GRSS JSTARS author page read on 2026-12-19 states no separate AI policy, so the IEEE policy applies.
