# Revised research hypothesis (Phase 2B), 2026-12-18

Status: adopted on the strategist's instruction (Phase-2B review). It supersedes the directional reading of H1/H1a
in `research/research_hypotheses.md`, which is kept for the record.

## What is retired
1. **The assumption that NDMI (moisture-index) recovery systematically lags NDVI (greenness) recovery.** The Phase-2
   pilot found discordance in both directions, with no consistent pooled direction
   (`reports/h1a_preliminary_analysis.md`). This negative result is preserved; it is not to be engineered away.
2. **The "≥ 10% of locations with a ≥ 2-month lag" prevalence marker** as a success criterion. It did not
   discriminate: measurement noise alone exceeded it.

## Revised research question
> Can measurement-aware, censoring-aware spatiotemporal modelling distinguish genuine differences in vegetation
> **spectral** recovery timing (greenness vs moisture-related indices) from sensor bias, observation noise and
> irregular satellite sampling?

## Working hypotheses (exploratory in Phase 2B; none is confirmatory)
- **H1a-R1 (identifiability).** Under the observation conditions actually found in the Landsat record (cloud and
  monsoon gaps, SLC-off, sensor transitions, about 0.55 z measurement noise), a measurement-aware latent-state model
  keeps false discordance near its nominal level while still detecting lags of some identifiable minimum size.
  Threshold crossing on observed anomalies does not.
  *Evidence:* the SYNTHETIC experiments (`reports/synthetic_recovery_validation.md`), which report false-positive
  rates, sensitivity, coverage and bias for each method.
- **H1a-R2 (artefact attribution).** Part of the apparent discordance in the merged Landsat series is attributable
  to measurable artefacts: cross-sensor NDMI bias, observation noise and gap structure.
  *Evidence:* the sensor-only and sampling-matched contrasts, the harmonisation variants and the placebo windows
  (`reports/revised_h1a_results.md`).
- **H1a-R3 (heterogeneity).** After those artefacts are accounted for, the direction and size of paired
  recovery-timing differences vary across vegetation strata, drought episodes and agro-climatic regions.
  This is assessed in **both** directions, with episode- and block-clustered uncertainty.

## Estimands (denominators always stated)
For an eligible pixel-episode with paired recovery times T_G (NDVI) and T_M (NDMI), with D = T_M − T_G:
- **Directional prevalence** π⁺_k = P(D ≥ k) and π⁻_k = P(D ≤ −k), for k = 1, 2, 3 months. These are
  estimated among pixel-episodes impacted in both indices (population P1), and also expressed over the eligible
  population (P0).
- **Asymmetry** A_k = π⁺_k − π⁻_k. This is the quantity that would support a directional claim. A_k ≈ 0 with
  π⁺_k, π⁻_k > noise level means two-directional discordance.
- **Excess over the noise reference**, measured two ways: drought-window minus placebo-window prevalence for the
  same blocks and method, and drought prevalence minus the SYNTHETIC zero-lag false-positive rate.
- **Estimators:**
  - M0: Manski-type bounds from interval classifications (definite / not ruled out).
  - M2/M3: posterior expected prevalence, the mean over pixels of P(D ≥ k | data), with the latent paths
    sampled by forward filtering and backward sampling.
  - Uncertainty from a block bootstrap and a block × episode bootstrap.

## Interpretation rules
- A latent spectral state is a model construct. It is not a measured physiological or ecological state.
- A directional claim requires all of the following:
  - |A_k| exceeds its block × episode bootstrap uncertainty;
  - the sign survives the sensor-only/sampling-matched contrasts and the harmonisation variants;
  - the sign is stable under leave-one-episode-out.
- Any result in a region used for development is exploratory. Held-out regions and the locked 2023–24 episode are
  untouched until the protocol is frozen (DECISIONS D-017).
