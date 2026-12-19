# Phase 5 verdict (one page): survey prioritisation under land-cover map disagreement

- **Status.** A feasible **planning prototype**, not a field-validated system.
- **Scope.** Exploratory and retrospective, on the 31 Karnataka development blocks. No visits or contact.
- **Not part of** the Karnataka recovery paper.

**A shortlist exists.**
- Both design maps were recovered on the full 30 m grid for all 31 blocks; 27 blocks are eligible under the rules
  frozen before scoring.
- **The k = 5 list.** The exact minimax-regret set over {GLCLUC 2020, WorldCover 2020} × {60 m, 120 m} is
  **B03, X05, X06, X07, X17**.
  - Worst-case regret 0.044: within 4.4% of each scenario's best possible 5-block total.
  - Unique optimum; MILP agrees (gap 0).
  - Frozen and hashed before stress testing (SHA-256 86ad8e90…).

**Cost comparison (k = 5, equal cost per block).**

| List | Worst-case regret | GLCLUC 60 / 120 m (ha) | WorldCover-2020 60 / 120 m (ha) | WorldCover-2021 regret, 60 / 120 m (bounds) |
|---|---|---|---|---|
| Minimax (= GLCLUC-only = mean-normalised) | 0.044 | 26.10 / 86.76 | 109.53 / 251.64 | 0.104–0.112 / 0.104–0.118 |
| WorldCover-only 60 m | 0.109 | 23.67 / 79.83 | 113.13 / 263.34 | 0.194–0.202 / 0.194–0.211 |
| Random (median of 10,000) | 0.803 | — | — | 0.67 (60 m, lower bound) |

- **Price of robustness.** Against the WorldCover-preferred list, minimax gives up 3.6 ha (3.2%) at 60 m and 11.7 ha
  (4.4%) at 120 m of WorldCover opportunity. The WorldCover list would instead lose 9.3–10.9% of the GLCLUC optimum.

**How membership and performance vary.**
- **Core blocks.** B03 and X06 are in every list at every budget. At k = 5 the lists differ only in the fifth block
  (X17 vs X08).
- **Budget dependence.**
  - k = 3: minimax = WorldCover list (regret 0.010). The GLCLUC list would lose 35.8%.
  - k = 8: minimax 0.051, against 0.117 (GLCLUC list) and 0.128 (WorldCover list).
- **The maps agree on which blocks, not on where.**
  - Block-rank Spearman ρ is 0.58 (60 m) and 0.42 (120 m).
  - The pixel-level opportunity overlap (Jaccard) is only 0.07 (60 m) and 0.15 (120 m).
  - WorldCover implies 3-4× more mapped proximity than GLCLUC.
- **Exclusions.** The frozen ≥ 0.90 support rule excluded X00 and X01, the 1st- and 4th-largest WorldCover-2020
  blocks. Neither was substituted.
- **Taluk rerun** (5 ambiguous blocks removed): k = 3 and 5 are unchanged. At k = 8, 6 of 8 blocks are kept and the
  regret rises from 0.051 to 0.062.

**Stress test: completed only as bounds (INCOMPLETE).**
- **Why incomplete.** WorldCover 2021 tie cells leave 0.34% (60 m) and 1.10% (120 m) of the design-support pixels
  undetermined. The pre-specified bounds are therefore reported instead.
- **k = 3 and 5.** Minimax is best or tied under 2021.
- **k = 8 reversal.** The WorldCover-2020 list does better than minimax under 2021.
- **Ordering.** The method ordering does not depend on radius or bound.
- **The 2021 k = 5 optimum shares 4 of 5 blocks.** It swaps X05 for X13, a block with zero GLCLUC and near-zero 2020
  opportunity. Product version alone can move a block from near-bottom to near-top.
- No p-values; no claim of agroforestry performance.

**What this does and does not establish.**
- **It establishes** a reproducible, exact, hash-audited way to pick survey blocks that limits the loss from trusting
  the wrong land-cover map. Here, the loss is under 5% across the two design maps.
- **It does not establish** that the blocks contain agroforestry (deliberate management), that the maps are right, or
  anything beyond these 27 development blocks.
- **The next step, if wanted,** is the draft blinded field design (`research/phase5_validation_design.md`), which needs
  PI approval, consent procedures and ethics review.

**Records and amendments.**
- Phase-4 access audit: Amendment A1 (rainfall cache after the freeze; development only; no breach evidenced) and
  Amendment A2 (Mysuru/Chamarajanagar inventory).
- Manuscript draft 2.1: §2 literature notes, §4.2 method-specific counts, and Appendix C as an IEEE
  acknowledgements proposal.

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
