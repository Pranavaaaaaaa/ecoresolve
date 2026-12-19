# RESEARCH HANDOVER: Phase 2C (2026-12-19)

**Scope.** Strategist review "ECORESOLVE_Phase_2C.md", executed in full and stopped at the phase boundary:
- no global extraction;
- no full model training;
- no digital twin, app or agroforestry work.

**Status of results.** Everything is **exploratory, development-region** evidence about **spectral** (NDVI/NDMI)
recovery. Synthetic results are labelled SYNTHETIC.

**Earlier handovers:** `RESEARCH_HANDOVER_phase2b.md` and `RESEARCH_HANDOVER_phase2.md`.

**Process.** Local commits only. Nothing pushed or published. No paid services, new accounts or personal
credentials were used.

## 1. Research decision carried out
- **The moisture-later hypothesis is closed as unsupported** in the development sample. Paired lag is **not**
  forecast.
- Two separate lines followed:
  - (i) a methods-paper evidence table on when Landsat can resolve paired recovery times
    (`research/methods_paper_evidence_table.md`);
  - (ii) a block-level feasibility hindcast of six-month joint spectral recovery (`reports/phase2c_hindcast_pilot.md`).

## 2. Protocol freeze and lock integrity
**Frozen before any new modelling** (commit **109b103**):
- `research/phase2c_protocol.md`;
- `configs/phase2c_split_manifest.json`;
- DECISIONS D-027.

**Locked by footprint, with a 10 km buffer:**
- Northern Dry (Bijapur, Bagalkot, Gadag);
- Raichur;
- Davanagere;
- Western Ghats (Kodagu, Chikmagalur, Shimoga, Uttara Kannada);
- **newly: Mysore and Chamarajanagar.**

All vegetation outcomes from **2023-06-01** onward are sealed in every region.

**Audit** (`scripts/phase2c_lock_audit.py`; metadata only: file dates, scene dates, footprints; no locked value
opened). Outputs are in `reports/phase2c/lock_*.csv` and `lineage_file_dates.csv`.

| finding | class | action |
|---|---|---|
| 0 of 31 development blocks inside a locked footprint; nearest X11 (Koppal) 4.93 km from Raichur | **buffer breach** | Raichur pixels within 10 km of X11 are excluded from final testing |
| Phase-1 `landsat_pilot_scene_stats.parquet`: 433 per-scene site medians ≥ 2023-06 at 4 development sites | inspected values (development footprint) | exclude those site windows from any 2023-06+ temporal test |
| Phase-2 one-day ETM+/OLI pairs: 21 pairs ≥ 2023-06 over the pilot AOI | inspected values (development footprint; sensor comparison, not recovery) | exclude those dates from any 2023-06+ test; the 2B offsets used 2013–2022 pairs only |
| Pilot cache: 373 scenes 2023-06..2023-10 on 12 blocks | cached, **never computed into labels**; Phase-2 follow-up ended ≤ 2023-03; every 2B/2C loader drops ≥ 2023-06 | treat as untouched |
| Observation-availability table: 60 rows ≥ 2023-06 | missingness only | none |
| Expansion blocks | last scene 2023-05-30 | — |

- **Locked regions:** no outcome was ever extracted for any locked district (scene metadata and rainfall only).
- **Hindcast check:** the cutoff-invariance rebuild in the hindcast (§5) shows that no issue-time quantity depends on
  later data.

## 3. Compact reconciliation table (§1 of the brief; full report `reports/phase2c_reconciliation.md`)
Values are drought counts, with placebo in brackets.

| item | before (2B as published) | after (same rows, corrected definition) |
|---|---|---|
| P0 / P1 / P2 | 144,600 / 44,750 / 40,061 (all 22 windows) [115,250 / 11,301 / 9,647] | analysis windows: 112,432 / 40,907 / 39,064 [unchanged] |
| right-censored-any | 11,760 [3,479], counted over **P0** rows, including single-index impacts | within P1: 4,689 [1,654] = P1 − P2; analysis windows 1,843 |
| "minimum overlap" 7,071 [1,825] | an apparent contradiction | different denominators, not a coding error |
| final paired states | — | both recovered 39,064; G rec / M cens 445; G cens / M rec 757; both censored 641; sum = P1 (tested) |
| clusters "8 usable" vs "9 analysed" | — | audit clock = end + 2, analysis clock = end + 1. They differ only for E201508 (NE, C201507: 11 vs 13 months) |
| M0 row reproduction | — | 425,984 rows; 0 status and 0 lag-bound mismatches |
| methods on a common sample (P1 under M0, M2 and M3: 18,440 px) | M0 [−0.30, +0.10], M2 −0.07, M3 −0.12 | M0 [−0.27, +0.13], M2 −0.08, M3 −0.12: ordering unchanged |
| **drought − matched placebo A₂** | not computed | **M0 −0.045 [−0.12, +0.02]** (identification range [−0.47, +0.40]); **M2 +0.018 [−0.16, +0.14]**; **M3 −0.021 [−0.12, +0.05]**; stable under leave-one-event-out and leave-one-placebo-out; P200409 included |
| impact contrast 30.9% vs 9.8% | onset … end + 6, all windows | equal 8-month exposure, 4–8 valid observations, event-balanced: **21.7% vs 5.8%** |
| pre-2001 cohorts | — | P199807 (analysed) uses a post-onset 2000 map: flagged; dropping it changes the contrast by < 0.001 |
| dry-season NDVI | — | H1a strata use the pre-onset baseline centre (tested origin-safe); the ≤ 2012 audit median is descriptive only |
| M0 intervals | "false-positive rate 0.20" read as "mostly noise" | FPR ≠ false-discovery proportion. SYNTHETIC false-discovery proportion 0.28–0.41; M0 intervals cover the noise-free time for only 37–40%; 65% of real intervals are zero-width (not exact) |

**Terminology.** "False disturbance" is replaced by **"impact flags in non-drought windows"**.

## 4. Bounded trajectory experiment (`reports/phase2c_trajectory_scorecard.md`)
**Design.** One model family (TM: a partially pooled block-mean recovery path), one frozen pass, 14 scenarios ×
5 repetitions × 60 blocks on real masks.

| | TM | C0 (threshold rule on block mean) |
|---|---|---|
| false alarm, null-type scenarios | 0.007–0.050 | 0.11–0.14 |
| sensitivity ±4 / ±2 | 0.66, 0.65 / 0.35, 0.29 | 0.31–0.33 / 0.17–0.21 |
| 90% coverage, core scenarios | 0.93–1.00 | 0.22–0.71 |
| abstention, core | 0.13–0.30 | 0.13–0.19 |
| real matched-placebo call rate | 0.089 (limit 0.10) | 0.022 |
| **verdict (frozen rules)** | **ACCEPTED for a future phase** | **FAILED** (archived) |

**Caveats:**
- **Real applicability is low.** Real block-mean deficits (0.9 z NDVI, 0.5 z NDMI) are far below the simulator's 2.5 z,
  so 74% of real drought block-windows abstain.
- **The simulator overstates NDVI–NDMI residual correlation** (0.93 vs 0.70 real), so false alarms are probably
  optimistic.
- **Directions of real calls:** 4 drought calls and 8 matched-placebo calls, **all greenness-later**. None is
  moisture-later.
- **Blind spots:** TM cannot represent non-recovery, and an unremoved sensor step biases it by +2.2 months.

## 5. Conditional baseline hindcast (`reports/phase2c_hindcast_pilot.md`)
**Preconditions: all passed.**
- Unit tests pass.
- **Full-pipeline cutoff rebuild from pre-issue scenes:** 22,109 / 22,109 pixels identical.
- No confirmation month ≥ 2023-06; the latest is 2020-04.
- Trigger: IMD 1951–2000, with all issues ≥ 2001-12.
- Fold isolation holds.

**Target and losses.**
- 11 IMD events, 5 clusters; issue = end + 4.
- Tall tree: **36 usable block-events** of 111 candidates, 7,403 risk pixels.
- Six-month status: 5,470 confirmed, 1,410 non-recovery, 523 unresolved (7%).
- Main loss: not impacted in both indices before issue.
- Mixed vegetation is shown separately: 73 block-events.

**Event-level pilot scores**, forward chain, tall tree, AE of the mid fraction, H1 − H0 per test event:

| event | H1 − H0 |
|---|---|
| Central E200610 | +0.005 |
| NE E200608 | **+0.132** |
| Central E201611 | −0.139 |
| Eastern E201701 | −0.279 |
| NE E201612 | −0.163 |
| Eastern E201811 | −0.086 |
| NE E201810 | −0.019 |

**Event-balanced AE.** H0 0.286, H1 0.208. The ranking is identical under lower, upper and mid labels and under
interval distance, and it survives deleting any single event.
- **Sensitivity:** the `jensen` variant gives the same ranking.
- **LOCO:** H0 0.292, H1 0.272.
- **Calibration:** not supported (< 30 block-events).

**Verdict: INCONCLUSIVE.**
- Deleting the whole 2016–17 cluster flips the tall-tree ordering (+0.008). This check was post hoc, made because the
  strategist asked that synchronised events be grouped.
- A pixel-weighted historical rate without features scores 0.229 against H1's 0.208. Most of the gain is weighting,
  not features.
- Coefficients change sign between folds.
- The base rate is confounded with sensor era: 2016+ events have about 0% unresolved and fractions of 0.91–0.96,
  against 0.0–0.8 before 2008.

## 6. Global design: Option A completed (`research/global_benchmark_design.md` §4.6)
**Revised screening manifest:** `data/processed/global_design/phase2c_rescreen.csv` and
`phase2c_screening_manifest.json`. Original outcomes are kept as columns.

**Reconciliation of the cell table:**
- 19 "coastal/island" flags = 15 undetermined + 4 cells failed on woody cover;
- plus 2 boreal cells above 60° N, giving 17 undetermined;
- the Nearctic boreal holdout already had a pass at (−66.5, 55.5);
- both Palearctic boreal development cells were undetermined.

**Re-screen:**
- non-boreal: native CHIRPS (0.05° → 0.25°);
- boreal: ERA5 via the Open-Meteo archive (anonymous; coordinates only), applied to all 4 boreal cells, with native
  CHIRPS also run for the Nearctic pair.
- **All 17 pass**, so Stage 2 is 36 pass / 12 fail. No original outcome changed and no holdout changed.
- **Every realm split is now feasible at the screening stage.**

**Data-source sensitivity:**
- native vs overview counts differ by 0–2 episodes;
- boreal ERA5 vs CHIRPS onsets agree for 3/3 and 4/9 ERA5 episodes, so event identity depends on the product.

**Dependence:** SPI-6 across the 36 passing cells has Bretherton N_eff ≈ 18, against 1.4 for Karnataka.

**Planning audit (8 blocks per cell, planning only):**
- 33/36 cells can host 4 CCI tree-proxy blocks; the 3 that cannot are shrub-dominated Mediterranean cells;
- the full 4/2/2 allocation is possible in 21 cells;
- **Arnhem Land savanna holdout burns about 52% per year**, so drought and fire recovery may be inseparable there;
- boreal cells have 2–4 low-observation months;
- the six-month observability screen is non-discriminating; the confirmation rule must be applied on real masks at
  Stage 3.

**No 30 m vegetation extraction was made outside Karnataka.**

## 7. Agro-climatic zones (`reports/phase2c/block_taluk_zone.csv`, `zone_overlap_with_locks.csv`)
**Mapping method:**
- Karnataka Revenue/KSNDMC drought-vulnerability report, Table 1 (taluk → zone; report p. 8 = PDF p. 21; downloaded
  2026-12-19; raw PDF git-ignored);
- × geoBoundaries IND ADM3 polygons (ODbL);
- block footprints assigned by area share.
- 5 post-2018 taluks are crosswalked to their assumed parent taluk and flagged uncertain: Kolar Gold Field, Kamalapur,
  Kurugodu, Kanakagiri/Karatagi, Kukunoor.

**Zone membership:**

| zone | blocks |
|---|---|
| Eastern Dry | 16: B00–B11, X17, X18, and X00 (Gubbi) and X06 (Tumakuru) from "dev_central_dry" |
| Central Dry | 6 |
| NE Dry | 3 (Kalaburagi) |
| **Northern Dry** | **4 (X10, X11, X12, X16 in Ballari/Koppal)** |
| NE Transition | 2 (X08, X09, Chincholi) |

- 5 blocks are split across taluks (largest share < 0.9); none of the splits crosses a zone.
- **No independent zone-transfer claim** is possible for Northern Dry, NE Dry or Central Dry, which all contain locked
  districts. Eastern Dry and NE Transition contain no locked district.
- Old IDs and development roles are unchanged.

## 8. Methods-paper claim/evidence/limitation table
**File:** `research/methods_paper_evidence_table.md`, claims C1–C12 plus a list of claims not to make.

**Core message:**
- per-pixel paired lags < 4 months are not identifiable;
- M0 intervals bracket the observed crossing, not the latent time;
- no drought-specific timing asymmetry at pixel or block scale;
- drought impact occurrence is the robust signal;
- event replication, not pixel count, limits inference.

## 9. Tests and reproducibility
**93 unit tests pass** (79 earlier plus 8 in `tests/test_endpoints.py` and 6 in `tests/test_trajectory.py`):
- row reconciliation and paired-state partition;
- horizon status;
- gap handling;
- issue-time cutoff invariance;
- the pre-onset dry-season centre;
- simulated truth (noise-free recovery);
- the T* definition;
- AR(1) recovery;
- hindcast fold isolation.

**Commands** (from the repository root, with `.venv`):
```
python scripts/phase2c_lock_audit.py
python scripts/phase2c_reconcile.py --recompute && python scripts/phase2c_reconcile.py
python scripts/phase2c_hindcast.py && python scripts/phase2c_hindcast.py --variant jensen
python scripts/phase2c_trajectory_experiment.py --stage all --jobs 8
python scripts/phase2c_taluk_mapping.py
python scripts/phase2c_global_rescreen.py --stage all && python scripts/phase2c_native_vs_overview_check.py
python -m pytest
```

**Run times:**
- recompute about 6 min;
- hindcast about 2–5 min per variant;
- trajectory about 1.5 h on 8 processes;
- global re-screen about 1.5 h (network-bound).

## 10. Failures, deviations and contradictory findings
- **C0 failed** its acceptance rules (archived).
- **TM passed** its frozen rules but is inapplicable to most real blocks, because the simulator amplitude was
  unrealistic (§4).
- **The hindcast skill verdict depends on the stability rule:** stable by the pre-declared rule, flipped by the
  cluster-level check.
- **Post-hoc analyses** are labelled as such: the cluster-deletion check, the pixel-weighted rate, and the simulator
  realism check.
- **The jensen_offset data variant uses an offset fitted on 2013–2022 pairs**, i.e. after early issue dates. The
  `jensen` sensitivity gives the same ranking.
- **Phase-2B wording errors corrected:**
  - "mostly noise" (from an FPR);
  - "false disturbance";
  - the denominators table labels.
- **Central Dry pre-2010 baselines are mostly undefined** (0–35% of pixels). These windows contribute little.
- **Fetch errors:** ERA5 rate-limit retries (HTTP 429) succeeded. One MCD64A1 read was missing (boreal 158.5, 68.5).

## 11. Recommendation: does recovery forecasting merit expansion?
**Not yet. Do not expand recovery forecasting now.**

The evidence:
- **Paired timing.** Asymmetry is not drought-specific (pixel and block scale), so there is no forecast target there.
- **Six-month joint recovery.** It is a feasible, low-ambiguity target after 2013, but skill over a historical rate is
  inconclusive on 11 events and 5 clusters. It is also confounded with sensor era.
- **More Karnataka blocks** would add spatial replicates of the same clusters (N_eff about 1.4), not the independent
  events needed to resolve skill.

**Proposed next phase, for the strategist to choose:**
1. **Write the identifiability methods paper now** (claims C1–C12). It is the best-supported contribution.
2. If forecasting continues, **switch the primary target to drought impact occurrence**, the robust signal, and
   pre-register the joint-recovery hindcast as secondary. Evaluate on **independent events from the global design**
   (N_eff about 18) rather than more Karnataka blocks. That needs approval of Stage-3 extraction (B-14).
3. If TM is pursued, run a **new, separately frozen** simulator calibrated to real block-mean amplitudes (about
   0.5–1 z) and cross-correlations (about 0.7), with a non-recovery component.

## 12. Decisions required from the strategist
1. Choose the next direction from §11 (paper only; paper + impact-occurrence forecasting; or stop).
2. Approve or amend Stage-3 global block sampling under Option A, given:
   - 3 tall-tree-infeasible Mediterranean cells;
   - fire dominance in the Arnhem Land holdout cell;
   - product-dependent boreal events (ERA5 vs CHIRPS consensus).
3. Accept the X11 buffer exclusion, and the treatment of the two inspected-value exposures for any future 2023-06+
   temporal test.
4. Confirm the parent taluks of the 5 post-2018 taluks, or provide official zone polygons (B-13).
5. Decide whether the hindcast stability rule should formally group synchronised events (cluster level) in future
   protocols.

## 13. File locations and Git identifiers
**Reports:**
- `reports/phase2c_reconciliation.md`;
- `reports/phase2c_hindcast_pilot.md`;
- `reports/phase2c_trajectory_scorecard.md`;
- `reports/phase2c/*.csv|json`.

**Research documents:**
- `research/phase2c_protocol.md`, `research/phase2c_data_dictionary.md`, `research/methods_paper_evidence_table.md`;
- `research/global_benchmark_design.md` §4.6;
- `research/research_readiness.md` (2C gate).

**Configuration:** `configs/phase2c_split_manifest.json`.

**Code:**
- `src/ecoresolve/recovery/endpoints.py`, `src/ecoresolve/recovery/trajectory.py`;
- `scripts/phase2c_*.py`.

**Progress files:** PROJECT_STATUS, TASKS, BLOCKERS (B-13, B-14), DECISIONS (D-027…D-033), CHANGELOG.

**Git commits (local only, not pushed):**
- **109b103**: protocol and manifest freeze, lock audit;
- **2cf2726**: Phase-2C results, reports, code and tests;
- earlier: 75f9cee, 89f250d, 778d1f8 (Phase 2B).

---
**Erratum (Phase 3, 2026-12-19; D-035).**
- **Trajectory rule 6:** the margin is two calls, not one. 9/90 = 0.10 still passes; failure starts at 10/90.
- **"TM cannot represent non-recovery":** should read "non-recovering blocks cannot be timed under the frozen call
  rules". The fitted unrecovered fraction is estimable.
- No result changed.
