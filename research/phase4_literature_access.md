# Phase 4 legal full-text access log (2026-12-19)

**Rules followed.**
- No paywall bypass, no login, no shadow libraries, no institutional credentials.
- Each source was tried once or twice through its public route.
- Missing text is **not** read as absence of content, and no novelty is inferred from it.
- No full text is committed to the repository or put in the Phase-4 ZIP. The one legally obtained PDF (Dou 2024) was
  read from a temporary job directory only.
- Metadata come from Crossref and PubMed. Access levels are also updated in `research/novelty_matrix.csv`.

| work | identifier | route tried | result | access level now |
|---|---|---|---|---|
| Dou et al. 2024, *Commun. Earth Environ.* 5:725 | doi 10.1038/s43247-024-01892-9; d-nb.info/1355561299/34 | DNB open-access PDF | **retrieved** (10 pages; CC BY-NC-ND 4.0) | **full text** (Methods, Results headings, recovery-time definition) |
| Anwer, Hu & Batunacun 2026, *Ecol. Indic.* 192:115683 | doi 10.1016/j.ecolind.2026.115683; ScienceDirect S1470160X2601085X | ScienceDirect | HTTP 403 (twice) | abstract (recorded earlier) |
| De Vos et al. 2025, *RSE* 330:114980 (11 authors) | doi 10.1016/j.rse.2025.114980; S0034425725003840 | ScienceDirect | HTTP 403 | abstract reconstructed from OpenAlex (not verbatim) |
| Yan et al. 2025, *Nature Plants* 11:731–742 | doi 10.1038/s41477-025-01948-4 | nature.com | login wall | metadata only |
| Kahveci & Malkoçoğlu 2026, *Environ. Monit. Assess.* 199(1):47 (published 2026-12-08; PMID 43149855) | doi 10.1007/s10661-026-16279-w | PubMed; Springer | PubMed abstract read; Springer redirects to sign-in | abstract |
| Kladny, Milanta, Mraz, Hufkens & Stocker 2024, *Ecol. Inform.* 80:102474 | doi 10.1016/j.ecoinf.2024.102474; hdl 10900/154326 | TOBIAS-lib (Tübingen) | timeout (twice), then HTTP 500 | abstract |

## What was read and how each work differs from ours

### Dou et al. 2024 (full text)
**Sections read.**
- **Methods:**
  - study region;
  - vegetation indices: L-band VOD (woody), X-band VOD (upper canopy), MODIS LAI (leaves);
  - drought data: SPEI-3 from MSWEP / GLEAM;
  - ancillary data;
  - anomaly representation: deseasonalised and detrended, with 2015–16 excluded from the climatology;
  - recovery-time calculation;
  - random-forest driver analysis.
- **Results:** section headings.

**Definitions.**
- **Data.** 0.25°, monthly, 2010–2022.
- **Impact.** The anomaly falls below −0.5 SD.
- **Drought start.** SPEI < −1 **and** the vegetation anomaly < −0.5 SD, for ≥ 2 months.
- **Recovery time.** From the anomaly minimum, or the drought end, until the anomaly returns above −0.5 SD.

**Differences from ours.**
1. Sensors and scale: coarse passive microwave and MODIS, not 30 m Landsat reflectance indices.
2. Drought onset is conditioned partly on the vegetation response. Ours is meteorological only, by project rule.
3. Detrending. We use pre-onset seasonal baselines without detrending.
4. No interval or right censoring. Recovery is a point duration.
5. No non-drought (placebo) control.
6. The question is different: differences in indicator recovery speed, not whether paired timing is identifiable under
   irregular sampling.

### Anwer et al. 2026 (abstract only): baseline and cadence comparison
**Baseline: comparable from the abstract.**
- *Their test, as the abstract states it.* A baseline-screening check found that 57% of driest-quartile fluorescence
  events had near-zero pre-drought baselines. Excluding them reduced an apparent +80-day greenness-first reversal to
  +8 days.
- *Ours.* Pixel seasonal baselines: calendar month ± 1, median and 1.4826·MAD over 8 pre-onset years, with a spread
  floor. On top of that, a matched non-drought control, so that baseline artefacts common to both kinds of window
  cancel.
- *The difference.* Theirs is a post-hoc screen on baseline magnitude. Ours is a structural floor plus a control. We
  did not run their screen. Whether near-zero baselines occur in our blocks has not been tabulated.

**Cadence: unresolved.** The abstract does not state the indicators' temporal resolution or how cadence differences
were handled. We cannot compare it with our monthly, gap-prone composites without the full text. **Request to the PI.**

### De Vos et al. 2025 (reconstructed abstract)
- They forecast NDVI-anomaly states operationally, with machine learning, up to 3 months ahead, in Africa.
- It is relevant only to the separate Phase-3 hindcast. There is no claim about their validation design beyond the
  abstract.

### Yan et al. 2025 (metadata)
- Mortality-event recovery *rate*.
- No comparison beyond the title and metadata.

### Kahveci & Malkoçoğlu 2026 (abstract)
**Corrections to our earlier record.**
- The authors are Ergün Kahveci and Salih Malkoçoğlu.
- The indices are **SAVI and NDMI**, not NDVI.

**What the abstract states.**
- ΔSAVI and ΔNDMI between three 3-year summer composites: 1984–86, 2004–06 and 2023–25.
- Topographic modulation analysed with LISA and spatial error models.
- Reported coefficients: ΔSAVI +0.171, ΔNDMI −0.214.

**Differences from ours.**
- Decadal composite change, with no continuous series and no drought events.
- No recovery timing and no censoring.
- Cross-sensor harmonisation of the 1984–2025 Landsat record is not mentioned in the abstract. That is **unknown**,
  not absent.

### Kladny et al. 2024 (abstract)
- They predict vegetation response to extreme drought with deep learning (ConvLSTM-type; Sentinel-2 plus weather, per
  the abstract).
- This is forecasting of the index state, not recovery-timing identifiability.

## Requests for the PI (legal institutional access needed)
1. Anwer et al. 2026: full text, for the cadence handling and the exact baseline-screen definition.
2. De Vos et al. 2025: full text, for the validation design and the definition of the event and anomaly target.
3. Yan et al. 2025: full text, for the recovery-rate definition and whether censoring is handled.
4. Kahveci & Malkoçoğlu 2026: full text, for the sensors, harmonisation and composite rules.
5. Kladny et al. 2024: the repository copy (hdl 10900/154326) when the server is back, or the publisher version.

No novelty statement in the manuscript depends on these texts. The position statement in §2 stays provisional until
they are read.
