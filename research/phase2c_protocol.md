# Phase-2C protocol (frozen 2026-12-19, before any Phase-2C modelling; DECISIONS D-027)

**Machine-readable companion:** `configs/phase2c_split_manifest.json`.

Nothing below may be changed after the corresponding computation has started, unless a DECISIONS entry records the
change and the reason. All results are **exploratory, development-region** evidence about **spectral** recovery.
They do not show ecological recovery, causal drought effects or validated predictive skill.

## 0. Research decision (strategist)
- The directional "moisture later" hypothesis is **closed as unsupported** in the development sample.
- Paired lag is not forecast.
- Two separate lines of work:
  - (i) a methods-paper evidence table on when Landsat can resolve paired recovery times;
  - (ii) a block-level feasibility hindcast of sustained joint spectral recovery within 6 months.

## 1. Locks
- **Spatial:** the locked districts are listed in the manifest, by footprint with a 10 km buffer:
  - Northern Dry: Bijapur, Bagalkot, Gadag;
  - Raichur;
  - Davanagere;
  - Western Ghats: Kodagu, Chikmagalur, Shimoga, Uttara Kannada;
  - **newly locked:** Mysore and Chamarajanagar.
- **Temporal:** every vegetation outcome from **2023-06-01** onward is sealed in every region.
  - Loaders drop scenes dated ≥ 2023-06-01 before compositing.
  - No label, confirmation, smoothing, training, normalisation, window selection or tuning may use them.
  - A hindcast horizon is excluded if its confirmation window reaches 2023-06.
- **Audit:** `scripts/phase2c_lock_audit.py` reads metadata only (file dates, scene dates, footprints). Exposures
  are classified as:
  - (a) footprint/metadata;
  - (b) cached but not computed into labels;
  - (c) inspected values.
  Class (c) records are excluded from any future final test.
- **The 31 development blocks stay development permanently**, whatever zone the taluk crosswalk assigns.

## 2. Reconciliation (§1 of the strategist's brief)
- **One record per pixel × block × window × variant × method.** The M0 record is recomputed with its full
  interval fields: trough, L, U, last valid observation and number of valid observations, per index.
- **Mutually exclusive final paired states within P1** (both indices impacted):
  - `both_recovered`;
  - `G_recovered_M_censored`;
  - `G_censored_M_recovered`;
  - `both_censored`.
  - The four must sum to P1 exactly (a tested invariant).
- **Censoring** is counted **within P1** unless a field name says otherwise (`*_anyP0`).
- **Endpoint by horizon:** for h = 3, 6, 12, 24 months after t0 (the first month after episode end), the paired
  status is one of:
  - recovered-by-h (both U ≤ h);
  - not-recovered-through-h (some index has L > h);
  - unresolved (otherwise).
- **Cohort source:** GLCLUC epoch ≤ onset year − 1. Windows with onset ≤ 2000 have no earlier map. They use the
  2000 map and are flagged `cohort_after_onset`.
- **Dry-season NDVI:**
  - The H1a strata use the episode's own pre-onset baseline centre (Feb–Apr). This is to be verified by test.
  - The strata-audit value (≤ 2012 median) is descriptive only.
- **Matched drought − placebo contrast:**
  - **Matching:** same block; same sensor era (onset < 2013 vs ≥ 2013); placebo onset month in the drought onset
    season (already enforced); placebo follow-up ≥ 12 months; valid-observation count in the first 12 follow-up
    months within a factor of 1.5.
  - **Contrast:** A₂(drought unit) − mean A₂(matched placebo units), averaged by event, then across events.
  - **Uncertainty:** cluster × block bootstrap.
  - **Sensitivity:** leave-one-event-out, and leave-one-placebo-out (P200409 stays in the primary result).
- **Terminology:** non-drought anomalies are "impact flags in placebo windows", not "false positives". No
  reference truth exists.

## 3. Bounded trajectory experiment (one model family, one fitting pass)
### 3.1 Model TM (partially pooled mean recovery path)
- **Data:** for each block × window and index i ∈ {G, M}, m_i(t) is the mean z over the window's P0 woody pixels
  that are valid in month t.
  - A month counts only if ≥ 30% of P0 pixels are valid.
  - t = months since the episode ends (t = 0 is the first month after the end); t = 0 … follow-up end.
- **Curve:** μ_i(t) = −A_i·[r_i + (1 − r_i)·exp(−t/τ_i)].
  - A_i is the amplitude at t = 0 (> 0);
  - r_i ∈ [0, 0.95] is the unrecovered fraction, allowing incomplete recovery;
  - τ_i ∈ [0.25, 60] months.
  - Index-specific timing τ_i and amplitude A_i.
- **Partial pooling:**
  - one event-level fit pools all blocks of the window's region × episode;
  - each block fit then penalises (log A, logit r, log τ) towards the event values with prior SDs (0.5, 1.0, 0.5);
  - fitted by weighted least squares, with weights = number of valid pixels.
- **Mean-curve timing estimand:** T*_i = the first integer t ≥ 0 with μ_i(t) ≥ −0.5.
  - It is +∞ if r_i·A_i ≥ 0.5 (non-recovery of the mean).
  - ΔT* = T*_M − T*_G.
  - **This is not the proportion of pixels recovered.** That estimand belongs to M0/M2/M3 and is never compared
    with ΔT*.
- **Uncertainty:** parametric bootstrap, B = 200.
  - A bivariate AR(1) residual process (φ_i, σ_i, cross-correlation) is estimated from the block-mean z of the
    pre-onset reference window (96 months, earlier episodes masked).
  - It is simulated at the observed months, added to the fitted curve, and refitted.
  - Intervals are 90% percentile intervals.
- **Calls:**
  - "moisture later" if the 90% interval of ΔT* lies entirely ≥ 0 with median ≥ 2;
  - "greenness later" symmetrically;
  - otherwise no call.
- **Abstain** if:
  - the fit fails;
  - A_i < 0.75 for an index (mean deficit too small);
  - T* is infinite in > 50% of replicates;
  - the ΔT* interval is wider than 12 months.
- **Comparator C0 (same target):** M0 interval logic applied to the block-mean series. Impact ≤ −1 for 2
  consecutive observations; recovery ≥ −0.5 for 2; gap ≤ 3. This gives [L_i, U_i] and ΔT* bounds
  [L_M − U_G, U_M − L_G].
  - "Call" if the bounds exclude (−2, 2) on one side.
  - "Abstain" if either index is not impacted or is censored.

### 3.2 Simulator (frozen; `src/ecoresolve/recovery/trajectory.py: simulate_block`)
- **Masks:** real per-pixel valid masks drawn at random from all three development groups (eastern, central, NE),
  each attached to a real window end month.
- **Pixels:** 120 per simulated block.
- **Truth per pixel:** z = mean path + shared block process + pixel process + measurement noise.
  - shared block process: AR(1), φ = 0.5, sd 0.7, G–M correlation 0.94 (near the 31-block estimates);
  - pixel process: AR(1), φ = 0.5, sd 0.4, correlation 0.5;
  - measurement noise: sd G 0.75, M 0.55 (unequal);
  - pixel timing jitter: ±1 month, uniform.
- **Default mean path:** exponential, A = 2.5, T*_G ~ U{2, …, 8}, and T*_M = T*_G + lag.
- **Truth estimand:** ΔT* of the noise-free block-mean path, the mean of pixel deterministic paths.
- **Scenarios (14):**

  | id | content |
  |---|---|
  | S0 | null |
  | Sp2 / Sm2 | lag +2 / −2 |
  | Sp4 / Sm4 | lag +4 / −4 |
  | S_uneq | null; noise sd G 1.0, M 0.4 |
  | S_offset | null; NDMI −0.3 z from month 3 after the end (unremoved sensor step) |
  | S_delay | null; both indices plateau 3 months before recovering |
  | S_delayM | NDMI starts recovering 3 months later; same shape |
  | S_logistic | lag +2; logistic shape, **outside the family** |
  | S_linear | null; linear ramp, **outside the family** |
  | S_recur | null; second dip of 1.5 z at months 8–10 |
  | S_nonrecM | NDMI non-recovering (r·A = 0.8) |
  | S_nonrec2 | both non-recovering |

- **Runs:** 5 independent repetitions × 60 simulated blocks per scenario. Seeds are 20261219 + 1000·scenario +
  rep. Evaluation draws are fresh (not used for any fitting choice).
- **Metrics by scenario**, with Monte Carlo SE across repetitions: bias, 90% coverage, interval width, call rates
  (false alarm when the true |ΔT*| < 2; sensitivity when the true |ΔT*| ≥ 2 in the right direction) and abstention.

### 3.3 Acceptance and failure rules (frozen)
TM is "accepted for a future phase" only if **all** of these hold:
- (1) false-alarm rate ≤ 0.10 in S0, S_uneq, S_delay, S_linear and S_recur;
- (2) sensitivity ≥ 0.50 in Sp4 and Sm4, and ≥ 0.25 in Sp2 and Sm2;
- (3) coverage ≥ 0.80 among non-abstained cases in S0, Sp2, Sm2, Sp4, Sm4 and S_uneq;
- (4) abstention ≤ 0.40 in the same scenarios;
- (5) |bias| ≤ 1 month in the same scenarios;
- (6) on real data, the call rate in matched placebo windows is ≤ 0.10.

Otherwise TM is **failed** and archived with its scorecard.
- S_offset, S_nonrec* and S_logistic are reported, not required.
- No rule may be met by abstaining or by suppressing calls. Rule (2) is mandatory.
- The same metrics are reported for C0.
- The real-data fit runs **once**, after the scorecard, whatever its outcome.

## 4. Conditional block-level hindcast
### 4.1 Preconditions (all must pass, otherwise forecasting is skipped and the failed checks are returned)
- P-a: the row-reconciliation tests pass.
- P-b: the cutoff-invariance test passes. Removing or altering all data from month ≥ issue leaves the risk set,
  issue-time features and assignment unchanged.
- P-c: gap-handling tests pass.
- P-d: no confirmation month ≥ 2023-06.
- P-e: the trigger product is IMD 1951–2000 SPI and every issue is ≥ 2001-01.
- P-f: fold-isolation test. No training label's confirmation month is ≥ the test issue month.

### 4.2 Target (primary)
- **Pixels:** GLCLUC tall tree at the epoch ≤ onset − 1. No dry-season-NDVI filter.
- **Episodes:** IMD 1951–2000 regional episodes in the manifest, with status "eligible". Issue = end + 4 months.
- **Baselines:** the 8 years before onset (origin-safe); data variant jensen_offset.
- **Risk set at issue,** using only months ≤ issue − 1:
  - impacted in both indices: ≥ 2 consecutive valid observations ≤ −1 (gap ≤ 3) in [onset, issue − 1];
  - **not jointly recovered:** no joint run, i.e. 2 consecutive valid months, gap ≤ 3, with **both** z_G and
    z_M ≥ −0.5, whose second observation is ≤ issue − 1;
  - **still under observation:** at least one valid observation in [issue − 4, issue − 1].
- **Label** (joint, sustained):
  - T = the start month of the first joint run at or after the last joint non-recovered observation before issue;
  - interval [L, U] as in M0, where U is the first month of the confirmed run and L is 1 + the month of the last
    valid month that is not jointly recovered.
- **Six-month status:**

  | status | rule |
  |---|---|
  | **confirmed recovery** | U ≤ issue + 5 |
  | **observed non-recovery** | L > issue + 5 |
  | **unresolved** | otherwise, including no observation after issue |
  | **competing change** | GLCLUC cropland or built at the next epoch, reported separately and excluded from fractions |

- **Block-event fractions** (N = risk set minus competing):
  - lower = confirmed / N;
  - upper = (confirmed + unresolved) / N;
  - mid = (lower + upper) / 2.
  - A block-event needs N ≥ 10 risk pixels.
- **Secondary:** separate-index recovery (G-only, M-only), same rules.
- If tall-tree block-events number < 10, the target is reported as infeasible, and mixed vegetation
  (shortveg_dense) is shown separately.

### 4.3 Models
- **H0:** the training-only historical rate, the event-balanced mean of training "mid" fractions.
- **H1:** binomial logistic regression at block-event level, weights N. Target = mid fraction.
  - **Features** (standardised on training data only):
    - mean z_G and mean z_M of the risk set at the last valid observation ≤ issue − 1;
    - regional IMD SPI-6 (1951–2000 reference) at issue − 1.
  - L2 penalty λ = 1.0, fixed. **No tuning.**
  - H1 is scored only when training has ≥ 2 clusters and ≥ 8 block-events.

### 4.4 Evaluation
- **Forward chain:** the test clusters, in order, are C200411, C200608, C201610 and C201807. Fold rule as in the
  manifest.
- **Leave-one-cluster-out** is a separate transfer diagnostic. No random or pixel splits.
- **Metrics per test block-event:**
  - |p − lower|, |p − upper|, |p − mid|;
  - distance to [lower, upper] (0 inside);
  - event-balanced means;
  - the H1 − H0 difference per event;
  - coverage = scored / candidate block-events.
- **Calibration** only if ≥ 30 scored block-events; otherwise "not supported".
- **Inconclusive rule:** skill is **inconclusive** if the H0/H1 ranking (event-balanced mean AE) differs between
  lower, upper and mid labels, or flips when any single test event is removed.

### 4.5 Descriptive impact contrast (not a forecast)
- Reproduce the 30.9% vs 9.8% joint-impact contrast under:
  - (a) an equal exposure length: impact searched in [onset, onset + 7] for both kinds;
  - (b) matched observation opportunity: pixels with 4–8 valid observations in that window, and placebo
    reweighted to the drought distribution of the valid-observation count;
  - (c) event-level weighting: the mean of per-event rates.

## 5. Global (Option A) and geography
- **Keep:** the six biome groups, the original draw (seed 20261218), the Stage-2 rules and the realm locks.
- **Undetermined cells:** re-screen all 17 undetermined cells.
  - Non-boreal cells use native-resolution CHIRPS v3 (0.05°) over the same 2° window, with an ocean/no-data mask.
  - All 4 boreal cells, including the passing Nearctic cell as a comparability sensitivity, use **ERA5**
    (Open-Meteo archive API, model `era5`).
  - ERA5 is read as a 3 × 3 grid of points over the 2° window, as daily precipitation summed to months, then
    SPI-6 with the 1981–2010 reference and the project episode rule.
- Original outcomes are retained. Each re-screen is reported as a new column with its data source.
- **Screening ≠ forecasting:** these rainfall products are for screening only. Origin-safe feature design is a
  later, separate task.
- **Planning audit:**
  - 8 blocks per feasible cell, as a planning target only;
  - ESA CCI 300 m tree fraction in 1.92 km windows (can 4 "tall-tree-proxy" blocks exist?);
  - MCD64A1 burned fraction (2 sample years);
  - snow and low-observation months;
  - six-month follow-up observability.
  - **No 30 m vegetation extraction** outside Karnataka.
- **Taluks:**
  - geoBoundaries IND ADM3 polygons (vintage recorded) × Karnataka Revenue Department Table 1;
  - block footprints are assigned by area share; split or uncertain assignments are reported;
  - old IDs and roles are preserved.
