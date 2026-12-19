# Phase 6: field-validation design v2 (PAPER ONLY — not authorised)

Date: 2026-12-19. Supersedes the design in `research/phase5_validation_design.md` (kept unchanged) for review purposes.

**Status.** Nothing in this document has been carried out or is to be carried out without separate PI approval. That
approval comes after the PI's review of ethics, permissions (land access, any institutional review) and costs. No
contact, recruitment, visit coordinates, consent material, spending or fieldwork has been prepared or requested. No
point coordinates are generated here.

## 1. Counts (verified in code from `per_block_design.csv`)

| Group (Phase-5 sampling group) | Eligible | Shortlist | Ambiguous-taluk (excluded) | Comparators left |
|---|---|---|---|---|
| Eastern dry (`dev_eastern_dry`) | 12 | 2 (B03, X17) | 1 (B01) | **9** (B00 B02 B04 B05 B06 B08 B09 B10 X18) |
| Central dry (`dev_central_dry`) | 6 | 3 (X05, X06, X07) | 0 | **3** (X02 X03 X04) |
| North-eastern dry (`dev_ne_dry`) | 9 | 0 | 4 (X11 X12 X15 X16) | **5** (X08 X09 X10 X13 X14) |
| Total | 27 | 5 | 5 | **17** |

The groups are the Phase-5 sampling groups. The official agro-climatic zone mapping (Phase 2C) places two
"central" blocks in the Eastern Dry zone. These labels are design strata, not claims about zones.

## 2. Why the Phase-5 design targets a restricted population

The Phase-5 draft drew 5 comparators "in proportion to the shortlist", which is 2 Eastern + 3 Central + 0 North-eastern.
- **Central:** all 3 comparators are forced in (inclusion probability 1). This is a census, not a sample.
- **Eastern:** 2 of 9, one of C(9,2) = 36 equally likely draws (inclusion probability 2/9 each).
- **North-eastern:** inclusion probability **0**. Those 5 blocks (including X08 and X13, see §8) can never be observed.
So the Phase-5 contrast estimates the difference between the shortlist and a **group-reweighted comparator mean over
Eastern and Central non-shortlisted, non-ambiguous blocks only**. It says nothing about the north-eastern group or the
full eligible set.

The shortlist is **deterministic** (exact minimax on two maps). An unrestricted permutation of arm labels assumes both
arms are exchangeable draws from one population. That does not reproduce how the shortlist was selected, so the Phase-5
"block-level permutation interval" is withdrawn.

## 3. Design A — restricted target (the Phase-5 draw, analysed correctly)

- **Target contrast.** θ_A = ȳ_S − [0.4 · Ȳ_E + 0.6 · Ȳ_C].
  - ȳ_S is the mean endpoint over the 5 shortlist blocks (fixed; every block observed).
  - Ȳ_E is the mean over the 9 Eastern comparators; Ȳ_C is the mean over the 3 Central comparators.
  - The weights 0.4 and 0.6 match the shortlist's group mix (2/5, 3/5).
- **Estimator.** θ̂_A = ȳ_S − [0.4 · ȳ_E,drawn + 0.6 · ȳ_C]. Here ȳ_E,drawn is the mean of the 2 drawn Eastern blocks
  (design-unbiased under simple random sampling without replacement), and ȳ_C is the census of the 3 Central blocks.
- **Uncertainty under the actual draw.**
  - Between-block (comparator only): Var = 0.16 · (1 − 2/9) · S²_E / 2, with finite-population correction. With 2
    drawn blocks S²_E has 1 degree of freedom, so this variance is shown but not used for a test. Central and shortlist
    blocks contribute no between-block sampling variance, because both are fixed.
  - Within-block: from the point sample in each block (§5), combined across blocks with the weights above.
  - Report the estimate, both variance parts and all block-level values. No p-value.

## 4. Design B — probability sample of the broader eligible set (alternative; also not authorised)

- **Target.** θ_B = ȳ_S − Ȳ_N, where Ȳ_N is the mean over **all 22 non-shortlisted eligible blocks**. Ambiguous-taluk
  blocks are included because the endpoint does not depend on zone assignment; they are flagged for a sensitivity
  analysis.
- **Draw (example allocation, 6 blocks; to be fixed with a seed before any visit).**

  | Stratum | N_h | n_h | Inclusion probability | Weight N_h / n_h |
  |---|---|---|---|---|
  | Eastern (non-shortlist, incl. B01) | 10 | 2 | 0.20 | 5.0 |
  | Central (non-shortlist) | 3 | 2 | 0.667 | 1.5 |
  | North-eastern (all) | 9 | 2 | 0.222 | 4.5 |

- **Estimator.** The stratified (Horvitz–Thompson) mean Ȳ̂_N = Σ_h (N_h/22) · ȳ_h. Its variance is
  Σ_h (N_h/22)² (1 − n_h/N_h) s²_h / n_h, with 1 degree of freedom per stratum, so it is again descriptive.
- **Sensitivity analyses.** Without ambiguous blocks; with a Neyman-type allocation if the PI funds more blocks.
- Every eligible block has a known, positive inclusion probability, so this design can describe the eligible set. It
  still cannot extrapolate beyond the 27 development blocks.

## 5. Within-block sampling and spatial support

- **Support.** The observation unit is a 30 m cell (one Landsat/GLCLUC pixel, the map grid), plus a 60 m-radius ring
  matching the 60 m proximity definition. Observers record crop and woody-perennial presence separately for the cell and
  the ring.
- **Two-phase point design** (map classes from each product's own rasters; inclusion probabilities recorded per point):
  1. a spatially balanced sample over the **whole** scored interior (n points, proposed 30), independent of every map;
  2. a supplementary sample inside each product's mapped-positive (opportunity) pixels (m points per product).
- **Interpretation.**
  - Points drawn only from mapped positives estimate **positive predictive value** (PPV) for that product, and nothing
    more.
  - Classification accuracy, sensitivity and negative predictive value need the independent sample from phase 1, which
    includes mapped-negative pixels. Combine the two phases only with their inclusion weights.
- No coordinates are produced in this document.

## 6. Endpoints, management evidence and adjudication

- **Primary endpoint** (block mean over phase-1 points): "crop and woody perennials co-occur **and** show observable
  management cues". Allowed answers are yes / no / **cannot tell**.
- **Management cues** (form check-list; an observed cue, not an inference about intent): regular spacing or rows;
  boundary or bund lines of trees; signs of pruning or lopping; tree guards or irrigation fixtures serving the trees.
  The design does not identify natural versus planted origin or species requirements.
- **Secondary endpoints.** Co-occurrence regardless of cues; PPV per product (from phase 2); evidence of recent clearing
  or planting since about 2020 (a separate item).
- **Blinded adjudication.**
  - Observers see coordinates and the blank form only: no arm, no map class, no rank.
  - Two observers record each point independently.
  - Disagreements go to a third adjudicator who is also blind to arm and map class.
  - Agreement before adjudication is reported.

## 7. Missing data, access failures and "cannot tell"

- **Recording.** Every access failure (no permission, unsafe, no route, refused) is recorded with its reason. No
  replacement block is drawn. Points may be replaced only from a pre-drawn, ordered reserve list for that block, and
  every replacement is reported.
- **Denominators.** Report attempted, accessed, "cannot tell" and classified points for each block.
- **Sensitivity.** Report three versions: "cannot tell" excluded, "cannot tell" = no, and "cannot tell" = yes (worst/best
  bounds). Treat unvisited blocks the same way at block level.

## 8. Optional note: map disagreements (no change to the arms, no added visits)

- **X17 vs X08.** GLCLUC favours X17 (60 m opportunity 4.32 vs 1.89 ha); WorldCover 2020 favours X08 (10.44 vs 6.84 ha).
  - The WC2020-only list contains X08 instead of X17. Under design A, X08 (north-eastern) has inclusion probability 0.
  - Under design B it is reached only if drawn (probability 2/9).
- **X05 vs X13 (WorldCover 2021 update).** X13 has zero GLCLUC opportunity and no GLCLUC-2015 tall-tree cohort, but enters
  the identified 2021 top five.
  - If X13 is drawn under design B, its phase-2 PPV sample for WorldCover 2021 describes that update. Otherwise the
    question stays open.
  - Neither case is a reason to visit a block on purpose. Any purposive visit would need its own protocol and would be
    reported separately from both designs.

## 9. Present-day usefulness versus historical map accuracy

A visit in 2027 or later observes the landscape at the time of the visit. Planning maps refer to 2016–2021, so:
- **Present-day survey usefulness.** Does the list point to blocks where managed crop–tree systems are found now? This
  is the primary interpretation.
- **Historical map accuracy.** Was the 2020 or 2021 map right then? This is **not** identifiable from a later visit
  without dated evidence. The recent-change item (§6) is descriptive only.

## 10. Data protection

- **No personal data.** Record no names, phone numbers, parcel numbers or images of people; use reviewer codes only.
- **Release.** No point-level data is released without PI approval.
- **Consent.** Land-holder consent procedures and any ethics review are for the PI to decide, before anything else.
