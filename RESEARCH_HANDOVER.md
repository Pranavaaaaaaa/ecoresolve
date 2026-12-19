# RESEARCH HANDOVER: Phase 4 (2026-12-19)

**Status.** Phase 4 is complete and stopped at the phase boundary. No Phase-5 work was started. Previous handovers are
kept as `RESEARCH_HANDOVER_phase3.md`, `_phase2c.md`, `_phase2b.md` and `_phase2.md`.

**One-page verdict:** `reports/phase4_verdict.md`.

## 1. Verdict
**INCONCLUSIVE (pre-specified coverage failure). No held-out confirmation run took place.**

- **The finding.** The frozen block draw read only the GLCLUC 2000 screening frame of the 12 held-out cells. Both
  Mediterranean cells have **0** eligible tall-tree blocks (≥ 25% trees ≥ 5 m per block):

  | cell | max block share |
  |---|---|
  | 115.5° E, 27.5° S | 0.016 |
  | 135.5° E, 33.5° S | 0.219 |

- **The consequence.** The frozen check 5 (≥ 1 scored cell in each of 6 biomes) cannot pass. Under the frozen rule a
  coverage failure takes precedence over performance, so the verdict is INCONCLUSIVE whatever the scores. This was
  committed in `d5da4b4`, before any held-out Landsat request.
- **The strategist's decision (Option 1).**
  - The other 10 cells (40 drawn blocks) stay **sealed**.
  - Nothing was substituted and no criterion was relaxed.
  - Per the frozen non-pass rule, forecasting is closed for this model version and the recommendation is monitoring:
    observed joint spectral stress flags, with coverage and uncertainty reported.
- **The cause.** Planning used ESA CCI 300 m tree-cover classes; the frame uses GLCLUC 30 m trees ≥ 5 m
  (`research/phase4_eligibility_discrepancy.md`). The two rules agree for 33 of the 36 cells; all 3 disagreements are
  Mediterranean.

**What is unchanged.** The Phase-3 development result stands exactly as reported, reproduced from row-level files:
- M4 − M3 = −0.005157 on midpoint labels;
- worst-case range [−0.015649, +0.005525];
- "ADVANCE (positive)" by its own frozen rule, which is development-only evidence.

Phase 4 adds no evidence for or against M4 outside the development cells.

## 2. Work completed (by Phase-4 section)
1. **§1 development audits** (`87d4a7a`).
   - The Phase-3 scores, differences and worst case are reproduced to full precision.
   - Dated errata, reporting only (`reports/phase4_errata_phase3.md`):
     - calendar counts;
     - unresolved-share definitions;
     - observation share 82.97% (not 84%), causal reading withdrawn;
     - OLI-only inconclusive;
     - rainfall by stratum;
     - period vs issue months;
     - eras.
   - Completeness decomposition: 739 nearly fully observed rows (56.94% of weight) carry −0.004737 of −0.005157.
   - 6 label-semantics unit tests.
2. **§2 freeze** (`9fe4866`).
   - Protocol: `research/phase4_protocol.md`.
   - Manifest: `configs/phase4_manifest.json`, with the allowlist of 12 cells, sources, dates ≤ 2022-12-31 and 25
     forbidden boxes.
   - Guard: `src/ecoresolve/evaluation/holdout_guard.py`.
   - Decision rule in code: `src/ecoresolve/evaluation/confirmation.py`.
   - Run script with a prediction hash ledger: `scripts/phase4_confirm.py`.
   - Freeze hashes: `configs/phase4_freeze_hashes.json`.
   - Development-only dry run.
3. **§2 held-out block draw, frame only** (`d5da4b4`). 40 blocks in 10 cells; the 2 Mediterranean cells have none. The
   pre-label disposition is in `reports/phase4/coverage_disposition_prelabel.json`.
4. **Option 1 records.**
   - `data/processed/phase4/sealed_holdouts.json`.
   - The access audit `reports/phase4_access_audit.md`.
   - The lock test `tests/test_phase4_locks.py::test_heldout_cells_remain_sealed_after_option_1`.
   - The eligibility note and table: `research/phase4_eligibility_discrepancy.md`,
     `reports/phase4/eligibility_cci_vs_glcluc.csv`.
5. **§4 rainfall sensitivity, development only.**
   - The single bounded CHIRPS check succeeded on its first attempt
     (`reports/phase4/chirps_availability_check.json`).
   - It was designed to replace ERA5 with native CHIRPS v3 for the 7 development cells, in the block SPI features and
     the cluster episodes.
   - Diagnosis and state: `reports/phase4_rain_sensitivity.md`. The single bounded CHIRPS check succeeded, but the development sensitivity is **incomplete**. The download was stopped at 2,770 / 3,528 windows (through 2013-10) because completion was not expected within 30 minutes. No result exists; the cache is preserved and resumable.
6. **§4 manuscript draft 2.**
   - Files: `manuscripts/landsat_recovery_limits_draft2.md`; draft 1 preserved; change log
     `manuscripts/draft2_changelog.md`.
   - Corrections:
     - A₂ is the **signed** π⁺ − π⁻; the abstract and §3.7 had called it one-sided;
     - the headline values are drought-minus-placebo contrasts;
     - impact occurrence is **not** pair-matched (8-month exposure, 4–8 valid composites, 20 / 18 per-window rates);
     - L = 1 + the last non-recovered month, with the zero-width adjacent example;
     - 18,440 (pre-filter, drought + placebo) vs 15,015 pixel-windows in 67 units;
     - 3 sampling groups vs 5 official zones;
     - taluk links (6 names, 5 blocks), with sensitivities for all methods (M2 +0.0177 → −0.0821 as events fall
       13 → 10), labelled post hoc;
     - archive wording ("not untouched");
     - "previously reported";
     - provenance commits;
     - prospective vs post-hoc analyses separated.
   - JSTARS: a one-paragraph abstract (233 words) and the provisional framing.
   - Appendix B (human contribution checklist) and Appendix C (draft AI-use statement) are for the PI. Authors, order,
     affiliations, funding and submission approval are unassigned.
7. **§4 legal full texts** (`research/phase4_literature_access.md`).
   - Dou 2024: **full text** (open access), Methods read, differences listed.
   - Kahveci & Malkoçoğlu 2026: authors and metadata corrected; SAVI + NDMI; abstract only, Springer requires sign-in.
   - Anwer 2026: the baseline test compared from the abstract; the cadence comparison is **unresolved** (HTTP 403).
   - De Vos 2025: HTTP 403.
   - Yan 2025: login wall.
   - Kladny 2024: repository HTTP 500.
   - No paywall was bypassed, no novelty was inferred from missing text, and the novelty matrix was updated.
8. **§5 packaging.**
   - This handover and the one-page verdict.
   - The diagnostics ZIP.
   - Updated PROJECT_STATUS, TASKS, BLOCKERS (B-15 updated, B-16 closed; B-17 and B-18 new), DECISIONS (D-038 to D-042),
     CHANGELOG and `research/research_readiness.md`.

## 3. Holdouts: consumed vs locked
| set | status after Phase 4 |
|---|---|
| 10 held-out international cells: boreal Nearctic ×2, savanna Australasia ×2 (including Arnhem Land), temperate Nearctic ×2, tropical-dry Neotropic ×2, rainforest Australasia ×2 | **SEALED.** Only the GLCLUC 2000 screening frame was read; block ids are recorded |
| 2 Mediterranean Australasia held-out cells | No eligible tall-tree block under the frozen frame; nothing beyond the frame was read |
| Karnataka Northern Dry, Raichur, Davanagere, Western Ghats, Mysuru / Chamarajanagar | Locked (unchanged) |
| X11 Raichur buffer exclusion; quarantined site-periods | Unchanged |
| Every outcome from 2023-06 onward | Locked; Phase 4 read nothing dated after 2022-12-31 |
| **Consumed in Phase 4** | **None** |

**Evidence.**
- The extraction log has one `select` entry.
- No `block_H*`, `scenes_H*`, `rain_H*`, `fire_H*`, feature or label file exists.
- No cache file was created after the freeze.
- No prediction ledger or confirmation summary exists.

See `reports/phase4_access_audit.md`.

## 4. Score, uncertainty and sensitivity tables
- **Held-out:** none, because the cells are sealed.
- **Development (Phase 3, reproduced):**
  - `reports/phase4/dev_audit.json`;
  - `reports/phase3/sensitivity_table.csv`, `period_scores_primary.csv`, `cluster_deletion.csv`, `cell_deletion.csv`,
    `calibration_M4.csv`, `cutoff_invariance.csv`.
- **Development rainfall sensitivity:** not computed (incomplete download). The related Phase-3 row "frozen rainfall
  source only" (M4 − M3 = −0.0065, 874 records) remains in `reports/phase3/sensitivity_table.csv`.

## 5. ZIP
**File:** `reports/phase4/phase4_diagnostics.zip`, with `phase4_diagnostics_manifest.json`.

**Contents:**
- development row-level predictions, with labels: the Phase-3 primary run;
- development score, uncertainty and sensitivity tables;
- the Phase-4 audits;
- the eligibility record (frame counts only);
- the freeze files;
- README and MANIFEST with SHA-256 checksums.

**Excluded:** raw imagery, caches, credentials and copyrighted full texts. There are no held-out predictions to
include.

## 6. Tests
**Result:** `python -m pytest`, **175 passed, 1 skipped** (2026-12-19; the skip is the Phase-4 held-out data test, which has no data by design).

**Covered:**
- allowlist guard;
- decision rule;
- forecast leakage;
- label semantics;
- scoring;
- the sealed-holdout lock test.

**Secret scan:** before each commit (see §9).

## 7. Deviations and limitations (honest list)
- **No held-out evidence.** This is the main limitation; it is caused by the eligibility mismatch, not by a run.
- **The mismatch is a design flaw found late.** It was not checked against the held-out frame before the freeze,
  because doing so would have meant reading the held-out frame before the freeze.
- **Rainfall sensitivity incomplete.**
  - The first downloader read one cell per file open and was slow. It was replaced by a month-major reader with the
    same window rule and the same cache, and its parts were reused.
  - A second parallel downloader was started and then stopped, because the server rate did not improve.
  - At about 3.6 months/min the run was stopped at 78.5%, per the strategist's 30-minute rule.
  - No sensitivity result exists. Even if it is finished later, it is development-only, on cells already used to
    design and judge M4.
- **Manuscript.** The JSTARS abstract was rewritten for the venue's no-abbreviation rule. The structured summary
  remains for internal review. IEEE's AI policy text was not read (the GRSS page states none).
- **Literature.** Five of the six target full texts are still inaccessible by legal public routes.

## 8. Decisions needed (strategist / PI)
1. **Accept the INCONCLUSIVE (coverage) verdict and the monitoring recommendation for this model version** (B-17).
   Any future geographic test needs a new, separately frozen protocol with a frame-consistent screen. It is not
   authorised and was not started.
2. **Rainfall sensitivity:** whether to finish it later from the preserved cache (about 35–50 min; development-only;
   optional).
3. **Manuscript:** authors, order, affiliations, funding, the AI-use statement, venue (JSTARS provisional; APC
   US $1,800) and submission approval (B-18).
4. **Full texts via institutional access:** Anwer, De Vos, Yan, Kahveci, Kladny (B-3).
5. **Taluk boundary evidence** for the six working links (B-13).

## 9. Files and commits
**Files:**
- **Verdict and audits:** `reports/phase4_verdict.md`, `reports/phase4_access_audit.md`,
  `reports/phase4_errata_phase3.md`, `reports/phase4_rain_sensitivity.md`, `reports/phase4/`.
- **Freeze:** `research/phase4_protocol.md`, `configs/phase4_manifest.json`, `configs/phase4_freeze_hashes.json`.
- **Eligibility:** `research/phase4_eligibility_discrepancy.md`, `data/processed/phase4/`.
- **Manuscript:** `manuscripts/landsat_recovery_limits_draft2.md`, `manuscripts/draft2_changelog.md`.
- **Literature:** `research/phase4_literature_access.md`, `research/novelty_matrix.csv`.

**Commands:**
- `python scripts/phase4_audit_dev.py`
- `python scripts/phase4_setup.py --manifest --hashes`
- `python scripts/phase4_confirm.py --stage select`
- `python scripts/phase4_rain_sensitivity.py --stage all`
- `python scripts/phase4_rain_report.py`
- `python scripts/phase4_package.py`
- `python -m pytest`

**Git (local only, never pushed):** `87d4a7a` (§1) → `9fe4866` (freeze) → `d5da4b4` (draw and coverage disposition) →
`17fbc63` (Option 1 records, draft 2, literature) → `00d6c67` (incomplete rainfall sensitivity, ZIP, handover, records) → the commit recording this id.
