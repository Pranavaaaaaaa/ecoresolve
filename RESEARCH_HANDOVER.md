# RESEARCH HANDOVER: Phase 5 (2026-12-19)

**Status.** Phase 5 is complete and stopped at the phase boundary. No Phase-6 work was started.
- **Previous handovers** are kept as `RESEARCH_HANDOVER_phase4.md`, `_phase3.md`, `_phase2c.md`, `_phase2b.md` and
  `_phase2.md`.
- **One-page verdict:** `reports/phase5_verdict.md`. Full results: `reports/phase5_results.md`.
- **Accepted from Phase 4.** The INCONCLUSIVE verdict, forecasting closed for this version, all 12 international
  holdouts locked (10 sealed), and every Karnataka lock, buffer and quarantine (X11 exactly as D-031).
- **Not resumed.** The CHIRPS rainfall sensitivity; its cache is untouched and stays incomplete.

## 1. Verdict

**A shortlist exists. It is a feasible planning prototype, not a field-validated system.**
- **k = 5 list.** The exact minimax-regret set of sampling blocks over {GLCLUC 2020, WorldCover 2020 v100} ×
  {60 m, 120 m} is **B03, X05, X06, X07, X17**.
  - Worst-case regret 0.044: within 4.4% of the best possible 5-block total in every design scenario.
  - Unique exact optimum; MILP agrees (gap 0).
- **Universe.** 27 of the 31 development blocks are eligible under rules frozen before scoring.
- **Order of operations.** The list was hashed and committed before the stress test (SHA-256 86ad8e90…, commit
  `d7e6aad`).
- **What the target is.** The quantity is *mapped crop-tree proximity*: hectares of mapped cropland within 60 m or
  120 m of a mapped tree in the same product. It is not agroforestry, suitability, damage, benefit or a planting
  recommendation.

**Robustness in numbers** (no pass threshold was invented).
- **Cost of robustness.**
  - k = 5: minimax is the GLCLUC-preferred list. Against the WorldCover-preferred list it gives up 3.2% (60 m) and 4.4%
    (120 m) of WorldCover opportunity. The WorldCover list would lose 9.3–10.9% under GLCLUC.
  - k = 3: the GLCLUC list would lose 35.8% under WorldCover; minimax gives up 1.0%.
  - k = 8: minimax regret is 0.051, against 0.117 (GLCLUC list) and 0.128 (WorldCover list).
  - Random lists (k = 5): median worst-case regret 0.803; 5th percentile 0.475.
- **Map disagreement.**
  - The maps agree moderately on *which* blocks: rank ρ 0.58 at 60 m and 0.42 at 120 m.
  - They largely disagree on *where*: pixel Jaccard 0.07 at 60 m and 0.15 at 120 m.
  - WorldCover implies 3-4× more proximity: 2.4× the cropland and 0.36× the tree cells.
- **Stress test: INCOMPLETE.** WorldCover 2021 v200 tie cells leave 0.34% and 1.10% of the design support undetermined.
  The pre-specified bounds were reported instead.
  - Minimax regret vs the 2021 optimum (k = 5): 0.104–0.118. The WorldCover-2020 list scores 0.194–0.211.
  - At k = 8 the ordering reverses: the WorldCover-2020 list scores 0.124–0.147 and minimax 0.164–0.194.
  - Neither radius nor bound changes the ordering.
  - The 2021 k = 5 optimum shares 4 of 5 blocks, swapping X05 for X13. X13 had zero GLCLUC and near-zero
    WorldCover-2020 opportunity, so the product version alone moves a block from near-bottom to near-top.
- **Taluk rerun** (5 ambiguous blocks dropped, 22 eligible). k = 3 and k = 5 are unchanged. At k = 8, 6 of 8 blocks
  are kept and the regret rises from 0.051 to 0.062.
- **Support rule effect.** The frozen ≥ 0.90 support rule excluded X00 and X01, the 1st- and 4th-largest
  WorldCover-2020 blocks. Neither was substituted.

## 2. Work completed (by brief section)

| § | Deliverable | Where |
|---|---|---|
| 1 | Question, scope and positioning (GROW/ASI page read; GROW PDF and South Asia DOI not readable; FAO definition read) | `research/phase5_positioning.md` |
| 2 | Preflight (metadata, licences, the GLCLUC 2016-2019 crop epoch, registration 4,096/4,096, 1 m modal aggregation, ties, locks, prior exposures); freeze | `data/processed/phase5/preflight.json`; `research/phase5_protocol.md`; `configs/phase5_config.json`; `0ab5db3` |
| 3 | Metric, support and per-block reporting | `data/processed/phase5/per_block_design.csv` |
| 4 | Exact minimax, baselines, random benchmark, hashed lists, WorldCover 2021 stress test (bounds), taluk rerun | `per_scenario_design.csv`, `selection_summary.json`, `random_benchmark.json`, `frozen_shortlists.json` + `.sha256`, `per_*_stress_wc2021.csv`, `stress_summary.json` |
| 5 | Monitoring context (M0 flags, denominators, suppression), maps and field cards, blank form, draft blinded validation design, versioned record | `monitoring_context_k5.csv`; `reports/phase5/maps/`, `field_cards.md`, `field_review_form_blank.md`; `research/phase5_validation_design.md`; `planning_record_v1.json` |
| 6 | Amendments: Phase-4 access audit A1 (rainfall cache after the freeze; development only; no breach evidenced) and A2 (Mysuru/Chamarajanagar inventory); manuscript draft 2.1 (§2 Anwer/De Vos/Yan/Kladny, §4.2 M0/M2/M3 counts, Appendix C replaced by an IEEE acknowledgements proposal) | `reports/phase4_access_audit.md` (appended); `manuscripts/landsat_recovery_limits_draft2_1.md`; `manuscripts/draft2_changelog.md` |
| 7 | Verdict, lock audit, ZIP, tests, records | `reports/phase5_verdict.md`, `reports/phase5_lock_audit.md`, `reports/phase5/phase5_diagnostics.zip` |

## 3. Holdouts and data access

- **Read in Phase 5:**
  - WorldCover 2020/2021 windows for the 31 development footprints (127 logged requests, 0 failures, 109 s of a
    20-minute budget);
  - two GLCLUC 2020 windows (B00, X00) for registration;
  - cached development grids;
  - Phase-2B development outcome flags (follow-up ≤ 2021-05) for the 5 shortlisted blocks, after hashing.
- **Not read:** Landsat, climate data, international cells, locked districts or anything after 2022-12.
- **Consumed:** nothing. Every lock is unchanged (`reports/phase5_lock_audit.md`).

## 4. Tests

- **Full suite:** `.venv/Scripts/python.exe -m pytest -q -o addopts=""` gives **203 passed, 1 skipped**: 175 from
  before Phase 5 plus 28 new in `tests/test_phase5_planning.py`.
- **What the new tests cover:**
  - class lookups (legend codes), units (0.09 ha; 282.24 ha interior), no double counting and distinct trees;
  - inclusive radius boundaries, the interior edge, and missing labels removing support (missing ≠ measured zero);
  - modal-aggregation registration, ties and nodata;
  - exact minimax = brute force = MILP on mock values, deterministic alphabetical ties;
  - unavailable, insufficient and trivial budgets;
  - forbidden reads (library guard and acquisition guard), shortlist-hash integrity and stress bounds;
  - monitoring suppression (never zero), and the run-script pipeline on mock values with config values.
- **ZIP check.** The selection was reproduced from the ZIP alone (`MANIFEST.json` key `reproduce`): (B03, X05, X06,
  X07, X17), max regret 65/1463.

## 5. ZIP

`reports/phase5/phase5_diagnostics.zip` (0.74 MB, 42 files + README + MANIFEST with SHA-256).
- **Contents:**
  - verdict, results, lock audit, field cards, form, figure and maps;
  - every per-block, per-scenario, stress and monitoring table; the record and acquisition log;
  - frozen lists and hash, fingerprints, manifests, config and protocol;
  - planning library, scripts and tests; validation design and positioning.
- **Not included:** imagery, grids, caches, credentials or full texts.

## 6. Deviations and limitations (honest list)

- **Preflight aggregation change (before any score).** 3 m → 1 m point sampling for WorldCover, made because ties left
  only 8/31 blocks at ≥ 90% support. Recorded in the protocol.
- **Design-run crash (D-044).** The design run crashed while writing its provenance manifest, after every output had
  been written. Only the manifest call was fixed and rerun; the selection was not recomputed, and the design stage
  refuses to rerun.
- **Stress test incomplete.** Tie cells leave part of the support undetermined, so only the pre-specified bounds are
  reported.
- **Unsampled pixels.** The support rule removes a 120 m disc around every tie cell. That excluded two high-WorldCover
  blocks. The planning prototype therefore covers 27 blocks, and its results depend on this frozen choice.
- **Maps cannot show management.** Proximity is not deliberate agroforestry (FAO). Tree definitions differ between the
  products. GLCLUC cropland is a 2016-2019 "any year" label. WorldCover 2021 shares lineage with 2020, and its
  algorithm changed.
- **Monitoring context is thin.** It covers a different cohort (tall trees), uses a thinned sample, and most rows are
  suppressed (< 10 pixels impacted in both indices). X05 has ≤ 5 cohort pixels.
- **Sample.** The 27 development blocks were drawn for a tree-stratified recovery study. They are not representative of
  farmland, and no prevalence is implied.
- **Literature.** GROW PDF, the South Asia study, Anwer, De Vos, the Yan USGS page and the Kladny publisher page all
  returned 403 or required a login. The strategist's notes are recorded as externally supplied.
- **Phase-4 audit.** Its "no file after the freeze" sentence was inaccurate as committed; corrected by Amendment A1.
  Non-access to held-out outcomes rests on cache and log absence and on the guard design, not on timestamps.

## 7. Decisions needed (strategist / PI)

1. **Planning prototype.** Accept it as a planning prototype, or close the experiment.
2. **Fieldwork.** Whether any field validation should be prepared (`research/phase5_validation_design.md`). It needs
   PI approval, ethics review, consent procedures and a budget. No contact or visit has been made.
3. **Support rule.** Whether a future version should treat WorldCover ties differently. That would need a new frozen
   protocol; no post-hoc relaxation is allowed.
4. **Manuscript draft 2.1:**
   - confirm the facts in the Appendix-C acknowledgements proposal, including whether and how ChatGPT/Codex
     contributed via the strategist's briefs;
   - authors, APC and submission (B-18);
   - institutional full texts (B-3).
5. **Taluk links.** The six taluk links stay provisional (B-13).

## 8. Files and commits

- **Commits (local only, not pushed):**
  - `0ab5db3`: freeze;
  - `d7e6aad`: design stage and frozen lists;
  - the boundary commit (stress, monitoring, field material, amendments, draft 2.1, ZIP, records) is recorded in
    CHANGELOG.md.
- **Run order:**
  1. `scripts/phase5_acquire.py`
  2. `scripts/phase5_preflight.py`
  3. `scripts/phase5_run.py design` (refuses to rerun)
  4. `scripts/phase5_run.py stress`
  5. `scripts/phase5_run.py monitor`
  6. `scripts/phase5_cards.py`
  7. `scripts/phase5_package.py`
