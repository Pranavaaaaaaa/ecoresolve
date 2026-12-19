# Phase 5 positioning and literature access (time-boxed, 2026-12-19)

**Scope.** A brief positioning of the Phase-5 survey-prioritisation prototype. Each source was tried once, with no
login and no paywall bypass. Access levels are what was actually served.

| Source | Route tried | Access | What we can say |
|---|---|---|---|
| ISRO, "Bhuvan Tool for Greening and Restoration of Wastelands with Agroforestry (GROW)" (page dated 2024-02-19) | isro.gov.in page | **page read (HTTP 200)** | Quote: the tool "integrates thematic geospatial datasets like Wastelands, Land Use Land Cover, Waterbodies, Soil Organic Carbon, and Slope to establish the Agroforestry Suitability Index (ASI) for national-level prioritization". About 6.18% and 4.91% of India's land are reported as highly and moderately suitable. Released by NITI Aayog on 2024-02-12. Raster resolution is not stated on the page. |
| NITI Aayog, GROW report (PDF, 2024-02-20) | niti.gov.in PDF | **not read (HTTP 403)** | Nothing beyond the ISRO page. We do not describe the report's methods. |
| South Asia agroforestry land-potential study, doi 10.1007/s42489-020-00045-0 | DOI → Springer | **not read** (redirect to a login) | Title, authors and abstract unverified; no claim made. |
| FAO Sustainable Forest Management toolbox, agroforestry module | fao.org | **read (HTTP 200)** | Definition: "land-use systems and technologies in which woody perennials (e.g. trees, shrubs, palms or bamboos) and agricultural crops or animals are used deliberately on the same parcel of land in some form of spatial and temporal arrangement." |
| GLAD GLCLUC 2020 dataset page | glad.umd.edu | read | Cropland epochs 2000-2003 and 2016-2019 ("cropland if a growing crop was detected during any year within the interval"); forest = ≥ 5 m height; CC BY. |
| ESA WorldCover data-access page | esa-worldcover.org | read | v100 (2020) and v200 (2021) use different algorithm versions; differences mix real change and algorithm change; CC BY 4.0. |

## How the prototype differs

1. **Land frame.**
   - GROW / ASI is a suitability index whose inputs include **wastelands**. It prioritises land for agroforestry
     expansion.
   - Our frame is the **opposite**: mapped cropland that already lies near mapped trees, in 31 pre-existing
     development sampling blocks. It answers where a survey is most likely to *find* crop-tree co-occurrence.
   - We never classify grassland, shrubland, forest or open natural ecosystems as available land. GROW is not used as
     ground truth or as an input.
2. **Estimand.**
   - GROW reports suitability shares.
   - We report hectares of **mapped crop-tree proximity**, a field-check opportunity. Under the FAO definition,
     agroforestry requires *deliberate* use on the same parcel, which no land-cover map observes (see
     `research/phase5_validation_design.md`).
3. **Map uncertainty.**
   - We treat two independently produced products (GLCLUC, WorldCover 2020) and two distances as **scenarios**, and
     choose the survey set by **minimax regret**.
   - Minimax regret is an established robust-decision criterion, so no first-of-its-kind claim is made.
   - A later map of shared lineage (WorldCover 2021) is used only as a descriptive stress test.
4. **Survey design.**
   - The prototype is a purposive, map-driven shortlist. It is not a probability sample, and it supports no estimate
     of regional prevalence.
   - The draft validation design adds a randomly drawn comparison arm, with equal effort within each block.

No searches beyond these sources were made in Phase 5. The survey-design and robust-optimisation literature is cited
only generically ("established"). No specific paper is cited from memory.

## Literature notes carried into manuscript draft 2.1 (the Karnataka recovery paper, not this experiment)

| Item | Access on 2026-12-19 | Use |
|---|---|---|
| Anwer et al. 2026 | publisher 403; abstract read earlier | The strategist's notes on cadence (8-day vs 16-day; −8 → +64 days), survival analysis and baseline screening are recorded as **externally supplied**, not read. |
| De Vos et al. 2025 | 403 | The strategist's note on 2021-2022 temporal validation is recorded as externally supplied. |
| Yan et al. 2025 | USGS record (pubs.usgs.gov/publication/70271426) 403 | metadata only |
| Kladny et al. 2024 | ScienceDirect route 403 (university repository previously HTTP 500) | abstract only |

All missing-full-text flags are kept. No priority or acceptance claims are made.
