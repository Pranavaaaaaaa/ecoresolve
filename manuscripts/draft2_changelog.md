# Manuscript draft 2: change log (2026-12-19)

- **Draft 1:** `manuscripts/landsat_recovery_limits.md`, preserved unchanged.
- **Draft 2:** `manuscripts/landsat_recovery_limits_draft2.md`.
- **Results.** No result was recomputed or changed. Every correction is to reporting, definitions or wording. Every
  value was re-checked against the source file listed in Appendix A.
- **Figures and tables.** The files under `manuscripts/figures/` and `manuscripts/tables/` are unchanged. Only their
  captions changed, in the text.

## Critical
| # | where (draft 1) | draft 1 | draft 2 | verification |
|---|---|---|---|---|
| C1 | Abstract (results), §3.7 estimand | A₂ = "share of P1 pixels with NDMI later by ≥ 2 months" (one-sided) | A₂ = π⁺ − π⁻, **signed**. π⁺ is the share with a definite NDMI-later lag (D_min ≥ 2); π⁻ is the share with a definite NDVI-later lag (D_max ≤ −2). M0 counts definite pixels only, with an identification range [π⁺ − π⁻_hi, π⁺_hi − π⁻]. M2/M3 use posterior probabilities. | `scripts/phase2c_reconcile.py`, `scripts/summarise_revised_h1a.py`, `intervals.classify_lag`; the CSV columns `pi_plus`, `pi_minus`, `A` satisfy A = pi_plus − pi_minus |
| C2 | Abstract, Fig. 2 caption | −0.045 etc. presented as values of the one-sided share | Stated as drought-minus-matched-placebo **contrasts** in signed A₂. The drought-window levels (−0.092 / −0.072 / −0.122) are reported separately. | `matched_drought_minus_placebo.csv`, `methods_on_common_sample.csv` |
| C3 | Abstract, Fig. 3 caption, §3.7 | impact occurrence "in matched non-drought windows"; "with equal exposure and observation counts" | **Not pair-matched**: all eligible windows were used. Exposure = composites onset..onset + 7. Pixels with 4–8 valid composites. Event-balanced = the mean of 20 drought and 18 placebo per-window rates. Re-weighted placebo 7.8% added. Median 6 valid composites in both. | `impact_contrast_comparable_exposure.csv`; `phase2c_reconcile.py` (no pairing in the impact contrast) |
| C4 | §3.4 | L = "the last month known not recovered" | L = 1 + the last valid non-recovered month; U = the first month of the confirmed run. Adjacent-observation example: L = U = t + 1, zero width. Zero width is not precision. | `src/ecoresolve/recovery/intervals.py` |
| C5 | §4.2 | "18,440 pixels, 67 block-window units" | 18,440 = common P1 pixel-windows **before** the unit filter, drought + placebo (15,079 + 3,361). The 67 drought units contain 15,015 pixel-windows (21 blocks, 9 clusters, 9,516 unique pixels). Placebo: 36 units, 3,204 pixel-windows, 2,769 unique pixels. Method-specific counts tabulated. | `methods_on_common_sample.csv`; reconciliation recomputation |

## Sample, units and design
| # | change |
|---|---|
| S1 | "three semi-arid agro-climatic groups" → **three sampling groups**, mapped to **five official zones** (16 / 6 / 4 / 3 / 2; 15 / 6 / 1 / 2 / 2 excluding the 5 ambiguous blocks). |
| S2 | Taluk working links are listed: KGF→Bangarapet, Kamalapur→Kalaburagi, Kurugodu→Ballari, Kanakagiri→Gangavathi and Karatagi→Gangavathi (separately), Kukunoor→Yelburga. That is 6 names and 5 blocks, pending official boundary evidence; no boundary is certified. |
| S3 | The taluk sensitivity is reported for **all** methods and labelled post hoc: M0 −0.0449→−0.072 (99→77 units); **M2 +0.0177→−0.0821 (46→31 units, 13→10 events)**; M3 −0.0205→−0.0316 (71→56, 13→11); hindcast 0.286/0.208→0.282/0.207. Draft 1 reported M0 and the hindcast only. |
| S4 | Placebo matching rule stated exactly: same block, same sensor era (< 2013 vs ≥ 2013), same onset season by construction, follow-up ≥ 12, median valid observations in the first 12 months within ×1.5. Draft 1 said "similar season, sensor era, follow-up, observation count". |
| S5 | Added the M2 leave-one-event and leave-one-placebo ranges and the M3 leave-one-placebo range (from the same CSV). Added "no equivalence margin was pre-specified". |
| S6 | Added all five impact-occurrence exposure rows from the source CSV (26.0 / 7.5% and 30.1 / 8.0% were missing). Per-window maxima named: E201609 Central Dry; P200409 Eastern Dry. |
| S7 | Study period: "1994–2023" → "1994–2023 (outcomes used only through May 2023)". |

## Wording
| # | change |
|---|---|
| W1 | §1 "No geographically or temporally held-out data were opened" and §3.1 "None were opened" → no locked outcome enters any result. The archive was **not untouched**: earlier exposures are quarantined (Limitation 7, reworded). |
| W2 | "Phase 2B, as published" → "as previously reported"; "Correction of a published count" → "previously reported count". "Published" is kept only for the Jensen et al. coefficients, which are published. |
| W3 | Causal or over-general wording removed. §4.3 heading "is drought-specific" → "Joint impact flags are more frequent in drought windows". Discussion "Does drought change whether impacts occur? yes, robustly" → a descriptive association, not a causal attribution. "It is therefore not a drought effect" → "not specific to drought windows". |
| W4 | §4.1: resolution results are properties of these estimators under these simulated conditions, **not** a universal Landsat resolution limit. |
| W5 | §7: pre-specified and post-hoc analyses listed separately. |

## Literature and access
| # | change |
|---|---|
| L1 | **Dou et al. 2024:** abstract → **full text read** (open access, CC BY-NC-ND 4.0; Methods and Results). Method differences listed: VOD/LAI at 0.25°; drought start partly conditioned on the vegetation response; detrending; no censoring; no non-drought controls. Volume 5:725 added. |
| L2 | **Kahveci:** "Kahveci et al.", "metadata only", "greening–moisture" → **Kahveci & Malkoçoğlu (2026)**, EMA 199(1):47, doi 10.1007/s10661-026-16279-w. **Abstract read (PubMed)**, **SAVI and NDMI**, three 3-year summer composites, LISA / spatial error models; full text behind sign-in. |
| L3 | **Kladny:** placeholder title replaced with "Enhanced prediction of vegetation responses to extreme drought using deep learning and Earth observation data", *Ecol. Inform.* 80:102474 (Crossref); repository copy unreachable. |
| L4 | **Anwer:** the baseline-screening result from the abstract is stated (57% near-zero baselines; +80 → +8 days). The cadence comparison is explicitly **unresolved**: not in the abstract, full text 403. Volume 192:115683 added. |
| L5 | **De Vos, Yan:** access failures stated (HTTP 403; login wall). |
| L6 | The "to complete before submission" list is updated. |

## Venue, authorship and AI use
| # | change |
|---|---|
| V1 | Provisional venue IEEE JSTARS. Framing: measurement reliability and reproducible limits. Constraints from the GRSS author page (2026-12-19): abstract 150–250 words, one paragraph, no abbreviations; double column; IEEE style; ORCID; fully open access with an APC of US $1,800 (for the PI to decide). |
| V2 | A JSTARS-form abstract (233 words, one paragraph, no abbreviations) is added; the structured summary is retained for internal review. |
| V3 | Authors, order, affiliations, funding and submission approval are left **unassigned**. |
| V4 | Appendix B (human contribution checklist) and Appendix C (draft AI-use statement) added for PI review. The GRSS page states no AI policy; the IEEE policy is to be checked before submission. |
| V5 | Appendix A provenance: "Phase-3 commit (see handover)" → `f44a752` (taluk sensitivity; D-035 errata). New rows added for the signed A₂ definition, the interval convention, the common-sample counts and the JSTARS constraints. |
| V6 | The Phase-4 replication outcome is mentioned only as out of scope (INCONCLUSIVE, coverage failure). Nothing from Phase 3 or 4 enters the paper's results. |

## Draft 2.1 (2026-12-19, Phase 5; dated amendments, draft 2 preserved unchanged)
1. **§2 Anwer et al. 2026.**
   - Added the strategist-supplied notes, marked "externally supplied, not read by us": 8-day GOSIF vs 16-day matched
     cadence; paired median GOSIF − NDVI difference −8 → +64 days; distinct from the dry-quartile baseline screen
     (+80 → +8); survival analyses.
   - Removed the implication that our cadence, ordering or censoring handling is new on its own.
   - Distinguished screening near-zero baselines (theirs) from flooring a scale estimate (ours).
2. **§2 De Vos et al. 2025.** Their 2021-2022 temporal validation (externally supplied) is kept separate from geographic
   confirmation.
3. **§2 Yan 2025 and Kladny 2024.** Added the public USGS record and the publisher route; both returned HTTP 403 to our
   requests on 2026-12-19. Access levels unchanged (metadata; abstract).
4. **§4.2.** "193 pairs / 99 units" is now labelled M0, with the method-specific counts M2 83 / 46 and M3 150 / 71
   (all 13 events, 9 clusters).
5. **Appendix C replaced** by a section-by-section acknowledgements proposal, checked against the IEEE Author Center
   policy page (read 2026-12-19).
   - It covers Claude Code, plus ChatGPT/Codex via the strategist's briefs (to be confirmed by the PI).
   - It marks frozen, exploratory and post-hoc status per section, and asserts no unverified human action.
6. **Header.** In a clean journal copy, the draft history and the appendices for the PI move out of the scientific text.
7. **Unchanged.** The signed A₂ correction (draft 2) and every number.

# Draft 2.2 (2026-12-19, Phase 6; `manuscripts/landsat_recovery_limits_draft2_2.md`; draft 2.1 unchanged)

| # | change | source |
|---|---|---|
| C1 | Header: draft 2.2 note; drafts 1, 2 and 2.1 preserved; the Phase 5–6 planning study is stated to be separate from this paper. | Phase-6 brief, Part E |
| C2 | Appendix C, systems: the OpenAI assistant's role as stated in the Phase-6 brief (generated the Phase 4–6 briefs; reviewed analyses and recalculated selected diagnostics; identified errors incl. the signed A₂ definition; supplied the Anwer and De Vos notes; audited the Phase-5 tables; did not run the repository or perform human verification). | Phase-6 brief, Part E |
| C3 | Appendix C, table: §2, §3.7, §4.2 and the taluk sensitivity marked "incorporated, supported" (re-derived from saved files). | repository records |
| C4 | Appendix C: analyses outside the manuscript (Phase-5 prioritisation, Phase-6 regret correction, state engine) listed separately and not disclosed as paper content. | Phase-6 brief, Part E |
| C5 | Proposed acknowledgement text no longer implies a separate human methodological reviewer; Phase 0–3 brief origin, human-written parts, model versions, authors' checks, author order, funding and submission left to the PI. | Phase-6 brief, Part E |

No scientific text, number, figure or table changed.
