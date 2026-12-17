# ECORESOLVE master brief — condensed record

> Condensed record of the PI's "Master Execution Prompt" (received 2026-12-17). It keeps every
> requirement but shortens the wording. **PI: please paste the verbatim original below the line
> at the end of this file so future sessions can consult the exact text.**

## Identity and target
- Working title: *ECORESOLVE: An Uncertainty-Aware Geospatial Digital Twin for Forest Recovery
  Forecasting and Climate-Resilient Agroforestry Planning.* Primary venue: IEEE JSTARS; alternatives:
  IEEE TGRS, IEEE Access, Landscape Ecology, Agroforestry Systems, Discover Informatics.
- Goal: an independent, reproducible, scientifically validated contribution, not a feature-rich app.

## Research question
Can quality-aware multisensor fusion, joint greenness–moisture recovery forecasting and spatial
uncertainty calibration improve selective, budget-constrained ecological assessment in
drought-affected tropical forest–agricultural landscapes? ("Spectrally discordant recovery":
greenness back to normal while moisture indicators remain abnormal.)

## Candidate contributions (provisional until audited)
A joint greenness–moisture recovery forecasting · B observation-quality-aware multisensor fusion ·
C spatial uncertainty calibration + selective prediction/abstention · D recovery-aware
budget-constrained decision optimisation vs risk-only/suitability-only · E reproducible Indian
post-drought recovery benchmark.

## Hypotheses
H1 joint greenness–moisture > greenness-only for identifying persistent spectral stress.
H2 quality-aware fusion improves forecasting under incomplete optical observations.
H3 spatially appropriate calibration improves reliability and selective prediction.
H4 recovery-aware, uncertainty-sensitive allocation improves decision utility at equal budgets.
Evaluate independently; document rejections.

## Phases (execution order §23)
0 literature/novelty audit (files: literature_review, references.bib, novelty_matrix.csv,
search_protocol, research_gap, competitor_analysis, feasibility_report, research_hypotheses,
risk_register) → 1 data acquisition & feasibility (Kolar+Chikkaballapura, Tumakuru+Chitradurga;
Western Ghats later external validation; 2013–2025 monthly; horizons 3/6/12 months; HLS, S2 SR
harmonized, S1 GRD, Dynamic World, CHIRPS, ERA5-Land, SRTM, SoilGrids, Farmland Trees of India,
Bhuvan GROW, Hansen GFC, Cloud Score+; provenance, versioning, QA, pilot first, quantitative count
of independent drought events and usable trajectories) → 2 recovery benchmark (NDVI, EVI, NDMI,
NBR, S1 VV/VH, rainfall/temperature anomalies, soil moisture, drought severity/history, terrain,
land cover, tree cover; leakage-safe seasonal anomalies (mean/sd or median/MAD); SPI/SPEI events
with onset/severity/duration/termination; separate greenness, moisture and joint targets with
persistence; right/interval censoring, repeated droughts, land-use conversion, fire/harvest
confounders; recovery discordance; data cards) → 3 baselines (seasonal mean, persistence,
NDVI-only, RF, GBM, Kaplan–Meier, Cox, RSF, discrete-time survival; recommended: gradient-boosted
discrete-time hazard with horizon-consistent cumulative probabilities; deep models only if
justified; no foundation models from scratch) → 4 quality-aware multisensor architecture
(optical/radar/climate/static encoders, reliability indicators, missingness masks, drought memory,
joint estimation; compare against optical-only, radar-only, concatenation, conventional fusion;
radar is not a substitute for optical moisture without evidence; prefer simpler if equal) →
5 uncertainty (bootstrap ensembles, quantiles, calibration, spatial conformal, conformal survival,
OOD, selective prediction; Brier, calibration curves, ECE, coverage, width, risk–coverage,
calibration under shift; abstention for insufficient/conflicting evidence, unfamiliar conditions,
high uncertainty, shift) → 6 decision intelligence (categories: monitor natural recovery, protect
mature trees, prioritise assessment, evaluate eligible farmland for agroforestry, gather more
evidence; ILP/knapsack/multi-objective/expected utility/VOI/active learning; compare random,
NDVI risk, predicted risk, suitability, uncertainty-aware, information-gain at identical budgets;
separate "strongly supported stress" from "most informative to observe"; proxy-based evaluation
wording) → 7 agroforestry planning (authoritative sources ICAR-CAFRI, ICRAF, GROW, literature; no
invented species traits; never promote planting in intact forest, open ecosystems, protected
areas, incompatible water stress, biodiversity harm; expert verification; no causal claims) →
8 digital twin only after validated components (versioned state, periodic updates, state
estimation/correction, historical replay, provenance, uncertainty, forecast verification,
feedback; separate observed/estimated/predicted/hypothetical; rename if assimilation not shown) →
9 validation (spatial blocks, temporal, spatiotemporal, independent calibration, external region;
leakage list; freeze protocol; metrics: time-dependent/integrated Brier, C-index, duration error,
P/R/F1, PR-AUC, calibration, coverage, risk–coverage, decision utility, runtime, memory, latency;
dependence-aware CIs; ablations: moisture, SAR, drought memory, quality weighting, calibration,
selective decisions; report failures) → 10 software (Python, GEE, GeoPandas, Rasterio, Xarray,
Pandas/Polars, sklearn, XGBoost, scikit-survival, lifelines, PyTorch if justified, Parquet/
GeoParquet/Zarr, PostGIS if needed, OR-Tools, FastAPI, React+TS, MapLibre, Docker, MLflow,
Pytest; lean; no blockchain/LLM/agents/3D; dashboard features listed in §17; observed vs
predicted vs simulated always distinguished).

## Process rules (§19, §22, §24)
Reproducibility record per experiment (data version, dates, bounds, preprocessing, features,
model config, seeds, splits, metrics, software, hardware, limitations). Tests for recovery
definitions, anomalies, censoring, alignment, temporal splitting, leakage, input validation,
survival consistency, optimisation constraints, provenance. Progress files PROJECT_STATUS,
TASKS, DECISIONS, BLOCKERS, CHANGELOG; CLAUDE.md maintained. No costs, no external publication,
no credentials, no fabricated results; escalate only genuine domain questions. End-of-session
report: work done, verified findings, files, tests, decisions, novelty risks, blockers, next
milestone, human input needed. Manuscript files under `manuscripts/` (§20) — not to contain
conclusions before experiments.

---
<!-- PI: paste verbatim original prompt below this line -->
