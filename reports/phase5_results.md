# Phase 5 results: survey prioritisation under land-cover map disagreement (EXPLORATORY planning prototype)

- **Scope.** 31 Karnataka development blocks; retrospective. "Site" means a 1.92 km sampling block.
- **Target.** Mapped crop-tree proximity, not agroforestry.
- **Protocol.** `research/phase5_protocol.md`, frozen in `0ab5db3`.
- **Tables.** `data/processed/phase5/`. Figures: `reports/phase5/`.
- **Units.** Hectares are on the 282.24 ha scored interior of each block.

## 1. Universe and coverage

- **Inputs.** Both design maps were recovered on the full 64 × 64 × 30 m grid for all 31 blocks.
  - GLCLUC: the native re-read reproduces the cached grid exactly for 2 of 2 blocks checked.
  - WorldCover: 1 m-sampled modal aggregation; 110 (2020) and 135 (2021) tie cells out of 126,976; no missing cells.
- **Eligible: 27 of 31.**
  - B11, X00 and X01 fail the frozen ≥ 0.90 common-support rule (0.893, 0.895, 0.899).
  - B07 has zero opportunity in all four scenarios.
- **Consequence of the support rule (no relaxation, no substitution).** X00 has the largest WorldCover-2020 60 m value
  of all 31 blocks (41.3 ha), and X01 the fourth largest (31.1 ha). Both are excluded by a rule fixed before scoring.
  The cause is unknown (tie) WorldCover cells, each of which removes a 120 m disc of support. This is recorded, not
  re-optimised.

## 2. How much the two design maps disagree

| | GLCLUC 2020 | WorldCover 2020 |
|---|---|---|
| Total opportunity, 27 eligible blocks, 60 m / 120 m | 40.95 / 146.97 ha | 171.54 / 441.63 ha |
| Pooled cropland cells (31 blocks) | 21,504 | 51,802 |
| Pooled tree cells (31 blocks) | 28,175 (≥ 5 m) | 10,245 (tree cover) |

- **Totals.** WorldCover maps about 2.4× more cropland and 0.36× as many tree cells. It yields 4.2× (60 m) and 3.0×
  (120 m) more mapped crop-tree proximity.
- **Block ranks agree moderately.** Spearman ρ between maps over the 27 eligible blocks is 0.58 (60 m) and 0.42
  (120 m). This is descriptive; no p-value is used.
- **Locations within blocks largely disagree.** The pooled pixel-level Jaccard overlap of the two maps' opportunity is
  0.074 at 60 m and 0.152 at 120 m. Per-block values range from 0 to 0.22 (60 m) and 0 to 0.42 (120 m).
- **Main disputes on the common support (31 blocks).**
  - 19,984 cells are WorldCover cropland that GLCLUC calls short vegetation, and 635 are WorldCover cropland that
    GLCLUC calls ≥ 5 m trees.
  - 540 cells are GLCLUC cropland that WorldCover calls shrubland, and 126 are GLCLUC cropland that WorldCover calls
    tree cover.
  - Likely contributors: GLCLUC's cropland is a 2016-2019 "any year" label, the tree definitions differ, and WorldCover
    labels many GLCLUC tall-tree pixels as shrub (Phase-2B row share 0.41).

## 3. Selection (exact; MILP agrees, gap 0; one exact optimum in every case)

| k | Minimax set | Worst-case regret | GLCLUC-only 60 m | WC-only 60 m | Mean-normalised | Random worst-case regret, 5% / median |
|---|---|---|---|---|---|---|
| 3 | B03 X06 X07 | **0.010** | B03 X06 X17 (0.358) | = minimax (0.010) | = minimax | 0.483 / 0.868 (exact, 2,925 sets) |
| 5 | **B03 X05 X06 X07 X17** | **0.044** | = minimax (0.044) | B03 X05 X06 X07 X08 (0.109) | = minimax | 0.475 / 0.803 (10,000 draws) |
| 8 | B03 X05 X06 X07 X08 X10 X16 X17 | **0.051** | B02 B03 X05 X06 X07 X10 X16 X17 (0.117) | B03 X05 X06 X07 X08 X14 X16 X17 (0.128) | B02 B03 X05 X06 X07 X08 X10 X17 (0.077) | 0.429 / 0.706 |

- **Ties.** Exact ties at the optimum: 1 (k = 3, 5 and 8). Near-ties within 1e-9: 1.
- **Hectares for k = 5 minimax.**
  - GLCLUC: 26.10 ha (60 m), 86.76 ha (120 m).
  - WorldCover 2020: 109.53 ha (60 m), 251.64 ha (120 m).
  - Regrets 0.000 / 0.031 / 0.032 / 0.044.
- **Cost of robustness, k = 5.**
  - Against the GLCLUC-preferred list: zero (identical list).
  - Against the WorldCover-preferred list: −3.60 ha of WorldCover-60 m opportunity (−3.2%) and −11.70 ha at 120 m
    (−4.4%).
  - In exchange, the WorldCover list would have given up 9.3% (60 m) and 10.9% (120 m) of the GLCLUC optimum.
- **Cost of robustness, k = 3 and k = 8.**
  - k = 3: the GLCLUC list would lose 35.8% of the WorldCover optimum. Minimax gives up 1.0% of the GLCLUC 60 m
    optimum (0.18 ha).
  - k = 8: minimax gives up 4.2% of the GLCLUC 60 m optimum and 0.9% of the WorldCover 60 m optimum, against each map's
    own list.
- **Membership stability.**
  - B03 and X06 are in every list at every budget.
  - B03, X05, X06 and X07 are in all four k = 5 lists.
  - The k = 5 lists differ only in the fifth block.
- **Worked example: why X17 enters and X08 does not (k = 5).**

| Block | GLCLUC 60 m (rank) | WorldCover 60 m (rank) |
|---|---|---|
| X17 | 4.32 ha (3) | 6.84 ha (6) |
| X08 | 1.89 ha (10) | 10.44 ha (5) |

  - Swapping X17 for X08 makes the WorldCover regret 0 but raises the GLCLUC regret to 0.093 (60 m) and 0.109 (120 m).
  - Keeping X17 costs at most 4.4% in any WorldCover scenario, so the worst case is lower with X17.
- **Meaning of "winning".** It is a property of the criterion, not validation.

## 4. WorldCover 2021 stress test (frozen lists; hash verified)

- **Status: INCOMPLETE.** On the same design-support pixels of the 27 eligible blocks, 280 of 81,731 pixels at 60 m
  (25.2 ha; 0.34%) and 902 at 120 m (81.2 ha; 1.10%) have undetermined 2021 opportunity because of tie cells.
- **Bounds supplement.** As pre-specified, the results below are lower and upper bounds, not a completed stress test.

| k | List | Regret vs 2021 optimum, 60 m (lower–upper bound) | 120 m |
|---|---|---|---|
| 3 | minimax (= WC-only, mean-normalised) | 0.047–0.053 | 0.078–0.082 |
| 3 | GLCLUC-only | 0.178–0.189 | 0.161–0.185 |
| 5 | minimax (= GLCLUC-only, mean-normalised) | 0.104–0.112 | 0.104–0.118 |
| 5 | WC-only | 0.194–0.202 | 0.194–0.211 |
| 8 | minimax | 0.164–0.173 | 0.178–0.194 |
| 8 | WC-only | 0.124–0.131 | 0.137–0.147 |
| 8 | GLCLUC-only / mean-normalised | 0.205–0.206 / 0.213 | 0.220–0.222 / 0.226–0.227 |

- **2021 optimum.** At both radii and both bounds the k = 5 optimum is {B03, X06, X07, **X13**, X17}. The minimax
  list shares 4 of 5; X13 replaces X05.
  - X13 had **zero** GLCLUC opportunity and only 1.80 ha (rank 16) in WorldCover 2020. Under WorldCover 2021 it
    reaches about 37 ha at 60 m (3rd).
  - So a single product version change moves a block from near-bottom to near-top. This is the kind of map
    sensitivity the shortlist cannot hedge against when neither design map shows the block. It is not evidence of land
    change, because the algorithm versions differ.
- **Reversal at k = 8.** The WorldCover-2020-only list scores better than minimax under 2021 at both radii and both
  bounds. At k = 3 and 5, minimax is best or tied.
- **Radius and bounds.** The method ordering does not depend on radius or bound at any k.
- **Random lists, k = 5** (60 m, lower bound): regret 5% / median / 95% = 0.41 / 0.67 / 0.88.
- **Not reported:** p-values (none computed), and any claim of verified agroforestry performance.

## 5. Taluk rerun (separate, exploratory; 5 ambiguous-taluk blocks removed; 22 eligible)

- **k = 3 and 5.** Lists are identical to the full universe, because no selected block is ambiguous. Regrets are
  unchanged: 0.010 and 0.044.
- **k = 8.** Minimax becomes {B02, B03, B08, X05, X06, X07, X08, X17}, with worst-case regret 0.062 (vs 0.051). It
  overlaps the full-universe list in 6 of 8.
  - X16 drops mechanically (it is an ambiguous-taluk block).
  - X10 drops through re-optimisation.
  - 2021 stress regrets for k = 8 are 0.20–0.21 (60 m), against 0.16–0.17 in the full universe.
- **Mechanical limit.** The reduced universe removes 5 of 27 candidates. It can only change lists that contained them
  (k = 8).

## 6. Monitoring context (after selection; never a selection input)

- **Coverage.** 37 block × episode rows for the 5 shortlisted blocks (M0, development episodes, follow-up ≤ 2021-05).
  Shares are reported for 10 rows (≥ 10 tall-tree pixels impacted in both indices); the rest are counts only.
- **By block.**
  - X05: at most 5 tall-tree pixels in the thinned sample, so every row is suppressed.
  - B03: the most context (4 reported episodes). E200208: 275 of 313 cohort pixels impacted in both; 0.94 both
    recovered; 0.06 unresolved by censoring.
- **Use.** This is descriptive history of a different cohort (tall trees, not crop-tree proximity). It does not
  forecast anything (`monitoring_context_k5.csv`).

## 7. Limitations

- **Maps, not management.** Proximity in a map says nothing about deliberate management, consent, tenure or
  irrigation. The draft validation design (`research/phase5_validation_design.md`) is unexecuted.
- **Definitions differ.** GLCLUC trees are ≥ 5 m; WorldCover "tree cover" is a different definition. GLCLUC cropland
  is a 2016-2019 "any year" label. The 2021 map shares lineage with the 2020 one, and its algorithm changed.
- **Aggregation choices** affect support: 1 m sampling, ties treated as unknown, and 120 m-disc support. The 0.90 rule
  excluded the highest-WorldCover block. Each choice was frozen before scoring.
- **Sample.** 27 development blocks that were sampled for a tree-stratified recovery study. They are not
  representative of Karnataka farmland, and no prevalence is implied.
- **Prior exposure.** Earlier phases saw WorldCover 2021 per pixel and the GLCLUC 2020 × WorldCover 2021 cross-tab
  (Phase 2B). No proximity value or ranking existed before the freeze (`research/phase5_protocol.md` §8).
- **Interpretation of results.** Minimax regret is a planning criterion. Its success here is a mathematical property
  and a descriptive stress result, not empirical validation.

---

## Amendment P6-1 (dated 2026-12-19, Phase 6; the text above is kept as originally published)

- **What changed.** The WorldCover-2021 "lower–upper bounds" above are the regrets of two **scenarios**: all unknown
  tie labels set to "not opportunity" (all-low) or to "opportunity" (all-high). They do **not** bracket regret, because
  the 2021 optimum's denominator depends on the same unknowns.
- **Corrected values.**
  - Exact conservative box bounds over the per-block intervals: k = 5 minimax 9.68–11.85 % (60 m) and 9.71–12.49 %
    (120 m); WC-2020-only 18.55–21.06 % and 18.69–21.83 %.
  - The remaining corrected tables, the pairwise re-check of every ordering claim and the identification of the 2021
    top five are in `reports/phase6_errata.md` (E2–E4).
- **Other corrections.**
  - Planning-record lineage: E5, `data/processed/phase6/planning_record_v2.json`.
  - Site-card links inside the diagnostics ZIP: E6.
  - The taluk-restriction "mechanical limit" statement: E7.
- **What did not change.** The frozen shortlists, the enumeration result (unique winner, 65/1463) and the INCOMPLETE
  status.
