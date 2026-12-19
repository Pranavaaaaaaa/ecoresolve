# Phase 7 verdict (2026-12-19): one page

**A working local decision-support application now exists, and it was checked in a real browser.** ECORESOLVE,
"Survey planning in Karnataka", opens directly on the answer to the brief's question: *keep all five survey blocks.*
The worst-case regret is 12.49 % for keeping, against 15.58 % for the best swap X05 → X13. It shows the
answer as a historical replay, with field verification unknown.

1. **Inputs audited and two reporting discrepancies corrected** (`reports/phase7_input_audit.md`,
   `reports/phase7_errata_addendum.md`).
   - All brief §1 checks pass, and the 48 protected inputs are byte-identical before and after.
   - **"8,209" corrected to 8,202.** The figure is reconciled against import attempts (8,458), visible rows (8,202) and
     active facts (8,200).
   - **Five "no cohort" blocks corrected.** There are four zero-cohort blocks (X04, X13, X14, X15); X12 has an
     insufficient cohort of 9 pixels. 180 = 144 + 36; 114 more months are suppressed.
   - **Wider replay checks.** Order and cutoff checks now cover all 39 stages.
2. **Additional mathematical finding verified independently, before the CSV was opened.** Every one-swap plan's lowest
   possible worst case (minimum 649/4276 = 15.18 %, X05 → X16) exceeds keeping's highest possible (259/2074 = 12.49 %).
   - Separation: 2.6898 pp.
   - Post hoc. X05 → X16 is the separation comparator, not the runner-up; the best conservative swap is still X05 →
     X13, tied with X14 on the maximum and ahead on the mean.
   - The strategist CSV agrees 111/111. The app does not read it.
3. **The app** (`app/`, launcher `ECORESOLVE.cmd`, distribution `dist/ECORESOLVE-7.0.0.zip`).
   - **Runtime.** Python standard library and plain browser code; loopback only; no runtime network requests.
   - **Data bundle.** Integrity-checked and stage-gated, built from the Phase-6 evidence through the existing state
     engine. The grids reproduce the Phase-5 pixel counts for all 31 blocks.
   - **Views.** Decision; Compare plans (111 choices, filters, sorting, ranges, units, the 2021-only view, a simulated
     unavailable block); Block evidence (true footprints with 30 m overlays, monitoring with honest gaps, X05 vs X13);
     Replay & sources (39 stages, late arrival, dated correction).
   - **Exports.** CSV and a printable brief.
4. **Testing.**
   - **Browser:** 64/64 checks in headless Chrome at 1366×768, 1440×900, 820×1180 and 390×844. Every request went to
     loopback and there were no console errors.
   - **Earlier stages:** opened through deep links carrying later-stage state, they reveal nothing later in text,
     labels, tooltips, exports, the brief or network requests.
   - **Launch:** 7/7, covering a path with spaces, an occupied port, restart and corrupt data.
   - **pytest:** see `reports/phase7_test_report.md`.

**Not done (out of scope).**
- No hosting, push, telemetry, accounts, field contact, new data or Phase 8 work.
- The Python launcher is verified; no stand-alone executable was built, and none is claimed.

**Decisions recorded only.**
- Design B is preferred for a future feasibility, ethics and cost review; nothing is authorised.
- Appendix C facts are as the strategist supplied them; no manuscript rewrite.
