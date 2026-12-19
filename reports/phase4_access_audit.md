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

---

## Amendment A1 (2026-12-19, Phase 5): reconciling the "no file after the freeze" statement

The original text above is preserved. This amendment corrects it and narrows its scope.

**1. What the §3 sentence actually covered.**
- The sentence is: "No file under `data/intermediate/` or `data/raw/` was created or modified after the freeze
  commit, checked with `find -newer` against commit `9fe4866`, 2026-12-19 15:57:45 +05:30".
- The command ran during the Phase-4 session **before** the development rainfall-sensitivity download started.
- The exact time of the check was not logged; this is a limitation.
- The statement was therefore true at the time of the check, but **not** at the time the audit was committed.

**2. What happened afterwards.**
- `data/intermediate/phase4_rainsens/` was created at 16:10:43 +05:30, 13 minutes after the freeze. Its
  `chirps_parts/` subfolders were written until the run was stopped (log: `stopped_utc` 12:53:29 UTC).
- The audit was committed later, in `17fbc63` at 16:20:41 +05:30. Its §4 was amended in `00d6c67` to mention the
  cache, but the §3 sentence was not updated. The sentence is therefore **inaccurate as committed**.

**3. What the cache contains** (checked on 2026-12-19 for Phase 5).
- Exactly 7 cell folders: +102.5_+25.5, +103.5_+20.5, +110.5_+30.5, +81.5_+19.5, −49.5_−26.5, −56.5_−22.5 and
  −71.5_−44.5.
- In `data/processed/phase3/cells_phase3.csv` all 7 have `role = development`: five tropical-rainforest cells, one
  Neotropic savanna cell and one Neotropic temperate-forest cell. These are the Phase-3 ERA5-fallback development
  cells.
- None appears in `data/processed/phase4/sealed_holdouts.json`.
- The contents are CHIRPS v3 monthly precipitation (1981-01 … 2013-10). This is not a Landsat outcome, a label or a
  score.

**4. Other post-freeze writes.**
- `find data/intermediate data/raw -newer <freeze time>` returns only the `data/intermediate` folder itself, apart from
  `phase4_rainsens/` and the Phase-5 cache `phase5/` (created 18:36, after the Phase-4 boundary). The folder itself
  appears because new subfolders were created in it.
- No file under `data/raw/` is newer than the freeze.

**5. Scope of the evidence.**
- Timestamps alone cannot prove non-access. A read leaves no modification time.
- Non-access to held-out outcomes rests on three things:
  - the absence of any held-out cache (`block_H*`, `rain_H*` and so on);
  - the select-only extraction log;
  - the guard design, which refuses held-out requests in the confirmation script and was never invoked past the
    select stage.
- The Phase-4 lock test (`tests/test_phase4_locks.py`) checks names and ledgers, not timestamps.
- **No breach is claimed and none is evidenced.** The correct statement is:

> "No file under `data/raw/` and no held-out-cell file anywhere under `data/` was created after the freeze. After the
> freeze, a development-only CHIRPS cache for the 7 Phase-3 fallback development cells was created in
> `data/intermediate/phase4_rainsens/` (incomplete)."

## Amendment A2 (2026-12-19, Phase 5): Mysuru / Chamarajanagar in the Phase-4 lock inventory

- **The lock.** Mysuru (Mysore) and Chamarajanagar were locked in **Phase 2C** (D-027; `configs/phase2c_split_manifest.json`
  region `locked_southern_dry`). They are listed in `data/processed/phase3/lock_lists.json` → `karnataka_locked_regions`.
- **Phase-4 freeze hash.** That file is in the Phase-4 freeze hashes (`configs/phase4_freeze_hashes.json`, normalised
  SHA-256 8b6ef194…). It still matches on 2026-12-19, and git shows it unchanged since `f31b140`. A raw byte hash
  differs only because of CRLF line endings in the working copy.
- **Inconsistencies in the Phase-4 narrative:**
  - The Phase-4 protocol's "What stays locked" list names Northern Dry, Raichur, Davanagere, the Western Ghats, the X11
    buffer, quarantined site-periods and the temporal lock. It **omits** Mysuru/Chamarajanagar.
  - §4 of this audit gives the reason as "locked in the manuscript sample". The correct reason is the Phase-2C lock
    (D-027).
- **Effect.** None on access. The lock was in force through the hashed lock list, and Phase 4 made no Karnataka
  request at all. Phase 5 reads nothing in Mysuru/Chamarajanagar: no read box intersects a locked district
  (`data/processed/phase5/footprints.csv`).
