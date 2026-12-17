# Research gap and refined research question

## What the audit changed
The original framing presents five co-equal contributions plus a "digital twin". The audit
(`literature_review.md` §3) shows:
1. The greenness–moisture divergence phenomenon is already reported (VOD vs LAI, structural vs
   functional, greening vs resilience; two 2026 papers on greening–moisture decoupling and
   NDMI/NDVI drought anomalies whose full texts we have not read).
2. Quality-aware SAR–optical fusion is a crowded field.
3. "Digital twin" implies data assimilation, which we have not yet demonstrated.

Preserving every original claim would expose the paper to reviewers who know this literature.
We therefore narrow the headline and demote the rest to supporting components (recorded in
DECISIONS.md D-006).

## Gap statement (provisional — conditional on full-text checks listed in BLOCKERS.md B-3)
Satellite drought-recovery studies (i) measure recovery retrospectively, (ii) mostly from a
single greenness/productivity signal at coarse resolution, (iii) treat unrecovered or
data-gapped trajectories by truncation or exclusion rather than censoring, and (iv) do not
report calibrated, geographically transferable uncertainty or how forecasts would guide
limited field-assessment effort. Where greenness–moisture or structure–function divergence has
been documented, it is described after the fact, not forecast.

## Refined central question
**At the end of a meteorological drought, can we forecast — with calibrated, geographically
transferable uncertainty — whether and when greenness and canopy-moisture spectral indices will
return to their seasonal reference at 30 m, and does the forecast moisture lag (discordance)
identify locations with recurrent or persistent spectral stress better than greenness-only
forecasts?**

Secondary question (application, proxy-evaluated): under a fixed assessment budget, does
allocating field assessment by calibrated recovery forecasts (with abstention) select more
locations that later show persistent spectral stress than NDVI-anomaly ranking or random
allocation?

## Contributions to target (re-ranked)
1. **Benchmark (E):** a reproducible, censoring-aware, meteorologically-defined post-drought
   spectral-recovery event dataset for Karnataka (HLS 30 m, 2013–2025), with data cards and
   leakage-safe splits. *Feasibility-gated (see feasibility_report.md).*
2. **Joint recovery forecasting (A):** discrete-time hazard models for greenness, moisture
   and joint recovery, with horizon-consistent 3/6/12-month probabilities and a discordance
   forecast; tested against seasonal, persistence, NDVI-only, KM, Cox and RSF baselines (H1).
3. **Spatially calibrated selective forecasting (C):** calibration and conformal/abstention
   methods for censored event times under leave-region-out shift; risk–coverage evaluation (H3).
4. **Decision analysis (D):** budgeted allocation as a proxy-evaluated downstream use (H4).
5. **Fusion (B):** S1/quality features as ablation-tested inputs (H2); a negative result is acceptable.

Deferred / renamed: "digital twin" → "iterative forecasting system with historical replay"
unless sequential state estimation is implemented and validated (Phase 8). Agroforestry
suitability is a later application layer that depends on expert-verified species data.

## Kill / pivot criteria (pre-registered)
* If < ~6 regionally independent drought episodes with usable 30 m follow-up exist in 2013–2025
  across all candidate regions, the event-level temporal generalisation claim is not
  supportable → pivot to (a) extending back to 2000 with MODIS 500 m (NDVI + NDMI from MOD09A1)
  as the primary benchmark, with HLS as a fine-scale case study, and/or (b) widening the
  geography (more semi-arid districts across the Deccan plateau).
* If the Kahveci 2026 / Krishnan 2026 full texts already forecast greenness–moisture
  recovery, Contribution A shifts from "new phenomenon/forecast" to "censoring-aware,
  calibrated forecasting and decision value" only.
* If moisture-index recovery adds no predictive information beyond greenness (H1 rejected),
  report it; the benchmark and calibration contributions stand on their own.
