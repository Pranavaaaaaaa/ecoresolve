# Phase-3 prospective protocol: international development hindcast of new joint spectral stress (FROZEN)

**Frozen** 2026-12-19, before any international vegetation outcome was computed.
- Previous commit: `3c3ff0c`.
- Machine-readable design: `configs/phase3_manifest.json`. The scripts read their parameters from it.
- Feature availability: `research/phase3_feature_availability.csv`.
- Cell table and lock lists: `data/processed/phase3/cells_phase3.csv`, `lock_lists.json`, from `scripts/phase3_setup.py`.
- Earlier manifests (`configs/phase2c_split_manifest.json`, `configs/expansion_regions.json`) are unchanged and still
  bind.

**Status of what follows.** This is an exploratory hindcast of *observable spectral stress* on development cells.
- It is not a drought-impact attribution.
- It is not a test on held-out cells.
- It is not a recovery forecast.

## 0. Question and estimand
**Question.** Do observations available before an issue date predict, for each block, the share of its eligible
tall-tree pixels that **newly meet a joint NDVI and NDMI stress rule** in the following six months?

**How drought enters.**
- Drought exposure (antecedent SPI) is a predictor and a reporting stratum.
- Individual flags are not attributed to drought.

**Relation to Phase 2C.** The 21.7% vs 5.8% contrast motivates the question but is neither its baseline nor its
expected performance, for three reasons:
- it used eight months from a retrospective onset;
- it used a broader cohort;
- it used drought and placebo windows selected retrospectively.

## 1. Cells and locks
**Cells.**
- Reconstructed from the saved draw (seed 20261218) and the Phase-2C revised CSV; hashes checked against both
  screening manifests (`input_hash_check.csv`; all match).
- 36 passing cells:
  - **24 development**: 5 moist tropical, 3 tropical dry, 3 savanna, 7 Mediterranean, 4 temperate, 2 boreal;
  - **12 held-out**, two per biome, locked by **biome × realm**: rainforest, savanna and Mediterranean × Australasia;
    temperate and boreal × Nearctic; tropical dry × Neotropic.
- Failed cells are not redrawn.

**Extraction scope.** 30 m extraction is permitted **only** in the 24 development cells, and only for 2002-06-01 to
2022-12-31. The global lock starts 2023-06-01, so nothing in or after 2023 is read. No held-out cell, locked stratum or
Karnataka locked district is read.

**Karnataka.**
- All 31 blocks remain development and are used to debug code only.
- They are never added to the international score.
- **X11** is accepted as development.

**Separation rule for future final tests.** Footprints within 10 km of the full polygon of *any* development footprint
are excluded. That covers X11, all Karnataka blocks and every Phase-3 block.

**Quarantine** (exact footprints and dates in `lock_lists.json`):
- the Phase-1 site medians at the 4 sites (1.5 km windows), from 2023-06 onward;
- the Phase-2 sensor-pair scene dates from 2023-06 onward. Pair lineage is not scene-complete, so the **whole pilot AOI
  for 2023-06 … 2025-12 is quarantined**;
- the uninspected pilot-cache scenes (2023-06 … 2023-10) are distinguished from inspected values. No claim of a
  pristine temporal archive is made.

**Taluk links (working assignments only):**
- KGF → Bangarapet (B01);
- Kamalapur → Kalaburagi (X15);
- Kurugodu → Ballari (X16);
- Kanakagiri and Karatagi, separately → Gangavathi (X11);
- Kukunoor → Yelburga (X12).

These are six names in five entries. Residual ambiguity and a sensitivity excluding these five blocks are reported
(`reports/phase3/taluk_sensitivity.csv`).

## 2. Sampling
**Block design.** 64 × 64 px (1.92 km) blocks on a UTM grid (the zone of the cell centre), fully inside the 1° cell.

**Screening** uses **GLCLUC 2000 only**, read on an 8 × 8 lattice.
- **Primary stratum, tall tree:** a share ≥ 0.25 of lattice points in classes 27–48 (the Karnataka rule).
- **Allocation:** up to 4 blocks per cell, at most 96 in total.

**Draw order.** One `default_rng(20261220)`; cells in ascending (biome, realm, lon, lat); a random permutation per
cell; ≥ 8 km geodesic separation from every block already chosen.

**Shortfalls** are recorded. Criteria are never relaxed.

**The 3 tree-infeasible Mediterranean cells:**
- The tall-tree rule is applied unchanged, and its yield is the explicit feasibility result.
- Up to 2 **shrub/open** blocks per cell (class 2–18 share ≥ 0.10) are drawn afterwards as a *separate descriptive
  check*. They never substitute for tall-tree blocks and never enter the primary score.
- Mixed strata are deferred.

**Technical check first.** One deterministic cell per biome (lowest CRC32 of the cell id) is checked for:
- masks;
- near-coincident ETM+/OLI agreement, reported only;
- missingness by calendar month;
- geography, runtime and provenance.

No label, risk set or stress flag is computed during the check. Any feasibility change is recorded in §8 **before**
labels are computed. The remaining cells are then processed in resumable batches.

## 3. Inputs (availability in `phase3_feature_availability.csv`)
**Landsat.**
- C2 L2 TM/ETM+/OLI/OLI-2, scene cloud ≤ 80%, Karnataka QA masks (snow masked).
- Jensen et al. 2026 **published** coefficients. No local offset, because a local offset would use pairs after early
  issues.
- Monthly median composites, thinned 2× (1,024 px per block).

**Rainfall** (SPI-3 and SPI-6, reference 1981–2010, which precedes every issue):
- non-boreal cells: CHIRPS v3 **native** 0.05° pixel at the block centre (a 5 km value);
- boreal cells: ERA5 via the Open-Meteo archive, nearest 0.25° grid point.
- Both are retrospective products, used as hindcast inputs.
- Overview and native CHIRPS are never mixed for event dating.
- Product disagreement is reported where a second product is available: CHIRPS exists below 60° N, so boreal cells
  above 60° N have **no** alternative, and that sensitivity is unavailable.

**Fire.**
- MODIS MCD64A1 monthly, 2010–2022, nearest 500 m cell.
- Unmapped or missing reads = **unknown**, never "no fire".
- Used for labels and sensitivity only. It is never a feature or an issue selector.
- Arnhem Land stays sealed. A later reporting rule for fire overlap in held-out cells is frozen now
  (`phase3_manifest.json` → `fire.future_rule_for_held_out_fire_overlap`).

## 4. Clock, risk set and labels
**Issue dates.**
- 1 January and 1 July, 2011-01 … 2022-07: 24 issues. The last full half-year ends before the lock.
- **Cutoff** = end of issue month − 2, applied to every input.
- Issue dates never depend on future drought, duration, rainfall or cloud.

**Cell calendar** (pre-issue, masks 2002-12 … 2010-11).
- A month is observable if ≥ 30% of a block's pixels had a valid observation in ≥ 50% of years (median over the cell's
  blocks).
- A half-year is eligible if ≥ 4 of its 6 months are observable.
- If neither half is eligible, the cell uses one growing-season window per year: the 6-month window with the most
  observable months, which must have ≥ 4.
- The cost in eligible dates is reported.
- A record belongs to the half-year containing its 4th target month.

**Reference.** Pixel calendar-month ± 1 median and 1.4826·MAD (floor 0.02, ≥ 4 values) over the 8 years to the cutoff.
It is frozen at the cutoff.

**Risk set**, fixed at issue; this is the denominator. A pixel enters if all of these hold:
- it is tall tree (classes 27–48) in the latest GLCLUC epoch ≤ issue year − 1;
- its reference is defined for both indices in ≥ 4 of the 6 target calendar months;
- it has ≥ 1 jointly valid month in cutoff − 5 … cutoff (growing-season calendar: cutoff − 11 … cutoff);
- it is **not active**: an active pixel has a qualifying run in both indices inside cutoff − 5 … cutoff.

A block-issue is scored only if it has ≥ 50 risk pixels. No post-issue exclusion is made.

**Label** (six target months; z uses the issue-time reference).
- **Run** in one index: two successive valid observations ≤ −1, with ≤ 3 missing months between them. Both
  observations must be inside the horizon; no observation from outside it is borrowed.
- **Positive:** both indices have a run in the horizon, not necessarily simultaneously.
- **Negative:** not positive; ≥ 4 jointly valid target months; and ≥ 1 index *determinately* non-qualifying, meaning no
  run and no valid ≤ −1 value next to a missing target month of that index.
- **Unresolved:** everything else.
- **Recorded separately:** possible conversion (the next epoch is not tall tree), burned in the horizon, fire unknown.
- **Block fractions over the full denominator N:** lower = positives / N; upper = (positives + unresolved) / N; the
  midpoint is a modelling convention.
- These describe monitoring outcomes and ambiguity. They are not bounds on physiological stress.

**Named sensitivities:**
- **simultaneous:** both indices ≤ −1 in the same two successive jointly valid months;
- **fire-competing:** non-positive pixels that burned, or have unknown fire, in the horizon count as unresolved.

## 5. Models (no model search; all frozen)
| model | inputs | fitting |
|---|---|---|
| M0 intercept | — | fractional logistic, intercept only, M4 weights |
| M1 climatology | — | training weighted mean per cell × calendar window, with fallbacks (biome × window, window, global; ≥ 2 records) |
| M2a persistence | the block's latest available midpoint fraction | fallback M1 |
| M2b observation | season, OLI share, prior valid months, reference opportunity | ridge fractional logistic |
| M3 rain | M2b + SPI-3, SPI-6 at the cutoff | ridge fractional logistic |
| M4 full | M3 + NDVI and NDMI recent z, 6-month slopes, recent stress share | ridge fractional logistic |

**Common fitting settings.**
- Ridge λ = 1 on features standardised with training data only; the intercept is unpenalised.
- Training-only mean imputation.
- Training weights equal the score weights: 1 / (blocks of the cell in the period × cells in the period).
- The target is the midpoint fraction, with Bernoulli deviance.

## 6. Evaluation
**Forward chronology.**
- 18 test half-years, 2014-H1 … 2022-H2. Each is held out whole across all cells.
- Training uses only records whose target window ended by the earliest cutoff in the test period. This is asserted in
  code, so every training label was available at the test issue.

**Synchronized clusters.**
- Clusters are connected components of the cells' rainfall episodes within a realm, with [onset − 2, end + 2]
  overlapping. They are defined from climate only.
- Cross-realm overlaps are counted but not merged (cross-realm mean SPI-6 r ≈ −0.01). A sensitivity merges them
  globally.
- Training excludes any cluster that also has records in the test period.
- Records outside any episode are non-event windows and are counted.
- The spatial N_eff ≈ 18 is **not** an event count.

**Primary score.** Out-of-time block-fraction MAE against the midpoint: blocks within a cell, then cells within a period,
then periods equally.

**Also reported:**
- lower and upper labels; unresolved shares;
- the worst-case paired loss-difference range over admissible labels (assumption-dependent);
- the well-observed subset;
- per biome; per period; per cluster;
- leave-one-cluster-out and leave-one-cell-out, each as (a) deleting scored records and (b) retraining;
- era subsets: 2014–16, 2017–21, 2022;
- OLI-only windows;
- fire-competing and simultaneous labels;
- calibration plots, only with ≥ 200 records;
- a moving-block bootstrap over periods (descriptive).

**Cutoff invariance.**
- Every post-cutoff input is truncated and, separately, perturbed: Landsat, rainfall, maps, fire and availability.
- Eligibility, features and issue assignment are recomputed end to end and must be identical.
- No local offsets exist. Next-event timing does not enter the calendar.

## 7. Decision rule (frozen)
**Advance** only if all of the following hold:
- M4's primary MAE is below the strongest baseline (min of M0, M1, M2a, M2b, M3);
- the paired difference is negative under lower, midpoint and upper labels;
- it is negative in every era subset with ≥ 3 test periods;
- it is negative after deleting any single synchronized cluster, both ways.

**Negative** if M4 ≥ the strongest baseline. Otherwise the result is **mixed or inconclusive**, and a monitoring-only
fallback is described.

A gain that M2b already achieves is learning observation opportunity, not stress. Held-out cells are not opened.

## 8. Feasibility changes recorded before labels (filled after the technical check; empty at freeze)
Recorded 2026-12-19 after `reports/phase3_technical_check.md` and the block draw. No label, risk set or stress flag had
been computed. **None of these changes a frozen rule.**
1. **Frame shortfalls.** Shortfalls follow the frozen GLCLUC-2000 rule; no cell was redrawn or substituted.
   - Two Mediterranean cells, (+20.5, −32.5) and (−70.5, −28.5), have **0 eligible tall-tree blocks**. They carry only the
     frozen descriptive shrub/open blocks (2 each).
   - Mediterranean (−71.5, −31.5) had been flagged tree-infeasible by the CCI planning proxy, but has 117 GLCLUC-eligible
     blocks. 4 were drawn; its 2 shrub/open descriptive blocks are also kept.
   - The final count is 88 tall-tree blocks in 22 cells, plus 6 descriptive blocks.
2. **Boreal calendar.** By the frozen calendar rule, the boreal cells get a growing-season calendar: issue 1 April,
   target April–September, recent monitoring window cutoff − 11 … cutoff. Snow months are QA-masked, never valid.
3. **Sensor offsets.** Harmonised ETM+ NDMI is above OLI in the Mediterranean check cell (OLI − ETM+ = −0.027). No local
   offset is fitted. The frozen OLI-only sensitivity and the `oli_share_12m` feature carry this.
4. **Land-cover turnover.** The tropical-dry check block I063 loses most of its tall-tree cover between 2000 and 2020
   (0.70 → 0.15). The frozen epoch rule handles this, and it is reported as `n_possible_conversion`; no extra exclusion.
5. **Extraction logistics.** Non-check extraction ran in parallel with the check cells. Extraction logging moved from CSV
   to JSON lines (`extraction_log.jsonl`); the legacy CSV is kept. CHIRPS reads go through a per-month cache with more
   retries. None of this changes any value.
6. **Pre-declared rainfall fallback** (recorded 13:15 IST, 2026-12-19, before any label).
   - **Status.** The CHIRPS data server (data.chc.ucsb.edu) has refused connections since about 11:58 IST. CHIRPS
     native series exist for 42 of 94 blocks. Seven non-boreal development cells are missing:
     - savanna (−56.5, −22.5);
     - temperate (−71.5, −44.5);
     - rainforest (+103.5, +20.5), (+81.5, +19.5), (−49.5, −26.5), (+102.5, +25.5) and (+110.5, +30.5).
   - **Rule.** If CHIRPS is still unreachable when the Landsat extraction completes, these cells use the frozen boreal
     source instead:
     - ERA5 via Open-Meteo, at the block centre for block series and over the cell lattice for clusters;
     - the same 1981–2010 SPI reference;
     - the same 2011+ issues.
   - **Flag.** Each block carries `rain_source`.
   - **Sensitivity.** A frozen sensitivity restricted to cells on their frozen rainfall source (CHIRPS or boreal ERA5)
     is added to the sensitivity table. It changes no other rule.
   - **If CHIRPS returns first,** the frozen source is used and this item is void.
