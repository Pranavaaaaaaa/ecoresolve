# Draft 3 changelog (from draft 2.2)

*2026-12-19. Draft 3 is `manuscripts/landsat_recovery_limits_draft3.md`; draft 2.2 and every earlier draft are kept
unchanged. The research question, data, methods, estimands and every reported value are unchanged; no analysis was
rerun. Every number was re-read from its source file (`manuscripts/draft3_evidence_table.md`).*

## Requested by the Phase-8 brief
| # | change | where |
|---|---|---|
| 1 | **Signed contrast separated from the unmatched impact comparison.** The abstract now introduces the 21.7% vs 5.8% result with "Separately, in an unmatched comparison"; §3.7 describes it as a different estimand outside the matched design, with no interval; §4.3 is retitled "Impact occurrence: an unmatched comparison" and opens by stating that the estimand differs from §4.2; Fig. 3's caption says it is not a contrast of the Fig. 2 estimand; the Discussion labels the 21.7% vs 5.8% figure "unmatched". | Abstract, §3.7, §4.2 title, §4.3, Fig. 3, §6 |
| 2 | **Limited resolution distinguished from zero lag.** New abstract sentence ("Because short lags could not be resolved, this is not evidence that the two indices recover at the same time"); §4.1 reading paragraph renamed "limited resolution, not zero lag"; §4.2 reading cites §4.1; new Limitation 3; Discussion answer "not resolvable here, not no difference". | Abstract, §4.1, §4.2, §5, §6 |
| 3 | **Abstract recounted** by script: one paragraph, 240 words (draft 2.2: 233). The block-mean trajectory sentence was dropped from the abstract to make room; it remains in §4.4. | Abstract |
| 4 | **Internal workflow narration removed** from the paper body: the draft-history note; "Draft 1 described …" and "Draft 2 quoted …" correction notes (§3.4, §3.7, §4.2); "the Phase-2B report gave 11,760" note (§3.4; replaced by the correct count with its window scope); the generator off-by-one note (§3.6); "reported in Phase 2B" (§4.2); "Phase-1 site medians and Phase-2 sensor pairs" (Limitation 7, now "earlier exploratory work"); the structured summary for internal review; the venue and APC block; the "Not included" block on the separate international studies; access-level narration with HTTP codes and dates (moved to the evidence table); Appendix A (moved to the evidence table); Appendix B (moved to the PI checklist). The correction history remains in `manuscripts/draft2_changelog.md` and this file. | throughout |
| 5 | **Externally supplied, unread notes removed from claims.** Draft 2.2 §2 reported notes on Anwer et al. (cadence, survival analyses) and De Vos et al. (temporal validation years) that we had not read in the source. Draft 3 states only what the abstracts say, and keeps the conservative statement that cadence handling, ordering and censoring are not claimed as new. The comparison of De Vos's temporal hold-out with the separate geographic replication study was removed, because that study is not part of this paper. | §2 |
| 6 | **Signs, denominators, uncertainty types, dates and matched counts verified** against the source files (evidence table). Additions from that check: | |
| 6a | Interval type named everywhere: "cluster × block (pigeonhole) bootstrap 95%" (the reconcile script's method); M0 identification ranges labelled as such. | §3.7, §4.2, Fig. 2 |
| 6b | **M2 sign depends on weighting.** The source file also holds unit-mean contrasts (M0 −0.050, M2 −0.033, M3 −0.049). M2 is +0.018 event-balanced but −0.033 unit-mean; draft 3 reports this (labelled post hoc) and says the M2 sign is not determined. | §4.2, §7 |
| 6c | **Uncertainty for M2/M3 levels.** Table 3 now gives the bootstrap intervals for M2 and M3 levels from the source file. The M3 drought-window level interval excludes zero (−0.240 to −0.024 native; −0.253 to −0.013 common), while the M3 placebo level is similar (−0.138); draft 3 states that a level excluding zero is not a drought-specific result. | §4.2 |
| 6d | Censored count scope: "4,689 ... over all 22 drought windows" (draft 2.2 said "all windows"). | §3.4 |
| 6e | Hindcast H0 0.286: confirmed as the 22 comparable block-events value (0.2861); the all-scored value 0.2867 would round to 0.287. Noted in the evidence table; text unchanged. | §4.5 |
| 6f | M2 leave-one-out ranges moved into the contrast table (were in a paragraph below it). | §4.2 |
| 7 | **Engineering and application results kept out.** Nothing from the survey-planning application (Phases 5–8) appears in the paper body; Appendix C mentions the Phase-8 brief only to separate it from the paper. | §1–§7, Appendix C |
| 8 | **Appendix C kept provisional**, with one new row on the draft-3 corrections requested through the brief, and a pointer to the project contribution log. Its facts remain for the PI to confirm. | Appendix C |

## Wording
- "locked" regions and period → "reserved for later testing" (same sets).
- "Recovery forecasting remains a future question" → "remains an open question".
- CONUS → "the conterminous United States".
- Journal name of Khalil 2026 written in full.
- Reference list: access-level brackets removed from the list (kept in the evidence table); no citation detail was added
  or changed. Missing details are listed in `reports/phase8_pi_checklist.md`.
