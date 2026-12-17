# Paper outline (IEEE JSTARS format) — draft v0.1, no results yet

Working title (revised after the novelty audit, DECISIONS D-006):
*Forecasting Post-Drought Greenness and Canopy-Moisture Spectral Recovery with Calibrated,
Geographically Transferable Uncertainty: A Censoring-Aware Benchmark for Karnataka, India*
(the original "digital twin" title is held back until state assimilation is demonstrated)

I. Introduction — drought recovery monitoring; greenness ≠ moisture recovery (cite §2.2 works);
   forecasting gap; censoring and leakage problems; contributions (benchmark, joint forecasting,
   spatially calibrated selective forecasting, proxy-evaluated allocation).
II. Related work — recovery time; greenness/water-content divergence; vegetation forecasting;
   SAR–optical fusion; spatial conformal and conformal survival; VOI/budgeted monitoring.
III. Study area and data — districts, CHIRPS v3, Landsat C2 L2 / HLS / S2 / S1, WorldCover,
   DEM, SoilGrids; native resolutions table; licences.
IV. Benchmark construction — SPI events; anomalies with frozen reference; recovery targets,
   persistence, right/interval censoring, confounders; discordance; data card.
V. Methods — baselines (KM, Cox, RSF, discrete-time hazard GBM); joint/discordance modelling;
   fusion features; calibration, conformal, abstention; allocation policies.
VI. Experimental protocol — spatial/temporal/external splits; metrics; block bootstrap.
VII. Results — [empty until the frozen protocol is executed]
VIII. Discussion — including negative results and the spectral-proxy caveat.
IX. Limitations; X. Conclusion; Reproducibility statement; References.

Figures planned: study area + drought episodes (have a feasibility draft:
`figures/feasibility_spi_districts.png`), pipeline diagram, example trajectories,
KM curves by index, calibration plots, risk–coverage, allocation comparison.
