# Phase 4 development rainfall sensitivity: INCOMPLETE (stopped at download; no result) (2026-12-19)

**Status.** **Not completed. No sensitivity result exists, and none is reported or implied.** The frozen Phase-3 result
and decision are unaffected, and so is the Phase-4 verdict, INCONCLUSIVE (coverage failure).

## What was attempted
**Purpose.** In Phase 3, 7 international development cells used the pre-declared ERA5 fallback because the CHIRPS
server was down:
- savanna −56.5/−22.5;
- temperate −71.5/−44.5;
- rainforest +103.5/+20.5, +81.5/+19.5, −49.5/−26.5, +102.5/+25.5 and +110.5/+30.5.

Phase 4 §4 allowed one bounded CHIRPS availability check, and the sensitivity only if CHIRPS was available.

**Availability.** The check succeeded on its first attempt at 10:38 UTC (`reports/phase4/chirps_availability_check.json`).

**Planned design** (`scripts/phase4_rain_sensitivity.py`, development only):
- native CHIRPS v3 (0.05°, 1981–2022) replaces ERA5 for those cells, in both the block SPI-3/SPI-6 features and the
  cells' SPI-6 episodes and clusters;
- everything else stays fixed, which the script asserts;
- the original predictions are reproduced from code first;
- held-out cells are refused by assertion.

## Why it stopped
**The size of the download.** It needs 7 cells × 504 months = 3,528 two-degree windows read from global monthly COGs on
the CHC server.

**What was diagnosed at the stop** (12:53 UTC; strategist instruction to stop if completion was not expected within
30 minutes):

| item | observation |
|---|---|
| progress | 2,770 / 3,528 windows cached and valid (78.5%). 394 / 504 months complete for all 7 cells (1981-01 … 2013-10); 106–110 months missing per cell |
| throughput | about 25 windows/min, or 3.6 months/min across all cells, over the last 10 minutes. Server-bound: a second parallel downloader earlier gave no gain |
| workers | 8 established connections, none stalled. The process used about 66% of one core, 133 MB of RAM; 5.6 GB RAM and 104 GB disk free |
| errors and retries | the log is empty (the stage prints only at the end). One month (2013-04) was briefly missing behind later months, a silent in-code retry that then succeeded. No failed month remained |
| cache reuse | per-month parts are skipped if present. The 180 parts from the first, per-cell downloader (16:11–16:21) were reused, not re-read. After the stop, every cached part loaded with the expected 40 × 40 float32 shape, and 0 were quarantined |
| remaining time | about 31 min of download, plus the record rebuild and about 25 refits for the cluster-deletion table. Expected completion was well over 30 minutes |

**Decision.**
- The pipeline was stopped gracefully, the cache preserved, and nothing restarted.
- No retry loop was started.
- No partial analysis was run, because the missing months cover the entire 2014–2022 scoring period.

## State left behind
- **Cache.** `data/intermediate/phase4_rainsens/chirps_parts/<cell>/<YYYYMM>.npy` is git-ignored and resumable:
  `stage_download` skips existing parts and reads each remaining month once for all cells.
- **Log.** `reports/phase4/rain_sensitivity_download_log.json` gives the per-cell valid months, the first missing month
  and the missing counts.
- **To finish later**, only if the strategist wants this development sensitivity:
  1. `python scripts/phase4_rain_sensitivity.py --stage all`, about 35–50 min at the observed server rate;
  2. `python scripts/phase4_rain_report.py`, which renders the report from the JSON.
- **The existing Phase-3 sensitivity still stands.** "Frozen rainfall source only (fallback cells removed, refit)" is
  in `reports/phase3/sensitivity_table.csv`: 874 records, M4 − M3 = −0.0065. It answers a related but different
  question, the result without those cells rather than those cells with CHIRPS.
