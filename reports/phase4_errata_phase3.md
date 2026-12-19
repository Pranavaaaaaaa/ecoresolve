# Errata to the Phase-3 reports, dated 2026-12-19 (Phase 4 §1 audit)

**Sources.**
- Script: `scripts/phase4_audit_dev.py`
- Outputs: `reports/phase4/dev_audit.json`, `dev_audit_coverage_scored_vs_test.csv`, `dev_audit_period_issue_map.csv`
- Inputs: the saved Phase-3 development files only. No held-out data was read.

**What did not change.** Every Phase-3 number was reproduced exactly from the row-level predictions (§A below).
**The original Phase-3 decision ("ADVANCE (positive)" by the frozen rule, D-037) stands unchanged.** All items in §B are
corrections to *reporting*. None changes a computed score, label, sample or decision.

## A. Reproduction (all checks pass)
| check | result |
|---|---|
| test records / cells / blocks / periods | 1,304 / 22 / 88 / 18 |
| midpoint MAE M3 / M4 (full precision) | 0.1508553 / 0.1456981 |
| M4 − M3 (lower, midpoint, upper) | −0.0029239, **−0.0051572**, −0.0071998 |
| worst-case paired range over admissible labels | −0.0156492 to +0.0055255 |
| positives + negatives + unresolved = N; N = risk set; lower/upper/mid recomputed | pass |
| explicit hierarchical weights sum to 1 and reproduce the nested mean | pass |
| unique (block, issue) keys | pass |
| period = half-year of the 4th target month | pass |
| feature cutoff = issue − 2 months | pass |
| every training label ends by the earliest cutoff in its test period | pass |
| no target after 2022-12 | pass |
| scored-record deletions (24 clusters, 22 cells) reproduced from rows | pass |
| scores match `hindcast_summary.json` | pass |

## B. Reporting corrections
1. **Calendar counts.**
   - The Phase-3 results report (§1) and handover said 15 two-half-year, 5 one-half-year and 4 growing-season cells.
     The correct assignment over all **24** development cells is **16 / 4 / 4**.
   - **Test rows** cover only the **22** cells with tall-tree blocks: **15 / 3 / 4**.
   - The two cells without tall-tree blocks are Mediterranean (+20.5, −32.5) and (−70.5, −28.5). Each has a calendar but
     no test rows.
2. **Unresolved shares mixed two sets.** The biome table in the Phase-3 results report §1 and the decision summary
   referred to **all 1,740 scored records**. The "overall 0.17" figure was the **1,304 test records**. The correct values:

   | set | mean of row unresolved fractions | pooled over pixel-issues |
   |---|---|---|
   | all scored records (1,740) | **22.86%** | 26.76% |
   | test records (1,304) | **16.96%** | **21.10%** |

   Aligned biome tables for both sets: `reports/phase4/dev_audit_coverage_scored_vs_test.csv`.
3. **Observation-model share.** "84%" is corrected to **82.97%**.
   - Calculation: (M0 − M2b) / (M0 − M4) = 0.0310549 / 0.0374312 at full precision, midpoint labels.
   - The causal reading ("the models mostly learn how observable new stress will be") is **withdrawn**. M2b's features
     (season, OLI share, prior valid months, reference opportunity) also encode ecology and phenology through season and
     mask history. The share is descriptive.
4. **OLI-only sensitivity.** It is reported as **inconclusive**: 90% of each label is unresolved, so it can neither
   confirm nor refute a sensor-mix effect.
5. **Rainfall counts.** "58 CHIRPS blocks" combined two strata. The split is:

   | stratum | CHIRPS native | boreal ERA5 | ERA5 fallback |
   |---|---|---|---|
   | tall-tree (88 blocks) | **52** | 8 | 28 |
   | descriptive shrub/open (6 blocks) | 6 | 0 | 0 |
6. **Period labels vs actual issues.** A period is the half-year containing the 4th target month. Growing-season issues
   can therefore precede their period.
   - Example: **2014-H1 contains growing-season issues dated 2013-10-01** (cutoff 2013-08), as well as January 2014
     issues.
   - "Issues 2014–2022" should read "periods 2014-H1 to 2022-H2; issues 2013-10 to 2022-07".
   - The full map is in `reports/phase4/dev_audit_period_issue_map.csv`.
7. **Era grouping.** The coded grouping is by period label: 2014–2016 = 2014-H1…2016-H2 (6 periods); 2017–2021 = 10
   periods; 2022 = 2 periods. It is not by issue date. So the October-2013 issues fall in the 2014–2016 era.

## C. New descriptive diagnostic (Phase 4; retrospective only)
- **Definition.** For each test row, g = |M4 − midpoint| − |M3 − midpoint|. The contribution of rows with
  unresolved/N ≤ 0.05 is taken at full original weight, with the complement contributing separately and no
  renormalisation.
- **Result:**

  | | rows | weight | contribution |
  |---|---|---|---|
  | rows with unresolved/N ≤ 0.05 | **739** | **56.94%** | **−0.0047367** |
  | complement | 565 | 43.06% | **−0.0004205** |
  | total | | | −0.0051572 |

- **Limits.** Follow-up completeness is unknown at issue time. This diagnostic is **not** usable for eligibility,
  fitting, a deployable subgroup or any decision. It shows that most of the aggregate gain sits in nearly fully observed
  target windows.

## D. Label semantics (documented, not changed)
- **Tests.** `tests/test_phase4_labels.py` (SYNTHETIC trajectories).
- **The rule.** The frozen rule labels **observable** joint stress, consistent with protocol §4:
  - A negative needs ≥ 4 jointly valid target months and ≥ 1 index with no run and no valid ≤ −1 value next to a
    missing month.
  - Two consecutive missing months between normal observations therefore give a **negative**, even though hidden low
    values in the gap would form a run in the complete trajectory.
- **What the labels are not.** They are not complete-data or physiological stress.
- **Code vs protocol.** No difference was found between code and the protocol text. Nothing changes the primary
  question, scores, locks or decision.
