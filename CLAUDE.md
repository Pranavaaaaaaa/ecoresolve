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
