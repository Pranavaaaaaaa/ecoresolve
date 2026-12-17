# Recovery-interval methodology: paired interval-censored greenness and moisture recovery (Phase 2, §8)

Code: `src/ecoresolve/recovery/intervals.py` (tests: `tests/test_intervals.py`, 11 tests) and
`src/ecoresolve/recovery/baseline.py` (tests: `tests/test_baseline.py`). Terminology: this is **spectral**
recovery of NDVI (greenness) and NDMI (a moisture-sensitive index). Neither is evidence of ecological recovery.

## 1. Clock and anomalies
- **Clock:**
  - t is an integer month relative to t0, the first month after the regional episode ends (retrospective, descriptive).
  - Negative t is allowed: recovery can begin during long episodes.
- **Monthly composite:** the median of all clear harmonised observations in the month (any sensor).
  The number of observations is kept, and months without a clear observation are missing. Nothing is interpolated.
- **Baseline** (origin-safe, event-specific):
  - per pixel and calendar month, the median and 1.4826 × MAD of composites from calendar months m−1, m, m+1;
  - taken from the **8 years before onset**, excluding earlier regional episodes and the 12 months after each;
  - at least 4 reference values per pooled month, and at least 9 of 12 calendar months defined, otherwise the pixel is `no_baseline`;
  - the spread is floored at 0.02 index units, so near-zero dry-season spreads cannot inflate anomalies
    (see the baseline artefact in the Mongolian-plateau study, doi:10.1016/j.ecolind.2026.115683).
  - Variants: expanding (all years since 1994), 5-year, linearly detrended (trend fitted on pre-onset
    deseasonalised values and extrapolated; sensitivity only, because detrending can absorb a genuine drought signal),
    and a 0.05 spread floor.
- **Anomaly:** z = (x − centre) / spread.

## 2. Single-index recovery interval
1. **Impact.**
   - Within the impact window [onset − t0, +6], at least **2 consecutive valid observations**
     (≤ 3 missing months apart) must have z ≤ −1.0.
   - The trough is the minimum among observations in such runs.
   - Otherwise the pixel is `not_impacted`; with no valid observation in the window it is `no_data`.
   - The 2-observation requirement was adopted after the single-observation rule flagged 36% (NDVI) of pixels
     in a non-drought placebo window as impacted. The rule change is recorded in DECISIONS D-012, with the
     single-observation rule kept as the `impact_single_obs` variant. The change was made before any lag summaries
     were computed for the full pilot.
2. **Recovery.** The first run of **2 consecutive valid observations** after the trough with z ≥ −0.5
   (≤ 3 missing months apart). The recovery month T is the unknown month the persistent run began.
3. **Interval** T ∈ [L, U]:
   - U = month of the first observation of the confirmed run;
   - L = 1 + month of the last valid observation before U with z < −0.5;
   - L = U when the months are observed back to back (`exact`). An unconfirmed recovered observation before U
     cannot narrow the interval, because L is set by the last *non-recovered* observation.
4. **Right censoring:**
   - no confirmed run before the end of follow-up gives T ∈ [L, ∞);
   - follow-up ends at the earliest of: 24 months after t0, the month before the next regional onset, or the data end (2023-10).
   - Censoring is **never** non-recovery.
5. **Relapse** (the "contradictory" trajectory): after a confirmed recovery, a later valid observation with z ≤ −1.0
   within follow-up. T stays at the first confirmed recovery, and `relapse = True` is reported.
   **Defect found in the pilot:** this single-observation rule flags 63–72% of recovered trajectories, so at the
   observed noise level it is noise-dominated. It must be redefined with persistence before use.
6. **Repeated disturbance:**
   - a new regional onset ends follow-up, which censors the trajectory;
   - earlier episodes are excluded from the baseline;
   - land conversion between map epochs is a flagged competing outcome (it cannot be dated within the 5-year epoch).

## 3. Paired lag D = T_M − T_G
- With T_G ∈ [L_G, U_G] and T_M ∈ [L_M, U_M]: **D ∈ [D_min, D_max] = [L_M − U_G, U_M − L_G]**.
- U = ∞ gives D_max = +∞ (moisture censored) or D_min = −∞ (greenness censored).
- Both indices come from the same scenes, so their observation masks are almost identical. Their intervals still
  differ because their threshold crossings differ.

| class (threshold k ≥ 1) | moisture lag (D ≥ k) | greenness lag (D ≤ −k) |
|---|---|---|
| definite | D_min ≥ k | D_max ≤ −k |
| ruled out | D_max < k | D_min > −k |
| indeterminate | otherwise, both intervals finite | same |
| unresolved (censored) | otherwise, an infinite bound | same |

- The sign class is moisture-later (D_min ≥ 1), greenness-later (D_max ≤ −1), simultaneous (D_min = D_max = 0) or ambiguous.
- If only one index is impacted, the pixel gets an impact pattern (`greenness_only` or `moisture_only`) and D is
  undefined. These pixels are counted in the eligible denominator and reported separately.

Tested cases: fully observed (exact), interval-censored by cloud gaps, right-censored, not impacted, no data,
persistence broken by a long gap, relapse, censored pairs (both directions), undefined pairs, single-observation impact
rejected, and a synthetic coverage test where random masks never exclude the true noise-free recovery month (300 trials).

## 4. Population estimands and denominators
| population | definition |
|---|---|
| P0 eligible | drought pixel-episodes in the stratum, with both baselines and impact-window data |
| P1 both impacted | P0 with both indices impacted (D bounds defined, possibly infinite) |
| P2 complete cases | P1 with both recovered (finite intervals) |
| P3 exact | P2 with L = U for both indices |

- **Prevalence identification bounds** (no assumption about where open cases fall):
  - lower = definite / N;
  - upper = (definite + indeterminate + unresolved) / N.
  - Over P0, pixels without a defined D count as "no lag".
- **Quantiles of D:** because D_min ≤ D ≤ D_max pixel by pixel, Q_p(D_min) ≤ Q_p(D) ≤ Q_p(D_max) for every p.
  This gives bounds on the median and IQR over P1 without assuming a distribution.
- Exact pairs (P3) give a point distribution, but P3 is a **selected subset**: pixels with dense observations
  and fast recovery. It is never reported alone (see the selection-bias table).

## 5. Uncertainty
- Pixels are not independent.
- CIs are percentile intervals from a cluster bootstrap over the 12 spatial blocks (1,000 replicates), plus a
  two-way bootstrap over blocks × regional episodes that also reflects having only 5 episodes.
- Leave-one-episode-out pooled estimates show how much any single episode drives the result.

## 6. Measurement noise: an important caveat found in this phase
- The interval bounds contain the recovery time **defined on the observed noisy z series**. Noise can still move the
  threshold crossing away from the latent recovery time.
- SYNTHETIC experiment (`h1a_summaries.py::synthetic_experiment`):
  - true D = 0 for every unit;
  - real pilot observation masks;
  - step recovery from z = −2 to 0;
  - iid Gaussian noise.
- Result: "definite" lags of ≥ 2 months appear in **about 4–5% of pairs at noise SD 0.3, 17–18% at 0.6 and 26% at 1.0**
  in each direction. The empirical month-to-month noise of the pilot anomalies is about 0.5–0.6 z-units.
- Consequences:
  1. "Definite lag" means definite **given the measured anomalies**. It is not proof of a physical lag.
  2. A raw prevalence of definite moisture lag must be compared with the noise-only false-positive rate at the
     empirical noise level.
  3. With equal noise in both indices, noise produces moisture-later and greenness-later lags **symmetrically**.
     The asymmetry between them is the more robust descriptive signal.
- Future work (forecasting phase): a measurement-error-aware model, e.g. a latent state-space or hidden-Markov
  recovery model with per-index observation noise, instead of thresholding raw anomalies.

## 7. Estimators considered for the population distribution of paired censored lags
- **Bivariate nonparametric MLE for interval-censored pairs (Turnbull-type):**
  - the MLE is not unique within regions of the plane;
  - it is computationally heavy for about 10^4 units with infinite bounds;
  - it assumes censoring is independent of the outcome, which is doubtful when cloudiness is seasonal and recovery
    is monsoon-driven.
  - Not adopted in this phase.
- **Parametric or copula models** for (T_G, T_M) with interval censoring: possible in the modelling phase.
  They need distributional assumptions the pilot cannot yet check.
- **Midpoint or multiple imputation:** rejected for primary reporting, because it turns intervals into point dates.
- **Adopted now:** transparent identification bounds (§4) with a cluster bootstrap. This follows the strategist's
  instruction to report bounds where a reliable estimator is not yet justified.
- References for the bivariate interval-censored NPMLE and copula approaches are still to be found and verified;
  none are cited here from memory.
