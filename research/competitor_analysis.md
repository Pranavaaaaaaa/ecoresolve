# Competitor / existing-platform analysis

Sources: public descriptions and the supplied references. Platform capabilities were **not**
re-verified hands-on in this session; the descriptions reflect published documentation as known
at the time of writing and need a check against the live platforms before being quoted.

| System | What it provides | Relation to ECORESOLVE | Differentiation we can defend |
|---|---|---|---|
| Global Forest Watch (WRI) | Tree-cover loss/gain (Hansen GFC), near-real-time deforestation alerts (GLAD/RADD, the latter S1-based), dashboards | Disturbance *detection*, mostly loss/clearing | We target post-drought *recovery forecasting* of standing vegetation, not clearing; calibrated probabilities; censoring |
| Dynamic World (R12, Brown et al. 2022) | 10 m near-real-time LULC class probabilities from S2 | Possible covariate/mask (land-cover state) | Not a recovery or drought product; must be used only with timestamps ≤ forecast cutoff |
| ISRO Bhuvan GROW (R24, NITI Aayog) | Agroforestry suitability (Greening and Restoration of Wastelands with Agroforestry) at district/national scale | Agroforestry suitability layer | Static suitability; ECORESOLVE adds recovery dynamics and uncertainty. Report content still to be reviewed |
| FAO SEPAL | Cloud platform for forest monitoring (change detection, BFAST, CCDC, time-series tools) | Tooling, not a product competitor | SEPAL could host methods; no recovery-event forecasting with censoring |
| ESA forest / Destination Earth digital twin initiatives | Earth-system digital twins (climate extremes, adaptation) | Terminology competitor | We avoid the "digital twin" claim unless assimilation is demonstrated |
| EarthNet / GreenEarthNet (Benson et al. 2024) | Benchmarks for S2 vegetation forecasting (Europe/Africa) | Closest *methodological* competitor for forecasting | Greenness trajectories vs our recovery *events*, moisture index, censoring, India |
| Global recovery-time studies (Yao 2023; Zheng 2026; Feng 2026) | Retrospective recovery-time maps & drivers | Closest *scientific* competitors | Forecast at event termination, 30 m, calibrated, transferability tests |

Positioning sentence (draft, provisional): *Existing platforms detect forest loss or map static
suitability; existing studies describe recovery retrospectively. ECORESOLVE forecasts post-drought
greenness and moisture-index recovery as censored events with calibrated, geographically tested
uncertainty, and evaluates how such forecasts could allocate limited field assessment.*
