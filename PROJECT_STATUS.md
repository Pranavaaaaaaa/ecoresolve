# Project status: 2026-12-19 (end of Phase 2C)

**Phase 2C is complete and stopped at the phase boundary.** It covered the strategist's review: close the
moisture-later hypothesis, reconcile, then run bounded experiments. The next step is the strategist's review of
`RESEARCH_HANDOVER.md`. Phase-2B status and handover are preserved in `RESEARCH_HANDOVER_phase2b.md` and git.

## Where we are
**Hypothesis.** Moisture-later is **closed as unsupported** in the development sample. Paired lag is not forecast.

**Locks** (frozen manifest `configs/phase2c_split_manifest.json`):
- locked regions: Northern Dry, Raichur, Davanagere, the Western Ghats, plus Mysore and Chamarajanagar;
- every vegetation outcome from 2023-06 onward is sealed in all regions;
- lock audit: 0 blocks inside a locked footprint; X11 sits in the Raichur buffer (4.9 km) and has a final-test
  exclusion.

**Reconciliation.**
- M0 is reproduced row for row.
- The denominator discrepancy was a labelling error: censoring was counted over P0 and all windows. Estimates are
  unchanged.
- **Drought minus matched-placebo A₂ is ≈ 0 for every method**, so the M3 greenness-later asymmetry is not
  drought-specific.
- The detectable drought signal is impact occurrence: 21.7% vs 5.8% event-balanced at equal exposure.

**Hindcast.** Six-month joint spectral recovery among tall-tree risk pixels:
- feasible (36 block-events, 11 events, 5 clusters, 7% unresolved);
- skill over a historical rate is **inconclusive**.

**Trajectory model (TM).** One frozen pass. All 6 acceptance rules pass, but real block-mean deficits are small, so 74% of drought block-windows abstain. No moisture-later call; greenness-later calls occur at a similar or higher rate in placebo windows. See `reports/phase2c_trajectory_scorecard.md`.

**Zones.** Blocks are mapped to the official agro-climatic zones:
- the "dev_ne_dry" group spans NE Transition, NE Dry and Northern Dry;
- most zones are shared with locked districts, so no zone-transfer claims.

**Global, Option A.** All 17 undetermined cells re-screened and all pass. Planning audit in
`research/global_benchmark_design.md` §4.6. No 30 m extraction outside Karnataka.

## Code and tests
- **New modules:** `recovery/endpoints.py`, `recovery/trajectory.py`.
- **New scripts:** `phase2c_lock_audit.py`, `phase2c_reconcile.py`, `phase2c_hindcast.py`,
  `phase2c_trajectory_experiment.py`, `phase2c_taluk_mapping.py`, `phase2c_global_rescreen.py`.
- **93 unit tests pass.**
