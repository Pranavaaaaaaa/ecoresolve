# Phase 6 test report (2026-12-19)

**Full suite:** `.venv/Scripts/python.exe -m pytest -q -o addopts=""` → **245 passed, 1 skipped**.
- The skipped test is `tests/test_phase4_locks.py:38`, "no Phase-4 cache", as in Phase 5.
- Before Phase 6 the suite had 203 passed and 1 skipped. Phase 6 adds 42 tests and changes no earlier test.

**Environment.** Python 3.13.0, numpy 2.5.5, pandas 2.3.3, pyproj 3.8.0, matplotlib 3.11.2, SQLite 3.45.3; Windows 11.

**What the Phase-6 tests cover.** All fixtures are SYNTHETIC, except the last test, which replays the committed real
evidence files.

| Area | Tests |
|---|---|
| Exact box regret extremes vs brute force (random boxes, ties, overlapping optima, zero widths, zero denominators) | `test_extremes_match_brute_force_random_boxes` ×12, `test_ties_and_overlapping_optima`, `test_zero_width_equals_point_value`, `test_zero_denominator_flagged` |
| All-low = all-high while a mixed completion differs | `test_all_low_all_high_do_not_bracket` |
| Pairwise comparison under a shared denominator (brute-force verified) | `test_dominance_shared_denominator` |
| Top-k identification; exact enumeration | `test_identified_topk`, `test_exact_minimax_brute` |
| Migrations, append-only triggers, scope pinning | `test_migrations_and_append_only` |
| Idempotent duplicates, stable content ids | `test_idempotent_duplicates_and_stable_ids` |
| Quarantine (9 cases: out of scope, post-2022 outcome, synthetic in real store, field in real store, unknown without reason, non-numeric, unknown stage, unknown field, missing field) | `test_quarantine` ×9 |
| Unknown is not zero | `test_unknown_is_not_zero` |
| Arrival-order invariance, conflicts, corrections | `test_order_invariance_and_conflicts`, `test_corrections_do_not_overwrite_snapshots` |
| Bitemporal late arrival | `test_late_arrival_bitemporal` |
| Earlier views unaffected by withheld or perturbed later inputs | `test_withholding_or_perturbing_later_inputs_cannot_change_earlier_views` |
| Sandbox-only synthetic records | `test_sandbox_only_synthetic` |
| Monitoring: past-only, cut-off, later perturbation invisible; small cohort unavailable | `test_monitor_series_past_only_and_cutoff`, `test_monitor_small_cohort_unavailable` |
| Replanning: 111 candidates, unavailability filter, no-change tie preference | `test_candidate_count_and_unavailable`, `test_replan_ranking_prefers_no_change_on_ties` |
| CLI init / import / duplicate / replay | `test_cli_init_import_replay` |
| Real committed evidence: stage A reproduces 65/1463; stage B gives 111 candidates and no change (259/2074); 0 synthetic rows | `test_committed_evidence_reproduces_stage_A_and_B` |

**Script-level checks** (recorded in `data/processed/phase6/replay_results.json` and `partA_summary.json`):
- ZIP integrity: 42 of 42.
- Audit cross-check: 48 of 48.
- Order invariance: 8 of 8 stages.
- Earlier-view protection: 3 of 3 stages × 2 perturbations.
- Quarantine: 8 of 8.
- Exact retraction restore: true.

## Per-test output (Phase-6 files)

```
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[0]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[1]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[2]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[3]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[4]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[5]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[6]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[7]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[8]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[9]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[10]
PASSED tests/test_phase6_regret_bounds.py::test_extremes_match_brute_force_random_boxes[11]
PASSED tests/test_phase6_regret_bounds.py::test_ties_and_overlapping_optima
PASSED tests/test_phase6_regret_bounds.py::test_zero_width_equals_point_value
PASSED tests/test_phase6_regret_bounds.py::test_zero_denominator_flagged
PASSED tests/test_phase6_regret_bounds.py::test_all_low_all_high_do_not_bracket
PASSED tests/test_phase6_regret_bounds.py::test_dominance_shared_denominator
PASSED tests/test_phase6_regret_bounds.py::test_identified_topk
PASSED tests/test_phase6_regret_bounds.py::test_exact_minimax_brute
PASSED tests/test_phase6_state.py::test_migrations_and_append_only
PASSED tests/test_phase6_state.py::test_idempotent_duplicates_and_stable_ids
PASSED tests/test_phase6_state.py::test_quarantine[bad0-out of scope]
PASSED tests/test_phase6_state.py::test_quarantine[bad1-outcome after]
PASSED tests/test_phase6_state.py::test_quarantine[bad2-synthetic]
PASSED tests/test_phase6_state.py::test_quarantine[bad3-no field observations]
PASSED tests/test_phase6_state.py::test_quarantine[bad4-no value]
PASSED tests/test_phase6_state.py::test_quarantine[bad5-non-numeric]
PASSED tests/test_phase6_state.py::test_quarantine[bad6-unknown stage]
PASSED tests/test_phase6_state.py::test_quarantine[bad7-unknown fields]
PASSED tests/test_phase6_state.py::test_quarantine[bad8-missing required]
PASSED tests/test_phase6_state.py::test_unknown_is_not_zero
PASSED tests/test_phase6_state.py::test_order_invariance_and_conflicts
PASSED tests/test_phase6_state.py::test_corrections_do_not_overwrite_snapshots
PASSED tests/test_phase6_state.py::test_late_arrival_bitemporal
PASSED tests/test_phase6_state.py::test_withholding_or_perturbing_later_inputs_cannot_change_earlier_views
PASSED tests/test_phase6_state.py::test_sandbox_only_synthetic
PASSED tests/test_phase6_state.py::test_monitor_series_past_only_and_cutoff
PASSED tests/test_phase6_state.py::test_monitor_small_cohort_unavailable
PASSED tests/test_phase6_state.py::test_candidate_count_and_unavailable
PASSED tests/test_phase6_state.py::test_replan_ranking_prefers_no_change_on_ties
PASSED tests/test_phase6_state.py::test_cli_init_import_replay
PASSED tests/test_phase6_state.py::test_committed_evidence_reproduces_stage_A_and_B
42 passed in 14.10s
```
