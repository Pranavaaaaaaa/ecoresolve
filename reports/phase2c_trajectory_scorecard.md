# Phase-2C bounded trajectory experiment: scorecard (one model family, one frozen pass)

**Run.**
- **Script:** `scripts/phase2c_trajectory_experiment.py`; **module:** `src/ecoresolve/recovery/trajectory.py`;
  **tests:** `tests/test_trajectory.py`.
- **Protocol:** `research/phase2c_protocol.md` §3, frozen in commit 109b103 before fitting.
- **Outputs:**
  - `reports/phase2c/trajectory_scorecard.csv`, `trajectory_acceptance.json`, `trajectory_real_calls.csv`;
  - `data/intermediate/phase2c/trajectory_sim_blocks.parquet`.

**Labelling.** §1–2 are **SYNTHETIC**; §3 is real development data. "Recovery" means spectral recovery of a **block
mean**.

**Estimand.** ΔT* = T*_M − T*_G of the fitted mean path, where T* is the first month the mean NDMI or NDVI anomaly
returns to ≥ −0.5 z.
- This is mean-curve timing, **not** the share of pixels recovered.
- It is therefore compared only with C0, which targets the same ΔT*. It is never compared with the M0/M2/M3
  pixel-level estimands.

**Process.**
- One model family (TM).
- One fitting pass: simulation, then the real pass, with no change in between.
- A smoke test on 6 blocks with B = 5 and a different seed checked the code path only; its metrics were not used.
- Wall time about 1 h 30 min (simulation on 8 processes, then the real pass).
- **Implementation clarifications, made before fitting and not tuning:**
  - for negative lags the later index receives |lag| (T*_M = T_ref, T*_G = T_ref + |lag|), so no recovery time is
    negative;
  - blocks are grouped into 10 simulated events of 6 for the event-level fit.

## 1. Synthetic scorecard
**Design.** 5 independent repetitions × 60 blocks per scenario, on real masks from all three development groups
(348 real windows with ≥ 12 months of follow-up). Values are means over repetitions, with Monte Carlo SE in the CSV.

**Rate definitions.** Rates are over **all** blocks; abstention counts as "no call", so abstaining cannot improve
sensitivity.
- false alarm = any call when the true |ΔT*| < 2;
- sensitivity = a correct-direction call when the true |ΔT*| ≥ 2.

| scenario | TM abstain | TM false alarm | TM sensitivity | TM coverage (90%) | TM width | TM bias | C0 false alarm | C0 sensitivity | C0 coverage |
|---|---|---|---|---|---|---|---|---|---|
| S0 null | 0.17 | **0.010** | — | 1.00 | 3.0 | +0.06 | 0.12 | — | 0.71 |
| Sp2 (+2) | 0.25 | — | **0.35** | 1.00 | 3.8 | −0.33 | — | 0.17 | 0.40 |
| Sm2 (−2) | 0.27 | — | **0.29** | 0.97 | 4.0 | +0.21 | — | 0.21 | 0.32 |
| Sp4 (+4) | 0.27 | — | **0.66** | 0.96 | 5.3 | −0.51 | — | 0.31 | 0.25 |
| Sm4 (−4) | 0.30 | — | **0.65** | 0.93 | 5.9 | +0.32 | — | 0.33 | 0.22 |
| S_uneq (noise G 1.0, M 0.4) | 0.13 | 0.007 | — | 1.00 | 3.0 | +0.04 | 0.14 | — | 0.70 |
| S_delay (both plateau 3 months) | 0.10 | 0.030 | — | 0.99 | 4.0 | −0.10 | 0.13 | — | 0.72 |
| S_linear (outside family) | 0.11 | 0.017 | — | 1.00 | 2.8 | −0.02 | 0.11 | — | 0.74 |
| S_recur (second dip, months 8–10) | 0.27 | 0.050 | — | 0.97 | 5.2 | +0.14 | 0.14 | — | 0.72 |
| S_logistic (+2, outside family) | 0.15 | — | 0.65 | 0.96 | 4.2 | +0.61 | — | 0.23 | 0.39 |
| S_delayM (NDMI starts 3 months later) | 0.18 | — | 0.78 | 0.95 | 5.2 | **+1.10** | — | 0.31 | 0.37 |
| S_offset (NDMI step −0.3 z) | **0.80** | **0.14** | — | 0.54 | 5.8 | **+2.21** | 0.21 | — | 0.60 |
| S_nonrecM (NDMI does not recover) | **0.99** | — | 0.01 | — | — | — | — | 0.29 | — |
| S_nonrec2 (neither recovers) | 1.00 | 0.000 | — | — | — | — | 0.09 | — | — |

- No wrong-direction calls by TM in any scenario. C0 makes 1–3%.
- In Sp2 and Sm2, 6–8% of blocks have a realised |ΔT*| < 2 (timing jitter). Their false-alarm entries rest on
  < 25 blocks and are only in the CSV.

## 2. Acceptance rules (protocol §3.3, evaluated mechanically)

| rule | TM | C0 |
|---|---|---|
| 1. false alarm ≤ 0.10 in S0, S_uneq, S_delay, S_linear, S_recur | **pass** (0.007–0.050) | fail (0.11–0.14) |
| 2. sensitivity ≥ 0.50 at ±4 and ≥ 0.25 at ±2 | **pass** (0.65/0.66; 0.35/0.29) | fail |
| 3. coverage ≥ 0.80 (core scenarios) | **pass** (0.93–1.00) | fail (0.22–0.71) |
| 4. abstention ≤ 0.40 (core) | **pass** (0.13–0.30) | pass |
| 5. \|bias\| ≤ 1 month (core) | **pass** (≤ 0.51) | fail |
| 6. real matched-placebo call rate ≤ 0.10 | **pass, barely: 0.089** (8/90) | pass (0.022) |

**Mechanical verdict:**
- TM: **ACCEPTED for a future phase**.
- C0 (threshold rule on the block mean): **FAILED** (archived).

## 3. Real development data (one pass, after the scorecard)
**Sample.** Every block × analysis window with ≥ 50 P0 pixels: 139 drought and 158 placebo windows, of which 90
placebo windows are matched to a drought window as in the reconciliation.

| set | block-windows | TM abstain | main abstention reason | TM calls | C0 calls |
|---|---|---|---|---|---|
| drought | 139 | 0.74 | small deficit: 98 (block-mean A < 0.75 z) | 4 (all greenness-later) | 9 |
| placebo, all | 158 | 0.89 | small deficit: 128 | 8 (all greenness-later) | 3 |
| placebo, matched | 90 | 0.82 | small deficit: 68 | 8 (all greenness-later) | 2 |

- **No moisture-later call anywhere.**
- Scorable drought windows cluster in Eastern E200610 (13/14 blocks), E201809 (8/14) and Central Dry 2012–2018.
- The drought and placebo call directions agree, consistent with the reconciliation finding: the greenness-later
  asymmetry is not drought-specific.

## 4. Why "accepted" does not establish usefulness (read with §2)
1. **The simulator's amplitude is unrealistic for block means.**
   - The frozen simulator used a block-mean deficit A = 2.5 z.
   - Real fitted block-mean amplitudes are median 0.92 z (NDVI) and 0.49 z (NDMI) in drought windows: most pixels in
     a block are not impacted (P1 is about 30%).
   - So **74% of real drought block-windows abstain**, far above the synthetic 13–30%. The scorecard therefore does
     not describe real operating conditions.
   - This was not foreseeable from the pixel-level Phase-2B fits used to freeze the simulator, and it is reported,
     not tuned away.
2. **Residual cross-correlation is overstated.**
   - Real pre-onset block-mean residuals have NDVI–NDMI correlation ≈ 0.70 (median; IQR 0.56–0.81).
   - The simulator implies about 0.93; φ is 0.36 real vs 0.5 simulated, and spread 0.69–0.75 z vs 0.71 z.
   - Lower cross-correlation makes ΔT* noisier, so the synthetic false-alarm rates are probably optimistic.
3. **The real placebo rule passes by one call.** Rule 6 gives 0.089 against 0.10. With one more call it would have
   failed.
4. **Known blind spots.** TM cannot represent non-recovery: it abstains in 99–100% of non-recovering scenarios. It is
   biased by unremoved sensor steps (S_offset: +2.2 months, 14% false alarms) and by delayed onset of one index
   (S_delayM: +1.1).

## 5. Conclusion for the methods paper
- At **block-mean** scale, a partially pooled parametric path identifies **±4-month** timing differences in about two
  thirds of simulated blocks and ±2 in about one third, with no wrong-direction calls.
- That is far better than the pixel-level M0/M2/M3 methods and the block-mean threshold rule (C0).
- But it only works where the block-mean deficit is large (≥ 0.75 z). In the real development sample that is about
  a quarter of drought block-windows.
- Within those, no moisture-later timing is observed, and greenness-later calls occur at the same or a higher rate in
  placebo windows.
- **No drought-specific paired timing difference is detected at block scale either.**
- If TM is carried forward, three things come first:
  - (a) a simulator recalibrated to real block-mean amplitudes and cross-correlations, as a **new**, separately frozen
    experiment;
  - (b) a non-recovery component;
  - (c) sensor-step handling.

## Erratum (Phase 3, 2026-12-19; strategist review): the results above are unchanged
1. **Arithmetic of rule 6.** The rule is a matched-placebo call rate ≤ 0.10 over 90 matched placebo block-windows.
   - 8/90 = 0.089 passes, and **9/90 = 0.100 would also pass**.
   - Failure would start at **10/90**.
   - So §2 ("pass, barely") and §4.3 ("with one more call it would have failed") overstate how close the result was:
     the margin is **two** calls, not one.
2. **"TM cannot represent non-recovery" (§4.4) is imprecise.**
   - The TM curve has a fitted unrecovered fraction r: a block whose path levels off below the recovery margin is
     *representable*.
   - The practical limitation is different. When T* is infinite in more than 50% of bootstrap refits, the frozen
     rules abstain, so TM cannot *time* non-recovery or call a lag for it.
   - The correct statement is: the fitted unrecovered fraction is estimable, but non-recovering blocks cannot be
     timed under the frozen call rules (abstention 99–100% in S_nonrecM and S_nonrec2).
3. **TM is not refitted.** These corrections change wording only.
