# Phase 6 reproducible commands

Run from the repository root with the project virtual environment (`.venv/Scripts/python.exe` on Windows). Every
command is offline.

```bash
# 0. environment and tests
python -m pip install -e .[survival,stac,dev]
python -m pytest -q -o addopts=""                       # 245 passed, 1 skipped

# 1. Part A: independent verification and correction (reads Phase-5 tables only; about 3-4 min, k = 8 enumerates 2.2 M sets)
python scripts/phase6_audit.py

# 2. evidence streams (maps, decisions, corrections, retrospective labels; monitoring from the cached Landsat grids
#    data/intermediate/benchmark/block_*.npz, which must exist locally)
python scripts/phase6_build_evidence.py all

# 3. state store, replay demonstrations, Part C replanning, SYNTHETIC sandbox, exports
python scripts/phase6_replay.py

# 4. diagnostics ZIP (checksums and relative links verified after extraction)
python scripts/phase6_package.py
```

## Command-line interface (state engine)

```bash
python -m ecoresolve.state.cli init     --db state.db
python -m ecoresolve.state.cli import   --db state.db data/processed/phase6/evidence/{retrospective,monitoring,map,decisions,corrections,late}.jsonl
python -m ecoresolve.state.cli import   --db state.db data/processed/phase6/evidence/map.jsonl      # duplicates: idempotent
python -m ecoresolve.state.cli replay   --db state.db --stages A_design_maps,B_wc2021
python -m ecoresolve.state.cli inspect  --db state.db --block X13 --stage B_wc2021
python -m ecoresolve.state.cli inspect  --db state.db --block B03 --stage M2021-06 --upto-seq 8195    # as known before the late import
python -m ecoresolve.state.cli compare  --db state.db --a A_design_maps --b B_wc2021
python -m ecoresolve.state.cli simulate --db state.db --stage B_wc2021 --top 5
python -m ecoresolve.state.cli simulate --db sandbox.db --stage B_wc2021 --unavailable X05            # use a separate store
python -m ecoresolve.state.cli export   --db state.db --stage B_wc2021 --out export/
```

## Expected key results
- Stage-A snapshot hash `1bdc33a4930a…` and stage-B snapshot hash `08b86e6f4ca3…` (identical through the script and
  through the CLI).
- Stage A: B03 X05 X06 X07 X17, 65/1463.
- Stage B: rank 1 = no change, 259/2074 (12.4879 %); rank 2 = X05 → X13, 31/199 (15.5779 %).
- Part A: all 48 rows of the strategist's audit CSV agree (`partA_crosscheck_audit.csv`).

## Outputs not committed (regenerated)

The SQLite stores in `data/intermediate/phase6/` (`state.db`, `state_shuffled.db`, `state_withheld.db`,
`state_perturbed.db`, `sandbox.db`).
