# Literature review and novelty audit — ECORESOLVE (Phase 0, round 1–2)

Date: 2026-12-17. Protocol: `search_protocol.md`. Evidence table: `novelty_matrix.csv`.
Verification of supplied references: `reference_verification.csv`.

**Access disclosure.** No full text was read in this session. Statements below rest on
abstracts (OpenAlex/Crossref), or only on titles/metadata where marked **[metadata only]**.
Claims about what a paper does *not* do are inferred from its abstract and must be confirmed
against the full text before they appear in a manuscript.

## 1. Verification of the 24 supplied references
All 23 DOIs are registered in Crossref and resolve to the works named (verdicts in
`reference_verification.csv`). Seven supplied titles are truncated forms of longer registered
titles; the registered titles are now used in `references.bib`:
R03 (Qiu et al. 2023, "…based on Spatio-Temporal Data…"), R06 (Lloret et al. 2011, "…effects of
successive low-growth episodes in old ponderosa pine forests"), R08 (Eliades et al. 2026, "…satellite
signals predict forest mortality…"), R13 (Sur et al. 2024, "…over India – a review"), R15 (Lou et al.
2025, "…A Model-Agnostic Framework for Measuring the Uncertainty of Spatial Prediction"), R22 (Gosme
et al. 2025), R23 (Yadav et al. 2024). R14 was supplied as an IEEE Xplore document number
(10960721); it resolves to Liu et al. 2025, *IEEE TCSVT* (not a remote-sensing venue). R24 (NITI
Aayog GROW report) is a web page (HTTP 200); its content has not yet been reviewed.
Several supplied references are very recent (2026) with 0–5 citations (R01, R08, R09, R10, R11,
R21): they are real, but have not yet been tested by the community.

## 2. Themes

### 2.1 Drought recovery time from satellites — mature field, not a novelty
Recovery duration after drought has a well-established satellite literature: global recovery-time
mapping from productivity/greenness (Schwalm et al. 2017, *Nature* [title only]; Yao et al. 2023,
*GCB*, R07: mean ≈3.3 months, soil moisture the main control), flash-drought recovery
(several 2024–2025 papers), compound drought–heat recovery (Feng et al. 2026), and drought memory
(Zheng et al. 2026, R09: event-based meteorological drought → LAI decline and recovery, with
antecedent exposure windows of 12–60 months). Forward tracing of R07 alone yields 309 citing works,
most of them China/global studies at coarse (MODIS/GIMMS) resolution.
**Implication:** "estimating drought recovery time from satellites" or "identifying drivers of
recovery time" is *not* a contribution. ECORESOLVE needs something those papers lack:
field-scale (30 m) forecasting issued at event termination, censoring-aware probabilities,
calibrated uncertainty, and a decision use.

### 2.2 Greenness vs moisture/structure divergence — the phenomenon is already reported
The "spectrally discordant recovery" idea has close precedents:
* Dou et al. 2024 (*Commun. Earth Environ.*): after the 2015–16 El Niño drought, woody components
  (VOD) recovered more slowly than upper canopy and leaves (LAI), pan-tropically.
* Konings et al. 2021 (*GCB*): vegetation water content as a distinct drought-response signal.
* Qiu et al. 2025 (*RSE*) [metadata only]: divergent structural vs functional remote-sensing signals
  in post-fire recovery; Fan et al. 2025 (*AFM*) [metadata only]: remote-sensing proxies overestimate
  post-fire recovery.
* Zhang et al. 2026 (*Geogr. Sustain.*): 40.6 % of Chinese mining areas showed sustained greening
  while resilience declined — "greening ≠ recovery" is published.
* **Kahveci 2026** (*Environ. Monit. Assess.*) [metadata only]: title — "Topographic modulation of
  Landsat-derived greening and moisture-related spectral decoupling in semiarid transition forests".
  This is the closest match to our terminology (Landsat, greening vs moisture-related indices,
  semi-arid forests). **Highest-priority full-text read.**
* Krishnan et al. 2026 (*Environ. Dev. Sustain.*) [metadata only]: MODIS NDMI and NDVI anomalies and
  drought response in Kerala, 2000–2024 — joint greenness–moisture drought analysis in India.
* Eliades et al. 2026 (R08): NDMI among 8 Landsat indicators carrying drought "memory" before
  mortality (Cyprus).
**Implication:** The *phenomenon* cannot be claimed as new, and the term "spectrally discordant
recovery" should be presented as our operational definition of a known decoupling, citing the works
above. Within the screened set we did not find (a) a censoring-aware event-time definition of
greenness vs moisture-index recovery at 30 m, (b) *forecasting* of the discordance at event
termination, or (c) its evaluation as a predictor of recurrent/persistent stress. These remain
candidate contributions, conditional on the two metadata-only papers.

### 2.3 Survival / time-to-event methods for satellite recovery — apparently uncommon
Queries Q06–Q08 and Q32–Q33 returned no study that fits Cox, random survival forest or
discrete-time hazard models to satellite-derived *recovery* events with explicit right/interval
censoring. Zheng et al. 2026 uses event-based odds models; most recovery papers drop unrecovered
pixels or cap recovery time at the window end (an implicit censoring bias). Survival methods are
standard in ecology for mortality and in forestry for tree survival, so an absence in our
OpenAlex screen is **weak evidence**: confirm on Scopus/WoS before any claim.

### 2.4 Vegetation forecasting with deep learning — greenness-only and mostly deterministic
GreenEarthNet/Contextformer (Benson et al. 2024, CVPR), ConvLSTM drought response (Kladny et al.
2024), VegeDiff (2025) and one-year probabilistic peak-NDVI forecasts (McPhillips et al. 2026)
forecast greenness trajectories, mostly in Europe/USA. None of the screened abstracts forecasts
recovery *events*, moisture indices, or reports calibrated event probabilities. They are strong
baselines for the *trajectory* task; we should not compete on image forecasting.

### 2.5 Optical–SAR fusion and quality awareness — crowded; weak novelty
SAR–optical fusion for gap filling and vegetation reconstruction is a large literature
(SEN1-2; Caballero et al. 2023 MOGP fusion of S1 RVI and S2 VWC; dense NDVI by fusion 2024; cloud
removal reviews 2025–26). Quality-weighted multisensor time-series learning is also published
(Suseno et al. 2026, MRTS-Boosting). S1 sensitivity to forest drought damage and canopy moisture
is documented (Schellenberg et al. 2023; Mediterranean post-fire S1 study 2023).
**Implication:** Contribution B is unlikely to be publishable as a headline novelty. Recommended
role: an engineering component whose value is tested by ablation (H2), with an honest negative
result acceptable.

### 2.6 Spatial uncertainty and conformal prediction — very active in 2025–2026
GeoConformal (Lou et al. 2025, R15), spatial-aware CP for HSI (Liu et al. 2025, R14), valid
model-free spatial prediction (Mao et al. 2023), CP for EO (Singh et al. 2024), and in 2026 alone:
GeoUniCP (design-based validity), group-dependence diagnostics showing coverage failure in
satellite retrievals (Jurczyński et al. 2026), Mondrian/dissimilarity-adaptive spatial CP, and
calibration of geospatial foundation models under shift. Conformal *survival* is developing
separately (Yi et al. 2025 IPCW conformal; Shin et al. 2025 weighted conformal under covariate
shift). In the screened set, no work combines conformal or calibrated uncertainty with **censored
environmental event times under geographic shift**. This intersection is a plausible
methodological contribution, but the field moves fast, so the search must be repeated before submission.

### 2.7 Selective prediction / abstention in remote sensing — sparse
Only a handful of 2026 classification papers (e.g. OATS-RS) use abstention. Evaluating
risk–coverage trade-offs for environmental *forecasts* appears rare: a modest but real
contribution if done rigorously.

### 2.8 Budget-constrained monitoring and value of information — mature theory, thin EO link
VOI for "monitor vs act" under budgets across multiple units (Bennett et al. 2018), ILP for
restoration funds over space and time (Shoo et al. 2021), systematic conservation prioritisation
(prioritizr 2024). We found no work that feeds calibrated EO-derived recovery forecasts into
assessment allocation. The binding constraint is **evaluation**: without field outcomes, decision
utility can only be measured against retrospective satellite proxies (circular unless proxy
outcomes are strictly later and independent of the inputs).

### 2.9 Digital twins — terminology risk
The Digital Twin Forestry review (Das & Andrew 2026, R01) defines the paradigm as EO coupled to
ecosystem models *through data assimilation*. Most "forest digital twin" systems (e.g. Qiu et al.
2023, R03: Cesium 3D, thinning simulation) are visualisation-centred. Unless ECORESOLVE
demonstrates sequential state estimation plus forecast verification, the term should be
replaced by "iterative near-term forecasting system" (Dietze-style; Q21 hits), which is also
the more established ecological framing.

### 2.10 India context
Karnataka drought studies are mostly VCI/MODIS monitoring (e.g. Western Ghats VCI 2025;
composite climatic drought vulnerability 2021). India-wide: ecosystem sensitivity to moisture
stress (Kashyap et al. 2024), BFAST recovery pathways (Bilal et al. 2025), S2 drought detection
with official declarations as reference (Sharma et al. 2025), farmland-tree decline (Brandt et
al. 2024, R18). No 30 m post-drought recovery benchmark with censoring was found for India.

### 2.11 Agroforestry decision support
Suitability mapping (Singh et al. 2022, R20; Mishra et al. 2026, R21) and species-selection DSS
(Gosme et al. 2025, R22; Yadav et al. 2024, R23) exist; natural-regeneration potential (Williams
et al. 2024, R17) and restoration priority areas (Strassburg et al. 2020, R19) give global
context. None links suitability to *post-drought recovery dynamics*. This is a valid but
secondary application layer; species knowledge must come from ICAR-CAFRI/ICRAF sources and expert
review (no invented traits).

## 3. Net novelty assessment (provisional)
| Candidate | Verdict | Reason |
|---|---|---|
| A joint greenness–moisture forecasting | **Partially novel, at risk** | Divergence known (2.2); forecasting + censoring + 30 m + India not found. Depends on Kahveci 2026 / Krishnan 2026 full texts. |
| B quality-aware fusion | **Weak** | Crowded (2.5); keep as ablation-tested component. |
| C spatial calibration + abstention | **Plausible** | Censored outcomes × spatial shift × selective prediction not found (2.6–2.7); fast-moving field. |
| D recovery-aware budget allocation | **Plausible application novelty; evaluation-limited** | Theory exists (2.8); evidence limited to proxy outcomes. |
| E Indian recovery benchmark | **Plausible** | No equivalent found (2.10); value depends on the event count (feasibility_report.md). |
| "Digital twin" | **Not defensible yet** | Requires assimilation (2.9). |

Refined research question: see `research_gap.md`.

## 4. Phase-3 contrast papers (2026-12-19; access levels as recorded)
- **Yan et al. 2025**, *Nature Plants* 11:731–742, doi:10.1038/s41477-025-01948-4 (R04).
  - Access: **metadata only**. The landing page required a login and no abstract text was available.
  - The title says it concerns recovery after **tree-mortality events**, not meteorological drought exposure.
  - No content claim beyond the title and metadata is made.
- **De Vos et al. 2025**, *Remote Sensing of Environment* 330:114980, doi:10.1016/j.rse.2025.114980 (R25).
  - Access: **abstract reconstructed from the OpenAlex inverted index** (not verbatim); the publisher page was not
    readable.
  - Content: machine-learning forecasts of below-average NDVI anomalies, up to 3 months ahead, for agricultural drought
    impact in Africa, from EO, meteorological-forecast and static predictors.
  - Closest antecedent of the Phase-3 international hindcast. Not a competitor to the Karnataka identifiability paper.
  - The sensors and resolution are not verified.
