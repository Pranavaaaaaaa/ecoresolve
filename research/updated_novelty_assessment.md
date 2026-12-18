# Updated novelty assessment (Phase 2B update, 2026-12-18)

The Phase-2 version is preserved verbatim in `research/updated_novelty_assessment_phase2.md`; its content follows
§0 below. `novelty_matrix.csv` now holds **49 works** (11 added in Phase 2B). Access levels are explicit.

## 0. Phase-2B additions (strategist §10) and what they change

| work | DOI | access | what it establishes | consequence for ECORESOLVE |
|---|---|---|---|---|
| Smith et al. 2023, *Earth Syst. Dynam.* 14:173, "Reliability of resilience estimation based on multi-instrument time series" | 10.5194/esd-14-173-2023 | abstract (OA PDF not read) | Changing sensors alter noise properties. This biases AR(1)/variance resilience indicators, especially when series are aggregated across instruments | **Direct precedent for our measurement problem.** Merged Landsat series need sensor-aware treatment. The novelty is NOT "multi-sensor series are biased" |
| Jensen et al. 2026, *Environ. Res. Lett.*, "Cross-sensor differences in Landsat Collection 2 spectral vegetation indices alter environmental inference" | 10.1088/1748-9326/aec6b3 | full text (Table 1) + abstract | Uncorrected ETM+/OLI differences change trends and the inferred climate coupling; polynomial harmonisation | The method source. Our regional validation shows its NDMI construction over-corrects by 0.011–0.015 here (`research/ndmi_harmonization_validation.md`). That finding is a small regional contribution, not a core one |
| Khalil 2026, *Adv. Stat. Clim. Meteorol. Oceanogr.* 12:111, "Robust doubly censored Weibull modelling of NDVI-based burn-scar persistence in satellite time series" | 10.5194/ascmo-12-111-2026 | abstract | Censoring-aware (doubly censored, Turnbull-checked) lifetime modelling of satellite-index recovery already exists | **Weakens** any claim that "censoring-aware satellite recovery time" is new on its own. Paired indices, drought forcing and the measurement model remain distinct |
| Wang & Zhang 2026, *Remote Sensing* 18:4118, "Phenological artifacts in satellite-based agricultural drought assessment…" | 10.3390/rs18234118 | abstract | Raw-NDVI recovery metrics are phenology-dominated; recovery anchored to the event minimum is mechanically linked to severity; censoring-aware Weibull half-recovery | Supports our deseasonalised, baseline-anchored design and the warning that recovery metrics can be artefacts |
| Ye et al. 2021 (online 2020), *RSE* (S-CCD) | 10.1016/j.rse.2020.112167 | abstract | Kalman-filter state-space modelling of dense Landsat series is established (disturbance monitoring) | The state-space machinery is **not** novel. Any contribution lies in the paired, censored recovery estimand and its validation |
| Puhm et al. 2020, *Remote Sensing* | 10.3390/rs12193135 | abstract | Structural time series + Kalman filter for forest change (Sentinel-2) | As above |
| Zhao et al. 2019, *RSE* (BEAST) | 10.1016/j.rse.2019.04.034 | metadata only | Bayesian change-point / trend uncertainty | Related uncertainty machinery |
| Blaschke et al. 2024, *Earth's Future* | 10.1029/2023EF004040 | abstract | Resilience inferred from a single-sensor record to avoid multi-sensor artefacts | Precedent for our single-sensor restriction of directional claims |
| Feng et al. 2026, *Commun. Earth Environ.*; Chai et al. 2025, *Nat. Commun.* | 10.1038/s43247-026-03927-9; 10.1038/s41467-025-67173-x | abstract | Global, coarse drought-recovery durations (compound extremes; flash droughts) | Global recovery-time statistics exist at coarse resolution. A global 30 m benchmark would have to justify itself by measurement-aware paired estimands |
| Vidya & Jeganathan 2024, *MAUSAM* 75(2) | 10.54302/mausam.v75i2.6323 | full text (PDF read: Table 1, methods) | ACZ-wise SPI drought hazard for Karnataka from IMD gridded data | Source of the district ACZ table; context, not a competitor |

**Search for related measurement-error-aware / paired recovery-time work.**
- Coverage: OpenAlex, abstracts, 2014+. Queries combined: "state space" / "Kalman" / "measurement error" /
  "observation error", with "recovery" / "drought" / "Landsat" / "NDVI" / "NDMI" / "paired" / "bivariate" /
  "interval censored".
- Found: state-space disturbance monitoring (Ye 2021, Puhm 2020), multi-sensor resilience bias (Smith, Blaschke), censored
  single-index recovery (Khalil, Wang & Zhang) and coarse global recovery times (Feng, Chai, Schwalm).
- **No work was found that estimates paired (greenness vs moisture-index) recovery-time differences with an
  explicit measurement model, interval censoring, and placebo/sensor controls.**
  This is an absence in an abstract-level OpenAlex search, not a proof of novelty. Scopus/WoS/IEEE remain
  unsearched (B-4).

**Revised position.**
- Every building block exists separately: discordance (Kahveci, Dou, Anwer, Valappil), state-space Landsat models
  (Ye 2021, Puhm 2020), sensor-bias awareness (Smith, Jensen, Blaschke) and censored recovery-time models (Khalil, Wang & Zhang).
- The remaining candidate contribution is their **combination into an identifiability-aware estimand**: population-level
  paired recovery asymmetry with propagated measurement, sensor and censoring uncertainty, and placebo-calibrated
  false-positive rates.
- Our own synthetic results narrow the claim further. Per-pixel lags are not identifiable at Landsat noise and gap
  levels (`reports/synthetic_recovery_validation.md`), so a "pixel-level recovery-lag forecasting" contribution
  is not supportable.
- The novelty claim stays **provisional and narrower** than in Phase 2.

---

# Phase-2 assessment (2026-12-17, unchanged below)

Date: 2026-12-17. Builds on `research/literature_review.md`, `research_gap.md` and `novelty_matrix.csv` (now 38
works). Access levels are explicit; nothing below relies on a full text that was not read.

## 1. References added or corrected in this phase

| work | DOI | verified metadata | access level | relevance |
|---|---|---|---|---|
| Kahveci & Malkoçoğlu (2026), *Environ. Monit. Assess.*, "Topographic modulation of Landsat-derived greening and moisture-related spectral decoupling in semiarid transition forests of the Kelkit Basin, Türkiye" (PubMed 43149855) | 10.1007/s10661-026-16279-w | Crossref | **abstract** | Same phenomenon (greening–moisture decoupling). Method is three 3-year summer composites (1984–86, 2004–06, 2023–25), ΔSAVI/ΔNDMI, LISA and spatial error models. Not drought-specific, not monthly, no recovery timing, no censoring, no forecasting |
| Valappil, N.K.M., Yusup, Y. & Hamza, V. (2026), *Environ. Dev. Sustain.*, "Characterizing drought patterns and vegetation response in Kerala, India using MODIS NDMI and NDVI anomalies (2000–2024)" | 10.1007/s10668-026-08192-6 | Crossref | **metadata only** | The paper earlier listed as "Krishnan 2026". "Ninu Krishnan Modon" is part of the first author's given name, and the surname is Valappil. It is the closest Indian NDVI+NDMI drought study. Recovery timing and censoring are unknown until the full text is read (B-3) |
| Dou et al. (2024), *Commun. Earth Environ.*, "Satellite observations indicate slower recovery of woody components compared to upper-canopy and leaves in tropical rainforests after drought" | 10.1038/s43247-024-01892-9 | Crossref + OpenAlex | **abstract** (OA full text not yet read) | Uses VOD vs LAI after the 2015–16 El Niño. Woody components recover slowest. Precedent that indicators of different vegetation components recover at different speeds |
| Manjunatha et al. (2026), *Discover Geoscience*, "A PCA-based composite drought index integrating meteorological and vegetation indicators in the North-Eastern Dry Zone of Karnataka, India" | 10.1007/s44288-026-00810-0 | Crossref | **abstract** (OA PDF not read) | Regional context. Its drought phases (2001–04, 2009–13, 2016–19) independently support our 2002–04, 2009–10, 2016–17 and 2018–19 episodes. It mixes vegetation indices into the drought definition, the circularity we avoid. KSNDMC station data are a possible validation source |
| Anwer, Hu & Batunacun (2026), *Ecol. Indic.*, "Root-zone moisture governs vegetation recovery after drought across the Mongolian plateau" | 10.1016/j.ecolind.2026.115683 | Crossref | **abstract** | Recovery order between indicators in drylands. It reports a **baseline artefact**: in the driest quartile, 57% of fluorescence events had near-zero baselines, and screening them collapsed an apparent +80-day greenness-first reversal to +8 days. We adopted a spread floor and a floor sensitivity analysis because of this |
| Jensen et al. (2026), *Environ. Res. Lett.* 21:234033 | 10.1088/1748-9326/aec6b3 | Crossref | **full text (Table 1)** | Harmonisation method source, not a competitor |
| Potapov et al. (2022), *Front. Remote Sens.* | 10.3389/frsen.2022.856903 | Crossref | abstract + data page | Historical land-cover strata |
| Roy et al. (2016), *Remote Sens. Environ.* | 10.1016/j.rse.2015.12.024 | Crossref | metadata / front matter (full text blocked) | Not used for coefficients |

## 2. What the added evidence changes
1. **The discordance phenomenon is not novel.** Kahveci (semi-arid forests, Landsat), Dou (tropical forests,
   VOD vs LAI), Anwer (drylands, indicator ordering) and Valappil (Kerala, MODIS NDVI+NDMI) all describe
   differences between greenness and moisture- or structure-sensitive indicators. This confirms the
   strategist's position.
2. **Still unoccupied, at abstract level:**
   - drought events defined from meteorology alone, with a placebo check;
   - **paired interval-censored** recovery times at 30 m with explicit lag identification bounds;
   - historical, survivorship-aware cohorts;
   - cross-sensor-harmonised 25-year monthly Landsat series in Indian semi-arid woody and scrub landscapes;
   - calibrated, selective forecasting of the paired outcome under leave-one-episode-out and spatial validation.
   None of the 38 matrix works reports censoring-aware paired recovery lags or forecasts of them.
3. **New risks to the contribution:**
   - (a) Our own measurement-noise experiment shows that threshold-based "lags" partly reflect noise.
     A contribution built on raw threshold crossings would be weak, so the modelling phase must use a
     noise-aware latent recovery model.
   - (b) Episode identification depends on the rainfall product (CHIRPS 6 vs IMD 3 episodes). This limits
     temporal claims.
   - (c) Valappil 2026 has not been read and may already report Indian recovery-lag statistics. Reading it is B-3, priority 1.

## 3. Provisional contribution statement (unchanged in substance, sharpened)
> Censoring-aware, uncertainty-calibrated forecasting of paired greenness and moisture-index **spectral**
> recovery after meteorologically defined droughts in semi-arid woody landscapes, with (i) interval-censored
> paired recovery-lag identification, (ii) survivorship-aware historical cohorts, (iii) explicit
> measurement-noise and product-dependence diagnostics, and (iv) geographically and episode-independent
> evaluation.

Novelty remains **provisional** until the full texts of Valappil 2026, Kahveci 2026 and Dou 2024 are read and
the search is repeated on Scopus/WoS/IEEE (B-4).
