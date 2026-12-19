# Methods paper: claim / evidence / limitation table (Phase 2C)

**Working question.** When can Landsat resolve paired (NDVI vs NDMI) spectral recovery times after meteorological
drought in semi-arid woody landscapes?

**Status.**
- Exploratory evidence from 3 development regions, 31 blocks and 9 CHIRPS clusters, plus SYNTHETIC experiments.
- Not validated, and novelty is not yet established (`research/novelty_matrix.csv`).
- "Recovery" is spectral recovery only.

## Identifiability and measurement claims

| # | claim (as it may be written) | evidence | limitation |
|---|---|---|---|
| C1 | *(Wording corrected in Phase 3: no universal cut-off)* The tested per-pixel methods **struggled to resolve short paired lags** (1–2 months; larger lags were also often missed) under the sampled real masks and simulated noise regimes. | SYNTHETIC on real masks (`reports/synthetic_recovery_validation.md` §4): posterior intervals about 7 months wide; M0 FPR (either direction, realised \|D\| < 2) 0.45–0.64; M0 false-discovery proportion 0.28–0.41 (`reports/phase2c/synthetic_fpr_fdp_realised_lag.csv`). | Simulator family (AR(1) process, Gaussian noise, exponential paths); one noise calibration. |
| C2 | Threshold-crossing (M0) intervals bracket the crossing time of the **observed** noisy series, not the latent spectral timing. Zero-width intervals are not exact. | Real data: 65% zero-width intervals. SYNTHETIC: M0 intervals contain the noise-free recovery month for 37% (NDVI) / 40% (NDMI) of pixels; only 8% of zero-width pairs are exact (`reports/phase2c_reconciliation.md` §10). | Depends on the recovery margin (0.5 z) relative to noise (about 0.75 z). |
| C3 | Nominal and realised lags differ. Error rates must be conditioned on the **realised** noise-free lag, and FPR ≠ false-discovery proportion. | SYNTHETIC: with nominal −4, 24% of pixels have realised \|D\| < 2; with nominal 0, only 13.5% have realised D = 0 (reconciliation §10). | Definition-dependent. |
| C4 | Measurement-aware state-space models reduce false calls only by losing sensitivity under realistic persistence. A low discordance estimate from them is not evidence of synchrony. | 2B realistic scenario: M3 FPR ≈ 0 with sensitivity ≈ 0 (`reports/measurement_model_comparison.md`). | One realistic scenario; φ from pilot fits. |
| C5 | Harmonised ETM+ NDMI (Jensen et al. 2026 coefficients) is biased high relative to OLI in this region, by 0.011–0.015. A calibration-only constant offset removes most of it, but residual bias varies by stratum. | `research/ndmi_harmonization_validation.md` (3 of 4 validation sets). | One overlap period (2013–2022); pair scarcity. |

## Development-sample findings (real data, development regions only)

| # | claim (as it may be written) | evidence | limitation |
|---|---|---|---|
| C6 | In the development sample **no drought-specific NDMI-vs-NDVI recovery-timing asymmetry is detectable**: drought minus matched-placebo A₂ is ≈ 0 for every method. | Matched contrast: M0 −0.045 [−0.122, +0.015], identification range [−0.47, +0.40]; M2 +0.018 [−0.163, +0.137]; M3 −0.021 [−0.119, +0.053]; stable under leave-one-event-out and leave-one-placebo-out (`reports/phase2c/matched_drought_minus_placebo.csv`). | 9 clusters; placebos not reference truth; sensor-era matching is coarse (2 eras). |
| C7 | The negative M3 drought A₂ (−0.12; Phase 2B) is **not** a drought effect. It also appears in matched non-drought windows, consistent with a measurement or model artefact (unequal noise). | Placebo M3 −0.06 to −0.14 on native and common samples (reconciliation §7–8). | Mechanism not established. |
| C8 | The drought-specific spectral signal that *is* detectable is **impact occurrence**: joint impact 21.7% (drought) vs 5.8% (placebo), event-balanced, at equal exposure and matched observation counts. | `reports/phase2c/impact_contrast_comparable_exposure.csv`. | Event range 0–69% (drought), 0–51% (placebo, P200409); descriptive only. |
| C9 | Method choice changes the estimand sample. M0, M2 and M3 differ in which pixels count as jointly impacted. Comparisons need the common sample, and conclusions do not change on it. | P1: M0 52,208, M2 23,283, M3 36,718, all three 18,440 (reconciliation §7). | — |

## Forecasting feasibility and design

| # | claim (as it may be written) | evidence | limitation |
|---|---|---|---|
| C10 | Block-level six-month *joint* spectral recovery is a **feasible hindcast target** with low label ambiguity after 2013, but **skill over a historical rate is inconclusive**. | 36 usable tall-tree block-events (11 events, 5 clusters); 7.1% unresolved; H1 0.208 vs H0 0.286 AE but a pixel-weighted rate gives 0.229; flips when C201610 is dropped (`reports/phase2c_hindcast_pilot.md`). | Sensor-era confound; 3 forward test clusters. |
| C11 | At **block-mean** scale, a partially pooled parametric recovery path identifies ±4-month timing differences in about 2/3 and ±2 in about 1/3 of simulated blocks, with false alarms ≤ 0.05 and no wrong-direction calls. The block-mean threshold rule fails. On real data it applies to only about 26% of drought block-windows and detects no drought-specific timing difference. | Frozen SYNTHETIC scorecard: all 6 acceptance rules pass; real matched-placebo call rate 0.089; 4/139 drought and 8/90 matched-placebo calls, all greenness-later (`reports/phase2c_trajectory_scorecard.md`). | Simulator amplitude (2.5 z) far above real block-mean deficits (0.9 / 0.5 z); cross-index residual correlation overstated (0.93 vs 0.70); the fitted unrecovered fraction is estimable but non-recovering blocks cannot be timed under the frozen call rules (corrected in Phase 3); rule-6 margin is two calls (9/90 = 0.10 still passes); sensitive to sensor steps. |
| C12 | Event replication, not pixels, limits inference. Geographic expansion inside one monsoon region adds spatial replicates of the same clusters (N_eff of SPI-6 1.35–1.41). | `research/regional_event_independence_audit.md`; reconciliation §3. | Karnataka only; global design not executed. |

## What must not be claimed
- Ecological recovery, or physiological "moisture" recovery.
- Causal drought effects.
- Natural-forest results.
- Validated or transferable predictive skill.
- Novelty, until the novelty matrix supports it.
- Any result for locked regions or for 2023-06 onward.
