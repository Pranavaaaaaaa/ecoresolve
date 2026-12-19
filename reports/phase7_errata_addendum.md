# Phase 7 errata addendum to the Phase 6 reports (dated 2026-12-19)

This addendum corrects wording in the Phase 6 reports. The original files are kept unchanged and receive only a dated
pointer to this page. No number used by a decision changes. Evidence: `reports/phase7_input_audit.md`.

## P7-E1. Shuffle count: 8,209 → 8,202

- **Where:** `reports/phase6_results.md`, order-invariance paragraph, "seeded shuffle of all 8,209 records".
- **Correct:** 8,202 evidence rows (six files, including the 7 late B03 rows).
- **Related quantities:**
  - The real store recorded 8,458 import attempts (8,202 inserted, 248 duplicates, 8 quarantined).
  - Stage B shows 8,202 evidence rows and 8,200 active facts after 2 supersessions.
- **Wider check:** order and cutoff checks now cover all 39 stages, not the earlier 8 key stages. Order is invariant at
  39/39 stages for each of 3 seeds. Cutoff: 38/38 stages are unchanged when later inputs are withheld and 38/38 when
  they are perturbed.

## P7-E2. Monitoring wording: four zero-cohort blocks, not five

- **Where:** `reports/phase6_verdict.md`, `reports/phase6_results.md`, `RESEARCH_HANDOVER_phase6.md` ("five blocks,
  including X13, have no tall-tree cohort"; "294 block-months missing (180 have no cohort…)").
- **Correct:**
  - **Zero-cohort blocks (4):** X04, X13, X14, X15.
  - **Insufficient cohort:** X12 has 9 cohort pixels, below the minimum of 10. It is insufficient, not absent.
  - Five blocks are below the minimum in total.
- **Block-month breakdown:** of 1,116 block-months, 822 are reportable. Of the 294 that are not:
  - 180 are below the cohort threshold (144 zero-cohort + 36 for X12);
  - 114 have fewer than 10 valid pixels although the cohort is large enough.
- **Visible is not reportable:** X13 has 36 visible rows and 0 reportable.

## P7-E3. Meaning of `months_since_last_reportable`

- **Meaning:** the archived field counts back to the **previous** reportable month and does not count the current
  month.
  - It is 1 in every row that follows a reportable month (799/799) and never 0, including in reportable months.
  - It is null for the 180 never-reportable rows.
- **Labels from now on:**
  - "Months since the previous reportable month" for the archived value.
  - "Age of the latest reportable value" for a derived inclusive age (0 when the current month is reportable). The
    application shows both.
- **Display rules:**
  - Never-reportable stays unknown.
  - Suppressed values are not drawn as zeros and gaps are not interpolated.
  - The 37 retrospective labels (10 reported, 27 suppressed) stay separate from monthly monitoring.

## P7-E4. Separation statement (new post-hoc audit; adds to Phase 6, corrects nothing)

- **Keep plan:** six-loss upper bound 259/2074 = 12.4879%.
- **Lowest one-swap lower bound:** 649/4276 = 15.1777% (X05 → X16).
- **Separation:** 2.6898 pp, so no completion of the 2021 labels makes any swap better than keeping.
- **Not the runner-up:** X05 → X16 is the separation comparator only. The best conservative swap remains X05 → X13
  (15.5779%), tied on the maximum with X05 → X14, which loses on the mean.
- **Status:** this statement was derived after the Phase 6 freeze and is labelled post hoc.

## P7-E5. Dates

- **Four kinds of date:** observation period, publication date, project acquisition and replay order are recorded
  separately in `reports/phase7_input_audit.md` §5.
- **Publication dates:** the WorldCover publication dates (v100 2021-10-20, Zenodo 5571936; v200 2022-10-28, Zenodo
  7254221) are strategist-supplied and were not fetched in this offline phase.
- **Unverified:** the GLCLUC v2 release date.
- **Unchanged:** `availability_known` stays 0 and the snapshot order is unchanged.
