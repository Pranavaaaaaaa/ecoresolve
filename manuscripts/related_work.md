# Related work (draft from abstract-level audit; every claim must be checked against full texts)

Source of truth: `research/literature_review.md` and `research/novelty_matrix.csv`.

**Drought recovery from satellites.** Recovery time after drought has been mapped globally from
greenness or productivity proxies, with soil moisture as a dominant control [Yao 2023] and with
legacy and antecedent-exposure effects [Zheng 2026; Eliades 2026]. These studies are retrospective
and mostly coarse-resolution.

**Divergent recovery signals.** Vegetation components recover at different rates (VOD vs LAI)
[Dou 2024]; vegetation water content carries drought information distinct from greenness
[Konings 2021]; greening can coexist with declining resilience [Zhang 2026]; structural vs functional
divergence and over-estimated recovery are reported after fire [Qiu 2025; Fan 2025 — metadata only];
greening–moisture spectral decoupling has been analysed with Landsat [Kahveci 2026 — metadata only]
and NDMI/NDVI drought anomalies in Kerala [Krishnan 2026 — metadata only].

**Vegetation forecasting.** Deep models forecast Sentinel-2 greenness [Benson 2024; Kladny 2024] and
long-lead peak NDVI [McPhillips 2026] but not recovery events, moisture indices or calibrated event probabilities.

**SAR–optical fusion.** Gap filling and joint modelling of S1/S2 [Caballero 2023] and quality-aware
multisensor learning [Suseno 2026] are established.

**Spatial uncertainty.** Geographically weighted and spatial-aware conformal prediction [Lou 2025;
Liu 2025; Luo 2026], failure of exchangeability under grouped dependence [Jurczyński 2026], and conformal
survival under censoring and covariate shift [Yi 2025; Shin 2025] are developing in parallel; their
combination for censored environmental event times under geographic shift was not found.

**Budgeted monitoring decisions.** Value-of-information for multi-unit monitor-vs-act decisions under
budgets [Bennett 2018] and ILP restoration allocation [Shoo 2021] provide the decision-theoretic basis.
