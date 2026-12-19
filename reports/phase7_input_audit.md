# Phase 7 input audit (dated 2026-12-19)

Read-only audit of every input the Phase 7 application displays. Each check ran in isolated temporary SQLite stores;
no frozen database or Phase 5/6 file was written. Script: `scripts/phase7_input_audit.py` (runtime 208 s).
Machine-readable result, including all SHA-256 values: `data/processed/phase7/input_audit.json`.

**Outcome: every check passed. Protected inputs were byte-identical before and after the run (48 files hashed).**

## 1. Protected inputs (SHA-256; excerpt; the full list of 48 is in the JSON)

| File | SHA-256 (first 16) |
|---|---|
| data/processed/phase5/frozen_shortlists.json | 86ad8e90e8a8a36b |
| data/processed/phase6/partC_111_alternatives.csv | b4e19c0489e1f1b2 |
| data/processed/phase6/replay_results.json | 5d32b5e327159e2f |
| data/processed/phase6/monitoring_series_2020_2022.csv | 17960bb6d8eb0727 |
| data/processed/phase6/evidence/monitoring.jsonl | 32a5e19a0d5e454c |
| data/processed/phase6/evidence/late.jsonl | c1f210b3ac3f9d57 |
| reports/phase6/phase6_diagnostics.zip | 78942e4a079b4452 |
| configs/phase6_config.json | 11db904c06b2df6e |

## 2. Brief §1 checks

| # | Check | Result |
|---|---|---|
| 1 | Phase 6 ZIP manifest | 64/64 entries match by SHA-256; the evidence files in the ZIP are identical to the repository copies |
| 1 | Block IDs | 31 blocks, 27 eligible, 4 excluded (B07 X_ZERO_ALL_SCENARIOS; B11, X00, X01 X_SUPPORT_LT_0.90) |
| 1 | Stages | 39 stages (archive, 36 months 2020-01 to 2022-12, A_design_maps, B_wc2021). Hashes for A and B equal the Phase 6 snapshot hashes (`1bdc33a4…`, `08b86e6f…`) |
| 1 | Alternatives | 111 sets, 6 losses each; recomputed with `replan.evaluate`, 111/111 rows equal the archived CSV |
| 1 | Corrected comparisons | 48 rows; 48/48 agree with the Phase 6 cross-check |
| 2 | Shuffle count | See §3 below: 8,202 rows, not 8,209 |
| 2 | Order invariance | All 39 stages: equal state hashes under 3 seeded shuffles (20261219, 7, 99): 39/39 per seed |
| 2 | Cutoff | All 38 non-final stages: state unchanged when every later-stage input is withheld (38/38) or perturbed (38/38). B_wc2021 has no later inputs |
| 3 | Monitoring | 1,116 block-months = 822 reported + 180 below the cohort threshold (144 zero-cohort + 36 X12) + 114 with fewer than 10 valid pixels |
| 3 | Cohorts | Zero cohort: X04, X13, X14, X15. X12 has 9 pixels (below the minimum of 10). Five blocks are below the minimum in total |
| 3 | Shortlist | 160 of 180 shortlisted block-months reportable; X05 cohort 17, 29 reportable; X13 36 rows, 0 reportable |
| 4 | months_since_last_reportable | 799/799 rows that follow a reportable month hold 1; no reportable row holds 0; 180 never-reportable rows are null. The archived field counts back to the previous reportable month, excluding the current one |
| 4 | Retrospective labels | 37 rows: 10 reported, 27 suppressed (fewer than 10 impacted pixels) |
| 5 | Separation | See §4 below |
| 6 | Dates | Recorded in §5 below; `availability_known` is 0 everywhere and stays 0; snapshots are not reordered |
| — | X05 unavailable | `cli.simulate` on a sandbox copy: 22 feasible replacements; X13 and X14 tie at 31/199, X13 wins on mean (9.5754 vs 11.6805); evidence rows unchanged |
| — | Latest map only | WorldCover 2021 identifies the same top five at 60 m and 120 m: B03 X06 X07 X13 X17. Its worst original-map regret is 31/199 = 15.5779% |

## 3. Reconciling "8,209"

`reports/phase6_results.md` says the order test shuffled "all 8,209 records". The replay script shuffles the
concatenation of the six evidence files, which contain **8,202 rows**:

| File | Rows |
|---|---|
| retrospective | 111 |
| monitoring | 7,805 |
| map | 248 |
| decisions | 29 |
| corrections | 2 |
| late | 7 |

Separate quantities that must not be confused:

| Quantity | Value |
|---|---|
| Import attempts into the Phase 6 real store | 8,458 (8,202 inserted + 248 duplicates + 8 quarantined) |
| Evidence rows visible at stage B | 8,202 |
| Active facts at stage B | 8,200 (2 superseded by the dated regret correction) |

"8,209" was a transcription error. No code or result used it.

## 4. Separation statement (new post-hoc audit, derived before the CSV was opened)

For each of the 111 plans:

- lower bound = max(the 4 exact design regrets, the 2 WorldCover-2021 regret minima over the per-block box);
- upper bound = the same with the 2 maxima.

| Quantity | Exact | % |
|---|---|---|
| Keep, upper bound | 259/2074 | 12.4879 |
| Keep, lower bound | 415/4276 | 9.7053 |
| Smallest one-swap lower bound (X05 → X16) | 649/4276 | 15.1777 |
| Separation | 119271/4434212 | 2.6898 pp |

Every one of the 110 one-swap plans has a lower bound above the keep plan's upper bound, so no completion of the
incomplete 2021 labels can make a swap better than keeping. The X05 → X16 plan only supplies the separation
comparator. It is **not** the runner-up. The best conservative swap is still X05 → X13 (31/199 = 15.5779%). X05 → X14
ties it on the maximum and loses on the mean (11.6805% vs 9.5754%). The worst-case difference between keeping and
X05 → X13 is 3.0899 pp.

The strategist's CSV (`ECORESOLVE_Phase_6_decision_audit.csv`) was compared only after this derivation: 111/111 rows
agree. The application does not read that CSV.

## 5. Source dates (four different kinds of date)

| Product | Observation | Publication | Project acquisition | Replay stage |
|---|---|---|---|---|
| WorldCover 2020 v100 | 2020 | 2021-10-20, Zenodo 5571936 (strategist-supplied; not fetched offline) | 2026-12-19 (Phase 5 log) | A_design_maps |
| WorldCover 2021 v200 | 2021 | 2022-10-28, Zenodo 7254221 (strategist-supplied; not fetched offline) | 2026-12-19 (Phase 5 log) | B_wc2021 |
| GLAD GLCLUC v2 | 2020 map (cropland 2016-2019); 2015 for the cohort | unverified | Phase 2 cache | A (2020 map); archive (2015 cohort) |

The WorldCover year and the algorithm changed together (v100 → v200), so the stage A → B change cannot be attributed to
land change alone.
