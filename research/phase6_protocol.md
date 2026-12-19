# Phase 6 protocol: landscape-state engine, temporal replay and one bounded replanning demonstration

**Status: FROZEN on 2026-12-19, before any Phase-6 comparison, monitoring summary or replanning result was computed.**
Configuration: `configs/phase6_config.json`. Record schema: `configs/phase6_evidence_schema.json`. Input hashes:
`data/processed/phase6/input_fingerprints.json` (87 files: Phase-5 tables, Phase-5 ZIP, strategist brief and audit CSV,
31 cached Landsat block grids and scene lists). Starting HEAD: `ec1e3b8`.

The library code and its tests (SYNTHETIC fixtures only) were written before the freeze; the only real-data operation
run before it was the integrity check of the Phase-5 ZIP (42/42 entries match; frozen hash 86ad8e90… reproduced).

## 1. Nature and limits
- All replay is **retrospective and exploratory**. It reconstructs what a planner could have seen if the evidence had
  arrived in the stated order. It is not an operational digital twin and makes no novelty claim.
- Offline, development data only (31 Karnataka development footprints). Restrictions are kept: X11 buffer,
  Mysuru/Chamarajanagar, all 12 international holdouts, every locked Karnataka district; no outcome after 2022-12; no
  network acquisition; the Phase-4 rainfall download is not resumed; forecasting stays closed.
- Frozen from Phase 5 and not redesigned: the 31 footprints, the 27 eligible ids, the common support, the tie and 90 %
  rules, and the frozen shortlists (SHA-256 86ad8e90…).
- The five-block list B03 X05 X06 X07 X17 is a **historical planning prototype**. It is never described as observed
  agroforestry, planting suitability, an intervention benefit or present-day condition.

## 2. Part A — correction of the Phase-5 interpretation (no re-extraction, no refreeze)
1. Integrity: the 42 ZIP entries against the ZIP manifest; the frozen hash.
2. Independent enumeration of all C(27,5) = 80,730 sets from the tabulated pixel counts, with integer arithmetic
   (`ecoresolve.planning.regret_bounds.exact_minimax`), reporting the winner, the tie count and the runner-up.
3. Exact interval regret for WorldCover 2021: R(S,v) = 1 − Σ_S v_i / T_k(v). Minimum: selected blocks at their upper
   count, others at their lower count. Maximum: selected blocks at lower, others at upper. T_k is recomputed on the same
   vector; zero denominators are flagged. These bounds are exact for the box of block totals and possibly conservative
   for real completions. The Phase-5 all-low and all-high values are relabelled as **scenarios**.
4. Coverage: both universes (main, taluk rerun), the four frozen rules, k = 3/5/8, 60 and 120 m. Random-set summaries
   are kept as published (scenario values) and labelled as such.
5. Pairwise comparisons: for equal k and a shared completion, set A is never worse than B iff Σ_{A∖B} L ≥ Σ_{B∖A} U.
   Each Phase-5 ordering claim is re-checked against this rule.
6. 2021 top-k identification: the top-k set is the same for every completion iff the smallest lower count inside it
   exceeds the largest upper count outside it, at each radius, for k = 5 and k = 8.
7. Lineage: the successful WorldCover item for each block and version is traced from the acquisition log; cached
   GLCLUC grids are distinguished from the two registration reads; planning record v2 is written; site-card links are
   checked after extraction.
8. The strategist's audit CSV is a cross-check only, compared after the independent computation.

## 3. Part B — state engine
- SQLite + Python standard library (`ecoresolve.state.store`). Evidence is append-only (triggers block UPDATE and
  DELETE), ids are content hashes, every import attempt is logged in `arrivals`, malformed or out-of-scope records are
  quarantined, duplicates are idempotent, snapshots are immutable and content-hashed, migrations are versioned.
- Streams: `map`, `monitoring`, `decision`, `field` (sandbox only), `retrospective_label`.
- **Replay stages** (39, total order): `S00_archive`; `M2020-01` … `M2022-12` (Landsat month visible at month end — a
  replay convention, true release lag unknown); `A_design_maps` (GLCLUC 2020 and WorldCover 2020 in hand; release dates
  not verified, so the stage is placed after the monitoring window and no 2020-dated view ever contains a map merely
  labelled 2020); `B_wc2021` (WorldCover 2021 revealed). `availability_known = 0` for every real record.
- Derived state at stage s uses only evidence whose stage is ≤ s; superseded records are excluded; same-key records with
  different values become an explicit `conflict`, independent of arrival order. A bitemporal view (`upto_seq`) shows
  what had arrived by a given import.
- Unknown values carry a `missing_reason` and are never zero. Field verification stays `unknown`. Synthetic records are
  refused in the real store and allowed only in a sandbox store.

## 4. Part B — monitoring stream (rules frozen here)
- Blocks: all 31 development footprints. Months: 2020-01 … 2022-12. Scenes dated on or after 2023-01-01 never enter.
- Cohort: GLCLUC 2015 trees ≥ 5 m (codes 27–48) on the full 64 × 64 grid (the latest epoch strictly before the series
  start). The cohort is fixed for the whole series.
- Inputs: cached QA-masked Landsat C2 L2 NDVI and NDMI with the published Jensen et al. harmonisation; no local offset,
  no smoothing, no future fit. Monthly composite = per-pixel median of valid scenes.
- Validity: a pixel is valid in a month if both composites are finite. A block-month is **reported** if ≥ 10 cohort
  pixels are valid; otherwise only counts are kept (never imputed). Blocks with < 10 cohort pixels are unavailable.
- Summaries: median and 25th/75th percentiles of NDVI and NDMI over valid cohort pixels; median standardised anomaly
  against a fixed past-only reference (2012-01 … 2019-12, calendar-month pooling, ≥ 4 reference values, spread floor
  0.02); months since the last reported month.
- Use: monitoring context only. No monitoring value enters any selection, ranking or replanning. It is not farm
  management evidence and does not imply condition or health.
- Fallback / companion: the 37 archived Phase-5 M0 rows (10 reported, 27 suppressed), each visible no earlier than its
  follow-up end, labelled RETROSPECTIVE (computed in 2026).
- Demonstrations: snapshots before and after stage A and stage B; one late arrival (B03, 2021-06 held back and imported
  last); one correction (the Phase-5 published 2021 regret record superseded by the Part-A conservative bounds); an
  alternative arrival order must give the same derived state; withholding or perturbing later inputs must not change
  earlier views.

## 5. Part C — one bounded replanning demonstration
- Universe: the 27 eligible blocks; k = 5; same supports. The frozen list is immutable; nothing is reallocated.
- Stage A: rebuild the plan from stage-A evidence only by exact enumeration, and assert that no 2021 field is visible.
  The recorded answer is not read into the solver; it is compared afterwards.
- Stage B: 111 candidates (frozen list + 5 × 22 single replacements). Six losses per set: the four exact design regrets
  and the two conservative (maximum) WorldCover 2021 regrets. Ranking: largest loss, then fewer swaps, then lower mean
  of the six losses, then sorted ids, in exact rationals. Also reported: the 2021-only top five (if identified), the
  latest-map choice and its original-map cost. No tuning; if no change wins, that is reported plainly.
- Sandbox (separate SYNTHETIC database): X05 marked unavailable → feasible one-swap list recomputed → retraction →
  exact restoration verified. One SYNTHETIC field observation changes verification status only in the sandbox.
  Denominators stay the 27-block benchmark. No yields, carbon, survival or benefit.

## 6. Part D and E
Paper-only validation design v2 (no contacts, coordinates, consent, spending or fieldwork; PI ethics, permission and
cost review first), with the comparator counts verified in code. Manuscript draft 2.2 with the updated Appendix C,
leaving prior drafts unchanged.
