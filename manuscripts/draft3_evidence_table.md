# Draft 3: evidence table (numbers, figures, tables, citations)

*2026-12-19. For `manuscripts/landsat_recovery_limits_draft3.md`. Every value in draft 3 was re-read from the source
file named here during Phase 8; "agrees" means the draft-3 value equals the source value at the stated rounding.
Commits are those in which the source file was last committed (from draft 2.2 Appendix A). No value was recomputed and
no source file was changed.*

## Abstract
| item | draft 3 | source | check |
|---|---|---|---|
| abstract | one paragraph, **240 words**, 10 sentences | counted by script (whitespace tokens of the abstract paragraph), 2026-12-19 | within JSTARS 150–250 |
| 31 development blocks | 31 | `reports/phase2c/block_taluk_zone.csv` (2cf2726) | agrees |
| false calls 45–64% | 44.8–63.5% (base scenario, M0, realised \|D\| < 2) | `reports/phase2c/synthetic_fpr_fdp_realised_lag.csv` (2cf2726) | agrees |
| contrast "close to zero ... wide uncertainty" | M0 −0.045 [−0.122, +0.015]; M2 +0.018 [−0.163, +0.137]; M3 −0.021 [−0.119, +0.053] | `reports/phase2c/matched_drought_minus_placebo.csv` (2cf2726) | agrees; all intervals include zero |
| 21.7% vs 5.8%, unmatched, equal 8-month exposure | 0.2171 (20 windows) vs 0.0577 (18 windows) | `reports/phase2c/impact_contrast_comparable_exposure.csv` (2cf2726), rows "fixed 8 months, 4-8 valid obs, event-balanced" | agrees |

## Section 3
| item | draft 3 | source | check |
|---|---|---|---|
| zones 16/6/4/3/2 and 15/6/1/2/2 | as stated | `reports/phase2c/block_taluk_zone.csv` (2cf2726) | agrees (unchanged from draft 2.2) |
| taluk sensitivity rows | M0 −0.0449→−0.072; M2 +0.0177→−0.0821; M3 −0.0205→−0.0316; H0/H1 0.286/0.208→0.282/0.207 | `reports/phase3/taluk_sensitivity.csv` (f44a752) | agrees (unchanged) |
| NDMI offset −0.0105; bias 0.011–0.015 | as stated | `research/ndmi_harmonization_validation.md` (75f9cee) | agrees (unchanged) |
| N_eff 1.35–1.41 | as stated | `research/regional_event_independence_audit.md` (75f9cee) | agrees (unchanged) |
| 9 / 5 / 3 clusters | as stated | `reports/phase2c/cluster_reconciliation.csv`, `hindcast_summary.json` (2cf2726) | agrees |
| P0 112,432; P1 40,907; P2 39,064 | analysis windows | `reports/phase2c/denominators_reconciled.csv` row drought/analysis_windows (2cf2726) | agrees |
| paired states 39,064 / 445 / 757 / 641 | sum 40,907 = P1 | same row | agrees |
| 4,689 censored within P1, all 22 windows | 4,689 | same file, row drought/all_windows, `censored_any_within_P1`, windows 22 | agrees (draft 2.2 said "all windows" without the count of windows) |
| method-specific P1 40,907 / 17,621 / 26,716; units 127 / 75 / 95; A₂ rows 40,878 / 17,559 / 26,658 | as stated | `reports/phase2c/methods_on_common_sample.csv`, `reports/phase2c_reconciliation.md` (2cf2726) | agrees |
| common sample 18,440 = 15,079 + 3,361; 15,015 / 67 / 21 blocks / 9 clusters; 9,516 unique; placebo 3,204 / 36 / 17 blocks; 2,769 | as stated | same | agrees |

## Section 4
| item | draft 3 | source | check |
|---|---|---|---|
| M0 FDP 28–41%; coverage 37% / 40%; 8% exact | 0.282–0.407; 0.373 / 0.396; 0.082 | `reports/phase2c/synthetic_fpr_fdp_realised_lag.csv` | agrees |
| M2/M3 false-call 0–0.04; FDP 0–0.10 | max 0.0435; max 0.103 | same | agrees at the stated rounding |
| M3 false-call ≈ 0, sensitivity ≈ 0 (realistic persistence) | as stated | `reports/measurement_model_comparison.md` (89f250d) | agrees (unchanged) |
| zero-width 65.7% / 65.4% | as stated | `reports/phase2c_reconciliation.md` §10 (2cf2726) | agrees (unchanged) |
| matched pairs and units: M0 193/99, M2 83/46, M3 150/71; 13 events, 9 clusters | as stated | `reports/phase2c/matched_drought_minus_placebo.csv`, "primary" rows | agrees |
| event-balanced contrasts and bootstrap intervals | −0.045 [−0.122, +0.015]; +0.018 [−0.163, +0.137]; −0.021 [−0.119, +0.053] | same, columns `contrast_event_balanced`, `ci95_pigeonhole` | agrees; interval type is the cluster × block pigeonhole bootstrap (`scripts/phase2c_reconcile.py` line 297) |
| M0 identification range | −0.473 to +0.401 | same, `identification_range` | agrees |
| leave-one-event-out ranges | M0 −0.055 to −0.027; M2 −0.007 to +0.050; M3 −0.043 to −0.003 | min/max of "leave out event" rows per method | agrees |
| leave-one-placebo-out ranges | M0 −0.072 to −0.015; M2 +0.005 to +0.052; M3 −0.035 to −0.003 | min/max of "leave out placebo" rows per method | agrees |
| **unit-mean contrasts (new in draft 3)** | M0 −0.050; M2 −0.033; M3 −0.049 | same, column `contrast_unit_mean`, "primary" rows | agrees; reported post hoc to show that the M2 sign depends on weighting |
| drought-window levels, native | M0 −0.092 [−0.299, +0.099]; M2 −0.072 [−0.162, +0.028]; M3 −0.122 [−0.240, −0.024] | `reports/phase2c/methods_on_common_sample.csv`, drought/native (M0: `A_lo`, `A_hi`; M2, M3: `A_ci_pigeonhole`) | agrees; **M2/M3 intervals new in draft 3** |
| levels, common drought | M0 −0.062 [−0.273, +0.133]; M2 −0.083 [−0.180, +0.027]; M3 −0.116 [−0.253, −0.013] | same, drought/common_P1_all_methods | agrees |
| levels, common placebo | M0 −0.074 [−0.354, +0.192]; M2 −0.066 [−0.206, +0.084]; M3 −0.138 [−0.297, +0.018] | same, placebo/common_P1_all_methods | agrees |
| impact table 30.9/9.8; 26.0/7.5; 30.1/8.0; 7.8; 21.7/5.8; ranges 0–69% (E201609) / 0–51% (P200409) | as stated | `reports/phase2c/impact_contrast_comparable_exposure.csv` | agrees |
| TM / C0 scorecard; 8/90; 9/90 passes; 74% of 139; deficits 0.92 / 0.49 z; 4/139 | as stated | `reports/phase2c/trajectory_acceptance.json`, `trajectory_scorecard.csv`, `trajectory_real_calls.csv`, `reports/phase2c_trajectory_scorecard.md` (2cf2726; erratum f44a752) | agrees |
| residual correlation 0.70 vs 0.93 | as stated | `reports/phase2c_trajectory_scorecard.md` §4 | agrees (unchanged) |
| hindcast 111 / 36 / 11 / 5 / 7,403 / 5,470 / 1,410 / 523 (7.1%) | as stated | `reports/phase2c/hindcast_summary.json` `results.tall_tree` | agrees |
| H0 0.286 vs H1 0.208 (22 block-events, 7 events) | 0.2861 / 0.2077 | same, `forward.stability.ae_mid_*` (comparable block-events 22, events 7) | agrees. Note: `forward.ranking.mid.H0` is 0.2867 over all scored block-events; the draft uses the 22 comparable block-events |
| LOCO 0.292 / 0.272 | 0.2924 / 0.2723 | same, `loco.ranking.mid` | agrees |
| +0.008 cluster deletion; 0.229 weighting; 0.91–0.96 vs 0.0–0.8 | as stated | `reports/phase2c_hindcast_pilot.md` (2cf2726) | agrees (unchanged) |

## Dates
| item | draft 3 | source |
|---|---|---|
| reserved period | outcomes from June 2023 onward | `configs/expansion_regions.json`, CLAUDE.md temporal lock |
| Landsat record | 1994–2023 (outcomes used through May 2023) | draft 2.2 structured summary; `reports/phase2c/landsat_record_by_block.csv` |
| descriptive SPI reference | CHIRPS v3, 1981–2010 | `research/spi_reference_audit.md` |
| hindcast SPI reference | IMD, 1951–2000 | `reports/phase2c_hindcast_pilot.md` |
| protocol freeze | commit 109b103 | git history |

## Figures and tables
| item | file | generator |
|---|---|---|
| Figs 1–5 | `manuscripts/figures/fig1_…` to `fig5_…` (unchanged from draft 2.2) | `scripts/manuscript_figures.py` |
| Tables T1b–T8b | `manuscripts/tables/` (unchanged) | same; `manuscripts/tables/provenance.csv` maps each to its source and commit |
| Table 3 intervals for M2/M3 | added in the text only; not yet in `manuscripts/tables/` | PI checklist item: regenerate T3 with the interval column if kept |

## Citations and access levels (from `research/reference_verification.csv`, `research/phase4_literature_access.md`)
| reference | access level | what draft 3 says beyond the title |
|---|---|---|
| Dou et al. 2024 | full text (open access, CC BY-NC-ND 4.0), Methods and Results read | design details and finding (§2) |
| Jensen et al. 2026 | full text (Table 1) | coefficients; no NDMI coefficients |
| Anwer, Hu, Batunacun 2026 | abstract; full text HTTP 403 | only the abstract's baseline-screening result; draft-2.2 cadence/censoring notes removed |
| De Vos et al. 2025 | abstract reconstructed from an OpenAlex index (not verbatim); full text HTTP 403 | aim, horizon, predictors |
| Kladny et al. 2024 | abstract; repository copy unreachable | aim only |
| Yan et al. 2025 | metadata only (login wall) | disturbance type and estimand from the title and record |
| Yao et al. 2023 | abstract | definition and driver |
| Schwalm et al. 2017 | title only | "global framing" only |
| Smith et al. 2023 | abstract | finding |
| Khalil 2026 | abstract | method |
| Wang & Zhang 2026 | abstract | finding |
| Manjunatha et al. 2026 | abstract | aim |
| Kahveci & Malkoçoğlu 2026 | PubMed abstract; full text behind sign-in | data, models, design |
