# Phase 6 verdict (one page) — 2026-12-19

**Overall.** All Phase-6 deliverables are complete; the phase stopped at its boundary. Every result is retrospective and
exploratory, on 31 Karnataka development blocks.
- The strategist's regret correction is **confirmed independently**: 48 of 48 audit rows reproduced from the original
  tables with exact arithmetic.
- The Phase-5 decision is reproducible from the evidence store alone.
- With WorldCover 2021 revealed, the conservative replanning criterion **keeps the frozen list unchanged**.

**Part A — correction (dated errata; the Phase-5 run is unchanged).**
- **Integrity.** All 42 ZIP entries match; the frozen hash is reproduced.
- **Enumeration.** All 80,730 sets: unique winner B03 X05 X06 X07 X17 (65/1463 = 4.44 %); runner-up B03 X06 X07 X08 X17
  (6.80 %).
- **No distinctive gain at k = 5.** GLCLUC-only (60 m) and the normalised mean give the same list.
- **Phase-5 2021 "bounds" relabelled.** They were all-low / all-high **scenarios**, which do not bracket regret.
- **Conservative box bounds added** (exact over per-block intervals; not confidence intervals). k = 5 minimax:
  9.68–11.85 % (60 m) and 9.71–12.49 % (120 m). WC-2020-only: 18.55–21.06 % and 18.69–21.83 %.
- **Ordering claims.** All Phase-5 ordering claims hold under direct pairwise comparison in the main universe. In the
  taluk universe at k = 8, minimax vs normalised mean is undetermined at 120 m.
- **2021 top five.** {B03, X06, X07, X13, X17} is identified for every completion at both radii (284 > 222 px;
  669 > 571 px), so the X05 → X13 swap holds for this product only.
  - The year and the algorithm changed together, so no cause is identified; the status stays INCOMPLETE.
  - At k = 8 the 2021 top eight is identified at 120 m but not at 60 m.
- **Lineage corrected.** Per-block STAC items are traced; the GLCLUC reads were registration checks; planning record v2
  is written.
- **Broken card links** in the Phase-5 ZIP are documented and fixed in the Phase-6 ZIP.
- **Taluk-restriction claim corrected.** At k = 8, X10 dropped while still eligible.

**Part B — landscape-state engine (works locally; not an operational digital twin).**
- **Store.** SQLite append-only store, with 5 streams and 39 explicit replay stages, and a CLI with init, import,
  replay, inspect, compare, simulate and export. JSON and GeoJSON exports have a schema.
- **Behaviour checks** — all passed: idempotent imports; 8 of 8 bad records quarantined; arrival-order invariance;
  earlier views protected from withheld or perturbed later inputs; bitemporal late arrival; non-destructive correction.
- **Monitoring.** 822 of 1,116 block-months are reportable from real cached Landsat. Monsoon months are the weakest.
  - Five blocks have no tall-tree cohort, including X13.
  - The archived 37 retrospective rows are replayed at their follow-up end.

**Part C — one bounded replanning demonstration.**
- **Stage A** reproduces the plan exactly, with no 2021 evidence visible.
- **Stage B** (111 candidates, six conservative losses). The best decision is **no change**: largest loss 12.49 %, set
  by WorldCover 2021 at 120 m.
  - Following the latest map (X05 → X13) removes all 2021 regret but costs 15.58 % against the original maps (rank 2).
  - This is a planning preference, not a probability or cost.
- **SYNTHETIC sandbox.** With X05 unavailable, the best feasible swap is X13 (15.58 %); the retraction restores the
  ranking exactly. A synthetic field record changes only the sandbox verification status.

**Part D — validation design v2 (paper only).**
- **Counts verified.** The Phase-5 matched draw targets a restricted population: Central is a census, Eastern is 2 of 9,
  and North-eastern has inclusion probability 0.
- **Permutation interval withdrawn.** The shortlist is deterministic.
- **Designs.** A correctly analysed restricted design and a stratified probability design over all 22 non-shortlisted
  eligible blocks are specified. Neither is authorised to run.

**Part E.** Manuscript draft 2.2: Appendix C only, using the OpenAI-assistant facts from the brief. Drafts 1, 2 and 2.1
are preserved, and the scientific text is byte-identical to draft 2.1.

**Streams.**
- Real: maps, monitoring, decisions.
- Retrospective: the 37 archived label rows.
- Missing: 294 block-months and all field verification.
- Synthetic: sandbox only; 0 synthetic rows in the real store.

**Tests.** 245 passed, 1 skipped.

**Boundary.** No push, publication, spending, accounts, contacts, field instructions or network acquisition. Phase 7 was
not started.


---
**Dated addendum, 2026-12-19 (Phase 7).** Wording corrections to this document are recorded in `reports/phase7_errata_addendum.md` (P7-E1 shuffle count 8,202, not 8,209; P7-E2 four zero-cohort blocks plus X12 with an insufficient cohort, not five without a cohort; P7-E3 meaning of `months_since_last_reportable`; P7-E4 post-hoc separation statement; P7-E5 dates). The text above is kept unchanged.
