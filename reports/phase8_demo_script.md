# ECORESOLVE 7.0.1: three-minute demonstration script (corrected in Phase 8)

*Replaces the Phase-7 script for release 7.0.1; `reports/phase7_demo_script.md` is kept unchanged. Every step below was
performed in a browser on the packaged release by `app/e2e/phase8_demo_walkthrough.cjs`; its screenshots and checks are
in `reports/phase8/demo/`.*

**Corrections to the Phase-7 script.**
- The launcher is `Start ECORESOLVE.cmd`.
- **X05 is explicitly reselected after visiting X13.** The Phase-7 script selected X13 at 1:00 and then pressed
  **Block** at 1:30 "on X05", but **Block** zooms to the *selected* block, so it showed X13.
- The simulation button is labelled **What if X05 is unavailable?**.
- Block selection uses the **Go to block** list above the map.

**Start.** Extract `ECORESOLVE-7.0.1.zip` and double-click `Start ECORESOLVE.cmd`. The browser opens on **Decision ·
Stage B**. Begin by pointing out the two chips at the top, "Historical replay" and "Field verification unknown".

| Time | Do | Say |
|---|---|---|
| 0:00 | Point at the headline **Keep all five survey blocks** and the five green IDs B03, X05, X06, X07, X17. | "This is a historical replay of a desk-based survey plan. After WorldCover 2021 arrived, the conservative choice is still the original five. No block has been visited." |
| 0:20 | Point at the two cards, **12.49%** (keep) and **15.58%** (X05 → X13), and the line "Keeping is 3.09 pp better". Open the definition card. | "Regret is the share of mapped crop–tree proximity that a plan misses compared with the best five blocks for the same map and radius. It is not a probability or a cost. In the worst case keeping misses 12.49%; the best swap could miss 15.58%." |
| 0:40 | Click **Compare with X05 → X13**. Point at the six scenario rows; the hatched amber marks are the 2021 ranges. | "On the four original scenarios the swap is worse. On the 2021 map it is best, but 2021 labels are incomplete, so those are ranges, not confidence intervals." |
| 1:00 | Open **Block evidence**. In **Go to block**, choose **X13 · Gulbarga** and point at the monitoring panel. | "X13 has strong 2021 map evidence but no tall-tree cohort, so it has no Landsat monitoring at all. That is missing monitoring, not an absence of change." |
| 1:15 | In **Go to block**, choose **X05 · Chitradurga** again. Point at the monitoring strip. | "Back to X05, the block the swap would drop. It has 17 cohort pixels and 29 of 36 months reportable; gaps stay blank, not zero. Monitoring never selects blocks." |
| 1:30 | With X05 selected, press **Block** on the map. | "Block zooms to the selected block. At this zoom the true 1.92 km footprint shows the 30 m crop–tree proximity layer: black is definite, amber is undetermined." |
| 1:45 | **Compare plans → 2021 map only**. | "If we trusted only the latest map, X13 would replace X05, with zero 2021 regret but 15.58% on the original maps. This changes the display only; nothing is saved." Then switch back to **Six scenarios (default)**. |
| 2:05 | Back on **Decision**, click **What if X05 is unavailable?**. The view moves to **Compare plans** under a dashed SIMULATED banner. | "This is a clearly labelled simulation. Of 22 feasible replacements, X13 and X14 tie on the worst case, and X13 has the lower mean." |
| 2:25 | **Reset (end simulation)**. | "One action resets it; the evidence is unchanged." |
| 2:35 | **Print brief** (or **Export CSV**). | "The brief records the stage, the compared plan, the IDs, the six losses, source versions and caveats. Nothing is shared automatically." |
| 2:50 | Optional: stage list → **End of 2021-06**. | "Earlier replay stages show only what was known then: no plan and no 2021 map." |

**What not to say.** Crop–tree proximity motivates a survey; it does not establish agroforestry, planting suitability,
forest resilience or any field benefit. The application is a historical research prototype, not an operational
system.
