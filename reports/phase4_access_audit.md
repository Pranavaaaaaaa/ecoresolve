# Phase 4 lock and access audit (2026-12-19)

## 1. Commit history checked at the start
- **HEAD at start:** `c839a10` (Phase 3 complete).
- **Expected Phase-3 chain present:** `f31b140` → `f44a752` → `ce70ea1` → `959dc72` → `fe4894c` → `f2418bc` →
  `c839a10`.
- **Phase-4 commits:** see `RESEARCH_HANDOVER.md` §10.

## 2. What was read for the 12 held-out cells

| input | cells | when | outcome-bearing? |
|---|---|---|---|
| GLCLUC 2000 v2 classes on the 8 × 8 block lattice (sampling frame) | all 12 | `--stage select`, after the freeze `9fe4866` | no (a 2000 land-cover map; defines the stratum) |
| the same frame recomputed (read-error check) | 2 Mediterranean | after the select stage | no |
| Landsat C2 L2, MODIS fire, CHIRPS / ERA5 (Phase 4), GLCLUC epochs at block level, calendars, risk sets, features, labels, predictions, scores | none | — | — |

**Earlier, before Phase 4 (unchanged, documented in Phase 2C/3).** Screening quantities only: CCI tree shares, MODIS
burned shares for 2008 and 2018, scene-metadata clear counts, and rainfall series for event screening. No Landsat
index value or label of a held-out cell has ever been computed.

## 3. Evidence
**Extraction log.** `data/processed/phase4/extraction_log_phase4.jsonl` contains exactly one entry:
`{"stage": "select", "status": "ok", "blocks": 40}`. It contains no `landsat`, `rain`, `fire` or `chirps_probe` entry,
and no `DENIED` entry.

**Caches.**
- `data/intermediate/phase4/` was never created.
- No file named `block_H*`, `scenes_H*`, `rain_H*`, `fire_H*`, `features_phase4*` or `labels_phase4*` exists anywhere
  under `data/`.
- No file under `data/intermediate/` or `data/raw/` was created or modified after the freeze commit. This was checked
  with `find -newer` against the time of commit `9fe4866`, 2026-12-19 15:57:45 +05:30.

**Reports.** No `prediction_hash_ledger.json` and no `confirmation_summary.json` exist.

**Test.** `tests/test_phase4_locks.py::test_heldout_cells_remain_sealed_after_option_1` asserts all of the above. It
also asserts that the sealed list is exactly the 12 allowlisted cells, 10 of them with drawn blocks.

**Guard.** Every request in the select stage passed `Allowlist.check` and none was denied. The guard tests show that
forbidden requests fail: development cells, Karnataka, unlisted places, 2023+ dates, unknown sources and boxes spanning
two cells.

## 4. Locks after Phase 4
**Preserved unchanged.** These Phase-3 files are preserved unchanged, and their hashes are in
`configs/phase4_freeze_hashes.json`:
- `data/processed/phase3/lock_lists.json`;
- `cells_phase3.csv`;
- the quarantined site-periods;
- the X11 rule.

**Sealed.** The 10 held-out international cells with drawn blocks (`data/processed/phase4/sealed_holdouts.json`).

**Not usable under the frozen frame.** The 2 Mediterranean held-out cells, which have no eligible tall-tree block.

**Still locked.**
- Karnataka Northern Dry (Bijapur, Bagalkot, Gadag), Raichur, Davanagere and the Western Ghats.
- Mysuru/Chamarajanagar (locked in the manuscript sample).
- Every Landsat outcome from 2023-06 onward. Phase 4 also read nothing dated after 2022-12-31.

**Development data used in Phase 4.**
- The Phase-3 international development records and caches (§1 audit; rainfall sensitivity).
- Native CHIRPS v3 (1981-01 … 2013-10) for the 7 development fallback cells, in a separate cache,
  `data/intermediate/phase4_rainsens/`. The download is incomplete; the original caches are not modified.
- The Phase-2C Karnataka tables, for the manuscript corrections.
