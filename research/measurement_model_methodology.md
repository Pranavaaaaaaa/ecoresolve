# Measurement-aware recovery modelling: methodology (Phase 2B)

Code: `src/ecoresolve/recovery/statespace.py` (model, estimation, sampling, recovery summaries) and
`src/ecoresolve/recovery/synthetic.py` (SYNTHETIC truth generator).
Tests: `tests/test_statespace.py` (9 tests). Validation: `reports/synthetic_recovery_validation.md`.
Real-data application: `scripts/revised_h1a_analysis.py`; results in `reports/measurement_model_comparison.md`.

## 1. What is being separated
The anomaly z_t of a monthly composite (NDVI or NDMI, standardised against the episode's origin-safe baseline;
`ecoresolve.recovery.baseline`) is decomposed as

    z_t = x_t + b_s(t) + e_t

| component | meaning | how it is handled |
|---|---|---|
| x_t | latent spectral-anomaly state: environmental process variability plus the drought response | AR(1) state (per index), x_t = φ x_{t−1} + w_t |
| b_s(t) | sensor-specific bias (TM/ETM+ vs OLI) | removed upstream by the validated harmonisation (`research/ndmi_harmonization_validation.md`). Its residual is propagated by data variants (Jensen, Jensen + calibration offset, raw) and by single-sensor and sampling-matched series. It is not estimated inside the model, because one sensor offset is not identifiable from a single pixel's trajectory. |
| e_t | measurement noise (residual cloud, BRDF/geometry, registration, compositing) | Gaussian. Variance R·n_t^(−α) depends on the number n_t of clear scenes in the monthly composite (observation-quality weighting) |
| missingness | cloud, monsoon, SLC-off and scene gaps | exact: missing months are skipped by the Kalman recursions. Composites are never interpolated into observations. |

- **Bivariate model (M3).** x_t = (x^G_t, x^M_t), with correlated process innovations (ρ_q) and correlated
  measurement errors (ρ_r). NDVI and NDMI share the NIR band, and cloud or shadow residuals affect both.
  Independence is therefore not assumed; it is estimated.
- **Temporal autocorrelation.** The AR(1) state captures autocorrelation in the signal. Measurement errors are
  assumed white. The synthetic experiments test how far that assumption can be violated (AR(1) noise, ρ = 0.5).

## 2. Estimation
- Parameters (φ, q, r, ρ_q, ρ_r, α) are fitted by maximum likelihood, using the Kalman-filter likelihood pooled
  over pixels: 100 random pixels per window (`FIT_PIXELS = 100`; reduced from the planned 250 for run time,
  fixed before any real-data result was inspected). Fits are warm-started from the previous window of the same
  block × variant (L-BFGS-B, ≤ 150 iterations).
- Windows whose reference window has no pixel with ≥ 12 valid observations cannot be fitted. These are mostly
  pre-1999 windows without an 8-year Landsat baseline. They are listed in `reports/benchmark_v2/ssm_skipped_windows.csv`
  and analysed by M0/M1 only.
- M2/M3 are run on six variants: jensen_offset, jensen, etm_only, oli_only and the two sampling-matched series.
  The raw (unharmonised) variant is analysed with M0/M1 only; it exists to show the harmonisation effect.
- The population analysis set is P1 pixels (woody strata, baseline available, both indices impacted) in windows
  with ≥ 12 months of follow-up, and units with ≥ 10 such pixels.
- They are fitted separately for each block × episode × data variant. Only the **non-drought reference window**
  is used: the 96 months before onset, with earlier episodes and the 12 months after them masked.
- No outcome information enters the parameters. The reference ends before onset, so the parameters are also
  origin-safe.

## 3. Filtering vs smoothing (leakage boundary)
- **Kalman filter (forward only):** the state at month t uses observations up to t. It is the only operation
  allowed for forecast-time features. Test: `test_filter_is_origin_safe_smoother_is_not`.
- **RTS smoother and FFBS (forward filtering, backward sampling):** use all observations up to the end of
  follow-up. They are used only to construct **retrospective target labels**: recovery times and lags.
  - Label uncertainty is carried forward as 100 posterior path draws per pixel. Downstream summaries are posterior
    probabilities, not point labels.
  - A forecasting phase must use these draws (or their distribution) as uncertain targets. It must never use them
    as features.

## 4. Recovery quantities from latent paths
For each posterior draw of the latent path, the same definitions as the threshold method are applied
(`recovery_from_paths`):
- **Impacted:** latent ≤ −1 for ≥ 2 consecutive months inside the impact window [onset, end + 6].
- **Recovery month T:** first month after the in-window minimum at which latent ≥ −0.5 for 2 consecutive months,
  within follow-up. Otherwise T = +∞ (right-censored).
- **Pixel posterior:**
  - P(impact);
  - P(recovered);
  - T median and 90% credible interval;
  - D = T_M − T_G per draw. Paired draws are joint for M3 and independent for M2. D = ±∞ when one index is
    censored.
  - P(D ≥ k) and P(D ≤ −k).
- **Lag class per pixel:** definite if P ≥ 0.9, ruled out if P ≤ 0.1, otherwise indeterminate.
- **Population prevalence:** the mean of P(D ≥ k) over pixels. This keeps uncertainty instead of thresholding it
  away.
- **Persistent relapse:** P(latent ≤ −1 for ≥ 2 consecutive months after T, within follow-up).

## 5. Candidate methods (a deliberately small set)
| id | method | why it is included |
|---|---|---|
| M0 | threshold-crossing intervals on observed z (Phase-2 primary) | mandatory baseline |
| M1 | running median of 3 valid observations, then M0 | the simplest robust smoother. It removes isolated spikes but models no noise. |
| M2 | univariate AR(1) state-space per index, quality-weighted, FFBS | separates noise from signal for each index |
| M3 | bivariate state-space with correlated process and measurement errors, joint FFBS | respects NDVI–NDMI dependence, as the strategist required |

- More elaborate models are **not** evaluated in this phase: local linear trend, seasonal state, Student-t errors,
  sensor-bias states, Gaussian processes.
- The decision rule (`reports/measurement_model_comparison.md`): choose the simplest model whose synthetic
  false-positive rate is ≤ 0.05 and coverage ≥ 0.85 in the base scenario, while keeping the highest sensitivity.

## 6. Known limitations, stated before results
- **Gaussian, white measurement errors.** Persistent artefacts (undetected haze, BRDF seasonality) behave like
  autocorrelated noise and can be absorbed into x_t.
- **AR(1) mean reversion.** In long gaps the posterior reverts towards 0, the baseline. This can bias T early, which
  the synthetic bias metrics show. It also widens the intervals, which is the honest response.
- **One parameter set per block × episode.** Pixel-level heterogeneity in noise is captured only through n_t.
- **Sensor bias is handled outside the model.** If the residual NDMI bias differs between eras, the model cannot
  detect it. Single-sensor analyses are the check.
- **Post-hoc finding (2026-12-19, see `reports/synthetic_recovery_validation.md` §3).** Under real-data-like
  dynamics (φ ≈ 0.35, process correlation ≈ 0.9), M3 collapses the NDVI–NDMI asymmetry towards 0, and M2
  attenuates it and biases it towards 'moisture later' when NDVI noise exceeds NDMI noise. This is a specification
  limit of the zero-mean AR(1) latent model, which has no structural recovery component. It is reported, not
  tuned away.
- **"Recovery" is a threshold crossing of a latent standardised anomaly.** It describes the spectral signal relative
  to the baseline, not ecological recovery.
