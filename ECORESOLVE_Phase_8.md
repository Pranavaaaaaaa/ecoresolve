# ECORESOLVE Phase 8 | Final evaluation and local release

Execute Phase 8 only in the existing ECORESOLVE repository. This is the final planned engineering phase. Complete the work, verify the exact deliverables, commit locally and stop. Preserve unrelated work, including reports/phase3/karnataka_debug_summary.zip. Never push, publish, submit, contact anyone, spend money or register accounts.

Read CLAUDE.md, RESEARCH_HANDOVER.md through 0b1503e, the Phase 7 brief, input audit, addendum, UI parity and test reports, and the Phase 6 errata, results and decision rule. Check the working tree before editing. Preserve the old handover, release, evidence and reports. Keep this brief unchanged. Record a short acceptance plan and initial input hashes before making changes. No new research protocol is needed.

## Decisions now settled

- Accept P7-E1 through P7-E5 with their stated qualifications. Keep the six-loss rule, existing tie breaks and exact arithmetic. Keep the 27 eligible blocks out of 31. Retain B03, X05, X06, X07 and X17. Freeze the scientific inputs, old snapshots, scores, exclusions, dates and recommendations. Do not rerun selection to improve results.
- Accept the local, read-only historical replay and the Windows Python launcher. Keep only the existing X05-unavailable exercise. No signed executable, app redesign, new model, integration, field module, extra scenarios or live feed. Field verification is unknown. Only the simulated case may change availability.
- Preserve every geographic and temporal lock, including the international holdouts, Arnhem Land, Karnataka exclusions and buffers, and outcomes from June 2023 onwards. Use existing authorized derived data only. Do not resume rainfall work, open holdouts, download data or expand the observation period.
- Design B remains a paper proposal for possible future feasibility, ethics and cost review. No field preparations. Authorship, funding, disclosures and submission remain with the PI.

## 1. Repair the map first

The supplied interactive screenshots show the block markers and some text on a largely blank background. The printable map shows the missing district boundaries and grid. Reproduce this on the original build and retain a before image. Investigate app/web/js/map.js around the district and graticule path creation and the world transform near line 264.

The SVG paths already store (x, −y). For that convention the vertical translation must be hh/2 + v.cy*v.k. The current subtraction moves the paths out of view. Confirm the projected screen position is (w/2 + (x−cx)k, hh/2 + (cy−y)k). Preserve the orientation and alignment of footprints, markers, rasters and print. Prefer one shared projection convention. Keep the source attribution and the warning that the simplified boundaries are geographic context.

Prove the repair with both geometry and rendered pixels. Compare several known visible district and grid vertices transformed with the actual browser matrix against an independent projection. Test fit, pan, zoom and resize. Verify visible strokes in the map viewport away from labels and controls, for example by comparing screenshots with the context layer on and off in the test harness. DOM element counts alone missed this. Compare the same map area in print and on screen.

Apply focused usability fixes within the current design.

- Keep the active map product, year and radius legible at all supported widths. The overlay selector currently truncates the year. Show an appropriate legend, loading state and explicit failed-layer message. Remove stale imagery immediately on a change. Never substitute a blank layer for a successful load.
- Keep markers clear of controls at fit, especially X15 on a phone. Declutter dense labels without moving geographic positions. Ensure keyboard users can reach every block by code or district using a labelled picker. Keep focus visible after re-rendering.
- Make Zoom to Block useful for inspecting 30 m cells. Aim for the footprint to fill roughly 60% of the shorter unobstructed dimension, with padding. Check X05 and X13. Wrap long footprint coordinates and check internal clipping at 390 px width. Keep the first decision and key buttons easy to reach.

## 2. Keep every comparison and export consistent

Source inspection found two selection paths. In app/web/js/views.js, renderCompare overrides the selected alternative for the 2021-only preference. In app/web/js/export.js, exportCSV reads altRow(ctx) from the previous rank. Reproduce the following sequences before patching and save the observed results. If a path is already guarded, document that evidence and retain a regression test.

1. At stage B in Compare, select rank 5, X05 → X16. Switch to 2021 map only. The visible plan with X13 must also be the active plan in the map, highlighted row, CSV and printable brief. Check the actual downloaded is_selected field.
2. Select rank 5 again under the six scenarios and return to Decision. Verify that the default best-swap statement about X13 cannot be paired with an X16 table or a difference calculated for another comparator.
3. Exercise rank 1, a non-default swap, restrictive filters, sorting, hectares, latest-only, X05 unavailable and reset. Include a filter that would hide the displayed selection. Make any reset or hidden selection explicit. Do not silently mark an unrelated row.

Use a single resolved view state for the recommendation, comparator, preference, simulation, units, filters, stage and exports. Distinguish the recommended plan from the selected comparator. Export exactly the advertised rows and units. Label any additional percentage columns clearly. A loss percentage and an area in hectares cannot share a unit label. Preserve exact values for ranking. Keep SIMULATED in the exercise screen, files and print content. Reset must restore the real view.

Check printed titles, maps, legends and footnotes at the archive, design, monthly and later-map stages. Before selection, omit any future eligibility or decision legend. Show only information visible at that replay stage. Describe replay order as a convention where actual availability is unknown.

## 3. Test rapid replay and delayed responses

Treat this as a source-level risk pending reproduction. In app/web/js/app.js, update changes S.stage before awaiting loadStage. A late response can leave controls and data on different stages. Inspect the automatic restart from B and printing during playback as well.

Test with deliberately delayed and reversed local responses, including B → archive → A, moving backwards during playback, a failed request followed by a successful one, and a late overlay response. Include deep links with invalid future selections. Install a generation guard or equivalent, commit stage and payload together and discard obsolete success and error responses. Prevent stale CSV and print output while loading. Pause playback for a stable print snapshot. Earlier stages must never display later decisions, layers or values, including transient frames, tooltips and accessibility text. Check B03 before and after the late June 2021 record becomes visible.

## 4. Verify the research values and final package

Use read-only comparisons with the existing evidence. Record expected and observed values. Report any unresolved disagreement without altering the reference to fit the app.

- Verify all 111 plans including keep and 110 single swaps, six losses, ranks and tie breaks. The conservative maximum regret is 12.49% for keep and 15.58% for X05 → X13, a difference of 3.09 percentage points. X14 ties on the maximum and loses on the secondary criterion.
- Separately verify the post-hoc bound. The lowest one-swap lower bound is 649/4276 for X05 → X16. The keep upper bound is 259/2074. Their difference is 2.69 percentage points after rounding. This compares all allowed single swaps under the specified uncertainty bounds. It gives no guarantee about actual field conditions or other decision rules.
- Check all 39 stages, 31 footprints, four exclusions, 1,116 monitoring rows and 822 reportable months across blocks, including 160/180 for the shortlist. Verify 180 below the cohort threshold, 114 otherwise suppressed, four zero-cohort blocks and X12 with nine pixels. Inspect gaps, both age fields and the separation of retrospective outcomes. Compare protected input hashes before and after.
- Build dist/ECORESOLVE-7.0.1.zip separately from 7.0.0. Keep the app release version distinct from unchanged evidence versions. Include Start ECORESOLVE.cmd, runtime assets, instructions and attribution. Exclude development dependencies, caches, private paths, raw imagery, secrets and test fixtures. Use loopback only.
- Extract the exact ZIP to a clean path containing spaces outside the repository. Launch there with no repository, external requests or admin privileges required. Repeat all prior launcher and browser checks plus the regressions above. Verify port fallback, shutdown, restart, corrupt file handling and cold offline operation. Run the full Python suite. Record actual versions, warnings, skips and limitations. Clearly separate declared compatibility from tested environments.
- Test desktop, laptop, tablet and phone. Retain matched before/after map images, usable zoom, missing monitoring, selected rank 5, 2021-only and hectares with the active chart visible, replay and simulation. Inspect rendered screenshots and PDFs. Parse the actual CSV downloads. Include keyboard navigation. Use existing browser tooling. Document unavailable optional environments honestly. If any runtime file changes, rebuild and repeat verification on the final archive.

## 5. Close the two writing tracks separately

Produce a concise engineering report for a CS project review. Explain the decision problem, architecture, data provenance, replay, optimization, what the application can demonstrate and its limitations. Include a readable diagram and a worked X05/X13 example. Explain why the map-specific top five can change while the robust choice stays fixed. The original five also matched the GLCLUC-only list. Avoid superiority claims. Mapped crop–tree proximity motivates a survey. It cannot establish agroforestry, planting suitability, forest resilience or field benefit. Describe the software as a historical research prototype. Include a corrected three-minute demo that explicitly reselects X05 after visiting X13.

Prepare manuscripts/landsat_recovery_limits_draft3.md as a clean review copy from draft 2.2. Keep the Karnataka recovery-timing question central. Maintain a separate changelog and evidence table for all numerical claims, figures, tables and citations. Remove internal workflow narration from the paper. Verify signs, denominators, uncertainty types, dates and matched counts against the source reports. Separate the signed drought-minus-placebo contrast from the unmatched 21.7% versus 5.8% impact comparison. Distinguish limited resolution from evidence of zero biological lag. Recount the abstract. Keep engineering and app results separate.

In the final project summary, retain the exploratory status of the international hindcast, uncertainty spanning zero under unresolved labels and the Phase 4 INCONCLUSIVE coverage verdict. No held-out performance was measured. Preserve the incomplete rainfall sensitivity. Avoid claims of novelty or publication readiness beyond the available literature and evidence.

Use existing sources only. List missing full texts, dates, permissions and author checks in a PI checklist. Do not invent citation details, author names, model versions or human verification. Record the OpenAI assistant's review of the supplied Phase 7 materials and preparation of this brief in the project contribution log. Distinguish those activities from article drafting. Keep Appendix C provisional for PI review.

## 6. Return and stop

Deliver the tested runnable ZIP separately, a compact reports/phase8/phase8_diagnostics.zip with relative links, example exports, screenshots, test logs, parity checks and manifest, plus the engineering report, demo, manuscript, evidence table and PI checklist. Verify the extracted diagnostics and give SHA-256 digests for both final archives. Document local launch, test and rebuild commands and which rebuilds need private caches. Update project records, archive the prior handover and give exact paths and local commit IDs.

Report READY FOR LOCAL RESEARCH DEMONSTRATION only if the map, export, replay, integrity and packaged-launch checks pass. Otherwise repair within Phase 8 where possible and report BLOCKED with the precise residual issue. Give a separate manuscript review status. Outstanding PI decisions do not block a verified local demonstration. No automatic Phase 9. Stop after this handover.
