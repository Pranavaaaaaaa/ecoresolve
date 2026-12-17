# Risk register

Scale: likelihood (L) and impact (I) 1–5. Owner: RA = research assistant (this agent), PI = professor.

| ID | Risk | L | I | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|
| R-NOV-1 | Kahveci 2026 / Krishnan 2026 (unread) already forecast greenness–moisture recovery | 2 | 5 | Full-text read (needs institutional access); pre-planned pivot in research_gap.md | PI→RA | open |
| R-NOV-2 | Spatial conformal for censored outcomes appears in 2026–27 before submission | 3 | 3 | Re-run search monthly; frame contribution as evaluation under geographic shift on real EO events | RA | open |
| R-NOV-3 | "Digital twin" wording criticised as hype | 4 | 3 | Rename unless assimilation is demonstrated (DECISIONS D-006) | RA | mitigated |
| R-DATA-1 | Too few regionally independent drought episodes in 2013–2025 (events are spatially synchronous) | 4 | 5 | Quantified in feasibility_report; pivot options: extend to 2000 with MODIS; widen geography | RA/PI | **assessed — see feasibility_report** |
| R-DATA-2 | Monsoon cloud cover leaves months without valid optical observations, so recovery timing is interval-censored | 4 | 3 | Interval censoring; S1 features; HLS L30+S30 combination; quantify gap lengths | RA | open |
| R-DATA-3 | Limited natural tree cover in semi-arid pilot districts (scrub, plantations, farm trees) | 3 | 4 | WorldCover tree fraction check; stratify by cover type; include shrubland as "woody vegetation" only with PI agreement | RA/PI | assessed |
| R-DATA-4 | Irrigation and cropping decouple vegetation indices from meteorological drought | 4 | 4 | Restrict to tree/woody masks; exclude cropland pixels from the primary benchmark; irrigation proxies | RA | open |
| R-DATA-5 | Confounders (fire, harvest, eucalyptus coppicing, land conversion) | 3 | 4 | Hansen loss year, MODIS burned area (MCD64), Dynamic World transitions as censoring flags | RA | open |
| R-DATA-6 | Planetary Computer API changes or rate limits | 2 | 3 | Cache raw extracts with manifests; GEE as alternate after PI approval | RA | open |
| R-DATA-7 | GEE use incurs cost if the Cloud project is commercial | 2 | 4 | Not used until PI confirms non-commercial registration | PI | blocked |
| R-MET-1 | Spatial autocorrelation inflates performance | 4 | 5 | Buffered block CV, leave-region-out, block bootstrap CIs | RA | mitigated in code |
| R-MET-2 | Circular evaluation (same indices define outcome and decision utility) | 4 | 5 | Outcomes from later, non-overlapping windows; drought from meteorology only | RA | mitigated in design |
| R-MET-3 | Recovery thresholds chosen post hoc | 3 | 4 | Pre-register thresholds; sensitivity analysis | RA | open |
| R-MET-4 | Interval-censored rows dropped in discrete-time expansion bias hazards | 3 | 3 | Document; implement interval-censored likelihood or multiple imputation of event month | RA | open |
| R-MET-5 | Non-stationary baselines: greening trends and cross-sensor offsets (TM/ETM+ vs OLI) bias a frozen early reference, so later months look "recovered" | 4 | 5 | Verified harmonisation coefficients; sensor indicator; rolling/expanding or detrended reference (all strictly pre-cutoff); sensitivity analysis | RA | open (seen in pilot) |
| R-VAL-1 | No field data: ecological meaning unverified | 5 | 4 | Wording discipline ("spectral recovery"); seek Karnataka Forest Dept/UAS Bengaluru/ATREE collaboration for a small field check | PI | open |
| R-LIT-1 | Search limited to OpenAlex (no Scopus/WoS/IEEE Xplore) | 4 | 3 | Repeat via institutional access | PI | open |
| R-ENG-1 | Windows/Python 3.13 geospatial wheel issues | 2 | 2 | Pinned venv; Docker later | RA | ok |
| R-ETH-1 | Agroforestry recommendations harm open ecosystems (savanna/grassland) mislabelled as degraded | 3 | 5 | Hard exclusion rules; expert review; never recommend planting in open natural ecosystems | RA/PI | design rule |
