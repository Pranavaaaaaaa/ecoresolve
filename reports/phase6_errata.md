# Phase 6 errata: Phase-5 regret interpretation, lineage and site-card links (dated 2026-12-19)

**Scope.** A dated correction of how Phase 5 was interpreted. The Phase-5 run, its frozen shortlists (SHA-256
86ad8e90…), its tables and its reports are unchanged. Short dated amendment notes pointing here are appended to
`reports/phase5_results.md` and `reports/phase5_verdict.md`. No re-extraction and no refreeze.

**Script.** `scripts/phase6_audit.py`. Outputs: `data/processed/phase6/partA_*` and `planning_record_v2.json`.

**Method.** Exact rational arithmetic, computed independently from the Phase-5 pixel tables. The strategist's audit
CSV was compared only afterwards: all **48 of 48** rows agree (`partA_crosscheck_audit.csv`).

## E1. Integrity and independent enumeration (confirmed, no change)

- **ZIP integrity.** All 42 manifest entries of `reports/phase5/phase5_diagnostics.zip` match their SHA-256. The archive
  has 44 members: the 42 entries plus README and MANIFEST. The frozen-shortlist hash is reproduced.
- **Enumeration.** I enumerated all C(27,5) = 80,730 five-block sets from the tabulated pixel counts:
  - **unique** winner B03 X05 X06 X07 X17, maximum regret **65/1463 = 4.4429 %**;
  - runner-up B03 X06 X07 X08 X17 at **6.8011 %**.
- **Other budgets and the taluk universe.**
  - k = 3: B03 X06 X07 (2/205), unique.
  - k = 8 (2,220,075 sets): B03 X05 X06 X07 X08 X10 X16 X17 (67/1318), unique.
  - Taluk universe: identical at k = 3 and 5; k = 8 gives B02 B03 B08 X05 X06 X07 X08 X17 (221/3581), unique.
- **No distinctive gain at k = 5.**
  - The GLCLUC-only 60 m rule and the normalised-mean rule return the same five blocks as minimax.
  - At k = 3, WorldCover-2020-only and normalised-mean return the minimax list.
  - So no advantage of minimax over these simpler rules can be claimed at k = 3 or 5.
  - At k = 8 the four rules differ.

## E2. The Phase-5 WorldCover-2021 "bounds" were scenarios

- **What Phase 5 reported.** For each list, the minimum and maximum of two completions: every unknown tie-cell label set
  to "not opportunity" (all-low) and every one set to "opportunity" (all-high).
- **Why that is not a bound.** Regret R(S,v) = 1 − Σ_S v_i / T_k(v) is a ratio whose denominator T_k (the 2021
  top-k sum) depends on the same unknowns. Mixed completions can therefore give lower or higher regret than either
  extreme. Example: for the frozen k = 5 list at 60 m, the scenarios give 11.16 % and 10.36 %. Mixed completions
  (for instance X05 at its lower count of 199 px with X13 at its upper count of 428 px) reach 9.68 % and 11.85 %. A SYNTHETIC
  brute-force test (`tests/test_phase6_regret_bounds.py::test_all_low_all_high_do_not_bracket`) has all-low = all-high
  = 0 while a mixed completion gives 0.6.
- **Correction.** The two values are now labelled **all-low / all-high scenarios**. Post-hoc **conservative bounds**
  over the box of per-block integer intervals [L_i, U_i] are added:
  - minimum: selected blocks at U, all others at L;
  - maximum: selected blocks at L, all others at U;
  - T_k recomputed on the same vector; a zero denominator is flagged (none can occur here).
  - Proof sketch (`src/ecoresolve/planning/regret_bounds.py`): R is non-increasing in every selected v_j and
    non-decreasing in every non-selected v_j.
  - Verified against brute force on random small boxes, ties, overlapping optima, zero widths and zero denominators
    (19 tests).
- **What the bounds are not.**
  - They are exact for the box of block totals, but may be conservative for real label completions, because a tie
    cell's label is shared by every pixel within the radius.
  - They are not confidence intervals, and they do not sharpen any pixel label.

**Corrected table (main universe, 27 blocks; regret in %; scenarios = all-low / all-high; box = exact conservative min–max).**

| k | List | 60 m scenarios | 60 m box | 120 m scenarios | 120 m box |
|---|---|---|---|---|---|
| 3 | minimax (= WC-only = mean-normalised) | 4.69 / 5.29 | **4.22–5.79** | 7.79 / 8.23 | **7.13–8.94** |
| 3 | GLCLUC-only | 17.81 / 18.85 | **16.74–19.94** | 16.06 / 18.49 | **15.17–19.42** |
| 5 | minimax (= GLCLUC-only = mean-normalised) | 11.16 / 10.36 | **9.68–11.85** | 11.76 / 10.42 | **9.71–12.49** |
| 5 | WC-2020-only | 20.24 / 19.37 | **18.55–21.06** | 21.07 / 19.44 | **18.69–21.83** |
| 8 | minimax | 16.40 / 17.28 | **15.81–17.91** | 17.81 / 19.39 | **17.06–20.21** |
| 8 | WC-2020-only | 12.36 / 13.05 | **11.92–13.53** | 13.69 / 14.74 | **13.03–15.47** |
| 8 | GLCLUC-only | 20.56 / 20.54 | **19.13–22.00** | 21.95 / 22.15 | **19.90–24.23** |
| 8 | mean-normalised | 21.34 / 21.28 | **19.88–22.76** | 22.58 / 22.74 | **20.51–24.85** |

**Taluk universe (22 blocks).** Values at k = 3 and 5 equal the main table. At k = 8:

| List | 60 m box | 120 m box |
|---|---|---|
| minimax | 19.13–21.36 | 19.14–22.71 |
| WC-2020-only | 11.94–12.93 | 11.99–13.54 |
| GLCLUC-only | 22.07–24.50 | 22.65–26.31 |
| mean-normalised | 19.69–22.04 | 19.16–22.72 |

Full table with exact fractions: `data/processed/phase6/partA_interval_regret.csv`.

**Random lists** (10,000 per k; main universe). The published Phase-5 quantiles (e.g. k = 5, 60 m: 0.41 / 0.67 / 0.88)
are the **all-low scenario**, kept as published. Recomputed box extremes for k = 5:
- 60 m: minimum 0.386 / 0.651 / 0.861 and maximum 0.420 / 0.683 / 0.888 (5 % / median / 95 %);
- 120 m: minimum 0.343 / 0.605 / 0.827 and maximum 0.393 / 0.656 / 0.865.

See `partA_random_sets_wc2021.json`.

## E3. Ordering claims re-checked by direct pairwise comparison

- **Rule.** For two lists of equal k under the **same** completion (shared denominator), A is never worse than B
  exactly when Σ_{A∖B} L ≥ Σ_{B∖A} U. Overlapping marginal bounds are not used to infer anything.
- **Results** (`partA_dominance.csv`):
  - **"At k = 3 and 5, minimax is best or tied."** Holds for every completion in the box at both radii.
    - k = 3: minimax is strictly never worse than GLCLUC-only.
    - k = 5: minimax is strictly never worse than WC-only.
    - Ties are identical lists.
  - **"k = 8: the WC-2020-only list does better than minimax under 2021."** Holds for every completion, at both radii.
  - **"The method ordering does not depend on radius or bound."**
    - Main universe: holds for every completion. At k = 8 the order is WC-only, minimax, GLCLUC-only, mean-normalised,
      and every pair is determined at both radii.
    - Taluk universe, k = 8: minimax vs mean-normalised is **undetermined at 120 m** (determined at 60 m), so the
      ordering there is not complete.
  - **Taluk k = 8 stress regrets "0.20–0.21 (60 m)"** were scenario values. The box is 19.13–21.36 %.

## E4. The 2021 top five and the X05 → X13 swap

- **Identification rule.** The 2021 top-k set is the same for every completion when the smallest lower count inside it
  exceeds the largest upper count outside it.
- **k = 5** (both universes): {B03, X06, X07, X13, X17} is **identified** at both radii.
  - 60 m: 284 > 222 px. 120 m: 669 > 571 px.
  - So the X05 → X13 swap holds for every completion of the unknown labels, **for WorldCover 2021 v200 only**.
- **The frozen list is not 2021-optimal.** Retaining four of the five sites does not make it optimal: its 2021 regret is
  at least 9.68 % (60 m) and 9.71 % (120 m) for every completion.
- **k = 8** (main universe):
  - 120 m: the top eight is identified as {B03, X05, X06, X07, X13, X14, X15, X17} (392 > 330).
  - 60 m: it is **not** identified (129 < 147), so the 60 m optimum depends on unknown labels.
  - Taluk universe: identified at 60 m, not at 120 m.
- **Status stays INCOMPLETE.** The map year and the classification algorithm changed together (v100 → v200), so no cause
  of the change, and no land change, is identified.

## E5. Source lineage (planning record v2)

- **Error in v1.** `planning_record_v1.json` repeated a project-wide STAC tile list for every block.
- **Actual acquisition log (127 entries):**
  - 1 STAC catalogue opening;
  - 31 + 31 WorldCover 2020 searches and reads;
  - 31 + 31 WorldCover 2021 searches and reads;
  - 2 GLCLUC reads.
  - Total: 62 WorldCover searches, 62 WorldCover reads, 2 GLCLUC reads and the opener.
- **The two GLCLUC reads** (B00, X00) were **registration checks**. GLCLUC opportunity came from the cached Phase-2 block
  grids (epoch 2020).
- **Per-block items.** The successful STAC item for each block and version (3 distinct tiles per version) is in
  `partA_lineage.csv` and `planning_record_v2.json`. v1 is kept unchanged; the global tile inventory stays in the
  acquisition log.

## E6. Site-card links in the Phase-5 ZIP

- **Problem.** The ZIP stores `reports/field_cards.md` and `maps/*.png`. The card's relative link `maps/B03_map.png`
  therefore resolves to `reports/maps/…` after extraction, which does not exist.
- **Repository unaffected.** The repository copy (`reports/phase5/field_cards.md` next to `reports/phase5/maps/`) works.
- **Fix.** The Phase-5 ZIP is left unchanged (it is checksummed). The Phase-6 ZIP places the cards and maps so the links
  resolve, and its packager checks every relative link after extraction.

## E7. Restricting the candidate set (taluk rerun)

- **Wrong claim.** Phase 5 said the reduced universe "can only change lists that contained" the removed blocks. That is
  wrong in principle. Removing candidates changes each scenario's top-k denominator whenever a removed block was in that
  top k. The optimum can then change even if every old winner stays eligible.
- **k = 3 and 5.** No removed block is in any scenario's top five (best rank 7: X15 in WorldCover 2020, 120 m). The
  denominators and the lists are therefore unchanged.
- **k = 8.**
  - X16 (rank 8 in three scenarios) and X15 (rank 7 in one) leave the denominators.
  - The list loses X16, which was removed, and also X10, which is **still eligible** and was dropped by re-optimisation.
  - It gains B02 and B08.
