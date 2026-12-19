# Phase 4 verdict (one page), 2026-12-19

## Verdict: INCONCLUSIVE (pre-specified coverage failure). No confirmation test was run.

**What was authorised.** One geographic replication of the Phase-3 comparison, M4 vs the registered baselines, on the 12
pre-selected held-out international cells. The design and its safeguards were frozen and committed before any held-out
access (`research/phase4_protocol.md`, `configs/phase4_manifest.json`, `configs/phase4_freeze_hashes.json`; commit
`9fe4866`).

**What happened.**
1. **The draw.** The frozen block draw read only the GLCLUC 2000 screening frame of the 12 cells. Ten cells gave 4
   tall-tree blocks each (40 blocks). **Both Mediterranean cells gave 0 eligible blocks**:

   | cell | max block tall-tree share | rule |
   |---|---|---|
   | Southwest Australia (115.5° E, 27.5° S) | 0.016 | ≥ 0.25 |
   | Eyre and York mallee (135.5° E, 33.5° S) | 0.219 | ≥ 0.25 |

2. **The coverage rule.** The frozen check 5 requires ≥ 1 scored cell in each of the 6 biomes. It therefore **cannot
   pass**. Under the frozen decision rule, a coverage failure takes precedence over performance, so the verdict is
   INCONCLUSIVE whatever the scores. This was recorded and committed (`d5da4b4`) before any held-out Landsat request.
3. **The cause.** The cells had passed planning because the Phase-2C screen used ESA CCI 300 m tree-cover classes. The
   frame uses GLCLUC 30 m trees ≥ 5 m (`research/phase4_eligibility_discrepancy.md`). The two rules agree for 33 of the
   36 cells; all 3 disagreements are Mediterranean.
4. **The strategist's decision (Option 1).** The 10 cells with drawn blocks are **kept sealed** rather than consumed for
   descriptive scores. No cell was substituted and no criterion relaxed. Forecasting is **not** extended. Per the
   frozen non-pass rule, the recommendation is monitoring with observed flags, coverage and uncertainty.

**What is and is not concluded.**
- **No new evidence about M4.** Phase 4 adds no evidence for or against M4 outside the development cells.
- **Phase 3 stands as it was.** The Phase-3 development result is unchanged: M4 − M3 = −0.005157 (midpoint);
  worst-case range [−0.015649, +0.005525]; "ADVANCE (positive)" by its own frozen rule. It is reproduced exactly from
  row-level files (`reports/phase4/dev_audit.json`).
- **Development diagnostics** (descriptive, retrospective):
  - 739 nearly fully observed test rows (unresolved/N ≤ 0.05; 56.94% of the weight) carry −0.004737 of the −0.005157
    gain;
  - the other rows carry −0.000421;
  - the observation-only model reaches 82.97% of the intercept-to-M4 improvement (0.0310549 / 0.0374312). This is not
    a causal attribution to visibility.
- **Wording.** No claim of geographic generalisation, operational utility, drought attribution, recovery timing or
  physiological damage is made.

**Holdouts.**

| status | what |
|---|---|
| consumed | none |
| read | the GLCLUC 2000 screening frame of 12 cells (no outcome) |
| sealed | 10 international cells (the 2 boreal Nearctic, 2 savanna Australasia including Arnhem Land, 2 temperate Nearctic, 2 tropical-dry Neotropic and 2 rainforest Australasia cells) |
| no eligible block | the 2 Mediterranean Australasia cells (not read beyond the frame) |
| still locked | Karnataka Northern Dry, Raichur, Davanagere, Western Ghats, the X11 buffer, quarantined site-periods, and every outcome from 2023-06 onward |

The access audit is in `reports/phase4_access_audit.md`.

**Completed regardless of the verdict.**
- The §1 audit and errata.
- The development rainfall sensitivity was attempted (CHIRPS was reachable on the single bounded check) but is
  **incomplete**: it stopped at 78.5% of the download and has no result (`reports/phase4_rain_sensitivity.md`).
- Manuscript draft 2 with its change log (`manuscripts/landsat_recovery_limits_draft2.md`,
  `manuscripts/draft2_changelog.md`).
- The literature access log (`research/phase4_literature_access.md`).
- The diagnostics ZIP (`reports/phase4/phase4_diagnostics.zip`).
- The handover (`RESEARCH_HANDOVER.md`).
