# Phase 5 lock and access audit (2026-12-19)

**History at start.** HEAD was `2c6e33e` (Phase-4 boundary), preceded by `00d6c67` → `17fbc63` → `d5da4b4` → `9fe4866`
→ `87d4a7a` and the Phase-3 chain. Phase-5 commits: see `RESEARCH_HANDOVER.md` §10.

## What Phase 5 read

| Input | Where | How | Evidence |
|---|---|---|---|
| ESA WorldCover 2020 v100, 2021 v200 | 31 development footprints + 0.0025° | 124 anonymous COG window reads, 1 STAC client, sequential, ≤ 2 attempts, 109 s of a 20-min budget, 0 failures | `data/processed/phase5/acquisition_log.jsonl` (127 entries, all "ok"; 32 block labels = 31 blocks + the STAC opener) |
| GLCLUC 2020 v2 native window | B00, X00 only | registration check | same log (2 entries) |
| Cached GLCLUC 2020 block grids | 31 development blocks | local | `data/intermediate/benchmark/block_*.npz`; fingerprints in `input_fingerprints.json` |
| Phase-2B outcome table (M0 flags) | 5 selected development blocks, development episodes, follow-up ≤ 2021-05 | local, after the shortlist hash | `monitoring_context_k5.csv`; script asserts follow-up ≤ 2022-12 |

**Not read:**
- Landsat, climate or rainfall data;
- any international cell;
- any locked Karnataka district.

**Guard.** Every acquisition request first passed `guard()`, which allows only the 3 named products and a bounding box
inside one development footprint. Tests show that other products and outside boxes are refused
(`tests/test_phase5_planning.py::test_acquisition_script_guard_rejects_outside_reads`, `test_forbidden_reads`).

**File-system check.** Since the Phase-5 start (18:26 +05:30), no file under `data/` outside
`data/processed/phase5/` and `data/intermediate/phase5/` has been created or modified (`find -newer`). This shows only
the absence of writes, not of reads (see Amendment A1 to `reports/phase4_access_audit.md`).

## Locks after Phase 5 (all unchanged)

- **Karnataka.**
  - Northern Dry (Bijapur, Bagalkot, Gadag), Raichur, Davanagere, the Western Ghats, and Mysuru/Chamarajanagar
    (Phase 2C, D-027) stay locked.
  - No Phase-5 read box intersects them (`footprints.csv`). The closest is X11, 4.53 km from Raichur, read box
    included.
  - X11 stays a development block. Raichur pixels within 10 km of X11 remain excluded from final testing (D-031).
- **International.** The 12 held-out cells stay locked, including their screening-only status. The 10 Phase-4 sealed
  cells stay sealed (`data/processed/phase4/sealed_holdouts.json`).
- **Temporal.** No outcome after 2022-12.
- **Quarantined site-periods and taluk links.** Quarantined site-periods are unchanged. The six taluk links stay
  provisional; the 5-block exclusion sensitivity is kept and was rerun for Phase 5.
- **Phase-4 rainfall cache.** `data/intermediate/phase4_rainsens/` is untouched and stays incomplete; the experiment
  was not resumed.
- **Hashed lock list.** `data/processed/phase3/lock_lists.json` matches its Phase-4 freeze hash (normalised SHA-256
  8b6ef194…). A raw byte hash differs only by CRLF line endings.

## Phase-5 order of operations (commit evidence)

1. `0ab5db3`, freeze: protocol, config, code, tests, preflight and fingerprints. No proximity score existed.
2. `d7e6aad`, design: scores and selections, then `frozen_shortlists.json` (SHA-256 86ad8e90…), committed **before**
   any WorldCover 2021 score.
3. Later commit (this boundary): stress scores (the hash is verified first), monitoring context, field material and
   records.

**Deviation.** The design run crashed after writing all outputs, while writing its provenance manifest. Only the
manifest call was fixed and rerun; selection was not recomputed (D-044).
