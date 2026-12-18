# Placebo and negative-control protocol (Phase 2B), pre-specified 2026-12-18

Implemented in `scripts/revised_h1a_analysis.py::region_windows`. The rule below was written and coded **before**
any placebo outcome was computed with it. Windows are selected from rainfall only; vegetation outcomes are never
used for selection.

## Why
- The Phase-2 rule (dry fraction ≤ 0.15, ≥ 12 months after any episode) left one usable placebo window
  (P202010, 40 both-impacted pixel-episodes). That is too few to estimate a placebo lag distribution.
- A negative control must reproduce the drought analysis as closely as possible, except for the drought itself.

## Relaxed, pre-specified rule (per development region)
1. **Season matching.** A placebo pseudo-onset month must have the same calendar month as the onset of at least
   one real regional episode in that region.
2. **Duration matching.** The pseudo-episode lasts the median duration of that region's real episodes. The impact
   window, t0 = end + 1 and follow-up are then defined exactly as for real episodes.
3. **Rainfall criterion.** The regional SPI-6 dry fraction (CHIRPS, retrospective 1981–2010 reference) is
   ≤ **0.25** in every month from pseudo-onset to pseudo-end + 6 months. The real-episode threshold is ≥ 0.5.
4. **Separation.**
   - The pseudo-onset is ≥ **6 months** after the end of any real episode. It was 12 months in Phase 2.
   - No real episode overlaps [pseudo-onset − 6 months, pseudo-end + 12 months].
5. **Follow-up.** At least 12 months of follow-up before the next real onset or the 2023-06 lock. Follow-up is
   truncated at the earliest of 24 months, the next real onset − 1 month, and the lock.
6. **Non-overlap.** Qualifying pseudo-onsets are taken in chronological order. A new placebo window must start
   ≥ 12 months after the previous placebo window ended. **All** qualifying windows are used; none is dropped after
   inspection.
7. **Candidate period.** Pseudo-onsets from 1997-01 to 2021-12.

## Matching diagnostics (reported, not used for selection)
For each placebo and drought window: season, observation frequency (valid observations in follow-up), sensor
composition (TM / ETM+ / OLI share), vegetation strata mix and follow-up length. These are reported side by side in
`reports/revised_h1a_results.md`, so residual differences between drought and placebo windows are visible.

## Outcomes reported for placebo windows
- False "disturbance" detections: the impact rate per index, and both indices together.
- Apparent discordance: π⁺_k, π⁻_k and A_k, computed with every method and data variant exactly as for droughts.
- Relapse flags, old and new (below).

## Relapse-after-recovery flag (redesigned)
- **Old (kept for comparison):** any single valid observation with z ≤ −1 after the confirmed recovery. In the
  pilot it fired for 63–72% of recoveries, which shows it is dominated by noise.
- **New, M0:** ≥ 2 consecutive valid observations with z ≤ −1, gaps ≤ 3 months, after the recovery month U and
  within follow-up (`ecoresolve.recovery.intervals.persistent_relapse`).
- **New, M2/M3:** posterior probability that the latent anomaly stays ≤ −1 for ≥ 2 consecutive months after the
  sampled recovery month, within follow-up. A relapse is called if the probability is ≥ 0.9.
- Both are reported for drought and placebo windows. The placebo rate is the noise reference for the flag.
