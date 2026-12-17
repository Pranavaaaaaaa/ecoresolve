# Research hypotheses (pre-registration draft v0.1, 2026-12-17)

Status: **draft, not frozen.** Freezing happens with the experimental protocol, before any test-set
evaluation; the freeze is recorded in DECISIONS.md. Each hypothesis is evaluated independently.
The unit of analysis is the **event-location** (a drought event × a 30 m sample location),
aggregated over spatial blocks for inference; CIs come from a spatial-block bootstrap.

| ID | Hypothesis | Primary test (held-out regions/period) | Comparator | Decision rule (provisional) |
|---|---|---|---|---|
| H1a | Moisture-index (NDMI) recovery lags greenness (NDVI/EVI) recovery after meteorological drought in a non-trivial fraction of event-locations | Distribution of discordance D = T_moist − T_green with censoring-aware estimation (Kaplan–Meier / Turnbull on each index; paired comparison) | D = 0 | Report the fraction with D ≥ 2 months and its block-bootstrap CI; "non-trivial" = lower CI bound > 10 % (threshold to be confirmed by PI) |
| H1b | Joint greenness+moisture features/targets identify locations with **subsequent persistent or recurrent spectral stress** better than greenness-only | PR-AUC for "persistent stress" defined on a *later, non-overlapping* window | Same model without moisture inputs/targets; NDVI-anomaly ranking | Improvement whose block-bootstrap CI excludes 0 |
| H2 | Observation-quality-aware fusion (S1 + quality/missingness features) improves recovery forecasts when optical observations are sparse | Integrated Brier score and C-index, stratified by optical-gap length | Optical-only; naive concatenation | Gain in the high-gap stratum with CI excluding 0; no loss elsewhere |
| H3 | Spatially appropriate calibration (block-wise/localised conformal or recalibration) gives empirical coverage closer to nominal under leave-region-out shift, and abstention improves risk–coverage | Coverage error and risk–coverage AURC per held-out region | Uncalibrated model; standard split-conformal with random calibration split | Smaller absolute coverage error in ≥ 3 of 4 held-out regions/folds; AURC reduction |
| H4 | Uncertainty-aware, recovery-aware allocation captures more later-confirmed persistent-stress locations per unit budget than risk-only, NDVI-ranking, suitability-only and random allocation | Proxy decision utility at identical budgets (5, 10, 20 % of locations) | Listed policies | Higher utility with CI excluding 0; described as proxy-based |

Notes
* "Persistent spectral stress" (H1b/H4 outcome) must be measured on observations strictly after
  the forecast horizon used as input, to avoid circularity.
* H1a is descriptive and needs no model; it is the first result to compute from the benchmark.
* Thresholds (recovery anomaly −0.5 robust-SD, persistence 2 valid observations, max gap 2
  months, 24-month follow-up) are provisional and will be subject to sensitivity analysis
  (±0.25 SD, persistence 1–3).
