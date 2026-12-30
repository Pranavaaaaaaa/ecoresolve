# Changelog

## 2026-12-17 — Session 1 (Phase 0 + Phase 1 feasibility)
- Repository initialised (git, venv, `pyproject.toml`, `CLAUDE.md`, progress files).
- Library: SPI with frozen reference; run-theory drought events; leakage-safe seasonal anomalies;
  persistence-based recovery targets with right/interval censoring and confounder truncation; joint
  recovery and discordance; discrete-time hazard expansion and horizon-consistent probabilities;
  buffered spatial block CV and straddle-excluding temporal split; provenance manifests; AOI utilities.
- Tests: 27 unit tests (all passing).
- Literature: 23/23 DOIs verified; OpenAlex corpus of 1,002 works; novelty matrix; review; bibliography
  generated from DOIs with title guards (one DOI typed from memory was wrong and was caught by the
  guard, then corrected).
- Feasibility: CHIRPS v3 SPI events for 8 districts (2000–2025); Planetary Computer inventory; WorldCover
  tree fractions; Landsat pixel-level pilot.
- Fix: PROJ/GDAL data now point at rasterio's bundled copies (machine PROJ_LIB points at an older PostGIS proj.db).

## 2026-12-17 — Session 2 (Phase 2: Tier-A pilot benchmark + descriptive H1a)
- Git: initial local commit `9d67b57` after a credentials, licence and cache audit (not pushed).
- New modules:
  - `landsat/` (C2 L2 scaling, QA_PIXEL / QA_RADSAT masks, SR valid range, Jensen 2026 harmonisation, fixed-grid extraction);
  - `recovery/intervals.py` (paired interval-censored recovery, lag bounds and classes, prevalence bounds);
  - `recovery/baseline.py` (monthly composites, origin-safe event baselines, detrending);
  - `drought/regional.py` (regional episodes);
  - origin-safe SPI and `forecast_origin`.
- Provenance manifests now store repo-relative paths.
- Data:
  - IMD 0.25° rainfall 1951–2024 (origin-safe reference);
  - GLCLUC 2000–2020 pilot strata;
  - 12-block Landsat extraction 1994–2023-10;
  - one-day side-lap harmonisation pairs (71 pairs).
- Findings: ETM+/OLI NDVI offset +0.042 → −0.002 after harmonisation, NDMI over-corrected (−0.011); 6 CHIRPS
  regional episodes of which IMD confirms 3; the single-observation impact rule fails the placebo test, so
  persistence-based impact was adopted (D-012); a SYNTHETIC experiment shows measurement noise creates spurious "definite" lags.
- Docs: SPI audit, event independence, land-cover audit, harmonisation report, interval methodology, data card,
  novelty update, revised protocol v0.2, pilot and H1a reports, RESEARCH_HANDOVER.md.

## 2026-12-18 · Phase 2B (geographical expansion, measurement-aware modelling) + global scope amendment
- Region roles and locks fixed before non-pilot outcomes were inspected (`configs/expansion_regions.json`, D-017).
  Rainfall screening covers 8 regions and 22 districts: CHIRPS v3, plus IMD 1901–2024 with three reference periods.
- NDMI harmonisation validation on 85 one-day ETM+/OLI pairs with calibration, temporal, geographic and
  geographic+temporal splits. Jensen NDMI over-correction replicated; Jensen + calibration offset chosen (D-018).
- New `recovery/statespace.py`: AR(1) univariate and bivariate Kalman filter, RTS smoother, FFBS, ML fit and
  warm start; posterior recovery and lag summaries. New `recovery/synthetic.py` (SYNTHETIC truth) and
  `intervals.persistent_relapse`.
- SYNTHETIC validation: 12 scenarios × 7 lags × 4 methods.
  - Fix before reporting: the truth generator hit the −0.5 threshold exactly at the nominal month, so floating
    point delayed realised recovery by 1 month in about half the pixels.
  - Metrics were always scored against realised truth; the rerun aligns nominal and realised lags.
  - Found by the new `tests/test_synthetic.py`.
- Expansion sample of 19 blocks (D-019). Extraction retried after transient STAC `IncompleteRead` errors; STAC and
  GDAL HTTP timeouts added after two jobs hung with no timeout.
- Global design screen: RESOLVE biome × realm frame, 48 candidate 1° cells, coarse and metadata screening only (D-022).
- Literature: 11 works added to the novelty matrix (49 total); all DOIs checked against Crossref. Ye et al. S-CCD
  year corrected to 2021.

## 2026-12-19 — Phase 2B completion
- Synthetic generator off-by-one fixed (exact −0.5 crossing); tests added; synthetic validation rerun (pre-fix
  metrics kept in data/intermediate). Correlated process option + post-hoc "realistic" scenario (D-023).
- Expansion extraction finished (19 blocks; 15,909 block-scene reads, 17 errors). Revised H1a analysis run on all 31
  blocks × 6–7 variants × M0–M3 (100 FFBS draws), about 5 h on 10 cores; summary with block/cluster/pigeonhole bootstrap.
- Vegetation strata audit on 31 blocks; Roy et al. 2016 India LULC (10.3334/ORNLDAAC/1336) identified via DataCite.
- Global design §4 screening results and §4.5 held-out-realm consequences; decisions D-023…D-026.
- New reports: measurement_model_comparison.md, revised_h1a_results.md; vegetation_strata_audit.md.
- Local commits only (checkpoint 75f9cee + final); nothing pushed.


## 2026-12-19 — Phase 2C (strategist review: close the moisture-later hypothesis; reconcile; bounded experiments)
- Protocol and split manifest frozen **before** modelling (commit 109b103; D-027). Mysore and Chamarajanagar are
  locked. Metadata-only lock audit: 0 blocks inside locked footprints; X11 lies 4.9 km from Raichur (buffer breach,
  recorded in the exposure register); 2 inspected-value exposures in development footprints (Phase-1 site stats,
  Phase-2 one-day pairs).
- §1 reconciliation (`scripts/phase2c_reconcile.py`): M0 reproduced row for row; denominator labels corrected (D-028);
  endpoint × horizon tables; cluster clock (D-029); cohort and baseline audit; methods on a common sample; matched
  drought − placebo contrast (≈ 0 for every method); impact contrast at equal exposure (21.7% vs 5.8%,
  event-balanced); FPR vs false-discovery proportion.
- New tested modules: `recovery/endpoints.py` and `recovery/trajectory.py`; new tests in `tests/test_endpoints.py` and
  `tests/test_trajectory.py`.
- Conditional hindcast (`scripts/phase2c_hindcast.py`): all preconditions pass, including a full-pipeline cutoff
  rebuild (22,109/22,109 identical); verdict inconclusive (D-030).
- Bounded trajectory experiment (`scripts/phase2c_trajectory_experiment.py`): 14 frozen scenarios × 5 repetitions × 60
  blocks on real masks, then one real-data pass.
- Taluk/zone mapping (`scripts/phase2c_taluk_mapping.py`; Revenue/KSNDMC Table 1; D-031).
- Global Option A: 17 undetermined cells re-screened (native CHIRPS; ERA5 via Open-Meteo for boreal) plus a planning
  audit (`scripts/phase2c_global_rescreen.py`; D-032).

- Phase-2C results committed as 2cf2726 (local only).

## 2026-12-19: Phase 3 (methods manuscript + international development hindcast)
**Commits:** `f31b140` freeze; `f44a752` sample, code and manuscript; `ce70ea1` technical check; `959dc72` fallback
declaration; `fe4894c` extraction; `f2418bc` results.

**New code:**
- `recovery/stress.py`: run rule, labels, calendar, issue records, cutoff-invariance tests;
- scripts `phase3_setup`, `phase3_extract`, `phase3_hindcast`, `phase3_technical_check`, `phase3_report_tables`,
  `phase3_figures`, `phase3_taluk_sensitivity` and `manuscript_figures`.

**Extraction.** 94 blocks (Landsat C2 L2, MCD64A1, CHIRPS / ERA5).

**Operational notes:**
- Background extractors were stopped once by host memory pressure. They were restarted with fewer threads, from
  per-block and per-month caches.
- The CHIRPS server became unreachable, and the pre-declared ERA5 fallback was used.
- Fire items have no single datetime, so the item start date is used.
- Fire month labels are stored as fixed-width strings, not pickled objects.

**Results.** The hindcast verdict is positive by the frozen rule but small (D-037). The methods-paper draft is written.
Phase-2C errata are recorded (D-035).

## 2026-12-19 — Phase 4 (one geographic confirmation + manuscript corrections)
**§1 audit** (`87d4a7a`). The Phase-3 development scores are reproduced exactly. Reporting errata were issued, with the
decision unchanged (D-038). A completeness decomposition and label-semantics tests were added.

**Freeze** (`9fe4866`). Protocol, manifest and allowlist guard, decision rule in code, prediction hash ledger, and freeze
hashes (D-039).

**Held-out block draw** (`d5da4b4`). Only the frame was read. Both Mediterranean held-out cells have no GLCLUC tall-tree
block, so the six-biome coverage check cannot pass.

**Strategist Option 1.**
- The 10 other cells stay sealed.
- Verdict INCONCLUSIVE (coverage failure) (D-040).
- New: the access audit, the CCI vs GLCLUC eligibility note, and a sealed-holdout lock test.

**Rainfall sensitivity.** One bounded CHIRPS check succeeded. The development-only CHIRPS sensitivity for the 7
ERA5-fallback cells was started; the reader was made month-major, one file open per month for all cells. It was
**stopped at 78.5% of the download**, because completion was not expected within 30 min. There is no result; the cache
is preserved (D-042).

**Manuscript draft 2.**
- Corrections: the signed A₂, the unmatched impact comparison, the interval convention, the counts, the zones and
  taluks, and the wording (D-041).
- Additions: JSTARS framing and abstract, the contribution checklist, and a draft AI-use statement.

**Literature.** The access log was written; Dou 2024 was read in full; the novelty matrix access levels were updated.

**Package.** The diagnostics ZIP, the handover (Phase-3 handover preserved) and the progress files.

## 2026-12-19 — Phase 5 (survey prioritisation under land-cover map disagreement)
**Preflight.**
- Guarded anonymous WorldCover 2020 v100 / 2021 v200 windows for the 31 development footprints: 127 requests, 0
  failures.
- GLCLUC registration check: exact.
- GLCLUC cropland epoch is 2016-2019.
- 1 m modal aggregation; ties treated as unknown.
- Lock intersections: none (X11 is 4.53 km from Raichur).
- Prior-exposure register.

**Freeze** (`0ab5db3`). `research/phase5_protocol.md`, `configs/phase5_config.json`, `src/ecoresolve/planning/`
(survey and monitoring), mock-raster tests and fingerprints (D-043).

**Design** (`d7e6aad`). Per-block proximity, eligibility (27/31), exact minimax k = 3/5/8 with MILP check, baselines,
seeded random sets and the taluk rerun. Frozen lists were hashed and committed before stress. Manifest-call fix
(D-044).

**Boundary commit.**
- WorldCover 2021 stress test (INCOMPLETE: bounds).
- Monitoring context (M0 joint flags; suppression rule).
- Maps and field cards, blank form, planning record v1, and the draft blinded validation design.
- Positioning (ISRO GROW page, FAO definition; GROW PDF and South Asia DOI not readable).
- Phase-4 audit amendments A1/A2 and manuscript draft 2.1 (+ changelog).
- Verdict, results, lock audit, diagnostics ZIP and handover (Phase-4 handover preserved as
  `RESEARCH_HANDOVER_phase4.md`).
- 203 tests pass, 1 skipped (D-045).
- Boundary commit: `3dc2c3d` (local only; not pushed).

## 2026-12-19 — Phase 6 (landscape-state engine, temporal replay, bounded replanning; regret correction)
**Freeze** (`b9c1b01`): protocol, config, evidence schema, input fingerprints, libraries (`ecoresolve.state`,
`planning.regret_bounds`, `planning.replan`) and SYNTHETIC tests, all before any Phase-6 result.

**Part A** (`scripts/phase6_audit.py`; dated errata `reports/phase6_errata.md`; Phase-5 amendment notes appended).
- ZIP integrity 42/42 and the frozen hash reproduced.
- Enumeration: unique winner 65/1463; runner-up 6.8011 %.
- Phase-5 2021 "bounds" relabelled as scenarios, with exact conservative box bounds added for both universes, 4 rules,
  k = 3/5/8 and both radii.
- Pairwise re-check of the ordering claims; identification of the 2021 top five.
- Lineage v2, card links and the taluk note.
- Strategist audit CSV agrees 48/48.

**Parts B–C** (`scripts/phase6_build_evidence.py`, `scripts/phase6_replay.py`).
- Real store with 5 streams and 39 stages.
- Monitoring from cached Landsat: 822/1,116 block-months reportable.
- Replay demonstrations, all passing.
- Stage A reproduces the plan; stage B (111 candidates): no change preferred (12.49 % vs 15.58 %).
- SYNTHETIC sandbox (X05 unavailable and retracted; one field record); exports with schema.

**Parts D–E.** Validation design v2 (paper only); manuscript draft 2.2 (Appendix C only) and its changelog.

**Records.** Verdict, results, access audit, commands, test report, figures, diagnostics ZIP; handover (Phase-5 handover
preserved as `RESEARCH_HANDOVER_phase5.md`); progress files (D-046–D-048, gate G6). 245 tests pass, 1 skipped.
Nothing pushed.
- Freeze commit `b9c1b01`; boundary commit `2fa7a82` (local only; not pushed).

## 2026-12-19 — Phase 7 (decision-support application)
- Input audit (`scripts/phase7_input_audit.py`, `reports/phase7_input_audit.md`): all §1 checks pass; order and cutoff
  checks extended to all 39 stages; 48 protected inputs unchanged. Errata addendum P7-E1 to P7-E5, with dated pointers
  on the Phase-6 documents.
- App data build (`scripts/phase7_build_app_data.py` → `app/data/`, version 7.0.0): stage projections from an isolated
  store, overlay grids verified against the Phase-5 counts and footprint origins, field-card PNGs, SHA-256 manifest.
- App (`app/server.py`, `app/web/`): loopback stdlib server with an allowlist, Host check, CSP, integrity check and
  token shutdown. Map, comparisons, evidence, replay, CSV, brief.
- Launchers `ECORESOLVE.cmd` and `ECORESOLVE_setup.cmd`; distribution script; launch test 7/7.
- Tests: `tests/test_phase7_app.py` (14); browser e2e `app/e2e/run_e2e.cjs` (64/64, pinned puppeteer-core 24.43.1).
  Full pytest: 259 passed, 1 skipped.
- Fixes found by testing: CSP-blocked inline styles (now CSSOM); a "WorldCover 2021" caveat visible at earlier stages
  (caveats are now stage-dependent); map fit, legend placement, label collisions and focus-restore panning.
- Diagnostics ZIP `reports/phase7/phase7_diagnostics.zip` (40 members, 0 checksum failures).
- Boundary commit `b672ea4` (local only), recorded in RESEARCH_HANDOVER.md and PROJECT_STATUS.md.

## 2026-12-19 — Phase 8 (final evaluation and local release)
- Acceptance plan and initial hashes (`reports/phase8_acceptance_plan.md`, `scripts/phase8_hashes.py`).
- Reproduction harness `app/e2e/phase8_regressions.cjs` (95 checks; pyproj fixture via
  `scripts/phase8_projection_fixture.py`); 7.0.0 run kept in `reports/phase8/before/` (35/95).
- App 7.0.1: map projection fix and usability (`map.js`), single resolved view state (`views.js`), generation guard and
  map tools (`app.js`), unit-named CSV and per-stage brief (`export.js`), narrow-screen layout (`app.css`), version
  (`server.py`). Data bundle unchanged (7.0.0).
- Release `scripts/phase8_package_app.py` → `dist/ECORESOLVE-7.0.1.zip`; launch tests from the ZIP
  (`scripts/phase8_launch_test.py`, 11/11); regressions 95/95; Phase-7 suite 64/64; demo walk-through 11/11
  (`app/e2e/phase8_demo_walkthrough.cjs`); values 46/46 (`scripts/phase8_verify_values.py`); `tests/test_phase8_app.py`
  (7). Full pytest: 266 passed, 1 skipped.
- Writing: engineering report with diagram, corrected demo, manuscript draft 3 with changelog and evidence table, final
  project summary, PI checklist, contribution log, test report, UI parity, commands, verdict.
- Diagnostics ZIP `reports/phase8/phase8_diagnostics.zip`, verified after extraction.
- Handover (Phase-7 handover archived as `RESEARCH_HANDOVER_phase7.md`); records D-052 to D-054, gate G8.
- Boundary commit `efa3834` (local only), recorded in RESEARCH_HANDOVER.md and PROJECT_STATUS.md.

## 2026-12-30 — History rewrite
- Removed the Claude co-author line from all 34 commit messages (trees, authors and dates unchanged); force-pushed to the private `origin`. Old → new commit IDs: `docs/commit_id_map.csv` (D-056).
