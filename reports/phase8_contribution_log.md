# Project contribution log (Phase 8 entry, 2026-12-19)

*Records who or what produced each kind of work, as far as the repository and the phase briefs document it. Nothing
here asserts a human action that is not documented. Model versions are not inferred.*

## Project team

**Rohan, Pranav, Saurya and Mohammad** shared the planning and execution of ECORESOLVE. The team combined its ideas and implementation work across research, analysis and application development.

The team worked across roles. The following proposed leads give each area a point of contact while the team reviews the division of responsibilities.

| Team member | Planning responsibilities | Execution responsibilities |
|---|---|---|
| Rohan | Research questions, literature review and experimental design | Maintain the protocols, check references and trace manuscript claims to evidence |
| Pranav | Geospatial sampling, data selection and quality controls | Prepare rainfall and satellite inputs, check map alignment and maintain data provenance |
| Saurya | Recovery measures, evaluation criteria and survey optimisation | Run statistical comparisons, reproduce shortlist calculations and check sensitivity to missing data |
| Mohammad | Application design, historical replay and release testing | Integrate the evidence store, maintain maps and exports, run regression tests and package releases |

The team supplied the names and confirmed shared work after Phase 8. Individual assignments remain proposals. Manuscript authorship and independent verification are still open.

## Systems and people
| contributor | documented role | evidence |
|---|---|---|
| Anthropic Claude (model family "Claude Opus"), via the Claude Code command-line agent | Wrote all code, ran all analyses and tests, built the application and releases, drafted all reports, manuscript drafts (1 to 3), this log and the PI checklist | commits co-authored "Claude" in the git history; every script under `scripts/`, `src/ecoresolve/`, `app/` |
| OpenAI assistant (ChatGPT/Codex as named in the Phase-7 brief; exact product and model versions **to be confirmed by the PI**) | Prepared phase briefs, reviewed uploaded materials and recalculated selected values (see below). According to the Phase-6 brief, did not run the repository and did not perform human verification | statements in `ECORESOLVE_Phase_6.md`, `ECORESOLVE_Phase_7.md`, `ECORESOLVE_Phase_8.md` |
| The PI and the research strategist | Authorised each phase and its decisions | the phase briefs and the user messages that relayed them; which person did what is **not documented** here and is left to the PI |

## Phase 8 entry: the OpenAI assistant
According to `ECORESOLVE_Phase_8.md`, the assistant:
1. **Reviewed the supplied Phase-7 materials.** The brief refers to "the supplied interactive screenshots", the printable
   map and "source inspection"; exactly which files were supplied is not recorded in the repository. From these it
   identified, before Phase 8 began:
   - the world-transform defect in `app/web/js/map.js` (vertical translation `hh/2 − cy·k` instead of `hh/2 + cy·k`);
   - two selection paths (the 2021-only override in `renderCompare` and `exportCSV` reading the previous rank);
   - the stage race risk in `app.js` (`S.stage` changed before awaiting `loadStage`);
   - usability defects (truncated overlay year, X15 under controls on a phone, small block zoom, clipped coordinates).
2. **Prepared the Phase-8 brief** (`ECORESOLVE_Phase_8.md`, kept unchanged), including the manuscript checks requested
   for draft 3.

These are **review and briefing activities**. They are distinct from article drafting: the assistant did not write any
part of draft 3. Its findings were treated as hypotheses. Each was reproduced on the 7.0.0 build before any change
(`reports/phase8/before/`, 35/95 checks passing) and verified fixed on the packaged 7.0.1 (95/95). The race findings
that were already guarded in 7.0.0 (late overlay after a stage change; invalid deep link at the archive; restart from
Stage B; B03 late arrival) were documented as such and kept as regression tests.

## Phase 8 entry: Claude Code
- Reproduction harness, map repair, single resolved view state, generation guard, CSV/brief changes, release 7.0.1,
  launch and browser tests, value verification, demo walk-through, diagnostics ZIP.
- Engineering report, corrected demo, manuscript draft 3 with changelog and evidence table, final project summary,
  PI checklist, this log, handover and progress records.

## Earlier phases (unchanged; see the earlier handovers)
- The Phase-6 brief states that the assistant generated the Phase-4, Phase-5 and Phase-6 briefs, reviewed analyses,
  recalculated selected diagnostics, identified manuscript errors (signed A₂ definition), supplied notes on Anwer 2026
  and De Vos 2025, and audited the Phase-5 tables (the regret-bound correction).
- The Phase-7 brief states that it produced the Phase-7 brief and audited the Phase-6 decision table.
- Not documented: the origin of the Phase 0–3 briefs; which parts of any brief were human-written.

## Not asserted
- That any person checked any number, re-ran any analysis or read any full text.
- Model versions of either system.
- Any authorship.
