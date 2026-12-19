# Phase 3: international development hindcast of new joint NDVI+NDMI stress (single frozen run)

**Date:** 2026-12-19.
**Protocol:** `research/phase3_protocol.md`, frozen in commit `f31b140`. Feasibility notes in §8 were recorded before
any label (commits `ce70ea1`, `959dc72`, `fe4894c`).
**Status:** an exploratory hindcast on **development** cells. The 12 held-out cells, Arnhem Land, all Karnataka locks
and every outcome from 2023-06 onward were never read.

**Separation.** This study is separate from the Karnataka methods paper (`manuscripts/landsat_recovery_limits.md`). No
Karnataka block enters any score; the Karnataka run was a code-path debug only (`reports/phase3/karnataka_debug_summary.json`).

**What is forecast.** At each issue date (1 Jan / 1 Jul from 2011, or one growing-season issue per year), the forecast
is the share of a block's eligible, currently unstressed tall-tree pixels that will *newly* meet the joint stress rule
within 6 months:

- **Joint stress rule:** two consecutive valid months ≤ −1 z, with ≤ 3 missing months between them, in both NDVI and
  NDMI.
- **Status:** this is observable *spectral stress*, not tree damage. Drought exposure is a predictor and a reporting
  stratum. Individual flags are not attributed to drought.
- **Label bounds:** labels are lower/upper fractions over the full risk set. The midpoint is a convention.

## 1. Coverage and attrition (`reports/phase3/attrition_table.csv`)
| biome | dev cells | cells with tall-tree frame | blocks | issues | scored | median risk px | test records (cells, periods) |
|---|---|---|---|---|---|---|---|
| boreal | 2 | 2 | 8 | 96 | 96 | 560 | 72 (2, 9) |
| Mediterranean | 7 | **5** | 20 | 480 | 464 | 413 | 344 (5, 18) |
| savanna | 3 | 3 | 12 | 236 | 234 | 389 | 178 (3, 18) |
| temperate forest | 4 | 4 | 16 | 288 | 283 | 854 | 211 (4, 18) |
| tropical dry forest | 3 | 3 | 12 | 240 | 234 | 327 | 175 (3, 18) |
| tropical rainforest | 5 | 5 | 20 | 432 | 429 | 890 | 324 (5, 18) |
| **total** | **24** | **22** | **88** | **1,772** | **1,740** | 511 | **1,304 (22, 18)** |

**Blocks.**
- 88 tall-tree blocks and 6 shrub/open descriptive blocks were drawn by the frozen rules and all extracted.
- No extraction failed. Read errors were ≤ 2 scenes per block, treated as missing.

**Sampling shortfall.** Two Mediterranean cells, (+20.5, −32.5) and (−70.5, −28.5), had **no** eligible tall-tree
block. No substitute was drawn.

**Calendars** (mask-only frozen rule, `data/processed/phase3/cell_calendar.csv`):

| calendar | cells |
|---|---|
| two half-years | 15 |
| one half-year | 5 |
| one growing season per year | 4 (both boreal cells, Polish temperate (+17.5, +54.5), Kenyan savanna (+36.5, −1.5)) |
| unobservable | **none** |

**Test periods.** 2014-H1 to 2022-H2: 18 half-years, 9 for boreal. The last target month is 2022-12.

**Risk-set attrition, pixel-issues summed** (`pixel_attrition_by_biome.csv`).
- Most loss comes from pixels already in an active joint flag at issue: 33,360 Mediterranean, 12,240 rainforest.
- Pixels with no recent valid observation are rare except in rainforest (8,204) and tropical dry forest (3,347).

**Label ambiguity among scored records** (`label_status_by_biome.csv`):

| biome | mean unresolved share (upper − lower) | median jointly-valid target months |
|---|---|---|
| Mediterranean | 0.08 | 6 |
| savanna | 0.13 | 5 |
| tropical dry forest | 0.27 | 5 |
| temperate forest | 0.29 | 5 |
| rainforest | 0.35 | 4 |
| boreal | 0.38 | 5 |

The overall mean unresolved share is 0.17.

**Rainfall sources.**

| source | blocks |
|---|---|
| CHIRPS native 0.05° | 58 |
| ERA5, boreal (frozen design) | 8 |
| ERA5, pre-declared CHIRPS-outage fallback (§8 item 6; 7 cells) | 28 |

**Fire (MCD64A1).**
- 94/94 blocks.
- Share of pixel-months with known burn status: 0.94–1.00 by cell.
- Over all issue windows: 15,907 burned and 69,269 fire-unknown pixel-months in target windows.

**Possible conversion.** 45,003 pixel-issues lost tall-tree status at the next GLCLUC epoch. They are labelled as they
are, not removed.

**Clusters** (climate only; SPI-6, 1981–2010 reference; `clusters.csv`):
- 133 episodes from 2008 onward fall into **38 within-realm clusters**, of which **24 contain scored test records**.
- 540 test records fall in a cluster window; 764 are non-event windows.
- Merged globally, the episodes chain into a single cluster (804 cross-realm overlapping pairs). That sensitivity is
  therefore degenerate and is reported as such.

**Cutoff invariance** (`cutoff_invariance.csv`). 40 random blocks × 2 modes (truncate / perturb after the cutoff):
80/80 identical issue-time quantities.

## 2. Primary result (`reports/phase3/hindcast_summary.json`, `predictions_primary.csv`)
**Score.** Block-fraction MAE, blocks → cells → periods, equal weights:

| model | lower | **midpoint** | upper |
|---|---|---|---|
| M0 intercept | 0.207 | 0.183 | 0.240 |
| M1 climatology | 0.214 | 0.172 | 0.219 |
| M2a persistence | 0.197 | 0.173 | 0.226 |
| M2b observation only | 0.175 | 0.152 | 0.214 |
| M3 + rainfall (**strongest baseline**) | 0.175 | 0.151 | 0.212 |
| **M4 + NDVI/NDMI anomalies and trends** | **0.172** | **0.146** | **0.204** |

**M4 minus M3** (strongest baseline):

| measure | value |
|---|---|
| lower label | −0.0029 |
| midpoint label | **−0.0052** |
| upper label | −0.0072 |
| moving-block bootstrap over periods, 95% | −0.0079 to −0.0024 |
| worst-case paired range over admissible labels | **−0.0156 to +0.0055** (includes 0) |
| periods where M4 beats M3 | 13 of 18 |
| M4 minus M2b (observation only) | −0.0064 |

**Era** (M4 vs M3):

| era | periods | M4 | M3 |
|---|---|---|---|
| 2014–16 | 6 | 0.148 | 0.156 |
| 2017–21 | 10 | 0.143 | 0.147 |
| 2022 | 2 (not scored for the rule) | 0.150 | 0.155 |

**Cluster deletion** (`cluster_deletion.csv`):
- Deleting each of the 24 test clusters' scored records leaves M4 − M3 between −0.0053 and −0.0049.
- Retraining without each cluster leaves it between −0.0058 and −0.0047.
- No deletion reverses the sign.

**Cell deletion** (`cell_deletion.csv`, 22 cells):
- Deleting scored records: −0.0056 to −0.0047.
- Retraining without the cell: −0.0060 to −0.0040.

**Frozen decision rule** (protocol §6). All four components are met: M4 beats the strongest baseline; it is negative
under lower, mid and upper labels; it is negative in every era with ≥ 3 periods; and it survives every cluster deletion.
**Frozen decision: ADVANCE (positive).**

## 3. Sensitivities (`reports/phase3/sensitivity_table.csv`; each refits the frozen comparison)
| sensitivity | records | strongest baseline | M4 − best |
|---|---|---|---|
| primary (midpoint) | 1,304 | M3 | −0.0052 |
| scored on lower / upper | 1,304 | M3 | −0.0029 / −0.0072 |
| no cluster blocking | 1,304 | M3 | −0.0047 |
| clusters merged globally (degenerate: 1 cluster) | 1,304 | M3 | −0.0046 |
| fire as competing outcome | 1,304 | M3 | −0.0055 |
| simultaneous joint rule | 1,304 | M3 | −0.0046 |
| **OLI-only target and feature windows (2013+)** | 1,204 | **M0 intercept** | **+0.0037** |
| well-observed subset (≥ 4 jointly valid target months) | 1,171 | M3 | −0.0048 |
| frozen rainfall source only (7 fallback cells removed, refit) | 874 | M3 | −0.0065 |

**The OLI-only sensitivity does not support the gain.** It also cannot test it, for this reason:

- With OLI alone, the median target window has **1** jointly valid month, against 5 in the primary records.
- The labels are therefore almost entirely unresolved: mean lower 0.03, upper 0.94, midpoint 0.48.
- So the midpoint is nearly constant, and an intercept wins trivially (MAE 0.04).
- Conclusion: the single-sensor check is **uninformative** at this observation density. It neither confirms nor refutes
  that the gain is free of sensor-mix effects.

## 4. Post-hoc diagnostics (labelled post hoc; the decision does not depend on them)
- **Sensor mix.** The M4 − M3 gain is −0.0044 where the OLI share over the previous 12 months is < 0.5 (260 records),
  and −0.0055 where it is ≥ 0.5 (1,044 records). There is no sign that the gain comes only from mixed-sensor windows.
- **Events.** The gain is −0.0055 in records within a drought-cluster window (540) and −0.0064 in non-event windows
  (764). It is not specific to drought windows.
- **Biome** (M4 − M3):

  | biome | M4 − M3 | note |
  |---|---|---|
  | tropical dry forest | −0.008 | |
  | savanna | −0.008 | |
  | Mediterranean | −0.007 | |
  | temperate forest | −0.003 | |
  | rainforest | −0.003 | |
  | boreal | **+0.0004** | no gain; 9 periods, 2 cells |
- **Where the skill comes from.** Of the 0.037 MAE improvement of M4 over the intercept, **0.031 (84%) is achieved by
  observation-opportunity features alone (M2b)**: season, OLI share, prior valid months and reference opportunity.
  - Rainfall adds 0.001.
  - Spectral anomalies and trends add 0.005–0.006.
  - Most of the predictable variation in the labels is therefore about how observable the target window is.
- **Calibration** (`calibration_M4.csv`, `figures/p3_calibration_M4.png`). By decile of M4 prediction, the midpoint
  observed fraction tracks the prediction from 0.07 to 0.27.
  - M4 over-predicts the lowest decile (0.071 vs 0.050) and the top decile (0.362 vs 0.291).
  - Every decile but the lowest lies within the lower–upper label band.
  - This is descriptive; no recalibration was done.

## 5. Reading
**Status of the decision.** By the frozen rule the result is **positive**, and it is reported as such. It was not
redefined after the outcomes were seen.

**Effect size.** The increment from pre-issue NDVI/NDMI state is **small**: 0.005 MAE on a scale where the baseline
error is 0.15, about 3%. Three findings limit it:

1. **The worst-case label range includes zero.** Under adversarial resolution of the 17% unresolved share, the gain could
   vanish.
2. **The single-sensor check is uninformative** (§3), so sensor-mix effects are not excluded by direct test. The
   post-hoc split by OLI share does not suggest them.
3. **Most of the skill over climatology is observation opportunity, not vegetation state.** An observation-only model
   already captures 84% of it. The protocol states that a model learning only observation opportunity is not a success;
   M4 adds a consistent but small increment beyond it.

**What is robust.** The spectral increment does not depend on any single synchronised cluster or cell. It is present in
5 of 6 biomes.

**Observability.**
- **Boreal:** no biome is unobservable under the frozen calendar rule, but boreal is observable only from May to
  September. It has the highest unresolved share (0.38), only 9 test periods, and no spectral gain.
- **Rainforest:** usable but ambiguous (unresolved share 0.35).

**Descriptive shrub/open blocks** (6). The frozen record builder defines the risk set on GLCLUC tall-tree pixels, so
these blocks give no scored stress fractions; one block has a few tall-tree pixels but too few for the 50-pixel
minimum. They remain a feasibility record. No tree substitution was made.

**Monitoring-only fallback.** This is what the programme should do if the strategist judges the increment too small to
act on.
- Publish the per-cell observability calendars, unresolved shares and the climatology/observation-only expectations as
  a monitoring baseline.
- Make no forecast claim beyond "observation opportunity predicts how much new joint stress will be *observable*".

## 6. Files
**Under `reports/phase3/`:**
- `hindcast_summary.json` (decision and components)
- `predictions_primary.csv` (per-record, per-fold predictions)
- `period_scores_primary.csv`
- `sensitivity_table.csv`
- `cluster_deletion.csv`, `cell_deletion.csv`
- `calibration_M4.csv`
- `cutoff_invariance.csv`
- `attrition_table.csv`, `pixel_attrition_by_biome.csv`, `label_status_by_biome.csv`
- `descriptive_shrub_open.csv`
- `hindcast_manifest.json`
- `figures/p3_*.png`

**Under `data/processed/phase3/`:**
- `blocks_phase3.csv`, `frame_feasibility.csv`, `sampling_manifest.json`
- `cell_calendar.csv`
- `cell_episodes.csv`, `clusters.csv`, `clusters_summary.json`
- `attrition_records.csv`
- `extraction_log.csv` / `.jsonl`

**Commands** (repository root, `.venv`):
```
python scripts/phase3_setup.py
python scripts/phase3_extract.py --stage select
python scripts/phase3_extract.py --stage landsat --cells check_spread   # resumable; several processes may share the queue
python scripts/phase3_extract.py --stage rain --rain-fallback era5      # fallback only for cells without a CHIRPS stack
python scripts/phase3_extract.py --stage fire
python scripts/phase3_technical_check.py
python scripts/phase3_hindcast.py --stage calendar
python scripts/phase3_hindcast.py --stage records
python scripts/phase3_hindcast.py --stage clusters
python scripts/phase3_hindcast.py --stage evaluate
python scripts/phase3_hindcast.py --stage invariance
python scripts/phase3_report_tables.py && python scripts/phase3_figures.py
```
