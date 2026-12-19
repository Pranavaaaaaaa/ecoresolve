# Phase 6 access audit (2026-12-19)

**Network.** None.
- Phase 6 made no network request: no STAC, no HTTP, no Earth Engine, and no account was used.
- The Phase-6 code (`scripts/phase6_*.py`, `src/ecoresolve/state/`, `src/ecoresolve/planning/regret_bounds.py`,
  `replan.py`) contains no network client.
- The Phase-4 rainfall download was not resumed, and its cache (`data/intermediate/phase4_rainsens/`) was not read.

**Inputs read** (all hashed at the freeze in `data/processed/phase6/input_fingerprints.json`, 87 files):
- **Phase-5 tables:** `data/processed/phase5/*.csv|json|jsonl`, verified against the Phase-5 manifests, or against git
  HEAD for files without a manifest entry.
- **Phase-5 ZIP:** `reports/phase5/phase5_diagnostics.zip`, read for the integrity check only.
- **Strategist material:** `ECORESOLVE_Phase_6.md` and `ECORESOLVE_Phase_5_regret_audit.csv`. The audit CSV was used as
  a cross-check after the independent computation.
- **Cached Landsat grids:** `data/intermediate/benchmark/block_{id}.npz` and `scenes_{id}.csv` for the **31 development
  blocks only** (B00–B11, X00–X18).
  - Bands used: Jensen-harmonised NDVI and NDMI, plus the GLCLUC epoch-2015 grid.
  - The calibration-offset file was hashed but **not used** (it was fitted later than the monitoring window).

**Holdouts and locks.**
- **Excluded by design and by code:** the 12 international held-out cells; Northern Dry, Raichur, Davanagere, the Western
  Ghats and Mysuru/Chamarajanagar.
- **The store's scope** admits only the 31 development ids plus `SET`. A test record with a locked-style id and one with
  an international-style id were both quarantined.
- **X11** is a development block; its monitoring rows use its own development footprint only. The 10 km Raichur buffer
  exclusion concerns locked-region pixels, and no such pixel was read.

**Temporal lock.**
- The cached scene lists run to 2023-10. That is a pre-existing cache, and its earlier exposure is documented in Phase 2C.
- Phase 6 removes every scene dated on or after **2023-01-01** before any computation, and then again inside
  `block_month_series`.
- The latest `obs_end` in any evidence record is 2022-12-31.
- A test confirms that changing values after the cut-off leaves earlier months unchanged. A record dated 2023-03 was
  quarantined.

**Synthetic material.**
- Synthetic records exist only in `tests/` fixtures and `data/intermediate/phase6/sandbox.db`, which is git-ignored and
  never exported.
- The real store holds 0 synthetic rows. The real store refuses field records.

**Personal data.** None was collected or stored. No coordinates finer than the 1.92 km block footprints are exported.

**Files written:**
- `data/processed/phase6/`;
- `data/intermediate/phase6/` (SQLite stores, git-ignored);
- `reports/phase6*`, `research/phase6_*`;
- `configs/phase6_*`;
- `manuscripts/landsat_recovery_limits_draft2_2.md`, `manuscripts/draft2_changelog.md` (appended);
- dated amendment notes appended to `reports/phase5_results.md` and `reports/phase5_verdict.md`;
- progress records.

No Phase-5 data file was modified.
