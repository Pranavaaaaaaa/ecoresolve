# ECORESOLVE: final project summary (Phases 0–8), 2026-12-19

*A summary of what the programme found and built, written for the PI. Every statement is taken from the phase reports
named in brackets. No novelty or publication readiness is claimed beyond what the evidence and the accessible
literature support.*

## 1. The research question and how it narrowed
The programme set out to forecast post-drought spectral recovery (greenness vs moisture) in drought-affected
tropical forest–agricultural landscapes of Karnataka and to prioritise assessments under a budget. It narrowed in
stages as the evidence came in:
1. **Phases 0–2B.** Paired NDVI/NDMI recovery timing after rainfall-defined droughts, with interval censoring and sensor
   harmonisation. No consistent moisture-later pattern appeared; the original directional hypothesis was retired.
2. **Phase 2C.** Matched drought vs non-drought (placebo) windows. The signed timing contrast was near zero for every
   estimator; joint impact flags were more frequent in drought windows (21.7% vs 5.8%, unmatched).
3. **Phase 3.** An exploratory international development hindcast of new joint spectral stress (22 cells, 6 biomes).
4. **Phase 4.** One frozen geographic replication: INCONCLUSIVE before any held-out outcome was read.
5. **Phases 5–8.** A separate planning study and local application: survey prioritisation of 5 of 31 Karnataka
   blocks under land-cover map disagreement, replayed over 2020–2022.

## 2. Scientific findings (development sample only)
- **Paired recovery timing is not resolvable at Landsat sampling here.** Under the real observation masks, the threshold
  method called a ≥ 2-month lag for 45–64% of pixels whose noise-free lag was shorter; the state-space smoothers avoided
  false calls mainly by losing sensitivity. This is limited resolution, not evidence of zero biological lag
  [`manuscripts/landsat_recovery_limits_draft3.md` §4.1].
- **No clear drought-specific direction.** The event-balanced drought-minus-matched-placebo contrast in the signed
  asymmetry was M0 −0.045 (bootstrap 95% −0.122 to +0.015), M2 +0.018 (−0.163 to +0.137) and M3 −0.021 (−0.119 to
  +0.053); the M2 sign depends on weighting [draft 3 §4.2].
- **Impact occurrence differs.** Over an equal 8-month exposure, joint spectral impact flags occurred in 21.7% of pixels
  in drought windows and 5.8% in non-drought windows. The windows were not matched; this is a descriptive association,
  not a causal attribution [draft 3 §4.3].
- **A frozen block-mean trajectory model** passed its six simulation and placebo rules but abstained on 74% of real
  drought block-windows [draft 3 §4.4].
- **The Karnataka six-month recovery hindcast** was inconclusive: the pre-declared ordering held, but deleting one
  synchronised cluster flipped it and most of the gain came from weighting [draft 3 §4.5].

## 3. International hindcast and its replication (separate studies)
- **Phase 3 (exploratory, development cells only).** The full model beat the strongest baseline by −0.005 MAE
  (bootstrap 95% −0.008 to −0.002), about 3% of baseline error, meeting the pre-declared rule. Under unresolved labels
  the worst-case gain ranges from −0.016 to **+0.006, spanning zero**. 84% of the improvement over an intercept came
  from observation-opportunity features. The single-sensor check was uninformative. 7 cells used the pre-declared ERA5
  rainfall fallback [`reports/phase3_decision_summary.md`].
- **Phase 4 verdict: INCONCLUSIVE (pre-specified coverage failure).** Both Mediterranean held-out cells had no eligible
  tall-tree blocks under the frozen GLCLUC frame (planning had used ESA CCI tree cover), so the frozen rule requiring a
  scored cell in every biome could not pass. The 10 other held-out cells were kept sealed. **No held-out performance
  was measured** [`reports/phase4_verdict.md`].
- **Rainfall sensitivity: incomplete.** The CHIRPS replacement for the 7 ERA5 cells was stopped at 78.5% of the
  download; no sensitivity result exists and none is implied. It was not resumed [`reports/phase4_rain_sensitivity.md`].

## 4. Survey-planning study and application (Phases 5–8)
- **Plan.** Exact minimax regret over four design scenarios selects **B03 X05 X06 X07 X17** (worst regret 4.44%) from 27
  eligible blocks [`reports/phase5_verdict.md`].
- **When WorldCover 2021 arrives.** Keeping the five has worst regret 12.49% (259/2074); the best single swap, X05 → X13,
  15.58% (31/199), tied with X05 → X14 and preferred on the mean. Keeping stays preferred under the six-loss rule; the
  separation check (649/4276 vs 259/2074, 2.69 points) shows no single swap beats keeping for any 2021 labels inside the
  intervals. This is a statement about mapped crop–tree proximity under these maps and this rule, not about field
  conditions [`reports/phase6_errata.md`, `reports/phase7_errata_addendum.md`, `reports/phase8/values_verification.json`].
- **Application 7.0.1.** A local, read-only, integrity-checked historical replay (39 stages) with map, decision,
  comparison, evidence, CSV and printable brief; Python standard library; loopback only. Phase 8 repaired the map
  projection, made every view and export read one resolved state, and guarded stage loading against late responses
  [`reports/phase8_engineering_report.md`, `reports/phase8_verdict.md`].
- **Field status is unknown**; no block was visited. Mapped crop–tree proximity motivates a survey; it does not
  establish agroforestry, planting suitability, forest resilience or field benefit.

## 5. Locks preserved throughout
International held-out cells (10 sealed, 2 without eligible blocks), Arnhem Land, the Karnataka locked regions and
buffers (Northern Dry, Raichur, Davanagere, Western Ghats, Mysuru/Chamarajanagar; the X11 buffer exclusion), and all
outcomes from June 2023 onward. Phase 8 downloaded no data, opened no lock and resumed no rainfall work
[`reports/phase8_verdict.md` §4].

## 6. Status
- **Manuscript:** review copy draft 3, not submitted; authorship, citations, full texts and disclosures open
  (`reports/phase8_pi_checklist.md`).
- **Application:** verdict in `reports/phase8_verdict.md`.
- **No Phase 9 is planned or started.**
