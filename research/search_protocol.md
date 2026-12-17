# Literature search protocol (Phase 0)

Status: executed 2026-12-17 (rounds 1–2). Reproducible: `python scripts/verify_references.py`
and `python scripts/literature_search.py` (API responses are cached locally; the de-duplicated corpus
is committed as `literature/search_results/corpus.jsonl`).

## 1. Objectives
1. Verify the 24 references supplied by the PI (existence, DOI, title, authors, venue, year).
2. Find prior work that overlaps any of the nine novelty dimensions in the brief (§7):
   greenness–moisture recovery forecasting; drought-specific recovery-duration prediction; survival
   analysis of satellite recovery events; quality-aware optical–radar fusion; spatially calibrated
   uncertainty; selective prediction; budget-constrained assessment; recovery-aware agroforestry
   planning; dynamic state assimilation (digital twins).

## 2. Sources actually used
| Source | Access | Used for |
|---|---|---|
| Crossref REST API | anonymous | DOI registration metadata of supplied references |
| doi.org content negotiation | anonymous | BibTeX |
| OpenAlex API | anonymous (shared daily budget) | search, abstracts, open-access status, forward/backward citations |
| Semantic Scholar Graph API | anonymous | abstract cross-check (no abstracts returned for the 5 gated papers queried) |
| Publisher landing pages (Springer) | via fetch | **failed** — login redirect (gated) |

**Not used (no access from this environment):** IEEE Xplore search, ScienceDirect search, Google
Scholar, Scopus, Web of Science. OpenAlex indexes most IEEE/Elsevier/Springer/MDPI records, but
coverage of 2026 conference papers and of abstracts from Elsevier/Springer is incomplete
(Elsevier abstracts are generally withheld from open indexes). This is a recorded limitation (see
`risk_register.md`, R-LIT-1).

## 3. Query design
* 38 free-text queries (`configs/literature_queries.json`), each mapped to one novelty dimension.
  Round 1: Q01–Q28. Round 2 (Q29–Q38) was added after screening round 1, to target the closest
  overlaps (multi-index recovery time, canopy-water vs greenness lag, S1 drought response, Cox/RSF in
  remote sensing, probabilistic recovery forecasts, field-verification prioritisation, India dry forests).
* Filters: publication date ≥ 2010-01-01; types article | preprint | review | conference-paper.
* Top 25 results by OpenAlex relevance per query.
* Forward citation tracing (works citing the seed, top 50 by citations) for six seeds: Yao 2023 (R07),
  Yan 2025 (R04), GeoConformal (R15), Eliades 2026 (R08), Zheng 2026 (R09), Digital Twin Forestry (R01).
* Backward tracing: `referenced_works` of seeds are stored in the cache; a systematic backward pass is
  still **pending** (TASKS.md).

## 4. Screening
1. Title screen of the top 9 hits per query and all forward-trace hits whose titles contain
   recovery / moisture / water content / NDMI / conformal / forecast / resilience terms.
2. Abstract screen of the ~40 candidates closest to the ECORESOLVE contributions.
3. Each screened work is classified in `novelty_matrix.csv` by the dimensions it covers, with the
   access level actually achieved: `full_text` (not achieved for any work in this session),
   `abstract`, or `metadata_only`.

## 5. Numbers (round 1 + 2)
* Supplied references: 24 → 23 DOIs, all registered and matching (7 supplied titles were truncated
  forms of the registered title); 1 non-DOI source (NITI Aayog GROW report page, HTTP 200, content
  not yet reviewed).
* Corpus: 1,002 unique works retrieved; ~420 titles screened; ~45 abstracts screened; 0 full texts read.

## 6. Known gaps (to do before manuscript submission)
* Full-text reading of the closest competitors (Kahveci 2026; Krishnan 2026; Dou 2024; Qiu 2025;
  Zheng 2026; Yao 2023; Benson 2024) — needs institutional access (BLOCKERS.md B-3).
* Systematic backward-citation pass; repeat search on Scopus/WoS/IEEE Xplore via institutional access.
* Re-run the search immediately before submission (fast-moving 2026 literature, especially spatial
  conformal prediction).
