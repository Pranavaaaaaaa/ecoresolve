# Phase 5: draft blinded field-validation design (NOT authorised; no contact, visit or recruitment)

Status: **draft for PI and strategist review only.**
- Nothing here has been carried out.
- Any fieldwork needs separate PI approval, an ethics review where the institution requires it, land-holder consent
  procedures and a budget decision. None of these has been requested.

## 1. Question

Is the frozen shortlist enriched, relative to comparable non-shortlisted blocks, for **deliberately managed tree-crop
systems**, as opposed to **incidental proximity** of mapped cropland and mapped trees?

The endpoint follows the FAO definition: woody perennials and crops "used deliberately on the same parcel of land in
some form of spatial and temporal arrangement". A map cannot observe this endpoint. This is why the Phase-5 target is
called mapped crop-tree proximity and never agroforestry.

## 2. Units and comparison set

- **Shortlist arm.** The 5 blocks of the frozen k = 5 minimax list (`data/processed/phase5/frozen_shortlists.json`,
  SHA-256 86ad8e90…).
- **Comparison arm.** Eligible blocks outside the shortlist (22 candidates).
  - Draw 5 at random with a seed fixed before any visit, stratified by development group (eastern / central /
    north-eastern dry) in proportion to the shortlist.
  - Exclude the five ambiguous-taluk blocks unless the PI decides otherwise.
- **Locked areas.** Northern Dry, Raichur, Davanagere, the Western Ghats and Mysuru/Chamarajanagar are **never** field
  sites under this design. Neither are the 10 km Raichur buffer around X11, nor any international held-out cell.

## 3. Within-block effort (equal across arms)

- **Points.** A fixed number n of observation points per block (proposed n = 30; to be set by a power and cost
  discussion), drawn by seeded spatially balanced sampling over the **whole** scored interior, not only over the
  mapped-opportunity pixels.
  - This avoids conditioning the field sample on the map being right.
  - A secondary, separately reported sample of m points inside each map's opportunity pixels estimates map-class
    accuracy.
- **Protocol.** The same visit duration, season (one fixed window, avoiding the monsoon peak) and protocol in every
  block.

## 4. Blinding

- **Reviewers.** Reviewers receive point coordinates and the blank form (`reports/phase5/field_review_form_blank.md`).
  They are not told which arm a block belongs to, see no map class, and see no block ranking.
- **Ordering.** Block visit order is randomised.
- **Scoring.** Scoring of the free-text uncertainty notes is done blind to arm.

## 5. Endpoints (pre-specify before any visit)

- **Primary.** Proportion of observation points classified "crop and woody perennials co-occur **and** appear
  deliberately managed" (yes / no / cannot tell; "cannot tell" is reported, not imputed).
- **Secondary.**
  - co-occurrence regardless of management;
  - incidental proximity;
  - natural or semi-natural habitat present;
  - irrigation;
  - access failure rate;
  - map-class accuracy for each product.
- **Comparison.** The analysis unit is the **block**, not the point. Report the shortlist-minus-comparison difference
  in block-mean proportions with a block-level permutation interval. With 5 + 5 blocks this is descriptive and
  low-powered, and it must be presented that way. No pixel-level or point-level p-values.

## 6. Data protection and ethics

- **No personal data.** Record no names, phone numbers, parcel numbers or images of people. Reviewer codes only.
- **Access.** Observation from public access unless consent is documented. Farmer consent is a form item, and a
  "no" ends the observation at that point.
- **Release.** No release of point-level data without PI approval.

## 7. What this design cannot show

- A higher managed-system rate on the shortlist would support the shortlist as an efficient **survey** list for
  these 27 development blocks in these map years. It would not show that the maps measure agroforestry, nor that the
  result transfers to other regions, nor any ecological, economic or planting benefit.
- A null result is reported as such.
