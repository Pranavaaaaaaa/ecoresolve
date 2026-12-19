# Phase 6 results: landscape-state engine, temporal replay and one bounded replanning demonstration

Date: 2026-12-19.
- **Protocol:** `research/phase6_protocol.md`, frozen at commit `b9c1b01` before any result below.
- **Nature:** retrospective and exploratory. This is a historical replay of evidence for a planning prototype, not an
  operational digital twin. No novelty is claimed.
- **Scripts:** `scripts/phase6_build_evidence.py`, `scripts/phase6_replay.py`. Library: `src/ecoresolve/state/`.

## 1. Which streams used what (direct statement)

| Stream | Records | What it is | Real / retrospective / missing / synthetic |
|---|---|---|---|
| `map` | 248 | Eligibility, support and crop–tree proximity for all 31 blocks (GLCLUC 2020, WorldCover 2020 v100; WorldCover 2021 v200 as integer intervals) | **Real** Phase-5 records (hash-verified). The 2021 unknown tie labels are kept as intervals: 280 px at 60 m and 902 px at 120 m stay unknown, never zero. |
| `monitoring` | 7,812 (7,805 + 7 late) | Monthly 2020-01 … 2022-12 woody-cohort summaries for 31 blocks | **Real** cached Landsat C2 L2, computed in Phase 6 under frozen rules. 294 of 1,116 block-months are **missing**: 180 have no cohort and 114 have fewer than 10 valid pixels. |
| `retrospective_label` | 111 | The 37 archived Phase-5 M0 joint-flag rows (10 reported, 27 suppressed) × 3 variables | **Retrospective** labels computed in 2026. Each is visible no earlier than its follow-up end. The suppressed rows keep their suppression reason. No monthly series was invented from them. |
| `decision` | 29 + 2 corrections | The frozen k = 5 plan (27 indicators) and the published Phase-5 2021 regret supplement, superseded by the Part-A conservative bounds | **Real** records of past decisions; the corrections are dated Phase-6 records. |
| `field` | 0 in the real store | — | Field verification is **unknown** for every block. One **SYNTHETIC** field record exists only in the sandbox store. |
| sandbox constraint | 2 | X05 "unavailable", then retracted | **SYNTHETIC**; sandbox only; never exported. |

## 2. State engine

- **Store.** SQLite with two versioned migrations.
  - Append-only evidence: SQLite triggers block every UPDATE and DELETE on evidence, the arrival log and snapshots.
  - Content-hash ids. Every import attempt is logged.
- **Stages.** 39 explicit replay stages:
  - `S00_archive`;
  - `M2020-01` … `M2022-12` (visible at month end; a replay convention, because the true release lag is unknown);
  - `A_design_maps`;
  - `B_wc2021`.
  The map stages carry `availability_known = 0`. They are placed after the monitoring window, so no 2020-dated view
  ever contains a map merely labelled 2020.
- **Demonstrations** (`data/processed/phase6/replay_results.json`):

| Check | Result |
|---|---|
| Duplicate import of `map.jsonl` | 248 duplicates, 0 new rows (idempotent) |
| Quarantine | 8 / 8 bad records held with reasons: international-style id, locked-district id, outcome dated 2023-03, synthetic record in the real store, field record in the real store, missing provenance, non-numeric value, unknown value with no reason |
| Different arrival order (seeded shuffle of all 8,209 records) | Same derived-state hash at all 8 checked stages; the audit trails differ |
| Withholding, or perturbing, every input after M2021-06 | Views at S00, M2020-12 and M2021-06 unchanged (hash-equal) |
| Late arrival (B03, 2021-06, imported last) | As known before the import: 0 rows for that month; as known after: 7 rows |
| Correction | Stage-B view before the correction import shows the published 2021 values (`as_published`, 10.36–11.16 % / 10.42–11.76 %). After it, they are superseded by the conservative bounds (9.68–11.85 % / 9.71–12.49 %). The stored earlier snapshot still holds the published values. |
| Before / after a new map | M2022-12 → A: 213 facts added, 0 changed. A → B: 64 added (2021 intervals, 31 × 2; the corrected regret records, 2), 0 changed |
| Synthetic rows in the real store | 0 |

- **Snapshots.** Content hashes: A_design_maps `1bdc33a4…`, B_wc2021 `08b86e6f…`. They are identical across reruns and
  between the script and the command-line route.
- **Exports** (`data/processed/phase6/export/`):
  - `state_*.json` and `blocks_*.geojson`: EPSG:4326 block polygons of 1.92 km, with the UTM origin in properties;
  - a JSON Schema for evidence records.
  - Aggregate block footprints only.
- **Example timeline for B03.** `data/processed/phase6/replay_timeline_B03.csv`:

| Stage | Retrospective labels | Monitoring months | Map scenarios | Planned visit | Field |
|---|---|---|---|---|---|
| S00_archive | 12 | 0 | — | — | unknown |
| M2020-06 | 12 | 6 | — | — | unknown |
| M2021-06 | 15 | 18 | — | — | unknown |
| M2022-12 | 15 | 36 | — | — | unknown |
| A_design_maps | 15 | 36 | GLCLUC and WC2020 at 60 m and 120 m | 1 | unknown |
| B_wc2021 | 15 | 36 | + WC2021 60 m and 120 m (intervals) | 1 | unknown |

## 3. Monitoring stream (real cached Landsat; rules frozen before computing)

- **Reconstructibility.** 822 of 1,116 block-months are reported (73.7 %). Among the 26 blocks with ≥ 10 cohort pixels,
  87.8 % of their block-months are reported.
  - X04, X13, X14 and X15 have **no** GLCLUC-2015 tall-tree pixels, and X12 has 9. Their series are unavailable, not
    zero.
  - **X13, which enters the 2021 top five, has no monitoring cohort at all.**
- **Seasonality of reportability.** The reported share falls in the monsoon months: June 0.68, July 0.54, August 0.55
  (January–May 0.82–0.84).
- **Frozen list.** Reported months out of 36: B03 35, X05 29 (cohort of 17 px), X06 31, X07 33, X17 32. The maximum gap
  since the last reported month is ≤ 4 months for every block on the list. See `reports/phase6/fig_monitoring_shortlist.png`.
- **Anomalies.**
  - Median standardised anomalies over reported block-months are positive in every year: NDVI +0.87 / +1.21 / +1.26 and
    NDMI +0.84 / +1.20 / +1.10 for 2020 / 2021 / 2022, against the fixed 2012–2019 reference.
  - This is **not interpreted**. The window includes wetter years, a different sensor mix (Landsat 7, 8 and 9; Landsat 9
    from late 2021; Landsat 7 on a drifting orbit) and no trend term. Unsmoothed single-month dips (for example X07,
    2022-08) are not screened beyond QA masks.
- **Use.** Monitoring is context only. It never entered selection or replanning, it is not farm-management evidence, and
  it does not imply that any block is healthy. A tall-tree statistic does not change the crop–tree ranking.

## 4. Bounded replanning (Part C)

- **Stage A (GLCLUC 2020 + WorldCover 2020 only).**
  - The 27-block universe and the four design scenarios were read from the stage-A snapshot.
  - No 2021 field or rank was visible; this was asserted in code.
  - Exact enumeration reproduces the recorded plan: B03 X05 X06 X07 X17, 65/1463 = 4.44 %, unique; runner-up 6.80 %.
  - The recorded answer was compared only after solving.
- **Stage B (WorldCover 2021 revealed, unknowns kept).** 111 candidates: the frozen list and 5 × 22 single replacements.
  - Six losses per candidate: four exact design regrets and two conservative (maximum) 2021 regrets.
  - Full table: `data/processed/phase6/partC_111_alternatives.csv`. Figure: `reports/phase6/fig_111_alternatives.png`.

| Decision | Blocks | Design regrets 60/120 m, GLCLUC · WC2020 (%) | 2021 regret box 60 / 120 m (%) | Largest of six |
|---|---|---|---|---|
| **Hedged choice = no change (rank 1 of 111)** | B03 X05 X06 X07 X17 | 0.00 / 3.12 · 3.18 / 4.44 | 9.68–11.85 / 9.71–12.49 | **12.49 %** (binding: 2021, 120 m) |
| Follow the latest map (rank 2) | B03 X06 X07 **X13** X17 | 13.45 / **15.58** · 13.05 / 15.38 | 0 / 0 (2021-optimal for every completion) | 15.58 % (binding: GLCLUC, 120 m) |
| Next best swaps (ranks 3–5) | X05 → X14 / X15 / X16 | — | — | 15.58 / 15.68 / 16.47 % |

Ranks 2 and 3 tie exactly on the largest loss (31/199). The tie is broken by the lower mean loss: 9.58 % for X13
against 11.68 % for X14.

- **The best decision is no change.** Following the latest map removes all 2021 regret, but costs up to 15.58 % against
  the original design maps: X13 has zero GLCLUC opportunity and 1.80 ha in WorldCover 2020. Keeping the list costs at
  most 12.49 % against the 2021 map.
- **Under this conservative criterion, keeping the list is preferred.** That is a planning preference over these six
  losses, not a probability or a cost model. Nothing was tuned; the ranking rule was frozen at `b9c1b01`.
- **Hectares, frozen list.**
  - Design maps: GLCLUC 26.1 / 86.8 ha and WorldCover 2020 109.5 / 251.6 ha (60 / 120 m).
  - WorldCover 2021: 153.3–160.4 ha at 60 m and 326.7–347.5 ha at 120 m.
- **Sandbox (SYNTHETIC, separate database; denominators stay the original 27-block benchmark).**
  - **X05 unavailable.** 22 feasible single replacements remain. The best is X05 → X13 at 15.58 %, tied on the maximum
    with X05 → X14 and broken by the lower mean loss.
  - **Retraction.** The 111-row ranking is restored exactly.
  - **Synthetic field record for X06.** Verification status in the sandbox becomes `SYNTHETIC verified`. It stays
    `unknown` in the real store, and the ranking does not change.
- Nothing was reallocated, no field instruction exists, and no yield, carbon, survival or benefit is computed.

## 5. Phase-6 tests

42 tests in `tests/test_phase6_regret_bounds.py` and `tests/test_phase6_state.py`. Full suite: see
`reports/phase6_test_report.md`.


---
**Dated addendum, 2026-12-19 (Phase 7).** Wording corrections to this document are recorded in `reports/phase7_errata_addendum.md` (P7-E1 shuffle count 8,202, not 8,209; P7-E2 four zero-cohort blocks plus X12 with an insufficient cohort, not five without a cohort; P7-E3 meaning of `months_since_last_reportable`; P7-E4 post-hoc separation statement; P7-E5 dates). The text above is kept unchanged.
