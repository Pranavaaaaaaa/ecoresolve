# Project status: 2026-12-19 (end of Phase 2B)

**Phase:** 2B (geographical expansion and measurement-aware recovery modelling), plus the global-scope design
amendment, is **complete** and stopped at the phase boundary. Awaiting the strategist's review (`RESEARCH_HANDOVER.md`).

## Where we are
- **Geography:**
  - 3 development regions defined by agro-climatic zone: Eastern Dry, Central Dry, North-Eastern Dry;
  - 31 blocks (12 pilot + 19 expansion);
  - LOCKED and untouched: Northern Dry, Raichur, Davanagere, the Western Ghats, and all outcomes from 2023-06.
- **Events:**
  - development regions: 11 CHIRPS episode clusters (8 usable);
  - rainfall is highly synchronised (N_eff ≈ 1.35);
  - CHIRPS and IMD disagree on 30–73% of episodes, depending on region (NE Dry 30%, Eastern 50%, Central 73%).
- **NDMI harmonisation:**
  - Jensen + calibration offset is primary;
  - the residual is magnitude- and era-dependent;
  - single-sensor series agree in sign.
- **Measurement models:**
  - M0–M3 implemented and tested;
  - SYNTHETIC validation shows per-pixel lags < 4 months are not identifiable;
  - the AR(1) state-space models are misspecified for the real dynamics (boundary fits, ρ_q ≈ 0.95).
- **H1a (exploratory):**
  - no moisture-later pattern;
  - a weak greenness-later tendency that is equally present in placebo windows;
  - one identified asymmetry, in open short vegetation, also not drought-specific;
  - drought impact detection works: 31% joint impact in drought windows vs 10% in placebo windows.
- **Global:**
  - design plus a coarse screen of 48 candidate cells (19 pass, 17 undetermined, 12 fail);
  - no 30 m extraction outside Karnataka (B-14).

## Code and tests
- New modules: `recovery/statespace.py` (Kalman, RTS, FFBS, ML fit) and `recovery/synthetic.py`; `persistent_relapse`.
- New scripts for:
  - regional feasibility, IMD fetch, NDMI validation and expansion extraction;
  - the revised H1a analysis and its summary;
  - synthetic validation and plotting;
  - the strata audit and the global screen.
- **79 unit tests pass.**

## Waiting on humans
- B-14: global design approval.
- B-13: ACZ taluk boundaries.
- B-7: IMD terms.
- B-3: full texts.
- B-6: Earthdata (also needed for the Roy et al. 1985–2005 India LULC).
- B-8: plantation records.
