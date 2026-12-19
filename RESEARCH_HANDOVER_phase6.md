# RESEARCH HANDOVER: Phase 6 (2026-12-19)

**Phase.** Phase 6, the landscape-state engine, temporal replay, one bounded replanning demonstration, and the correction
of the Phase-5 regret interpretation.
- **Starting HEAD:** `ec1e3b8`. **Freeze commit:** `b9c1b01`.
- **Status:** complete and stopped at the Phase-6 boundary. Phase 7 was not started.
- **Previous handovers** are kept: `RESEARCH_HANDOVER_phase5.md`, `_phase4.md`, `_phase3.md`, `_phase2c.md`,
  `_phase2b.md`, `_phase2.md`.
- **Boundary kept.** Local commits only. No push, publication, spending, accounts, contacts, field instructions,
  real visits or network acquisition.

## 1. Verdict

See `reports/phase6_verdict.md` (one page).
1. **The Phase-5 regret correction is confirmed independently.** I recomputed everything from the original tables with
   exact arithmetic, then compared with the strategist's audit CSV: 48 of 48 rows agree.
   - The Phase-5 WorldCover-2021 "bounds" were all-low / all-high **scenarios**. They are relabelled, and exact
     conservative box bounds are added. k = 5 minimax: 9.68–11.85 % (60 m) and 9.71–12.49 % (120 m).
   - Every Phase-5 ordering claim survives a direct pairwise check in the main universe.
   - The 2021 top five {B03, X06, X07, X13, X17} is identified for every completion at both radii, for WorldCover 2021
     v200 only.
   - The status stays INCOMPLETE; no cause of the change is identified.
2. **The planning decision is reproducible from evidence alone.** Stage A (2020 maps only) re-derives B03 X05 X06 X07
   X17 (65/1463), with no 2021 information visible.
3. **With WorldCover 2021 revealed, the conservative criterion keeps the list unchanged.** Largest of six losses 12.49 %,
   against 15.58 % for following the latest map (X05 → X13), which would cost that much against the original maps.
   This is a planning preference, not a probability or cost.
4. **A working local state engine exists.** SQLite, append-only, explicit replay stages, CLI, JSON/GeoJSON export and
   schema. It passes idempotency, quarantine, order-invariance, earlier-view-protection, late-arrival and correction
   checks. It is a historical replay tool and data contract for Phase 7, not an operational digital twin.
5. **The monitoring stream is reconstructible for 73.7 % of block-months** (87.8 % where a tall-tree cohort exists).
   - Monsoon months are the weakest.
   - Five blocks, including the 2021 entrant X13, have no tall-tree cohort.
   - Monitoring is context only.

## 2. Work completed (by brief part)

| Part | Deliverable | Location |
|---|---|---|
| A1 | ZIP integrity (42/42), frozen hash, independent enumeration (80,730 / 2,220,075 sets) | `data/processed/phase6/partA_enumeration.json`, `partA_summary.json` |
| A2–A5 | Scenario relabelling; exact box bounds with proof sketch and brute-force tests; both universes, 4 rules, k = 3/5/8, both radii; random-set box quantiles; pairwise checks; top-k identification | `reports/phase6_errata.md` E2–E4; `partA_interval_regret.csv`, `partA_dominance.csv`, `partA_topk_identification.csv`, `partA_random_sets_wc2021.json`; `src/ecoresolve/planning/regret_bounds.py` |
| A6 | Lineage (per-block items; GLCLUC registration reads), planning record v2, card-link fix, taluk-restriction note | E5–E7; `partA_lineage.csv`, `planning_record_v2.json` |
| A (dated) | Amendment notes appended to `reports/phase5_results.md` and `reports/phase5_verdict.md` (original text kept) | — |
| B freeze | Protocol, config, evidence schema, input fingerprints (87 files) | `research/phase6_protocol.md`, `configs/phase6_config.json`, `configs/phase6_evidence_schema.json`, `data/processed/phase6/input_fingerprints.json` |
| B engine | Store, views, monitoring summariser, CLI | `src/ecoresolve/state/` |
| B streams | Map, monitoring (real), decisions + corrections, retrospective labels, late arrival | `data/processed/phase6/evidence/*.jsonl`, `monitoring_series_2020_2022.csv` |
| B demos | Snapshots before/after maps, late arrival, correction, quarantine, idempotency, order invariance, earlier-view protection, exports | `data/processed/phase6/replay_results.json`, `replay_timeline_B03.csv`, `export/` |
| C | Stage-A reproduction; 111 alternatives; latest-map comparison; SYNTHETIC sandbox | `partC_111_alternatives.csv`, `reports/phase6_results.md` §4, `reports/phase6/fig_111_alternatives.png` |
| D | Validation design v2 (paper only) with verified counts, two designs, optional disagreement note | `research/phase6_validation_design_v2.md` |
| E | Manuscript draft 2.2 (Appendix C only); changelog | `manuscripts/landsat_recovery_limits_draft2_2.md`, `manuscripts/draft2_changelog.md` |
| Return list | Verdict, errata, results, access audit, commands, test report, figures, ZIP | `reports/phase6_*.md`, `reports/phase6/` |

## 3. Which streams used real, retrospective, missing or synthetic records

| Stream | Status |
|---|---|
| Map evidence (31 blocks; GLCLUC 2020, WorldCover 2020, WorldCover 2021 intervals) | **Real** Phase-5 records, hash-verified. The 2021 unknowns are kept as intervals. |
| Monitoring (31 blocks × 36 months) | **Real** cached Landsat, computed under frozen rules. 294 block-months are **missing** (no cohort or < 10 valid pixels), never imputed. |
| Retrospective labels (37 archived rows) | **Retrospective** (computed in 2026). 27 rows are suppressed, with their reasons. |
| Decisions | **Real** past decisions plus dated Phase-6 corrections. |
| Field verification | **Missing** (unknown) for every block. |
| Unavailability constraint, retraction, field observation | **SYNTHETIC**, in the sandbox store only. 0 synthetic rows in the real store; none exported. |

## 4. Holdouts and data access

See `reports/phase6_access_audit.md`.
- **No network.** The Phase-4 download was not resumed, and its cache was not read.
- **Blocks.** Only the 31 development blocks. The international holdouts, the locked Karnataka districts,
  Mysuru/Chamarajanagar and the Raichur buffer were not touched.
- **Dates.** Scenes dated on or after 2023-01-01 are dropped before any computation. The latest evidence `obs_end` is
  2022-12-31.
- **Unchanged.** Every frozen Phase-5 file and hash.

## 5. Tests

**245 passed, 1 skipped.**
- The skip is the Phase-4 cache test, as before.
- 42 of these tests are new in Phase 6: brute-force regret extremes, engine behaviour, monitoring cut-off, replanning,
  the CLI, and a replay of the committed real evidence.
- See `reports/phase6_test_report.md`.

## 6. ZIP

`reports/phase6/phase6_diagnostics.zip`, with a checksum record in `reports/phase6/phase6_diagnostics_manifest.json`.
- **Contents:** reports, research documents, configs, figures, Part-A tables, replay results, evidence JSONL, exports,
  code and tests, manuscript draft 2.2 with its changelog, the brief and the audit CSV, and the Phase-5 site cards
  (under `cards/`, so their map links resolve).
- **Checks after extraction:** every SHA-256, and every relative link in the cards.
- **Excluded:** raw imagery, SQLite stores, credentials, restricted inputs and personal data.

## 7. Limitations (honest list)

- **The replay is a reconstruction, not history.**
  - The release dates of GLCLUC 2020, WorldCover 2020 and WorldCover 2021 were not verified, so the map stages are
    explicit replay stages.
  - The Landsat release lag is unknown, so availability at month end is a convention (`availability_known = 0`
    everywhere).
- **The box bounds are conservative.** Real label completions share tie cells across pixels within a radius, so the
  true range can be narrower. These are not confidence intervals.
- **The six-loss rule is one conservative preference.** It weights the four design scenarios and two 2021 radii
  equally, through a maximum. Another defensible rule (e.g. 2021 only) would choose X13. The comparison is shown in full,
  and no rule was tuned.
- **The positive monitoring anomalies (median z ≈ +0.8 to +1.3) are not interpreted.** Candidate explanations include
  wetter years, the sensor mix (Landsat 9 from late 2021, Landsat 7 on a drifting orbit) and the lack of a trend term.
  - The series is unsmoothed and QA-masked only; single-month dips such as X07 in 2022-08 are not screened.
  - The GLCLUC-2015 tall-tree cohort is tiny for X05 (17 px) and absent for X13.
- **Not a digital twin.** No process model, no forecast, no present-day condition and no farm-management evidence.
- **Validation design v2 has very little power.** Both designs are descriptive, with about 1 degree of freedom per
  stratum. A field visit after 2027 measures present-day survey usefulness, not historical map accuracy.
- **Appendix C restates the brief's description** of the OpenAI assistant. Model versions, the origin of the Phase 0–3
  briefs and the authors' own checks remain for the PI.

## 8. Decisions needed (strategist / PI)

1. **Accept the Phase-6 errata** as the record of the Phase-5 2021 interpretation (scenarios relabelled; box bounds
   added; ordering claims re-checked; top five identified for v200 only).
2. **Replanning criterion.** Accept the six-loss conservative criterion as the default demonstration rule, or name the
   alternative (e.g. 2021-only, or weighted). The engine accepts either without changing any stored evidence.
3. **Phase 7.** Whether to authorise it, and its scope: a data contract consumer such as a read-only viewer, or more
   streams. Not started.
4. **Field validation.** Whether either paper design should go to ethics, permission and cost review (design A
   restricted; design B probability-based). Nothing will be prepared until the PI decides.
5. **Appendix C.** Confirm the facts: OpenAI product and model versions; whether the Phase 0–3 briefs came from the same
   assistant; which parts of the briefs were written by people; the authors' own checks. Authors, order, funding, the
   US $1,800 publication charge and submission remain open.
6. **Map release dates.** Whether to record verified release dates for GLCLUC 2020, WorldCover 2020 and WorldCover 2021,
   so the map stages can carry `availability_known = 1`. This needs only documentation lookups, not data.

## 9. Files and commits

- **Commits (local only):**
  - `b9c1b01`: Phase-6 freeze (protocol, config, schema, fingerprints, libraries, SYNTHETIC tests).
  - `2fa7a82`: Phase-6 boundary (all results, reports, ZIP, handover, records).
- **Reproduce:** `reports/phase6_commands.md`.
- **Progress records:** `PROJECT_STATUS.md`, `TASKS.md`, `BLOCKERS.md`, `DECISIONS.md` (D-046–D-048), `CHANGELOG.md`,
  `research/research_readiness.md` (gate G6).


---
**Dated addendum, 2026-12-19 (Phase 7).** Wording corrections to this document are recorded in `reports/phase7_errata_addendum.md` (P7-E1 shuffle count 8,202, not 8,209; P7-E2 four zero-cohort blocks plus X12 with an insufficient cohort, not five without a cohort; P7-E3 meaning of `months_since_last_reportable`; P7-E4 post-hoc separation statement; P7-E5 dates). The text above is kept unchanged.
