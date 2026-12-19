# Phase-4 protocol: one geographic confirmation on the 12 pre-selected held-out international cells

**Status: FROZEN on 2026-12-19, before any held-out input was downloaded or any held-out value viewed.**

**Freeze files:**
- this file;
- `configs/phase4_manifest.json`, which is machine-readable and authoritative where the two differ;
- `configs/phase4_freeze_hashes.json`, which holds SHA-256 hashes of every frozen file, the package versions and the
  seeds.

**Code:**
- `scripts/phase4_confirm.py`, the single run;
- `src/ecoresolve/evaluation/holdout_guard.py`, the access guard;
- `src/ecoresolve/evaluation/confirmation.py`, the decision rule;
- `src/ecoresolve/evaluation/hierarchical.py`, the scoring.

**Tests:** `tests/test_phase4_guard.py`, `test_phase4_decision.py`, `test_phase4_forecast.py`,
`test_phase4_scoring.py`, `test_phase4_labels.py`.

**Commits:** start HEAD `c839a10` (Phase 3 complete); development audit `87d4a7a`; the freeze is the next commit.

## 1. What this is, and what it is not
- **What it is.** It is the one confirmation the strategist authorised: a geographic replication, under a historical
  hindcast, of the Phase-3 comparison. The question is whether M4 improves six-month joint spectral-flag fractions over
  the registered baselines in cells never used for development.
- **What it does not establish.** It does not establish real-time or future-year performance, drought attribution,
  recovery timing or physiological damage. Maps, rainfall products and harmonisation coefficients are used as they are
  available *retrospectively* (see §9).
- **Run discipline.** The experiment runs once and ends regardless of outcome. There are no new models, no tuning, no
  replacement cells, no repeated trials, no extension into 2023 and no fusion.

## 2. The single access exception
**What is allowed.**
- Only the 12 `HELD_OUT_TEST` cells of `data/processed/phase3/cells_phase3.csv`, which are identical to
  `lock_lists.json` `international_test_cells`.
- That is two per biome:
  - boreal, Nearctic (−75.5, 56.5), (−66.5, 55.5);
  - mediterranean, Australasia (115.5, −27.5), (135.5, −33.5);
  - savanna, Australasia (131.5, −13.5) **Arnhem Land, a member, so included**, and (140.5, −8.5);
  - temperate forest, Nearctic (−128.5, 54.5), (−82.5, 37.5);
  - tropical dry forest, Neotropic (−64.5, −18.5), (−36.5, −7.5);
  - tropical rainforest, Australasia (137.5, −2.5), (143.5, −6.5).
- No other cell is allowed.

**How it is enforced.** Every request passes `Allowlist.check(source, bbox, start, end)` before it is sent. A request
must:
- be from a frozen source, with its frozen window:

  | source | window |
  |---|---|
  | Landsat | 2002-06-01..2022-12-31 |
  | MODIS fire | 2010-01..2022-12 |
  | CHIRPS / ERA5 | 1981-01..2022-12 |
  | GLCLUC | epochs 2000–2020 |

- lie inside exactly one allowlisted cell box, plus a margin of 0.02° (rainfall windows: 0.55° or 0.8°);
- not intersect the Karnataka envelope or any development cell;
- end on or before 2022-12-31.

Denials are logged and stop the stage. The tests show that forbidden requests fail: development cells, Karnataka,
unlisted places, 2023+ dates, unknown sources, and boxes spanning two cells.

**What stays locked.**
- Every Phase-3 lock file is preserved unchanged.
- All Karnataka locks stay locked: Northern Dry, Raichur, Davanagere, Western Ghats, the X11 buffer, quarantined
  site-periods and the 2023-06 temporal lock.
- No Karnataka request is made.

**Prior exposure of the held-out cells, before Phase 4 (screening only, no outcome).**
- GLCLUC tall-tree shares, used for feasibility.
- MODIS burned shares for 2008 and 2018.
- Landsat scene-metadata clear-scene counts.
- Rainfall series (CHIRPS native stacks for 5 non-boreal cells; ERA5 lattices) used for screening event counts.
- No Landsat index value, label or score of any held-out cell has ever been computed.

## 3. Sampling (frozen; carried over from Phase 3)
**Frame and stratum.**
- Frame: every 64×64 px block (1,920 m) whose corners lie inside the 1°×1° cell. Block grid aligned to multiples of
  1,920 m in the cell's UTM zone.
- Screening map: GLCLUC 2000, read as an 8×8 lattice.
- Stratum: tall tree, meaning a share ≥ 0.25 of the lattice in classes 27–48. At most 4 blocks per cell; at most 48
  blocks in total. There is no descriptive stratum.

**Draw.**
- A fresh `numpy.default_rng(20261220)`.
- Cells in ascending (biome, realm, lon, lat) order. All frames are computed first, then one permutation per cell.

**Separation.**
- ≥ 8 km between block centres. This applies to every Phase-4 block already chosen and to every development block:
  Phase-3 international blocks I000–I093, Karnataka B00–B11 and X00–X18.
- ≥ 10 km between polygons, checked conservatively: centre distance − 2 × 1.358 km ≥ 10 km from every development
  footprint.

**Shortfall.** A shortfall is recorded without substitution and the criteria are never relaxed. The first block drawn
in a cell is its technical-check block.

## 4. Technical check before full extraction (predeclared)
- **When.** The 12 check blocks are extracted first.
- **What is checked.**
  - Scene dates lie inside 2002-06-01..2022-12-31.
  - Arrays have shape (n, 4, 64, 64) and are float16.
  - GLCLUC epochs 2000–2020 are present.
  - Counts: scenes found, scenes with clear pixels, scenes without clear pixels and read errors.
  - The valid-observation share by calendar month, from masks only.
  - Runtime, and that no guard denial occurred.
- **What is never computed.** No index value, label, risk set, stress flag, calendar decision or score is computed or
  viewed.
- **Integrity failure.** An integrity failure stops the run and the result is INVALID.
- **Checks never alter rules.** A cell with zero usable scenes is recorded and is never replaced.

## 5. Extraction (frozen)
- **Landsat inputs.** Landsat C2 L2 from Planetary Computer. Processing follows Phase 3: TM/ETM+/OLI/OLI-2, scene
  cloud ≤ 80%, the Phase-3 QA masks (snow masked), the published Jensen et al. coefficients and no local offset.
- **Limits.** At most 2 Landsat processes × 16 threads. STAC search: 6 attempts. Scene read: 3 attempts.
- **Passes.** One main pass plus at most 2 retry passes, for blocks still without a cache file.
- **Dispositions.** The log separates four cases:
  - `ok`;
  - `no_source_observations`: no scene, or no scene with valid pixels;
  - `failed_download`: still failing after the last pass;
  - per-scene read errors, counted separately from scenes without clear pixels.
- **Caches.** Caches are written once and never overwritten.

## 6. Rainfall and fire (frozen before any held-out access)
**Boreal cells.** ERA5 via the Open-Meteo archive (model era5), the grid point nearest each block centre.

**Non-boreal cells.** Native CHIRPS v3 at 0.05°, the pixel containing the block centre, chosen in this order:
1. Use the locally cached native 2°×2° stack from Phase-2C screening if it exists (5 of the 10 non-boreal cells have
   one).
2. Otherwise **probe** the CHIRPS server once per rain-stage run: at most 3 attempts, 600 s apart, each a 60 s range
   request.
3. If the probe succeeds, download with the Phase-3 policy (12 attempts per month). If any month still fails, use
   rule 4.
4. Otherwise apply the **pre-declared outage fallback**, the objective equivalent of Phase-3 protocol §8 item 6. ERA5
   is used for every block of the cell and for its cluster episodes, labelled
   `ERA5 Open-Meteo era5 (pre-declared CHIRPS-outage fallback, Phase 4)`.

**What carries over unchanged.** The SPI reference is 1981–2010 (it precedes every issue). Cached series that extend
past 2022-12 are truncated on read. Every fallback is listed in `rain_sources_phase4.csv`.

**Fire.**
- MODIS MCD64A1 Burn_Date. A value > 0 means burned. A value of 0 means not burned. A value of −1 or −2, a missing
  item or a read failure means **unknown**, never unburned.
- The rule `fire.future_rule_for_held_out_fire_overlap` is applied verbatim: *"report fire-overlap share of held-out
  records and score them with and without fire-competing records; no drought-only interpretation where burned
  share > 0.2"*.
- **Reported quantities.**
  - The record share with ≥ 1 burned pixel and with ≥ 1 fire-unknown pixel.
  - Pooled burned and unknown pixel fractions.
  - Each reported overall, per cell, and for Arnhem Land separately.
- **Scoring.**
  - Scored with all records.
  - Scored without records that have any burned or fire-unknown pixel.
  - Plus the Phase-3 fire-competing label sensitivity.
- **When the 0.2 rule triggers.** Either the record share or the pixel fraction exceeding 0.2 triggers the
  no-drought-only-interpretation rule.
- **Not in the decision.** None of this enters the decision. There are no post-hoc exclusions.

## 7. Calendars, records, periods, training, clusters, models (frozen; Phase 3 unchanged)
**Calendars.** Calendars come from each held-out cell's own 2002-12..2010-11 masks (≥ 30% of pixels valid in ≥ 50% of
years; median over the cell's blocks):
- two half-years, or one, or a growing-season window, or unobservable;
- calendar months in both hemispheres.

**Records.**
- Issues 2011–2022. Cutoff = issue month − 2. Six-month horizon.
- Risk set from the GLCLUC epoch ≤ issue year − 1, with N ≥ 50 fixed at issue.
- Label rules as in Phase 3: these are *observable* flags, see `tests/test_phase4_labels.py`.

**Periods.** 18 half-years, 2014-H1..2022-H2. A record belongs to the half-year that contains its 4th target month, so
a growing-season issue may precede its period.

**Training.**
- Only the original Phase-3 international development records, from `records.parquet`, tall tree, scored. No
  Karnataka record and no held-out record, in any year.
- Training records must have target end ≤ the earliest held-out cutoff in the period, and there must be ≥ 20 of them.
- Imputation means, standardisation and coefficients are fitted on those records only.

**Clusters.**
- Within-realm connected components of the unchanged Phase-3 development episodes together with the held-out cells'
  episodes, built by the same rule:
  - SPI-6 ≤ −1 over ≥ 50% of 0.25° land cells;
  - merge gap 2, minimum 2;
  - from 2008 onward;
  - intervals [onset − 2, end + 2] overlapping.
- A development record is removed from a period's training set if it shares a cluster with any held-out record of that
  period.
- Clusters are splitting variables, never features. A global-merge sensitivity is run, and degeneracy is reported.

**Models.** M0, M1, M2a, M2b, M3 and M4 are frozen with the Phase-3 features, ridge λ = 1.0 and the Phase-3 weights.
- **M1** for unseen cells falls back from cell×window to biome×window, then window, then global, all from development
  data.
- **M2a** is the block's own latest scored midpoint fraction whose target window ended ≤ the cutoff. It is asserted to
  use no window ending after the cutoff. Otherwise M2a falls back to M1. There is no local recalibration.

## 8. Run discipline
1. **Stage order:** `select → landsat --batch check → techcheck → landsat --batch rest (and rest_reverse in a 2nd
   process) [→ retry ≤ 2] → rain → fire → calendar → records → clusters → predict → invariance → score`. Every stage
   first verifies the freeze hashes.
2. **Records.** Issue-time features and eligibility are written to `features_phase4*.parquet`. Target labels are
   written to `labels_phase4*.parquet`. These are separate files, and only counts are printed.
3. **Predict.** Predict writes every prediction variant to `reports/phase4/predictions_phase4_unlabelled.parquet`,
   plus the issue-time eligibility. Then it writes the SHA-256 ledger (`prediction_hash_ledger.json`), which also
   hashes the label files. All of this happens **before** any held-out target label is joined. The only labels predict
   reads are, through M2a, those of windows already ended at each cutoff. The variants are:
   - primary;
   - each cluster refit;
   - each development-cell refit;
   - no cluster blocking;
   - global-merge clusters;
   - fire-competing labels;
   - the simultaneous rule;
   - OLI-only;
   - development fallback-rain cells removed.
4. **Invariance.** Truncation and perturbation of every post-cutoff input, on up to 40 held-out blocks; it must be 100%
   identical.
5. **Score.** Score refuses to run if any ledger hash differs. It then joins labels, checks integrity, applies `decide()`
   **once** and writes `confirmation_summary.json`. Nothing is rerun after the score.
6. **Interruption.** If interrupted, resume only the identical frozen job. No rule changes after any held-out score.

## 9. Retrospective availability (documented, not corrected)
- **GLCLUC epochs.** The 2000–2020 product (v2) was released after every issue date, so these maps did not exist as used
  at the 2011–2020 issues.
- **Rainfall products.** CHIRPS v3 and ERA5 are retrospective reanalysis or blended products.
- **Harmonisation.** The Jensen et al. coefficients were published in 2026.

The hindcast therefore says how the frozen models would have scored given today's archive versions. It says nothing
about what a 2014 forecaster could have done.

## 10. Decision (one; full precision; identical paired records; original equal weights)
**Conventions.**
- Differences are M4 − comparator; negative favours M4.
- **M3** is the fixed scientific comparator.
- The **strongest baseline** is the minimum midpoint MAE among M0, M1, M2a, M2b and M3, chosen once, with ties resolved
  by model order. If it differs from M3, checks 2–4 are applied to both.

**Checks.**
1. M4 midpoint MAE < every baseline.
2. The difference is < 0 on lower, midpoint and upper labels, with predictions fixed. The midpoint difference is < 0 in
   every era (2014–16, 2017–21, 2022 as coded) with ≥ 3 scored periods.
3. The midpoint difference is < 0 after removing each scored synchronised cluster in two ways:
   - (a) deleting its scored records;
   - (b) excluding it from development training, refitting, and scoring without its records.

   A refit that is identical by design is stated.
4. For each record, d(y) = |M4 − y| − |comp − y|. The weighted aggregate of max(d(L), d(U)) must be < 0. This range is
   conditional on the label rules and is **not** a confidence interval. It is brute-force tested.
5. **Coverage:** ≥ 1 scored cell in each of the 6 biomes, all 18 periods represented, and every mandatory check
   evaluable. A NaN or a missing refit counts as not evaluable.

**Outcomes.**

| outcome | when |
|---|---|
| **INVALID** | any integrity failure (takes precedence) |
| **INCONCLUSIVE (coverage)** | check 5 fails |
| **NEGATIVE** | M4 ties or loses to the strongest baseline |
| **INCONCLUSIVE** | M4 wins but another check fails |
| **POSITIVE** | all checks pass |

- **POSITIVE wording.** Reported only as "limited geographic support for a small incremental gain in predicting
  six-month joint spectral flags under the recorded label conventions", quantified, and limited to the sampled cells.
- **Any non-pass.** Forecasting is closed for this version; the recommendation becomes monitoring with observed flags,
  coverage and uncertainty; nothing is rescued by subset or new model.
- **Either way.** The experiment ends.

**Descriptive only (never in the decision).**
- Leave-one-held-out-cell-out.
- Development-cell influence.
- Paired moving-block bootstrap over periods (L = 2, 2,000 reps; never geographic certainty).
- Per biome, period and cell.
- Fire overlap.
- Rainfall source.
- Completeness decomposition (retrospective).
- Observation-model share.
- Calibration.
- OLI-only.
- Simultaneous rule.
- No-cluster-blocking.
- Global merge.
- Fallback-rain removal.
- Well-observed subset.

## 11. Details left undefined by Phase 3 for new regions, fixed now
- **Blocks.** Fewer than 4 eligible blocks: keep what exists. None: disposition "no eligible blocks". No substitutes.
- **Calendar.** An unobservable calendar means no issues, disposition "unobservable calendar". Calendar months are used
  in both hemispheres.
- **Grid and maps.** UTM zone from `cells_phase3.csv`; GLCLUC tiles from `tile_name()`. A tile still unreadable after
  4 attempts is a failed download.
- **Realms.** Every held-out realm (Nearctic, Australasia, Neotropic) has development cells, so within-realm clustering
  is defined.
- **Models for unseen cells.** M1 uses biome×window from same-biome development cells in other realms. M2a may use the
  block's own 2011–2013 labels, which are never scored.
- **Masks and fire.** Snow is masked as in Phase 3. A missing MODIS month is unknown.
- **Training size.** A test period whose training set has fewer than 20 records is not scored, and that fails
  coverage. In Phase 3 the smallest training set was 287 records.

## 12. Dry run before the freeze (development data only)
- **Command.** `--stage dryrun` ran the forecasting and decision code on development data only. The pseudo-held-out
  set was the 6 Phase-3 technical-check cells; the other 18 cells were training. It gave 346 records and all 18
  periods.
- **What it showed.** The decision code flagged the dry run "not evaluable", as designed, because only 3 cluster refits
  were computed. This is a code-path check only (`reports/phase4/dryrun_dev_pseudo_holdout.json`), not a result.
  Its scores were not inspected.
