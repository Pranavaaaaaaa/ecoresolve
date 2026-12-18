# Synthetic recovery validation (Phase 2B): SYNTHETIC RESULTS ONLY

> Every number here comes from **simulated** trajectories. They show what the methods can and cannot identify
> under controlled conditions resembling the pilot's observation pattern. They are **not** evidence about real
> vegetation, and synthetic performance is not ecological validation.

- **Code:** `scripts/synthetic_recovery_validation.py`, using the truth model in `src/ecoresolve/recovery/synthetic.py`
  (tests: `tests/test_synthetic.py`).
- **Figure:** `figures/synthetic_recovery_validation.png`.
- **Outputs:** `reports/synthetic/synthetic_metrics_by_scenario_lag.csv`, `scenarios.json`,
  `synthetic_fitted_params.json`.
- **Reproduce:**

  ```
  python scripts/synthetic_recovery_validation.py
  python scripts/synthetic_recovery_validation.py --only realistic_phi0.35_procrho0.9
  python scripts/plot_synthetic_validation.py
  ```

  The full run takes about 12 minutes.
- **Version note:**
  - The first run used a truth generator that put the latent curve exactly on −0.5 at the nominal month, so floating
    point delayed realised recovery by one month in about half the pixels. `tests/test_synthetic.py` caught this.
  - All metrics were always scored against *realised* truth, and the corrected rerun changed results by ≤ 0.02.
  - The pre-fix metrics are kept in `data/intermediate/synthetic_metrics_pre_generator_fix.csv`.

## 1. Design
- **Truth.**
  - For each simulated pixel, NDVI and NDMI latent anomalies are environmental AR(1) variability, plus a drought dip
    of depth `depth` z that recovers exponentially.
  - The curve first exceeds −0.5 at T_G (uniform 1–10 months after episode end) and at T_M = T_G + nominal lag.
  - Nominal lags: −4, −2, −1, 0, +1, +2, +4. Positive means moisture recovers later.
- **Observation.**
  - Measurement noise with sd 0.55 (NDVI) and 0.53 (NDMI) z, the median pilot noise estimated in Phase 2.
  - Missing months are copied **from real pilot pixels**: the actual Kolar/Chikkaballapura cloud, SLC-off and
    scene-gap masks.
- **Realised truth.** Recovery months are scored on the **noise-free latent truth**, which still contains
  environmental variability, using the same persistence rule.
  - Environmental variability makes realised lags differ from nominal ones. At nominal lag 0 the realised mean D is
    +0.41, and 37% of pixels have a realised D ≥ 2.
  - Discordance is common even without any systematic lag. This is a property of the latent process, not of
    measurement.
- **Scenarios (13).** Truth φ = 0.7 with independent NDVI/NDMI process variability unless stated:
  - base;
  - dip depth 1.5 and 3.5;
  - slow recovery;
  - AR(1) measurement noise (ρ = 0.5);
  - correlated NDVI–NDMI measurement noise (ρ = 0.5);
  - an uncorrected NDMI sensor bias of −0.4 z;
  - half the observations;
  - noise sd 0.8 and 0.3;
  - a repeated disturbance;
  - a genuine short reversal;
  - **realistic**: φ = 0.35, NDVI–NDMI process correlation 0.9, noise sd 0.77/0.60.
    - This scenario was **added after the real-data fits** (`reports/measurement_model_comparison.md` §2). Those fits
      gave φ ≈ 0.3–0.4 and process correlation at the 0.95 bound. That was the 12 pilot blocks; across all 31
      blocks the median φ is about 0.5, between this scenario and the base scenario (φ = 0.7).
    - It is labelled post hoc. It tests the model under conditions resembling the data, and it was not chosen to
      favour any result.
- **Size.** About 300 pixels per scenario × lag. Model parameters are fitted once per scenario on a simulated
  reference window. Methods M0–M3 are defined in `research/measurement_model_methodology.md`.

## 2. Per-pixel results (base scenario)
| metric | M0 threshold | M1 median-3 | M2 univariate SSM | M3 bivariate SSM |
|---|---|---|---|---|
| "moisture lag ≥ 2" called at nominal lag 0 | 0.33 | 0.33 | 0.06 | 0.07 |
| false positive, moisture lag ≥ 2 (realised D < 2) | **0.20** | 0.19 | **0.005** | 0.011 |
| false positive, greenness lag ≥ 2 | 0.18 | 0.17 | 0.010 | 0.000 |
| sensitivity, moisture lag ≥ 2 (nominal +2 / +4) | 0.54 / 0.62 | 0.55 / 0.61 | **0.17 / 0.22** | 0.16 / 0.23 |
| T_M coverage (nominal 90%) | **0.38** | 0.37 | 0.93 | 0.93 |
| T interval width (median, months) | 0 | 0 | 7 | 7 |
| T_M bias (months; + = late) | +1.0 | +0.7 | −1.1 | −1.1 |
| D interval coverage | 0.24 | 0.26 | 0.91 | 0.91 |

1. **The threshold method (M0, the Phase-2 primary) is badly overconfident.**
   - About a fifth of non-lagged pixels are called "definite ≥ 2-month lag" in each direction.
   - Its intervals have zero width yet cover the truth only 38% of the time.
   - **Phase-2 pixel-level "definite lag" counts should therefore be read as largely noise.**
2. **When the state-space models are correctly specified (φ = 0.7), they are calibrated but have low per-pixel power.**
   - Coverage is 0.93 and false positives are ≤ 0.01.
   - A nominal 4-month lag is called "definite" in only about 22% of pixels, because posterior intervals span about
     7 months.
3. Even under correct specification, the state-space models place recovery about 1 month early. This is mean
   reversion across observation gaps, and it is shared by both indices.

## 3. Population-level estimands
Base scenario (figure, panels b and c):

| nominal lag | true P(D ≥ 2) | M3 posterior mean | M0 Manski bounds | true A₂ | M2 / M3 A₂ | M0 A₂ bounds |
|---|---|---|---|---|---|---|
| −4 | 0.20 | 0.23 | [0.18, 0.30] | −0.36 | −0.29 / −0.29 | [−0.43, −0.17] |
| −2 | 0.26 | 0.29 | [0.26, 0.38] | −0.21 | −0.14 / −0.15 | [−0.29, −0.03] |
| 0 | 0.38 | 0.40 | [0.35, 0.47] | +0.05 | +0.05 / +0.05 | [−0.09, +0.19] |
| +2 | 0.44 | 0.45 | [0.39, 0.52] | +0.12 | +0.11 / +0.12 | [−0.01, +0.23] |
| +4 | 0.59 | 0.52 | [0.50, 0.60] | +0.36 | +0.27 / +0.26 | [+0.17, +0.36] |

- **Twelve scenarios with truth φ = 0.7:**
  - Without sensor bias (11 scenarios), the M3 asymmetry tracks the truth. Mean error is within ±0.04 per scenario;
    max |error| is 0.10–0.25, largest with half the observations and with repeated disturbances. Estimates shrink
    towards 0 at large |lag|.
  - M0 bounds cover the true A₂ in 57–100% of lags (86% in base). They are 0.16–0.58 wide.
- **Uncorrected NDMI sensor bias** (−0.4 z) breaks every method:
  - M3 overstates A₂ by +0.31;
  - M0 bounds cover the truth in 0 of 7 lags.
  - A state-space model cannot tell a sensor offset during recovery from slower recovery.
- **Realistic scenario (φ = 0.35, process correlation 0.9): the state-space models fail in a specific way.**
  - Parameters are recovered (fitted φ 0.37/0.33, ρ_q 0.88). The recovery estimands are not:

    | nominal lag | true A₂ | M0 A₂ bounds | M2 A₂ | M3 A₂ | T_M bias M2 / M3 (months) |
    |---|---|---|---|---|---|
    | −4 | −0.46 | [−0.46, −0.21] | −0.16 | −0.07 | −1.7 / −1.3 |
    | −2 | −0.29 | [−0.35, −0.09] | −0.05 | −0.05 | −2.2 / −1.7 |
    | 0 | −0.04 | [−0.11, +0.19] | +0.10 | −0.01 | −2.6 / −2.4 |
    | +2 | +0.30 | [+0.05, +0.32] | +0.17 | +0.02 | −4.1 / −4.0 |
    | +4 | +0.42 | [+0.20, +0.41] | +0.26 | +0.04 | −4.2 / −4.2 |

  - **M3 collapses the asymmetry to about 0 whatever the truth.** With strongly correlated process variability, the
    model attributes the index-specific part of recovery to noise and draws nearly identical NDVI and NDMI paths.
    Per-pixel calls fall to 0.
  - **M2 is attenuated and directionally biased.**
    - At |lag| ≥ 2 it keeps the sign but attenuates the asymmetry by 38–83%.
    - At nominal lag 0 it shows a **spurious moisture-later shift**: +0.10 against a true −0.04. NDVI noise is
      larger than NDMI noise here (0.77 vs 0.60), so the NDVI posterior is shrunk more towards the baseline and
      'recovers' earlier.
    - Its intervals under-cover (T coverage 0.74–0.88).
  - Both place recovery **2–4 months early**. With φ ≈ 0.35 the latent state reverts to the baseline quickly once
    observations thin out.
  - **M0's Manski bounds contain the true A₂ at 5 of 7 lags** and miss narrowly at ±4. They are the most robust
    method here.
- **Diagnosis.** The zero-mean AR(1) latent model has no structural recovery component. When the environmental
  process is weakly persistent and shared between indices, as in the real data, the drought trajectory is not
  separable from "process variability" by this model.
  - This is a specification problem, not a tuning problem.
  - A structural recovery component (an episode-specific mean path with index-specific timing) would be needed.
  - It is **not** developed in this phase: the strategist asked for a bounded model set, and it belongs to the next
    modelling phase if authorised.

## 4. Identifiability under the actual observation conditions
| claim | identifiable? |
|---|---|
| a specific pixel's recovery lag of 1–2 months | **No**: posterior intervals are about 7 months wide, and M0 calls are about 20% false positives |
| a specific pixel's lag of ≥ 4 months | weakly, and only under correct specification (about 22% sensitivity) |
| the population share with a ≥ 2-month moisture lag | yes, about ±0.05 if the model is correctly specified and sensor bias is controlled; **not** with M3 under realistic dynamics |
| a population directional asymmetry A₂ | **bounded** by M0 (robust, wide). M2's point estimate is attenuated **and biased towards 'moisture later' when NDVI is noisier than NDMI**, which is the case in the real fits. M3 is uninformative under realistic dynamics |
| any of the above with an uncorrected NDMI offset of about 0.4 z | **No** |

**Answer to the research question, within the synthetic world.**
- Measurement-aware modelling can separate population-level recovery differences from observation noise and
  irregular sampling **only when its latent dynamics are correctly specified**.
- Under data-like dynamics, the current AR(1) state-space models do not achieve this.
- Transparent identification bounds (M0) remain valid but wide.
- Sensor bias must always be controlled outside the model.

## 5. Guarding against the "make it unable to detect anything" failure
- The strategist warned against improving false positives by blinding the method. The realistic scenario shows that
  **M3 does exactly this under real-data-like dynamics.** Its near-zero false-positive rate there comes with near-zero
  sensitivity. Its low real-data discordance estimates must therefore not be read as evidence of synchrony.
- M2 retains sign information for large lags but adds a noise-asymmetry bias. M0 bounds retain coverage.
- No threshold, prior or method setting was changed after any result was seen.

## 6. Limitations
- The truth is simple: exponential recovery, Gaussian noise, one recovery per episode. Phenology is absent because
  z anomalies are assumed deseasonalised.
- Masks come from two pilot districts only.
- The realistic scenario uses the median fitted parameters. Real NDMI fits put the measurement variance near 0
  (a boundary solution), which no scenario reproduces.
