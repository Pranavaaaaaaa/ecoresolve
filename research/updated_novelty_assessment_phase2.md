# Updated novelty assessment (Phase 2, §2 and §11)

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
