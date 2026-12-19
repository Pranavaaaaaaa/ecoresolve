# Phase 3 technical check: one development cell per biome, before any label

**Date:** 2026-12-19.
**Protocol:** `research/phase3_protocol.md` §2; cells selected by the frozen rule (lowest crc32 of the cell id within
each biome).
**What was computed:** masks, scene counts, observability by calendar month, near-coincident ETM+/OLI agreement,
GLCLUC tall-tree shares, runtime and provenance.
**What was not computed:** no risk set, stress flag or label of any kind. Nothing was fitted.

**Sources:**
- `reports/phase3/technical_check_blocks.csv`
- `technical_check_sensor_pairs.csv`
- `technical_check_months.csv`
- `scripts/phase3_technical_check.py`

## 1. Blocks checked
Ten tall-tree blocks were checked, at least one per biome. The other blocks in these cells were still downloading.

| biome (cell) | blocks | scenes searched | scenes with clear px | read errors | observable months, 2003–10 | GLCLUC tall share 2000 / 2020 |
|---|---|---|---|---|---|---|
| boreal (+158.5, +68.5) | I004–I007 | 694–978 | 333–467 | 0 | 5 (May–Sep) | 0.26–0.58 / 0.32–0.61 |
| Mediterranean (−71.5, −31.5) | I022, I023 | 1,487 | 1,303–1,308 | 1 each | 12 | 0.29, 0.25 / 0.29, 0.25 |
| savanna (−44.5, −7.5) | I039 | 1,289 | 1,067 | 2 | 12 | 0.40 / 0.39 |
| temperate forest (+148.5, −36.5) | I043 | 1,335 | 988 | 1 | 10 (Jul–Aug not) | 0.89 / 0.87 |
| tropical dry forest (+103.5, +14.5) | I063 | 555 | 439 | 0 | 10 (Jul, Sep not) | **0.70 / 0.15** |
| tropical rainforest (+102.5, +25.5) | I083 | 1,579 | 1,252 | 2 | 11 (Jul not) | 0.48 / 0.38 |

- **Runtime:** 193–975 s per block with 24 reader threads. Throughput is bandwidth-limited (see §5).
- **Read errors:** ≤ 2 per block. They are logged per scene, with `n_clear = −1` in `scenes_<id>.csv`. A failed scene is
  treated as missing, never as clear.
- **Scene dates:** every one lies between 2002-06-01 and 2022-12-31. No block holds a scene on or after the 2023-06
  lock (asserted on load, and in `tests/test_phase3_locks.py`).
- **Sensors:** each block has TM, ETM+, OLI and OLI-2 scenes. Boreal blocks have few OLI-2 scenes (7–13).
- **Projection:** the UTM zone is computed per cell (EPSG 32648–32757), and every block was read in its own zone.

## 2. Observability calendars (masks only)
**Rule.** A month is observable if ≥ 30% of the block's pixels are jointly valid in ≥ 50% of the years 2002-12 to
2010-11. A calendar is then set per cell from the median over its blocks (`cell_calendar.csv`).

**Results:**
- **Boreal.** Only May–Sep are observable (median year-shares 0.62–0.88; 0 from Nov to Apr, snow- and night-masked).
  - Neither half-year has ≥ 4 observable months, so the frozen rule gives a **growing-season calendar**.
  - Issue: 1 April. Target: April–September.
  - Cutoff: February. The "recent monitoring" window therefore reaches back to the previous growing season (cutoff − 11).
  - April is unobservable but inside the target window; that is the frozen rule. Snow-affected months are QA-masked, so
    they are missing, never treated as valid observations.
- **Temperate forest (Australasia).** Jul–Aug are unobservable (snow and cloud). H2 still has 4 observable months, so
  the calendar stays half-yearly.
- **Tropical dry forest (Indomalayan).** Monsoon months are thin: Jul 0.12, Sep 0.25. The calendar is half-yearly
  (H2 = 4).
- **Tropical rainforest (Palearctic, Yunnan).** Jul is unobservable; the calendar is half-yearly.
- **Mediterranean and savanna.** All 12 months are observable.

These calendars come from masks only, and from the blocks cached at the time of the check. `cell_calendar.csv` is
regenerated from all blocks before labels are built. The rule is not changed.

## 3. ETM+/OLI agreement
**Data.** Near-coincident ETM+/OLI pairs within 8 days, 2013-04 to 2016-12, ≥ 100 common valid pixels: 1,746 pairs in
total (48 tropical dry to 540 Mediterranean).

**Differences.** Medians of the per-pair median differences, OLI minus ETM+:

| biome | ΔNDVI raw | ΔNDVI harmonised | ΔNDMI raw | ΔNDMI harmonised | harmonised ΔNDMI IQR |
|---|---|---|---|---|---|
| boreal | +0.034 | +0.005 | +0.023 | +0.001 | −0.030 to +0.023 |
| Mediterranean | +0.068 | +0.027 | +0.021 | **−0.027** | −0.038 to −0.014 |
| savanna | +0.062 | +0.021 | +0.032 | −0.000 | −0.010 to +0.011 |
| temperate forest | +0.054 | +0.018 | +0.019 | +0.011 | −0.005 to +0.026 |
| tropical dry forest | +0.052 | +0.016 | +0.027 | +0.001 | −0.020 to +0.034 |
| tropical rainforest | +0.055 | +0.015 | +0.016 | −0.007 | −0.020 to +0.014 |

**Reading:**
- The published Jensen coefficients remove most of the raw offset in every biome.
- A residual NDVI offset of +0.005 to +0.027 remains.
- In the Mediterranean cell, NDMI is over-corrected (−0.027). This is the same direction as found in Karnataka (Phase 2B,
  −0.011 to −0.015).

**Consequences under the frozen design:**
- No local offset is fitted, since that would use future pairs.
- Both indices are expressed as z-anomalies against each pixel's own 8-year reference. A constant sensor offset matters
  only where the sensor mix differs between the reference years and the target window.
- That case is covered by:
  - the OLI share over the previous 12 months, used as a feature in every model from M2b onward;
  - the frozen OLI-only sensitivity, with target and feature windows from 2013 onward.

## 4. Land-cover dynamics flagged (no design change)
- **Tropical dry forest block I063 (Cambodia/Thailand border).** GLCLUC tall-tree share falls from 0.70 in 2000 to 0.15
  in 2020.
- The frozen risk set uses the latest map available at each issue (epoch ≤ issue year − 1). Pixels lost before an issue
  therefore leave the risk set. Losses inside a target window are counted as `n_possible_conversion` and labelled as they
  are.
- This is recorded so that tropical-dry results are read with high land-cover turnover in mind. Conversion is not
  removed silently.

## 5. Process notes (no effect on data values)
**Landsat extraction order.**
- Extraction of the non-check cells began in parallel with the check cells, for throughput, before this check was
  written up.
- No risk set, stress flag or label was computed for any block before this report.
- The design, rules and seeds did not change.
- Lock files (`block_<id>.lock`) let several extractor processes share the queue. Two stopped processes left one stale
  lock, which was removed by hand. A block file is written only after all its scenes are read, so an interrupted block leaves no cached file and is redone.

**CHIRPS.**
- The CHIRPS server answered slowly (about 11 s per request). The first rain run stopped after one monthly file stayed
  unreadable through six retries, while a parallel prefetch was adding load.
- The prefetch was stopped. Reads now go through a per-month cache, with 12 retries and 8 threads.
- No month is filled or interpolated. If a month stays unreadable the stage fails, and it is reported.

## 6. Verdict
The technical check passes for all six biomes:
- masks behave as expected, including snow and polar night in the boreal cell;
- every block has scenes from all four sensors;
- no scene falls in the locked period;
- the published harmonisation removes most of the cross-sensor offset.

Extraction of the remaining development blocks continues under the frozen design, without waiting for approval
(as `ECORESOLVE_Phase_3.md` §3 allows).

**Feasibility changes recorded before labels:** see `research/phase3_protocol.md` §8.
