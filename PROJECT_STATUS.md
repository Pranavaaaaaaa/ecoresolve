# Project status: 2026-12-19 (end of Phase 8, final handover)

**Phase 8 is complete and stopped at the final handover.** No Phase 9 was started. Next step: PI/strategist review of
`RESEARCH_HANDOVER.md` and `reports/phase8_verdict.md`.

## Phase 8 in brief (final evaluation and local release)
- **Application: READY FOR LOCAL RESEARCH DEMONSTRATION.** Release `dist/ECORESOLVE-7.0.1.zip` (app 7.0.1, data 7.0.0
  unchanged; SHA-256 4a2a2684…d92f; full digest in the handover). Map projection repaired and proven (browser matrix vs pyproj
  0.00 px), one resolved view state for screen/map/CSV/brief, stage-loading generation guard, usability fixes.
- **Tests on the extracted ZIP.** Launch 11/11; Phase-8 regressions 95/95 (7.0.0: 35/95); Phase-7 suite 64/64; values
  46/46; demo 11/11; pytest 266 passed, 1 skipped. Protected inputs 47/47 unchanged.
- **Manuscript.** Draft 3 review copy with changelog and evidence table; ready for PI review, not for submission.
- **Locks.** All unchanged; no download, no rainfall work, no holdout, no selection rerun.
- **Commit.** Boundary `efa3834` (local only; not pushed).

---
# Previous status: end of Phase 7 (kept for reference)

**Phase 7 is complete and stopped at the phase boundary.** No Phase-8 work was started. Next step: strategist review
of `RESEARCH_HANDOVER.md` and `reports/phase7_verdict.md`.

## Phase 7 in brief (local decision-support application; historical replay; read-only)
- **App.** ECORESOLVE, "Survey planning in Karnataka". Python standard-library server on 127.0.0.1 plus plain browser
  code, with no runtime network. It opens on the decision: keep all five survey blocks, 12.49 % vs 15.58 % (X05 → X13),
  3.09 pp. Views: Decision, Compare plans (111 choices), Block evidence (true footprints, 30 m overlays, monitoring with
  gaps), Replay & sources (39 stages). CSV export and printable brief.
- **Launch.** `ECORESOLVE.cmd` (double-click); distribution `dist/ECORESOLVE-7.0.0.zip`.
- **Audit and errata.** All brief §1 checks pass; 48 protected inputs unchanged. Corrections: 8,209 → 8,202; four
  zero-cohort blocks plus X12 insufficient; months-since semantics. Post-hoc separation ≥ 2.6898 pp. Addendum:
  `reports/phase7_errata_addendum.md`.
- **Tests.** pytest 259 passed, 1 skipped; browser 64/64 (all requests loopback, no console errors); launch 7/7.
- **Locks.** All unchanged. No acquisition, no CHIRPS, no held-out data, nothing after 2022-12 in the app.
- **Commit.** Boundary `b672ea4` (local only; not pushed).

---
# Previous status: end of Phase 6 (kept for reference)

**Phase 6 is complete and stopped at the phase boundary.** No Phase-7 work was started. Next step: strategist review
of `RESEARCH_HANDOVER.md` and `reports/phase6_verdict.md`.

## Phase 6 in brief (landscape-state engine, temporal replay, bounded replanning; retrospective, exploratory)
- **Regret correction (Part A).** Independently confirmed: 48/48 rows of the strategist audit reproduced. The Phase-5
  WorldCover-2021 "bounds" were all-low / all-high scenarios; exact conservative box bounds were added (k = 5 minimax
  9.68–11.85 % at 60 m, 9.71–12.49 % at 120 m). The ordering claims hold in the main universe. The 2021 top five is
  identified for v200 only. Lineage was corrected (planning record v2) and the card links fixed. Dated errata:
  `reports/phase6_errata.md`.
- **State engine (Part B).** Local SQLite, append-only, 39 replay stages, CLI and JSON/GeoJSON export with schema. All
  engine checks pass: idempotency, quarantine, arrival-order invariance, earlier-view protection, late arrival and
  non-destructive correction. Monitoring: 822/1,116 block-months reportable from real cached Landsat.
- **Replanning (Part C).** Stage A reproduces B03 X05 X06 X07 X17 (65/1463) with no 2021 data visible. Stage B: the best
  of 111 candidates is **no change** (12.49 % largest loss); following the latest map (X05 → X13) costs 15.58 % against
  the original maps. Sandbox: SYNTHETIC only.
- **Paper-only designs.** Validation design v2 (Part D) and manuscript draft 2.2 with Appendix C (Part E).
- **Locks.** All unchanged; no network; nothing after 2022-12.
- **Tests.** 245 passed, 1 skipped.
- **Commits.** Freeze `b9c1b01`; boundary `2fa7a82` (local only; not pushed).

---
# Previous status: end of Phase 5 (kept for reference)

**Phase 5 is complete and stopped at the phase boundary.** No Phase-6 work was started. The next step is the
strategist's review of `RESEARCH_HANDOVER.md` and `reports/phase5_verdict.md`.

## Phase 5 in brief (survey prioritisation under land-cover map disagreement; exploratory planning)
- **Shortlist.** On 27 of the 31 development blocks eligible under the frozen rules, the exact minimax-regret k = 5
  list is **B03, X05, X06, X07, X17**.
  - Worst-case regret 0.044 across GLCLUC 2020 / WorldCover 2020 × 60 / 120 m.
  - Hashed before the stress test (`d7e6aad`).
  - The target is mapped crop-tree proximity, not agroforestry.
- **Map disagreement.** The maps agree moderately on which blocks (ρ 0.58 / 0.42), but little on where within blocks
  (Jaccard 0.07 / 0.15). WorldCover implies 3-4× more proximity.
- **WorldCover 2021 stress test.** INCOMPLETE (ties), so bounds only. At k = 5 minimax is best or tied (regret
  0.10-0.12); at k = 8 the order reverses. The 2021 optimum swaps X05 for X13, a product-version effect.
- **Records.**
  - Phase-4 access audit amended (A1 rainfall cache after the freeze, development only; A2 Mysuru/Chamarajanagar).
  - Manuscript draft 2.1: literature notes, §4.2 method-specific counts, and Appendix C as an IEEE acknowledgements
    proposal.
- **Locks.** All unchanged. No Landsat or climate data read; the CHIRPS sensitivity was not resumed.
- **Tests.** 203 passed, 1 skipped.

---
# Previous status: end of Phase 4 (kept for reference)

Phase 4 completed and stopped at its boundary (handover: `RESEARCH_HANDOVER_phase4.md`).

## Phase 4 in brief
**Confirmation verdict: INCONCLUSIVE (pre-specified coverage failure).**
- The frozen block draw found no eligible GLCLUC tall-tree block in either Mediterranean held-out cell. The six-biome
  coverage check therefore cannot pass.
- This was recorded before any held-out Landsat request (`d5da4b4`).
- Strategist Option 1: the other 10 held-out cells stay **sealed**. Nothing was substituted or relaxed.
- Forecasting is closed for this version, and monitoring is recommended.

**Cause.** The planning screen (ESA CCI 300 m tree classes) and the frozen frame (GLCLUC 30 m, trees ≥ 5 m) disagree
for Mediterranean cells (`research/phase4_eligibility_discrepancy.md`).

**Development audit.** The Phase-3 scores are reproduced exactly. The reporting errata do not change the Phase-3
decision (`reports/phase4_errata_phase3.md`).

**Rainfall sensitivity.** CHIRPS replaced the ERA5 fallback for 7 development cells; this is development only
(`reports/phase4_rain_sensitivity.md`). The single bounded CHIRPS check succeeded, but the development sensitivity is **incomplete**. The download was stopped at 2,770 / 3,528 windows (through 2013-10) because completion was not expected within 30 minutes. No result exists; the cache is preserved and resumable.

**Manuscript draft 2.** `manuscripts/landsat_recovery_limits_draft2.md`, with its change log. Corrections: the signed A₂,
the unmatched impact comparison, the interval convention, the counts and the wording. Provisional venue JSTARS; authors
unassigned.

**Literature.** `research/phase4_literature_access.md`. Dou 2024 was read in full; the other five works remain blocked
or abstract-only.

**Locks.**
- Consumed: none.
- Read for the 12 held-out cells: only the GLCLUC 2000 screening frame.
- Still locked: the Karnataka regions, outcomes from 2023-06 onward, and the quarantines.

---
# Previous status: end of Phase 3 (kept for reference)

**Phase 3 is complete and stopped at the phase boundary** (a single run plus a paper draft). The next step is the
strategist's review of `RESEARCH_HANDOVER.md` and `reports/phase3_decision_summary.md`.

## Phase 3 in brief
**Methods paper.** `manuscripts/landsat_recovery_limits.md` (draft 1)
- Figures and tables come from saved Phase-2C results; the provenance appendix links each number to its source file
  and commit.
- Wording corrections are recorded as D-035.

**International development hindcast** of *new joint NDVI+NDMI spectral stress* (`reports/phase3_hindcast_results.md`)
- **Sample.** 22 development cells in 6 biomes, 88 tall-tree blocks, 1,304 test records, 2014–2022.
- **Frozen decision: POSITIVE by the pre-declared rule.** M4 MAE 0.146 vs 0.151 for the strongest baseline (M3);
  gain −0.005, bootstrap 95% −0.008 to −0.002.
- **The gain is small:**
  - the worst-case label range includes 0;
  - the OLI-only check is uninformative (90% of each label unresolved);
  - 84% of the skill over an intercept comes from observation-opportunity features;
  - boreal shows no gain.
- **Robust to deletion:** no single synchronised cluster or cell reverses it.

**Locks.** All 12 held-out cells, Arnhem Land, the Karnataka locks and outcomes from 2023-06 onward are untouched.

**Data notes.**
- The CHIRPS server became unreachable during extraction. The 7 cells without CHIRPS used a fallback that was
  pre-declared before any label (ERA5), and a sensitivity analysis is reported.
- Two Mediterranean cells had no tall-tree frame; this is recorded, with no substitution.

---
# Previous status: end of Phase 2C (kept for reference)

**Phase 2C is complete and stopped at the phase boundary.** It covered the strategist's review: close the
moisture-later hypothesis, reconcile, then run bounded experiments. The next step is the strategist's review of
`RESEARCH_HANDOVER.md`. Phase-2B status and handover are preserved in `RESEARCH_HANDOVER_phase2b.md` and git.

## Where we are
**Hypothesis.** Moisture-later is **closed as unsupported** in the development sample. Paired lag is not forecast.

**Locks** (frozen manifest `configs/phase2c_split_manifest.json`):
- locked regions: Northern Dry, Raichur, Davanagere, the Western Ghats, plus Mysore and Chamarajanagar;
- every vegetation outcome from 2023-06 onward is sealed in all regions;
- lock audit: 0 blocks inside a locked footprint; X11 sits in the Raichur buffer (4.9 km) and has a final-test
  exclusion.

**Reconciliation.**
- M0 is reproduced row for row.
- The denominator discrepancy was a labelling error: censoring was counted over P0 and all windows. Estimates are
  unchanged.
- **Drought minus matched-placebo A₂ is ≈ 0 for every method**, so the M3 greenness-later asymmetry is not
  drought-specific.
- The detectable drought signal is impact occurrence: 21.7% vs 5.8% event-balanced at equal exposure.

**Hindcast.** Six-month joint spectral recovery among tall-tree risk pixels:
- feasible (36 block-events, 11 events, 5 clusters, 7% unresolved);
- skill over a historical rate is **inconclusive**.

**Trajectory model (TM).** One frozen pass. All 6 acceptance rules pass, but real block-mean deficits are small, so 74% of drought block-windows abstain. No moisture-later call; greenness-later calls occur at a similar or higher rate in placebo windows. See `reports/phase2c_trajectory_scorecard.md`.

**Zones.** Blocks are mapped to the official agro-climatic zones:
- the "dev_ne_dry" group spans NE Transition, NE Dry and Northern Dry;
- most zones are shared with locked districts, so no zone-transfer claims.

**Global, Option A.** All 17 undetermined cells re-screened and all pass. Planning audit in
`research/global_benchmark_design.md` §4.6. No 30 m extraction outside Karnataka.

## Code and tests
- **New modules:** `recovery/endpoints.py`, `recovery/trajectory.py`.
- **New scripts:** `phase2c_lock_audit.py`, `phase2c_reconcile.py`, `phase2c_hindcast.py`,
  `phase2c_trajectory_experiment.py`, `phase2c_taluk_mapping.py`, `phase2c_global_rescreen.py`.
- **93 unit tests pass.**
