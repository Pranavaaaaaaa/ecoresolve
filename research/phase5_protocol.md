# Phase 5 protocol: survey prioritisation under land-cover map disagreement (FROZEN)

Status: **frozen before any crop-tree proximity score, ranking or optimisation was computed.** The freeze is the
local commit that adds this file, `configs/phase5_config.json`, `scripts/phase5_run.py`,
`src/ecoresolve/planning/`, `tests/test_phase5_planning.py` and `data/processed/phase5/input_fingerprints.json`.
The commit id is recorded in DECISIONS.md (D-043). Everything here is **exploratory, retrospective planning on
development blocks**. It is not a validated system, not part of the Karnataka recovery manuscript, and involves no field
visit or contact.

## 1. Question and scope

- **Question.** A survey team can inspect **k = 5** equally costly 1.92 km sampling blocks (k = 3 and 8 are
  sensitivities). Which five retain the most **mapped crop-tree proximity** across plausible land-cover products and
  proximity definitions? How much could the shortlist change if the planning map is wrong?
- **Universe.** Only the 31 original Karnataka development blocks (B00-B11 pilot, X00-X18 expansion), inside their
  original polygons. No replacement, district expansion or new validation region.
- **Unit.** A site is a sampling block, never a cadastral parcel or an identified farm.
- **What the target is.** Mapped crop-tree proximity is a map-derived field-check opportunity. It is **not**
  agroforestry area, land suitable for conversion, damage, causal benefit or a planting recommendation.
  - Grassland, shrubland, forest and open natural ecosystems are never treated as unused or plantable land.
  - A map cannot show deliberate management. The FAO definition requires woody perennials and crops "used deliberately
    on the same parcel of land". That needs field evidence (see §7).
- **Statistical role.** The regret criterion is a planning rule. Winning it is a mathematical property of the rule,
  not empirical validation. No regional prevalence is estimated, and no p-values are computed.

## 2. Inputs (recorded during preflight, before scores)

| Layer | Role | Native | Grid used here | Source date | Licence |
|---|---|---|---|---|---|
| GLAD GLCLUC 2000-2020 v2, 2020 map, tile 20N_070E | design map 1 | 0.00025° (≈ 27.6 m), EPSG:4326 | cached Phase-2 block grids (nearest native pixel centre) | 2020 map; **cropland from the 2016-2019 four-year epoch** (see below); tree height circa 2020 | CC BY 4.0 |
| ESA WorldCover 2020 v100 (Planetary Computer `esa-worldcover`, product_version 1.0.0) | design map 2 | ≈ 10 m, EPSG:4326 | 30 m area-weighted modal class (§3) | 2020 | CC BY 4.0 |
| ESA WorldCover 2021 v200 (product_version 2.0.0) | later descriptive stress test only | ≈ 10 m | same | 2021 | CC BY 4.0 |

**GLCLUC crop epoch.** The GLAD dataset page (fetched 2026-12-19) says "The cropland mapping was performed for two
four-year epochs, 2000-2003 and 2016-2019". A pixel counts as cropland "if a growing crop was detected during any
year within the interval".
- The 2020 cropland class is therefore a **2016-2019 multi-year** "ever cropped" label, not a single-year 2020 label.
- This alone can make GLCLUC cropland larger than, and differently placed from, WorldCover's single-year class.

**WorldCover versions.** The ESA data-access page says the 2020 and 2021 maps "were generated with different
algorithm versions (v100 and v200, respectively), changes between the maps include both changes in real land cover
and changes due to the used algorithms".
- WorldCover 2021 is therefore neither independent truth nor a one-year change measure.

**Acquisition** (`scripts/phase5_acquire.py`; log in `data/processed/phase5/acquisition_log.jsonl`).
- Reads: 127 anonymous windowed reads (STAC search plus COG windows) in 109 s. No failed attempt; the 20-minute budget
  was not exhausted.
- Rules: one downloader; at most 2 attempts per request; GDAL retries disabled.
- Guard: every bounding box must lie inside one development footprint + 0.0025°.
- GLCLUC: two native windows (B00, X00) were re-read only to check registration.
- Excluded: no Landsat, no climate data, no authentication, no other product or year.

**Registration.**
- The freshly read GLCLUC 2020 native windows reproduce the cached 64 × 64 block grids exactly (4,096 of 4,096
  pixels in both B00 and X00).
- Block origins in the caches match the block tables for all 31 blocks.
- WorldCover windows: one STAC item per block and version, all EPSG:4326, pixel 0.0000833°.

## 3. Grid, aggregation and classes

- **Grid.** The full 64 × 64 × 30 m block grid in EPSG:32643, with origin (x0, y1) per block. The thinned 32 × 32
  values are never upsampled.
- **WorldCover to 30 m.**
  - Each 30 m cell gets 30 × 30 equally spaced sample points (1 m apart). Each point takes the class of the native
    10 m pixel that contains it, without interpolation.
  - The cell's class is the class with the most points (the modal class); point counts act as 1 m area weights.
  - An exact tie between the two largest counts is unresolved and becomes **unknown** (code 254).
  - Any nodata point makes the cell **missing**.
  - The mixed-cell fraction (1 − modal share) is recorded.
  - Pooled over 31 blocks: tie cells 110 (2020) and 135 (2021), from 126,976 cells; missing cells 0 and 0; mixed cells
    46,211 and 50,129; 25th percentile of modal share 0.90.
- **Change made during preflight, before any score.** A first pass used 10 × 10 points (3 m). That produced 548 and
  606 tie cells from count quantisation and left only 8 of 31 blocks at ≥ 90% common support. The sampling was refined
  to 1 m before any proximity value was computed. Support is a validity statistic, not a score.
- **Classes.**

| Product | Tree | Crop | Invalid / unknown |
|---|---|---|---|
| GLCLUC | 27-48 = terra-firma trees ≥ 5 m (legend rows 27 = 5 m … 48 = > 25 m) | 244 | 255 and "not used" codes |
| WorldCover | 10 tree cover | 40 cropland | 0 nodata, 254 tie |

  - GLCLUC exclusions from "tree": 25-26 (3-4 m trees) and 125-148 (wetland trees, not terrestrial).
  - GLCLUC ≥ 5 m trees and WorldCover tree cover are **different definitions** and are not forced to be equivalent.
  - Water, built-up, wetland, grass, shrub, bare, snow, moss and short vegetation are never crop.
  - Conflicts, unmapped data and exclusions are tracked separately.
  - A pixel that is crop in one product and tree, grass or shrub in the other is reported as a **disagreement**
    (per-block columns `cropG_as_W_*` and `cropW_as_G_*`).

## 4. Metric and support

- **v[b, s]** = hectares (pixels × 0.09 ha) of mapped cropland whose pixel centre lies within Euclidean distance d
  (closed ball, tolerance 1e-9 m) of at least one **distinct** mapped tree pixel centre **in the same product**.
  - Each crop pixel is counted once.
  - Four scenarios: {GLCLUC, WorldCover 2020} × d ∈ {60 m, 120 m}.
  - The distances are design choices, not biological thresholds.
- **Interior.** Pixels 4…59 on both axes: the whole pixel is ≥ 120 m from the block edge and the centre ≥ 135 m.
  That is 3,136 pixels = 282.24 ha. Tree neighbours may come from anywhere in the block.
- **Common support.** An interior pixel whose focal pixel and full 120 m neighbourhood are valid in **both** design
  maps. The same support is used for all four scenarios.
  - Lost area and fraction are reported per block.
  - A measured zero (support present, v = 0) is distinguished from missing (no support → value `None`).
- **Eligibility.**
  - A block needs common support ≥ 0.90 of the interior. Preflight validity check: 3 of 31 blocks fall below, at
    0.893, 0.895 and 0.899.
  - A block with v = 0 in every design scenario is never selected.
  - No post-score substitution or relaxation.
- **Per-block reporting** (`per_block_design.csv`):
  - support, lost area and v per scenario;
  - map-specific crop and tree shares of support;
  - pixel-level opportunity overlap (intersection, union, Jaccard), with an explicit "undefined_no_opportunity" when
    the union is empty;
  - crop-disagreement breakdowns, ranks and a reason code.

## 5. Selection

- **Regret.** O[s] = the sum of the k largest v[b, s] over eligible blocks, and R[S, s] = 1 − Σ_{b∈S} v[b, s] / O[s].
  If O[s] = 0 the budget is reported as uninformative for that scenario. "Insufficient" (n < k) and "trivial"
  (n = k) are flagged.
- **Minimax rule.** Minimise max_s R[S, s].
  - Tie-breaks: lower exact mean regret, then the alphabetically smallest sorted tuple of block ids.
  - **Exact complete enumeration** of all k-subsets, in chunks.
  - Near-ties within 1e-9 are re-checked with exact rationals.
  - Tie counts and the tolerance are reported.
  - An independent MILP (scipy HiGHS, mip_rel_gap 0) checks the objective, and its gap is reported.
  - k = 8 uses the same chunked enumeration, which is memory-safe.
- **Baselines** (equal cost, identical support, deterministic ties by block id):
  - GLCLUC-only 60 m top-k;
  - WorldCover-2020-only 60 m top-k;
  - top-k by mean normalised score (mean over s of v[b, s] / max_b v[b, s]);
  - uniform random eligible k-subsets: 10,000 seeded draws (seed 20261219 + k), or exact enumeration when
    C(n, k) ≤ 10,000.
- **Reported:**
  - hectares by scenario, and mean and worst-case regret;
  - set overlap and random-baseline quantiles;
  - cost of robustness: hectares the minimax list gives up under each map's own 60 m and 120 m scenario, relative to
    that map's preferred list;
  - one interpretable example of a block entering or leaving the list.
- **Taluk rerun.** A separate exploratory rerun drops the 5 ambiguous-taluk blocks (B01, X11, X12, X15, X16) from the
  eligible universe. It shows how much the smaller universe mechanically limits overlap.

## 6. Stress test (after hashing)

1. The design stage writes `frozen_shortlists.json` (canonical JSON: every list for k = 3, 5, 8 in both universes,
   plus the random draws) and its SHA-256 in `frozen_shortlists.sha256`. The design stage refuses to run twice.
2. Only then does the stress stage verify the hash and score every frozen list with WorldCover 2021 at 60 m and
   120 m. It uses the **same design-support pixels and the same eligible universe**, with no refitting.
3. **Completeness.** The stress comparison is complete only if the 2021 opportunity is determined for every
   design-support pixel of every eligible block. Unknown 2021 labels (ties) can leave pixels undetermined.
4. **If incomplete:** the comparison is marked **INCOMPLETE** and coverage (undetermined pixels) is described.
   - As a pre-specified, clearly labelled **bounds supplement** (not a completed stress test), lower (undetermined → 0)
     and upper (undetermined → 1) hectares and regrets are reported, each against the same-budget 2021 optimum from
     the same bound.
5. Ties, reversals and radius dependence are reported.
6. No pixel-based or random-draw p-values, and no claim of verified agroforestry performance.

## 7. Monitoring context and field material (after selection)

- **Monitoring context.** For each k = 5 minimax block, the historical observed NDVI/NDMI joint flags of the existing
  woody cohort are attached.
  - Source: Phase-2B outcomes, variant jensen_offset, threshold method M0, drought episodes. SHA-256 77d3ed93…,
    unchanged since Phase 2B.
  - Cohort: GLCLUC tall trees from the epoch ≤ onset − 1, on the thinned 32 × 32 sample.
  - For each block and episode: onset, end, follow-up end (all ≤ 2021-05, so no outcome after 2022-12), and
    denominators (cohort, usable baseline, impacted in both indices).
  - Joint counts are reported, plus the share left unresolved by right-censoring.
  - Shares are given only when ≥ 10 pixels are impacted in both indices. Otherwise counts only. An absent value is
    "unavailable", never zero.
  - Never used to choose sites. No international model, no imputation.
- **Field material.** For each chosen block, a map and field card with:
  - north arrow, scale and source dates;
  - crop/tree agreement, disputed cells and missingness;
  - selection reason and caveats;
  - aggregated block IDs only.
- **Other field material:**
  - a blank review form;
  - a draft blinded validation design;
  - a versioned machine-readable record with field verification status "unknown".
- No visits, contact, app, state assimilation or Phase 6.

## 8. Locks and prior exposure register

- **Locks.**
  - No read box intersects a locked Karnataka district (`data/processed/phase5/footprints.csv`). The nearest is X11,
    4.53 km from Raichur, measured from the read box with its 250 m margin.
  - X11 stays a development block. Raichur pixels within 10 km of X11 remain excluded from final testing (D-031).
  - The 12 international held-out cells and the Phase-4 sealed cells are not read.
  - No Landsat outcome after 2022-12.
  - The Phase-4 rainfall-sensitivity cache is untouched and stays incomplete.

**Prior exposure register** (no earlier step computed a crop-tree proximity value or ranked blocks on it):

| When | Script | What was seen |
|---|---|---|
| Phase 1 | `feasibility_stac_coverage.py` | district-level WorldCover 2021 class fractions |
| Phase 1 | `feasibility_landsat_pilot.py` | WorldCover 2021 used for pilot-site screening |
| Phase 2 | `analyze_pilot_h1a.py` | WorldCover 2021 label per thinned pixel in the pilot blocks |
| Phase 2B | `vegetation_strata_audit.py` | GLCLUC 2020 × WorldCover 2021 cross-tabulation on the 32 × 32 thinned pixels of all 31 blocks (pooled: GLCLUC cropland → WorldCover cropland 0.91; GLCLUC tall tree → WorldCover tree 0.58 and shrub 0.41) |
| Phase 2B-3 | outcomes pipeline | GLCLUC epochs (including 2020 for the "converted next epoch" flag) as cohort and conversion labels |
| Phase 2B | block sampling | GLCLUC **2000** tree / crop fractions per block (`pilot_blocks.csv`, `expansion_blocks.csv`) |
| Phase 5 preflight | `phase5_preflight.py` | pooled class counts over all 31 blocks; per-block common-support fractions and tie counts (validity only); no per-block crop or tree share; no proximity; no ranking |

- WorldCover 2020 v100: no prior read found (repository search).
- Phase 5 preflight pooled cells (31 blocks × 4,096):
  - GLCLUC 2020: crop 21,504; tree ≥ 5 m 28,175.
  - WorldCover 2020: crop 51,802; tree 10,245; shrub 52,663.
  - WorldCover 2021: crop 44,642; tree 22,136; shrub 47,458.

## 9. Deliverables

- `data/processed/phase5/`: per-block and per-scenario tables, frozen lists and hash, stress tables, monitoring
  context, machine-readable record.
- `reports/phase5/`: maps, field cards, blank form, verdict, diagnostics ZIP.
- `research/phase5_validation_design.md`, `research/phase5_positioning.md`.
- Amendments to Phase-4 records are dated and preserve the originals.
