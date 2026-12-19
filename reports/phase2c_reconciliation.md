# Phase-2C §1: denominator, label and contrast reconciliation (EXPLORATORY, development regions)

**Scope.**
- Real Landsat, development blocks only (31), outcomes ≤ 2023-05. Spectral recovery only.
- **Script:** `scripts/phase2c_reconcile.py`, run as `--recompute` then the default pass.
- **Tables:** `reports/phase2c/`. **Record dictionary:** `research/phase2c_data_dictionary.md`.
- **Tests:** `tests/test_endpoints.py` (row reconciliation, horizon status, gap handling, cutoff invariance,
  pre-onset dry-season centre).

## 0. Reproduction check
- M0 was recomputed with full interval fields (trough, L, U, last valid observation, number of valid observations,
  per index), using the Phase-2B loader, windows and baselines.
- It reproduces the Phase-2B primary-variant M0 table **row for row**: 425,984 rows, 0 rows missing on either side, and
  0 status or lag-bound mismatches over the 324,576 rows with a defined baseline.
- The key (pixel, block, window, variant, method) is unique in both the new table and the Phase-2B table.

## 1. Compact reconciliation table (drought; placebo in brackets)

| quantity | Phase-2B as published | what it actually counted | corrected, same rows |
|---|---|---|---|
| P0 (woody, baseline OK) | 144,600 [115,250] | **all 22 [20] windows**, including follow-up < 12 months | analysis windows: 112,432 [115,250] |
| P1 (impacted both) | 44,750 [11,301] | P0 rows, all windows | analysis windows: 40,907 [11,301]; units with ≥ 10 P1: 40,878 [11,124] |
| P2 (both recovered) | 40,061 [9,647] | P1 rows, all windows | analysis windows: 39,064 [9,647] |
| right-censored-any | 11,760 [3,479] | **P0 rows** with either index censored, including pixels impacted in only one index | within P1, all windows: 4,689 [1,654] = P1 − P2 exactly; analysis windows: 1,843 [1,654] |

**Why the strategist's "minimum overlap" of 7,071 [1,825] arises.**
- P2 + censored-any − P1 = 40,061 + 11,760 − 44,750 = 7,071 (and 9,647 + 3,479 − 11,301 = 1,825 for placebo).
- That would be a contradiction if the three counts were measured on the same rows. They were not:
  - censored-any was computed over P0 (`summarise_revised_h1a.denominators`, field `right_censored_any`);
  - the denominators table covered all windows, not the analysis set.
- This was a **labelling error in the summary table**, not in the outcomes:
  - the A₂ estimates in `reports/revised_h1a_results.md` used P1 within analysis windows and are unaffected;
  - P1 is 40,878 because units need ≥ 10 P1 pixels.

**Mutually exclusive final paired states within P1** (`denominators_reconciled.csv`; they sum to P1 in all four
kind × scope cells, and this is tested):

| state | drought, all windows | drought, analysis | placebo |
|---|---|---|---|
| both recovered | 40,061 | 39,064 | 9,647 |
| G recovered, M censored | 581 | 445 | 398 |
| G censored, M recovered | 1,311 | 757 | 502 |
| both censored | 2,797 | 641 | 754 |
| **sum = P1** | 44,750 | 40,907 | 11,301 |

**Conversion (competing outcome).** Next-epoch cropland/built among P1:
- drought: 1,150 (all windows) and 1,063 (analysis windows);
- placebo: 221.

These pixels are kept in every count above and are never silently excluded.

**Before/after log.** Old values: `denominators_phase2b_as_published.csv`; new values:
`denominators_reconciled.csv`. No estimate changed. The field `right_censored_any` is renamed
`censored_any_over_P0_(2B_field)`, and `censored_any_within_P1` is added.

## 2. Endpoint × horizon cross-tabulations
- **File:** `endpoint_horizon_crosstabs.csv` (P1, analysis windows).
- **Clock:** months after t0, the first month after the episode end.
- **Statuses:** recovered by h (U ≤ h); not recovered through h (L > h); unresolved.
- At the last horizon, follow-up ends at t0 + 23 at most. So "24" means end of follow-up, and its unresolved count
  equals the censored-any count.

| h (months after t0) | both recovered by h | not both, through h | unresolved |
|---|---|---|---|
| 3 | 17,533 [2,605] | 18,180 [6,693] | 5,194 [2,003] |
| 6 | 29,672 [4,589] | 9,184 [4,664] | 2,051 [2,048] |
| 12 | 36,470 [9,020] | 4,342 [2,156] | 95 [125] |
| end of follow-up | 39,064 [9,647] | — | 1,843 [1,654] |

- At h = 6, 1,652 drought P1 pixels have greenness recovered but moisture not recovered through h.
- Most short-horizon ambiguity is observation gaps (unresolved), not censoring.

## 3. Clusters: "8 usable" vs "9 analysed"
**File:** `cluster_reconciliation.csv`, which lists all 22 CHIRPS development episodes.
- The audit (`research/regional_event_independence_audit.md`) counted follow-up **from end + merge gap (2)**, the month
  cessation is confirmed (`follow_up_months` in `regional_episodes_by_product.csv`).
- The H1a analysis counted it **from the episode end** (t0 = end + 1, `fu_months` = follow-up end − end).
- The rules differ only for **E201508 (North-Eastern Dry, cluster C201507)**:
  - audit: 11 months (unusable);
  - analysis: 13 months (usable).
  - This explains the 9th cluster.
- No coding error. Future work uses one clock: the hindcast clock (issue = end + 4) for forecasting, and t0 for
  retrospective description.

**The 14 drought windows with follow-up ≥ 12 months.** 13 of them contribute units with ≥ 10 P1 pixels; Central Dry
E200411 has no pixel with a defined baseline (§5).

| region | episodes (cluster) |
|---|---|
| Eastern Dry | E200208 (C200204), E200610 (C200610), E200910 (C200910), E201610 (C201608), E201809 (C201809) |
| Central Dry | E201210 (C201206), E201609 (C201608), E201811 (C201809), E200411 (C200410: 0 baseline-OK pixels) |
| NE Dry | E200411 (C200410), E201106 (C201106), E201508 (C201507), E201703 (C201608), E201811 (C201809) |

**Events and dimension are different things.**
- **Count:** 13 contributing region-episodes are spatial replicates within only 9 temporal clusters.
- **Effective dimension:** N_eff 1.35–1.41 is a property of the correlated regional SPI-6 series. It measures how many
  independent rainfall "directions" the three regions span (about one shared monsoon). It is **not** a count of
  events.
- **Temporal replication** comes from the 9 clusters. Spatial replication within a cluster tests ecological
  heterogeneity under the same forcing.

## 4. Pre-2001 cohorts and baseline years
**Files:** `baseline_and_cohort_by_window.csv`, `landsat_record_by_block.csv`.

**Cohort maps.** Every cohort uses the GLCLUC epoch ≤ onset year − 1, except windows with onset ≤ 2000. Those have no
earlier map and use the **2000 map (post-onset)**:
- drought E200005 (Central Dry; follow-up 11, not analysed);
- placebos P199809 (Central; 8% baseline OK), P199908 (Eastern; 0%) and **P199807 (NE Dry; 66% baseline OK, analysed,
  4 matched pairs)**.

Leaving P199807 out changes the matched M0 contrast by < 0.001 (§7). It is flagged `cohort_after_onset` and is
excluded from any future confirmatory use.

**Landsat record.** Every block's cache starts in January 1994. The median number of scenes before 2000 is 39 (Eastern),
68 (Central) and 73 (NE).

**Baseline coverage.** Baselines need ≥ 4 valid values per calendar month (m ± 1) in the 8 years before onset, and at
least 9 calendar months defined:
- **Central Dry** baselines are poor before 2010: 0–35% of pixels have a defined baseline for E200005–E200411, and
  70% for E201110/E201210.
- Eastern Dry and NE Dry are ≥ 97% after 2001.
- Central-Dry early episodes therefore contribute almost nothing. This is a data-density limitation, not a design
  choice.

## 5. Dry-season greenness (origin safety)
- **H1a strata.** `dry_season_ndvi` in the H1a records is the mean Feb–Apr **baseline centre computed strictly before
  onset** (`episode_baseline`).
  - It is origin-safe.
  - `test_baseline_dry_season_centre_is_pre_onset` verifies that replacing every post-onset value leaves it
    unchanged.
- **Strata audit.** The ≤ 2012 median Feb–Apr NDVI in `research/vegetation_strata_audit.md` is **descriptive only**.
  - It is not used for eligibility, features, triggers or assignment in any Phase-2B or 2C computation.
  - The hindcast uses GLCLUC tall tree only, with no NDVI filter.
- The event trigger is rainfall-only. Assignment (block role) is fixed by the manifest.

## 6. Strata totals (analysis windows, all rows including omitted ones)
**Files:** `strata_totals_glcluc.csv`, `strata_totals_observable.csv`.

| GLCLUC stratum (drought) | rows | baseline OK | P1 |
|---|---|---|---|
| tree_tall | 32,713 | 30,681 | 14,862 |
| tree_short | 397 | 358 | 119 |
| shortveg_dense | 78,563 | 71,385 | 24,627 |
| shortveg_open | 10,657 | 10,008 | 1,299 |
| cropland (not P0) | 23,055 | 22,060 | 5,209 |
| built (not P0) | 4,731 | 4,418 | 1,006 |
| other / sparse (not P0) | 412 | 355 | 69 |

**Observable strata within P0 (drought), P0 / P1:**
- tall tree 25,013 / 12,073;
- dry-season-green woody 5,677 / 2,790;
- probable short woody 10,008 / 1,299;
- uncertain mixed 71,385 / 24,627;
- other tree 349 / 118.

Tall tree is reported separately from mixed and open vegetation. **None of these strata is natural forest**, and none
is labelled so.

## 7. Methods on one common sample
**File:** `methods_on_common_sample.csv`. A₂ is the share with moisture lag ≥ 2 minus the share with greenness lag ≥ 2.

| sample | M0 bounds | M2 | M3 |
|---|---|---|---|
| native (2B) | [−0.299, +0.099] (40,878 P1) | −0.072 [−0.162, +0.028] (17,559) | −0.122 [−0.240, −0.024] (26,658) |
| common pixel-windows, P1 under **all three** | [−0.273, +0.133] | −0.083 [−0.180, +0.027] | −0.116 [−0.253, −0.013] |

- The common P1 sample has 67 units, 9 clusters and 15,015 pixels.
- **Placebo (common sample):** M0 [−0.354, +0.192], M2 −0.066, M3 −0.138 [−0.297, +0.018].
- **Exclusions.** No M0 row lacks an M2/M3 window: skipped SSM windows still produce rows. The samples differ because
  P1 differs by method: M0 has 52,208 P1 pixel-windows, M2 23,283 and M3 36,718, with 18,440 P1 under all three.
  - M2 and M3 call impact from the posterior P(impact) ≥ 0.5 per index. They are more conservative than M0's
    two-observation rule, especially for the noisier NDVI.
- **Conclusion.** Restricting to the common sample does not change the methods' ordering: M3 is most negative and M2
  near zero.

## 8. Drought minus matched placebo, the direct contrast
**Files:** `matched_drought_minus_placebo.csv`, `matched_contrast_by_event_*.csv`, `matched_pairs_*.csv`.

**Matching:**
- same block;
- same sensor era (TM/ETM+ before 2013, ETM+/OLI from 2013);
- placebo onset season equal to the drought onset season, by construction;
- follow-up ≥ 12 months;
- median valid observations in the first 12 follow-up months within a factor of 1.5.

**Pairs:** 193 for M0 (116 TM/ETM+, 77 ETM+/OLI), over 99 drought units, 13 events and 9 clusters. **P200409 is
included** (31 pairs).

| method | event-balanced drought − placebo A₂ | 95% pigeonhole (cluster × block) | range over leave-one-event-out | range over leave-one-placebo-out |
|---|---|---|---|---|
| M0 (definite-only point; identification range [−0.473, +0.401]) | −0.045 | [−0.122, +0.015] | −0.055 … −0.027 | −0.072 … −0.015 |
| M2 | +0.018 | [−0.163, +0.137] | −0.007 … +0.050 | +0.005 … +0.052 |
| M3 | −0.021 | [−0.119, +0.053] | −0.043 … −0.003 | −0.035 … −0.003 |

- **The drought-specific asymmetry is indistinguishable from zero for every method.**
- The negative M3 drought A₂ (−0.122) is therefore **not** a drought effect: the same asymmetry appears in matched
  non-drought windows.
- No single event or placebo changes the sign of the M0 or M3 contrasts (always negative). M2 ranges from −0.007 to +0.052 across deletions.
- **Event contributions:** M0 per-event contrasts range from −0.262 (NE E201106) to +0.071 (Central E201210); see the
  per-event files. The M0 identification range per event spans about 0.3–1.4.

**Antecedent conditions** (`antecedent_rainfall_and_prewindow.csv`; mean over windows):

| kind | CHIRPS SPI-6, 6 months before onset | at onset | block-mean pre-window z_G | z_M |
|---|---|---|---|---|
| drought | +0.12 | −1.34 | +0.01 | +0.19 |
| placebo | +0.26 | +0.33 | +0.15 | +0.21 |

- Antecedent rainfall and pre-window spectral anomalies are similar for drought and placebo windows.
- Two NE-Dry placebos (P201211, P200705) start under mildly negative SPI (CHIRPS −0.84 and −0.34 at onset). The placebo
  rule caps only the drought-area fraction at 25%.
- **Terminology.** Impact flags in placebo windows are reported as *impact flags in non-drought windows*, not "false
  positives": there is no reference truth that no stress occurred.

## 9. Impact contrast under comparable exposure (descriptive; not a forecast)
**File:** `impact_contrast_comparable_exposure.csv`. Joint impact share of P0 pixels.

| definition | drought | placebo |
|---|---|---|
| Phase 2B (impact window onset … end + 6, all windows) | 30.9% | 9.8% |
| fixed 8-month exposure from onset | 26.0% | 7.5% |
| fixed 8 months, pixels with 4–8 valid observations | 30.1% | 8.0% (7.8% reweighted to the drought observation-count distribution) |
| fixed 8 months, 4–8 valid observations, **event-balanced** | **21.7%** (20 windows; 0–69%) | **5.8%** (18 windows; 0–51%) |

- The contrast shrinks once exposure length and event weighting are equalised, but remains about 3.7 : 1.
- The median number of valid observations in the exposure window is 6 for both kinds.
- The impact signal is the robust drought-specific spectral signal in this sample; recovery-timing asymmetry is not.

## 10. M0 intervals: what they bracket
**Real data (P1, analysis windows):**
- 65.7% of greenness intervals and 65.4% of moisture intervals have **zero width** (L = U).
- The median width is 0 and the 90th percentile is 4 months; 12–13% are wider than 3 months.
- There are no negative widths.

**Zero width is not zero uncertainty.**
- L = U means the observed series crossed the threshold between two back-to-back monthly composites.
- The interval brackets the crossing month **of the noisy observed series**, not of the noise-free spectral state.
- `test_gap_handling_runs_and_intervals` shows two things:
  - a run broken by more than 3 missing months is not a run;
  - an interval across a gap is wide, from L = last non-recovered observation + 1 to the first observation of the run.

**Synthetic check (SYNTHETIC, `synthetic_fpr_fdp_realised_lag.csv`, base scenario):**
- **Coverage.** M0 intervals contain the noise-free greenness or moisture recovery month for only **37% / 40%** of
  pixels. Of 41.5% zero-width pairs, only 8% are exact. Noise (σ ≈ 0.75 z against a 0.5 z recovery margin) moves
  crossings by months.
  - The M0 interval is an identification range for the **observed** crossing. It is not a confidence interval for the
    latent timing.
  - Identification range (bounds) and sampling uncertainty (bootstrap over clusters and blocks) are reported
    separately throughout. Overlapping intervals are not read as equivalence.
- **Nominal vs realised lag.** The realised noise-free lag D_true differs from the nominal lag, because pixel process
  variation and timing jitter move each pixel's crossing.
  - With nominal −4, 24% of P1 pixels have a realised |D| < 2; with nominal 0, only 13.5% have realised D = 0.
  - Rates must therefore be stated against the realised lag.
- **Error rates.**
  - FPR = share of definite k = 2 calls among pixels with realised |D| < 2: M0 0.45–0.64 and M1 0.40–0.55, against
    M2/M3 0–0.04.
  - False-discovery proportion = share of definite calls that are wrong (realised D on the wrong side of ±2): M0
    0.28–0.41, M2/M3 0–0.10.
  - **These are different quantities.** Phase 2B (`RESEARCH_HANDOVER_phase2b.md` §9 item 4,
    `reports/revised_h1a_results.md` §7) inferred from an M0 false-positive rate of about 0.20 that the Phase-2
    "definite lag" prevalences were "mostly noise". A false-positive rate does not give the share of calls that are
    false.
  - The synthetic false-discovery proportion (0.28–0.41) says about one third of M0 definite k = 2 calls are wrong in
    the base scenario. That supports "heavily contaminated", not "mostly noise". The corrected wording is used from
    Phase 2C on.
  - Phase 2B also called P200409 a "false disturbance" and used "false-disturbance rate". Without reference truth these
    are **impact flags in non-drought windows**; corrected here.

## 11. What changed and what did not
- **Changed:** the denominators table labels; the cluster count explanation; the post-onset cohort flag for P199807;
  and the terminology "impact flags in non-drought windows".
- **Unchanged:** every Phase-2B estimate (row-for-row reproduction).
- **New result:** the matched drought − placebo contrast. The M3 asymmetry is not drought-specific.
