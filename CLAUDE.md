# ECORESOLVE — persistent instructions for every session

Research programme (PI: professor with limited availability) aiming at an IEEE JSTARS paper:
*uncertainty-aware forecasting of post-drought spectral recovery (greenness vs. moisture) and
budget-constrained assessment prioritisation* in drought-affected tropical forest–agricultural
landscapes of Karnataka, India. The full original brief is in `docs/master_prompt.md`.

## Read first, every session
1. `PROJECT_STATUS.md` (where we are), `TASKS.md` (what is next), `BLOCKERS.md`, `DECISIONS.md`.
2. `research/research_readiness.md` (gate decisions), `research/research_hypotheses.md`.
3. Update all five progress files after each substantial milestone; append to `CHANGELOG.md`.

## Scientific non-negotiables
- **Spectral recovery is a proxy.** Never write "ecological recovery", "forest recovered" or
  "restoration benefit" for satellite-index recovery without independent evidence. Use
  "spectral recovery", "greenness recovery", "moisture-index recovery".
- **Drought events come from meteorological indices only** (SPI/SPEI from CHIRPS/TerraClimate/
  ERA5-Land). Never define drought from NDVI decline and then use that decline as impact evidence.
- **Censoring:** incomplete follow-up is right-censored, never "non-recovery". Missing months
  between the last non-recovered and first recovered observation produce interval censoring.
- **Leakage:** reference climatologies/SPI parameters frozen at or before the forecast cutoff;
  spatially buffered block CV; temporal splits exclude trajectories that straddle the cutoff;
  no future land-cover maps/embeddings as features; final test set touched once, after the
  protocol in `research/experimental_protocol.md` is frozen (record the freeze in DECISIONS.md).
- **Dependence:** millions of correlated pixels are not independent samples. Units of inference
  are events × spatial blocks; confidence intervals by block bootstrap.
- **Resolution honesty:** keep native resolution + quality as metadata; never present a
  resampled coarse variable (CHIRPS 5 km, ERA5-Land 9 km, SoilGrids 250 m) as fine-scale data.
- **Conformal guarantees** are not claimed under spatial dependence/shift unless the method's
  assumptions are met; report empirical coverage per held-out region instead.
- **No fabrication:** no invented papers, numbers, species requirements or "accessed" full texts.
  Literature access level (full text / abstract / metadata) is recorded in
  `research/reference_verification.csv` and `research/literature_review.md`.
- Synthetic data only in unit tests or clearly labelled `SYNTHETIC` demos; never in results.
- Report negative results. A rejected hypothesis is documented, not engineered away.
- Novelty claims are provisional until `research/novelty_matrix.csv` supports them.

## Phase-2 rules (strategist review 2026-12-17; see DECISIONS D-009…D-016)
- Two datasets: **Tier A** (2000–2025 Landsat 5/7/8/9 harmonised to OLI, historical predictors only) and
  **Tier B** (modern S1/S2/Landsat, fusion only). Never put Tier-B-only features into Tier A.
- SPI: CHIRPS 1981–2010 is for **retrospective episode definition only**. Forecast predictors use
  `spi_origin_safe` / `spi_rolling_origin_safe` (IMD 1951–2000 reference). Forecast origin = episode end +
  merge_gap + 2 months.
- Regional episodes (not district events) are the temporal replicates. E202311+, Tumakuru/Chitradurga and the
  Western Ghats are RESERVED: do not extract or inspect their recovery outcomes before the protocol freeze.
- Cohorts come from the GLCLUC epoch ≤ onset year − 1. WorldCover 2021 is a descriptive label only. Conversion is a
  competing outcome, never a silent exclusion. Natural vs planted trees is not identifiable: do not label it.
- Recovery times are intervals [L, U] (U = inf if censored). Lags are reported as identification bounds with
  denominators (P0–P3), alongside the SYNTHETIC noise-only false-positive rate and the moisture-vs-greenness asymmetry.
- Phase boundary: no predictive modelling, fusion, optimisation, digital twin or app until the strategist authorises it.

## Phase-2B rules (strategist review 2026-12-18; DECISIONS D-017…D-022)
- Region roles are in `configs/expansion_regions.json`.
  - Development: Eastern Dry, Central Dry (Tumakuru/Chitradurga), North-Eastern Dry.
  - LOCKED: Northern Dry, Raichur, Davanagere (final test) and the Western Ghats (external transfer).
  - Never call development-region results "validation".
- Temporal lock: no Landsat outcome from 2023-06 onward in any region.
- Primary data variant: Jensen + calibration offset. Directional NDMI-vs-NDVI claims need single-sensor
  (ETM+-only / OLI-only, sampling-matched) confirmation.
- Primary estimands are population-level (posterior prevalence and asymmetry). Per-pixel lags at < 4 months are not
  identifiable (SYNTHETIC validation).
- Global scope: Karnataka is the development region. No 30 m extraction elsewhere until
  `research/global_benchmark_design.md` is approved.
- Never push to any remote other than the private GitHub repository `origin` (github.com/Pranavaaaaaaa/ecoresolve), which the user authorised on 2026-12-30 (D-055). Never make it public or publish anything else without PI approval. Never use the gcloud credentials on this machine.

## Engineering conventions
- Python ≥3.11, package in `src/ecoresolve`, venv in `.venv` (`.venv/Scripts/python.exe` on Windows).
- Install: `python -m pip install -e .[survival,stac,dev]`. Tests: `python -m pytest`.
- No empty modules; add a subpackage only with tested code.
- Every derived dataset gets a JSON manifest via `ecoresolve.provenance.write_manifest`.
- Raw/intermediate data are git-ignored; scripts must regenerate them. Small summary tables
  under `data/processed/feasibility/` and `reports/` are committed.
- Data access: Microsoft Planetary Computer STAC (anonymous) and CHC CHIRPS HTTP are used now.
  **Google Earth Engine is NOT to be used until the PI confirms a non-commercial EE-registered
  Cloud project** (cost risk). Never commit credentials; `.env.example` lists variable names only.
- No paid services, no external publication of code/data/manuscripts without PI approval.
- Frontend/dashboard work comes after validated science (execution order in `docs/master_prompt.md` §23).
