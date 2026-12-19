# Research readiness assessment — gate after Phase 0/1 (2026-12-17)

| Gate | Criterion | Evidence | Verdict |
|---|---|---|---|
| G0.1 References | Supplied references exist and are correctly cited | 23/23 DOIs verified; 7 truncated titles corrected; R24 web page not reviewed | **PASS** |
| G0.2 Novelty | At least one defensible contribution survives the audit | Phenomenon (greenness–moisture divergence) already reported; fusion crowded; censoring-aware forecasting + spatially calibrated selective forecasting + Karnataka benchmark not found (abstract level) | **CONDITIONAL PASS** — narrowed framing (D-006); depends on full-text checks (B-3) |
| G0.3 Terminology | Claims match what will be demonstrated | "Digital twin" withheld; "spectral recovery" wording enforced (CLAUDE.md) | **PASS (by policy)** |
| G1.1 Data access | Core data obtainable without cost | CHIRPS v3, Landsat C2 L2, S2, S1, MODIS, WorldCover, DEM accessible anonymously; GEE and HLS 2013–2019 blocked (B-1, B-6) | **PASS** (via Planetary Computer) |
| G1.2 Event count | ≥ ~6 regionally independent drought episodes with follow-up | 2013–2025: ~4–5 synchronous episodes (~3 usable); 2000–2025: ~9 | **FAIL for 2013–2025 scope; PASS if extended to 2000–2025** |
| G1.3 Observation density | Enough clear observations to time recovery at monthly resolution | Dry season fully covered; Jul–Aug largely missing (scene level); pixel-level pilot: see feasibility_report §4 | **PASS with interval censoring** — pilot: 72–86 % of months usable 2013–2025, 46–61 % in 2000–2012; Jun–Sep mostly missing |
| G1.5 Baseline stationarity | Reference climatology not biased by sensor change/trend | Pilot shows a level shift between the Landsat 7 and 8 eras (sensor and/or trend) | **OPEN** — harmonisation + trend-aware reference required (R-MET-5) |
| G1.4 Vegetation population | Sufficient tree-covered land | 181–2,220 km² tree cover per district, but plantations/orchards mixed in; shrub-scrub important | **CONDITIONAL** — needs natural-vs-plantation stratification and a PI scope decision (B-5a) |
| G2 Protocol | Provisional protocol written and leakage controls coded/tested | `manuscripts/experimental_protocol.md` v0.1; 30 unit tests incl. leakage tests | **PASS (provisional, not frozen)** |

## Recommendation
**Do not start Phase 2 at full scale on the 2013–2025 HLS design.** Proceed with a revised design, pending
PI confirmation (B-5c):

1. **Primary benchmark: Landsat Collection 2 L2 (TM/ETM+/OLI), 30 m, 2000–2025**, giving ~9 regional
   drought episodes, with cross-sensor harmonisation from a verified published method. Temporal test:
   the 2023–24 episode, plus leave-one-episode-out cross-validation across all episodes.
2. **Densification 2016/2020–2025:** Sentinel-2 L2A and HLS (from 2020) for observation density, and
   Sentinel-1 for the fusion ablation (H2) only where S1 exists (≥ 2015).
3. **Coarse-scale replication:** MODIS MOD09A1 500 m NDVI/NDMI 2000–2025 as an independent check that
   the discordance findings are not artefacts of sparse Landsat sampling.
4. **Geography:** keep the four pilot districts. Add the Western Ghats as the external shift test.
   Consider more semi-arid Deccan districts if the event × block count stays small after sampling.

Next executable milestone (no PI input needed): implement the Phase-2 sampling + monthly composite
extraction for a small Kolar–Chikkaballapura subset with Landsat C2 L2, then compute the H1a descriptive
discordance statistics on real data, labelled as pilot.

## Phase-2 gate update (2026-12-17)
| criterion | status |
|---|---|
| Independent drought episodes (2000–2025, pilot region) | 6 (CHIRPS), of which 3 are confirmed by IMD; 5 used in the pilot, 1 reserved. **Marginal**: supports episode-wise description, not broad temporal generalisation |
| Leakage-safe predictors available | yes (IMD 1951–2000 reference; tested) |
| Cross-sensor consistency | NDVI yes; NDMI residual −0.011 to −0.017 (documented, sensitivity-bracketed) |
| Historical eligibility without survivorship | yes (GLCLUC epochs); natural vs planted **not identifiable** |
| Usable paired trajectories | 9,505 woody pixel-episodes in 12 blocks × 5 episodes |
| H1a descriptive signal | heterogeneous, two-directional, modestly above noise; **direction not robust** |
| **Readiness for forecasting** | **Not yet.** Needs (1) a noise-aware recovery target, (2) the sensor-era NDMI check, (3) the strategist's decision on scale-up |

## Phase-2B gate update (2026-12-19)
| criterion | evidence | status |
|---|---|---|
| Independent drought episodes | Development regions: 11 CHIRPS clusters (5 in the pilot), 8 usable with ≥ 12 months of follow-up. IMD 1951–2000: 6 clusters. Rainfall N_eff ≈ 1.35 across regions (mean r 0.78) | **Improved but limited.** Expansion adds clusters (2004–05, 2011–12, 2012–13), not independent climate replicates |
| Origin-safe predictors | IMD 1951–2000 reference precedes all origins except Central Dry E200005 (origin 2000-10) | **PASS with exception** (D-017: strict forecasts from origins ≥ 2001-01; 1901–1950 fallback) |
| NDMI cross-sensor consistency | Jensen over-correction replicated (−0.015 TM); Jensen + offset residual ≤ 0.007, but magnitude- and era-dependent (−0.018 dry to +0.031 wet) | **Conditional.** A shifts by about 0.02–0.05 between variants; single-sensor checks agree in sign |
| Per-pixel recovery lags | SYNTHETIC: M0 false positives 0.20, coverage 0.38; state-space coverage 0.93 but sensitivity ≤ 0.23 at 2–4 months | **FAIL**: not identifiable below about 4 months |
| Population estimands | SYNTHETIC: unbiased only under correct latent dynamics and controlled sensor bias. M0 bounds robust but wide | **PASS (bounds); FAIL (state-space point estimates under realistic dynamics)** |
| Drought-specific signal | REAL: joint-impact rate 30.9% in drought vs 9.8% in placebo windows | **PASS** for impact detection |
| Drought-specific recovery asymmetry | REAL: A₂ drought ≈ placebo under every method; no moisture-later pattern | **Not detected** |
| **Readiness for predictive modelling** | — | **Not for paired lag forecasting.** Possible for impact/recovery *occurrence* (§ RESEARCH_HANDOVER recommendation) |

## Phase-2C gate update (2026-12-19)
| criterion | evidence | status |
|---|---|---|
| Lock integrity | Metadata-only audit: 0 dev blocks in locked footprints; X11 4.9 km from Raichur (exclusion recorded); 2 inspected-value exposures, both in development footprints | **PASS with recorded exceptions** |
| Label and denominator integrity | M0 reproduced row for row; paired states partition P1; the 11,760 figure was a P0-level count | **PASS** (labels corrected, estimates unchanged) |
| Drought-specific recovery asymmetry | Matched drought − placebo A₂ ≈ 0 for M0/M2/M3, stable under leave-one-event-out and leave-one-placebo-out | **Not detected**; hypothesis closed |
| Drought-specific impact | 21.7% vs 5.8% event-balanced, equal exposure, matched observation opportunity | **PASS** (descriptive) |
| Block-mean timing model (TM) | Synthetic acceptance rules all pass; real abstention 74%; placebo rule 0.089 against a 0.10 limit | **Conditional**: method promising, real applicability low |
| Hindcast skill (6-month joint recovery) | Feasible target; H1 > H0 by the pre-declared rule, but flips at cluster level and mostly reflects weighting | **INCONCLUSIVE** |
| Independent events | Karnataka 9 clusters (N_eff 1.4); global screen N_eff about 18 of 36 cells | Global design adds independence; Karnataka alone does not |
| **Readiness for expanded recovery forecasting** | — | **Not yet justified** (RESEARCH_HANDOVER §11) |


## Gate after Phase 3 (2026-12-19)
| Gate | Criterion | Evidence | Verdict |
|---|---|---|---|
| G3.1 Locks | No held-out cell, Arnhem Land, Karnataka lock or ≥ 2023-06 outcome read | Lock tests pass; derived files are < 2023-06 | **PASS** |
| G3.2 Pre-registration | Protocol, sample and fallback committed before labels | `f31b140`, `f44a752`, `ce70ea1`, `959dc72`, `fe4894c` | **PASS** |
| G3.3 Forecast skill (development) | M4 beats the strongest baseline under the frozen rule | −0.0052 MAE; all four components met | **PASS (small effect)** |
| G3.4 Robustness beyond the rule | Worst-case labels and single-sensor check | Worst-case range includes 0; OLI-only uninformative | **NOT MET** |
| G3.5 Paper | Methods manuscript with linked numbers | Draft 1; full texts pending (B-3) | **DRAFT** |

**Recommendation:** do not expand forecasting. The strategist chooses between a single frozen held-out confirmation and
the monitoring-only fallback.

## Gate after Phase 4 (2026-12-19)
| Gate | Criterion | Evidence | Verdict |
|---|---|---|---|
| G4.1 Freeze before access | Protocol, guard, decision code and hashes committed before any held-out read | `9fe4866`; the guard passed every request | **PASS** |
| G4.2 Coverage (frozen check 5) | ≥ 1 scored cell in each of 6 biomes | Both Mediterranean held-out cells have 0 GLCLUC tall-tree blocks (`d5da4b4`) | **FAIL (by design flaw)**: CCI planning vs GLCLUC frame |
| G4.3 Geographic confirmation of M4 | Frozen five-check rule | Not run; 10 cells sealed (strategist Option 1) | **INCONCLUSIVE** |
| G4.4 Locks | No held-out outcome read; nothing after 2022-12 | Access audit and lock test | **PASS** |
| G4.5 Paper | Draft with verified definitions and access levels | Draft 2 and change log; authors unassigned | **DRAFT 2** (PI decisions pending) |

**Recommendation:** forecasting is closed for this model version, and monitoring is recommended (observed flags, with
coverage and uncertainty reported). Any future geographic test is a new strategist decision. Phase 5 has not been
started.

## Gate after Phase 5 (2026-12-19)
| Gate | Criterion | Evidence | Verdict |
|---|---|---|---|
| G5.1 Freeze before scores | Protocol, config, code, fingerprints committed before any proximity value | `0ab5db3`; prior-exposure register | **PASS** (one pre-score aggregation change, recorded) |
| G5.2 Design maps on full grid | Both design maps on the 64 × 64 × 30 m grid for the footprints | 31/31; registration 4,096/4,096 (2 blocks) | **PASS** |
| G5.3 Shortlist | Exact optimum, ties and solver check reported | k = 3/5/8 unique optima; MILP gap 0 | **SHORTLIST EXISTS** (27 eligible) |
| G5.4 Stress test | Frozen lists hashed first; complete 2021 support | Hash verified; 0.34% / 1.10% undetermined | **INCOMPLETE** (bounds reported) |
| G5.5 Locks | No locked or held-out read; nothing after 2022-12 | `reports/phase5_lock_audit.md` | **PASS** |
| G5.6 Field validity | Deliberate management observed | None (no visits) | **NOT ESTABLISHED** (prototype only) |

**Recommendation.** Treat the shortlist as a map-robust survey planning prototype for these development blocks only.
Any field validation is a new PI decision. No Phase 6 started.


## Gate after Phase 6 (2026-12-19)
| Gate | Criterion | Evidence | Verdict |
|---|---|---|---|
| G6.1 Correction verified | Independent exact recomputation; audit cross-check after | 48/48 agree; enumeration unique; brute-force tests | **PASS** (Phase-5 2021 interpretation corrected) |
| G6.2 Freeze before results | Protocol, config, schema, fingerprints committed first | `b9c1b01` | **PASS** |
| G6.3 Engine behaviour | Idempotent, quarantine, order-invariant, earlier views protected, corrections non-destructive | `replay_results.json`; 42 tests | **PASS** |
| G6.4 Reproducible decision | Stage A re-derives the frozen plan without 2021 data | 65/1463, unique | **PASS** |
| G6.5 Replanning | 111 candidates, frozen rule, no tuning | No change preferred (12.49 % vs 15.58 %) | **DEMONSTRATED** (planning preference only) |
| G6.6 Field validity | Observed management | None | **NOT ESTABLISHED** |

**Recommendation.** The engine is a usable local data contract and replay tool for these development blocks. Any
consumer (Phase 7), field validation or new data stream is a new strategist or PI decision.

## Gate after Phase 7 (2026-12-19)
- **G7 (application) PASSED for the authorised scope.**
  - **Delivered:** a read-only, offline, stage-gated decision-support app reproducing the Phase-6 decision. Every
    displayed number is traceable to the frozen evidence (`reports/phase7_ui_parity.md`).
  - **Verified:** in a real browser (64/64); launch tests 7/7; parity tests.
  - **Not claimed:** no new scientific claim. The separation statement is a post-hoc audit.
  - **Unchanged:** field validation, causal benefit, current conditions and forecasting stay out of scope.
- **Next gate (Phase 8):** strategist decision; not started.

## Gate after Phase 8 (2026-12-19)
- **G8 (local release) PASSED: READY FOR LOCAL RESEARCH DEMONSTRATION.**
  - Map, export, replay, integrity and packaged-launch checks all pass on the extracted 7.0.1 ZIP
    (`reports/phase8_verdict.md`).
  - Research values re-verified (46/46) and protected inputs unchanged (47/47); no selection rerun.
  - Not claimed: field validity, causal benefit, current conditions, forecasting, geographic generalisation.
- **Manuscript gate:** draft 3 ready for PI review; NOT ready for submission (PI checklist).
- **Scientific gates unchanged:** international hindcast exploratory (worst-case gain spans zero); Phase-4
  INCONCLUSIVE (coverage); no held-out performance measured; rainfall sensitivity incomplete.
- **Next gate:** none planned. No Phase 9.
