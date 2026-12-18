# RESEARCH HANDOVER: Phase 2B (geographical expansion and measurement-aware recovery modelling) + global scope design

- **Date:** 2026-12-19.
- **Phase-2 handover:** preserved verbatim in `RESEARCH_HANDOVER_phase2.md`.
- **Evidence labels used throughout:**
  - **[REAL]** real Landsat/rainfall data in *development* regions, exploratory;
  - **[SYN]** synthetic;
  - **[DESIGN]** proposal only.
- **Nothing in this phase is independently validated.** The locked regions and the 2023-06+ period were not
  touched.

## 0. Direct recommendation
**Narrow the research target. Do not move to predictive modelling of paired recovery lags.**
1. **Paired-lag forecasting is not supportable.**
   - [SYN] Per-pixel lags below about 4 months are not identifiable at Landsat noise and gap levels.
   - [REAL] There is no drought-specific population-level asymmetry to forecast. A₂ is the same in drought and
     placebo windows under every method.
   - Forecasting a quantity that is not identified, or not present, would not be defensible.
2. **What the evidence does support** (two narrower targets, which can be combined):
   - **(a) A methodological paper:** *identifiability of paired spectral recovery timing under real Landsat
     observation conditions.* It combines:
     - population-level identification bounds;
     - placebo-calibrated false-positive rates;
     - single-sensor controls;
     - synthetic identifiability on real masks;
     - a demonstration that a widely reported greenness–moisture discordance is largely within measurement and
       placebo variability in Karnataka's dry zones.
     It is a negative-result-led contribution. The novelty audit
     (`research/updated_novelty_assessment.md`) found no work combining these elements, at abstract level.
   - **(b) A forecasting target that is identified:** drought *impact* and *recovery occurrence by horizon h*, for
     each index separately or for "both recovered", at block level.
     - The signal exists: joint impact is 30.9% in drought windows vs 9.8% in placebo windows.
     - Interval censoring is already implemented.
     - This keeps the original uncertainty-aware forecasting aim without depending on paired lags.
3. **Pivot is not recommended.**
   - The benchmark, leakage controls and measurement framework are reusable for (a) and (b), and for the global
     design.
4. **One bounded modelling step is justified before (b):**
   - a **structural recovery-trajectory model** (hierarchical, episode-level mean path with index-specific timing);
   - the AR(1) latent model is demonstrably misspecified (§7).
   - It should be time-boxed. If it also fails the synthetic realistic scenario, (a) stands on the bounds alone.

## 1. Work completed
| strategist § | deliverable | status |
|---|---|---|
| 1–2 geography, feasibility | `research/geographical_expansion_plan.md`, `reports/expanded_region_feasibility.md`, `configs/expansion_regions.json` | done |
| 2 event independence | `research/regional_event_independence_audit.md` | done |
| 3 hypothesis | `research/revised_research_hypothesis.md` | done |
| 4 latent-state models | `research/measurement_model_methodology.md`, `src/ecoresolve/recovery/statespace.py` | done |
| 5 synthetic validation | `reports/synthetic_recovery_validation.md`, `src/ecoresolve/recovery/synthetic.py` | done (rerun after generator fix) |
| 6 NDMI harmonisation | `research/ndmi_harmonization_validation.md` | done |
| 7 placebo | `research/placebo_protocol.md` | done |
| 8 strata | `research/vegetation_strata_audit.md` | done |
| 9 rainfall | `research/regional_event_independence_audit.md` §3–5 (IMD 1901–2024, licensing in BLOCKERS B-7) | done |
| 10 literature | `research/updated_novelty_assessment.md`, `research/novelty_matrix.csv` (49 works) | done |
| 11 model comparison, H1a | `reports/measurement_model_comparison.md`, `reports/revised_h1a_results.md` | done |
| scope amendment | `research/global_benchmark_design.md` | design + screen, awaiting approval |

## 2. Actual data coverage
- **Regions** (agro-climatic zones; district unions until taluk ACZ boundaries exist, B-13):
  - **development:**
    - Eastern Dry (Kolar, Chikkaballapura);
    - Central Dry (Tumakuru, Chitradurga);
    - North-Eastern Dry (Ballari, Koppal, Kalaburagi; Yadgir has no eligible block).
  - **LOCKED, not extracted:** Northern Dry (Bijapur, Bagalkot, Gadag), Raichur, Davanagere, the Western Ghats.
  - Mysuru and Chamarajanagar were screened as "later" only.
- **Landsat:**
  - 31 blocks (12 pilot + 19 expansion), 1994–2023-05;
  - expansion: 15,909 block-scene reads (4,640 unique scenes), 13,600 with clear pixels, 17 read errors.
  - Expected clear observations per point per year:
    - 2000–12: 6.6–17.0;
    - 2013–23: 22.0–43.4;
    - July: < 1 in Central and North-Eastern Dry.
- **Rainfall:**
  - CHIRPS v3 1981–2025;
  - IMD 0.25° 1901–2024 (raw not committed);
  - SPI references: CHIRPS 1981–2010 (retrospective) and IMD 1951–2000 (origin-safe; 1901–1950 fallback).
- **Land cover:**
  - GLCLUC 2000–2020 (30 m; cohorts);
  - ESA CCI 2000/2020 and WorldCover 2021 (checks only).
- **Global:**
  - 8,454-cell frame;
  - 48 candidate cells screened with coarse/metadata data only;
  - **no 30 m extraction outside Karnataka.**

## 3. Regional drought-event counts [REAL]
| | Eastern Dry only (pilot) | development regions | all 8 Karnataka regions |
|---|---|---|---|
| CHIRPS episode clusters (±2 months) | 5 | 11 | 14 |
| usable (≥ 12 months of follow-up, before the lock) | 5 | 8 | — |
| IMD 1951–2000 clusters | 3 | 6 | — |
| Bretherton N_eff of regional SPI-6 | — | **1.35** (mean r 0.78) | — |

- **CHIRPS vs IMD episodes** (consensus / CHIRPS-only / IMD-only):

  | region | consensus | CHIRPS-only | IMD-only |
  |---|---|---|---|
  | Eastern Dry | 3 | 3 | 0 |
  | Central Dry | 3 | 7 | 1 |
  | North-Eastern Dry | 7 | 2 | 1 |

- **Did expansion improve independent event coverage?**
  - **Partly.** It added 3 usable clusters (2004–05, 2011–12, 2012–13).
  - It did **not** add climatic independence: N_eff ≈ 1.4.
- **Origin-safety audit:** one failure, Central Dry E200005 (origin 2000-10). Strict forecasts are allowed only
  from origins ≥ 2001-01 (D-017).

## 4. Usable and unusable trajectories [REAL]
**Drought windows (placebo in brackets):**

| | count |
|---|---|
| woody with baseline (P0) | 144,600 (115,250) |
| impacted, NDVI | 49.3% (16.9%) |
| impacted, NDMI | 37.6% (17.5%) |
| **both impacted (P1)** | **44,750 = 30.9%** (11,301 = 9.8%) |
| both recovered within follow-up (P2) | 40,061 (9,647) |
| P1 with any right-censoring | 26% (31%) |
| GLCLUC conversion by the next epoch | 2.8% (2.0%), treated as a competing outcome, not excluded |
| analysis set (units with ≥ 10 P1 pixels, follow-up ≥ 12) | M0 127 units / 40,878 P1; M2 75 / 17,559; M3 95 / 26,658 |

- **Unusable state-space windows:** 333 block × window × variant combinations had < 12 reference observations
  (44 in the primary variant). They are listed in `reports/benchmark_v2/ssm_skipped_windows.csv`.

## 5. Sensor harmonisation results [REAL]
- **One-day ETM+/OLI pairs (85):**
  - Jensen et al. 2026 over-corrects NDMI: TM −0.015, GT −0.013.
  - Jensen + calibration offset (NDMI −0.0105, NDVI +0.0040) leaves −0.005 / +0.007 / −0.002 on validation pairs.
  - The residual is **magnitude-dependent** (−0.018 dry to +0.031 wet), **era-dependent** (2017–22 −0.018 vs
    2013–16 −0.003, consistent with ETM+ orbit drift) and **geometry-dependent** (−0.027 when the sun-elevation
    difference is > 4°).
- **Effect on H1a:** A₂ shifts by about −0.02 to −0.05 between the raw, Jensen and Jensen + offset variants.
- **Single-sensor series** (ETM+-only, OLI-only, sampling-matched) agree in sign with the merged series.
- **Rule:** directional claims smaller than about 0.05 in A cannot be attributed to vegetation (D-018).

## 6. Historical vegetation eligibility [REAL]
- **31 blocks, 31,744 pixels.**
- GLCLUC tall tree → WorldCover tree 0.58; WorldCover tree → GLCLUC tall tree 0.72.
- **"Scrub" has no agreed definition:**
  - only 3.4% of WorldCover shrubland is GLCLUC open short vegetation;
  - CCI calls 70–80% of GLCLUC short vegetation cropland or mosaic.
- **Dry-season-green woody** (pre-2013 Feb–Apr NDVI ≥ 0.5) is 3.0% of woody pixels, threshold-sensitive
  (5.2% / 1.2% at 0.45 / 0.55), and absent in North-Eastern Dry.
- Natural vs planted is **not identifiable**. The only historical source with a plantation class is Roy et al.
  1985/1995/2005 (doi:10.3334/ORNLDAAC/1336), which needs an Earthdata login (B-6).

## 7. Measurement-model results [SYN + REAL]
- **[SYN] base scenario:**

  | | M0 | M2 | M3 |
  |---|---|---|---|
  | false positive, moisture lag ≥ 2 | 0.20 | 0.005 | 0.011 |
  | T coverage | 0.38 | 0.93 | 0.93 |
  | sensitivity at +4 months | 0.62 | 0.22 | 0.23 |

- **[SYN] population A₂:**
  - tracked within ±0.04 mean error when the model is correctly specified;
  - an uncorrected NDMI bias of 0.4 z gives +0.31 error, and M0 bounds coverage 0/7.
- **[REAL-FIT]** (394 primary-variant fits):
  - φ ≈ 0.5;
  - process correlation ρ_q ≈ 0.94, with **49% at the 0.95 bound**;
  - boundary measurement variances in 23–37% of fits.
  - The bivariate model is weakly identified.
- **[SYN] realistic scenario** (post hoc, D-023):
  - **M3 collapses A to ≈ 0 whatever the truth**;
  - M2 attenuates A and biases it towards "moisture later";
  - **M0 bounds contain the truth at 5 of 7 lags.**
- **Pre-specified rule:** selects M2. Under realistic dynamics, M0 bounds are kept as primary (D-024).

## 8. Revised H1a results [REAL, exploratory]
- **A₂ = P(moisture lag ≥ 2) − P(greenness lag ≥ 2)**, primary variant:

  | | drought | placebo |
  |---|---|---|
  | M0 bounds | [−0.299, +0.099] | [−0.346, +0.201] |
  | M2 | −0.072 [−0.163, +0.025] | −0.066 [−0.172, +0.052] |
  | M3 | −0.122 [−0.242, −0.013] | −0.061 [−0.189, +0.061] |

  - CIs are pigeonhole (block × cluster) bootstrap intervals.
- **No moisture-later pattern. Drought ≈ placebo.**
- Leave-one-cluster-out is stable: M2 stays within [−0.083, −0.063] and M3 within [−0.137, −0.106].
- **Heterogeneity:**
  - North-Eastern Dry is most negative (M3 −0.173), Central Dry ≈ 0;
  - tree strata are slightly positive (+0.05, CI includes 0, and similar in placebo);
  - **open short vegetation is strongly negative (greenness later): M0 bounds [−0.524, −0.194]. The same appears
    in placebo windows ([−0.594, −0.036]).**
- **Episode class:** consensus and CHIRPS-only episodes agree. IMD-only episodes contribute no unit.
- **Relapse:** the single-observation flag affects 64–73% of recovered pixels; the persistent rule 31–38%.
  Placebo rates are ≥ drought rates.

## 9. Contradictory findings (retained)
1. **M3's drought CI excludes 0** (greenness later), yet the synthetic results say M3 cannot identify A under
   these dynamics. The interval is not interpretable as evidence.
2. **The sampling-matched ETM+-only series** (M3 −0.03) is closer to 0 than OLI-only (−0.10). With 2–3 clusters
   this cannot be resolved.
3. **The pilot-only fits** (12 blocks) suggested weaker persistence (φ ≈ 0.35) than all 31 blocks (φ ≈ 0.5). The
   realistic synthetic scenario was based on the pilot fits.
4. **Phase-2 pixel-level "definite lag" prevalences** ([21%, 35%] moisture vs [19%, 33%] greenness) are now judged
   mostly noise (M0 false-positive rate ≈ 0.20).
5. **Placebo P200409 (Eastern Dry) is a widespread false disturbance.**
   - M0 joint-impact rate > 50% in 9 of 14 blocks (B00: 70% with M0, 57% with M3).
   - The window passes the rainfall placebo rule, yet the vegetation is anomalous.
   - Candidate explanation, untested: carry-over from the 2002–03 drought (E200208).
   - Placebo-window rainfall criteria therefore do not guarantee undisturbed vegetation. The window was kept, as
     the protocol requires.
   Placebo-window rainfall criteria do not guarantee undisturbed vegetation.

## 10. Test results
- `python -m pytest`: **79 passed**, 0 failed (2026-12-19).
- New tests:
  - `test_statespace.py` (9): filter origin-safety, smoother vs filter, FFBS, fitting, recovery from paths;
  - `test_synthetic.py` (10): nominal-month truth, masks, sensor bias, noise and process correlation;
  - relapse persistence (1).
- The synthetic generator off-by-one was found by a test and fixed; the experiment was rerun.

## 11. Scientific limitations
- **Development regions only.** Nothing here is validation. Rainfall N_eff ≈ 1.4, so temporal generalisation is
  limited to about 8 usable clusters.
- **Synthetic truth is simple:** exponential recovery, Gaussian noise. Real NDMI fits are at boundary solutions
  that no scenario reproduces.
- **Harmonisation residual** is about 0.01 NDMI and magnitude- and era-dependent. A cannot be resolved below
  about 0.05.
- **Tree-stratified block sampling.** Prevalences describe the sample, not the districts. Design weights are
  approximate.
- **Event definition:** CHIRPS and IMD disagree on 30–73% of episodes. ACZ boundaries are approximated by
  districts.
- **The state-space methods lose about 25–40% of units.** Their analysis sets are a non-random subset (better
  observed, more recent).
- **The global screen** uses CHIRPS overviews (within 3–15% of full resolution in spot checks) and 1° ESA CCI;
  19 coastal cells are undetermined.

## 12. Decisions required from the strategist
1. **Accept the recommendation (§0):** narrow to (a) the identifiability paper and/or (b) impact and recovery
   occurrence forecasting. Or choose otherwise.
2. **Authorise one time-boxed structural recovery-trajectory model**, evaluated on the same synthetic and placebo
   suite, before any forecasting.
3. **Global design (`research/global_benchmark_design.md`):**
   - approve, amend or reject the biome × realm frame and Stage-2 rules;
   - choose option A or B for the savanna, Mediterranean and boreal held-out realms (§4.5).
4. **Accounts:** NASA Earthdata (Roy et al. LULC; HLS) and Copernicus CDS (ERA5-Land, boreal SPEI). Both are free,
   but registration with personal details needs PI consent.
5. **ACZ boundaries:** request the taluk-level table or shapefile (B-13).
6. **Confirm the region roles:** whether Mysuru and Chamarajanagar are development or locked for the next phase.

## 13. Relevant file locations
- **Plans and audits:** `research/geographical_expansion_plan.md`, `research/regional_event_independence_audit.md`,
  `research/ndmi_harmonization_validation.md`, `research/vegetation_strata_audit.md`, `research/placebo_protocol.md`.
- **Hypothesis and methods:** `research/revised_research_hypothesis.md`, `research/measurement_model_methodology.md`.
- **Results:** `reports/expanded_region_feasibility.md`, `reports/synthetic_recovery_validation.md`,
  `reports/measurement_model_comparison.md`, `reports/revised_h1a_results.md`.
- **Tables:** `reports/benchmark_v2/`, `reports/synthetic/`, `data/processed/{expansion,harmonization_v2,strata_v2,global_design,benchmark_v2}/`.
- **Figures:** `figures/synthetic_recovery_validation.png`, `figures/revised_h1a_asymmetry.png`,
  `figures/ndmi_harmonization_validation.png`.
- **Global:** `research/global_benchmark_design.md`, `scripts/global_design_screen.py`.
- **Data card:** `research/benchmark_data_card.md` (v0.2 section).
- **Decisions:** `DECISIONS.md` D-017 to D-026. **Blockers:** `BLOCKERS.md` B-13, B-14.

**Reproduce (in order):**
```
python scripts/fetch_imd_rainfall.py --start 1901 --end 2024 --bbox 73.9,11.4,78.8,18.6 --out imd_rf25_monthly_karnataka.npz   # raw, not committed
python scripts/regional_feasibility.py                          # rain, landcover, landsat stages
python scripts/ndmi_harmonization_validation.py
python scripts/build_expansion_benchmark.py                     # about 1 h, network-bound
python scripts/vegetation_strata_audit.py
python scripts/synthetic_recovery_validation.py
python scripts/synthetic_recovery_validation.py --only realistic_phi0.35_procrho0.9
python scripts/plot_synthetic_validation.py
python scripts/revised_h1a_analysis.py --blocks all --draws 100 --jobs 10   # about 5 h on 10 cores
python scripts/summarise_revised_h1a.py
python scripts/global_design_screen.py
```

## 14. Git commit identifiers (local only; nothing pushed)
- `9d67b57` Phase 0–1;
- `a286035` Phase 2;
- `4b7fbf1` Phase-2 handover id;
- `75f9cee` Phase-2B checkpoint;
- the final Phase-2B commit is recorded in the next commit message and below.
