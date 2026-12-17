# Tier-A pilot benchmark: results (Kolar + Chikkaballapura), 2026-12-17

**EXPLORATORY.** Recovery means **spectral** recovery of NDVI (greenness) and NDMI (moisture index).
Commands and the data card are in `research/benchmark_data_card.md`. Machine-readable outputs:
`data/processed/benchmark/`, `reports/benchmark/`.

## 1. Data actually obtained
| item | value |
|---|---|
| blocks | 12 (8 tree, 4 open-short-vegetation/scrub; GLCLUC 2000 stratification; ≥ 8 km apart) |
| analysed pixels | 12 × 1,024 = 12,288 (60 m spacing) |
| Landsat scenes searched (scene cloud ≤ 80 %), 1994-01 to 2023-10 | 10,423 block-scene reads (1,892 unique scenes); **0 read errors** |
| scenes with ≥ 1 clear pixel in the block | 8,400 (TM 1,627; ETM+ 3,762; OLI 2,575; OLI-2 436) |
| clear scenes per block per year | **6.8** (1994–99), **18.1** (2000–12), **39.1** (2013–23) |
| regional episodes analysed | 5 (E200208, E200610, E200910, E201610, E201809); E202311 reserved |
| placebo windows | 3 defined; P202010 usable; P200010 partly usable (434 woody pixels with a baseline); P199910 unusable |

## 2. Cross-sensor consistency inside the benchmark (all 12 blocks)
Same-month L8 vs L7 monthly composites, 2013-04 to 2022-12, 549,112 pixel-months. Values are the median over
blocks of the per-block median difference.

| index | raw L8 − L7 | harmonised |
|---|---|---|
| NDVI | **+0.041** | **−0.002** |
| NDMI | **+0.013** | **−0.017** (over-corrected) |

- NDVI harmonisation works.
- NDMI is over-corrected. The over-correction is larger here than in the one-day-pair test (−0.011), and largest
  in the dry season (−0.020) compared with the wet season (−0.003).
- This bias is the main known source of artificial NDMI change across 2013. The `no_harmonisation` sensitivity
  variant brackets it (§5).

## 3. Measurement noise
- Month-to-month noise of z-anomalies, from the non-drought reference before 2018: median over blocks
  **0.55 (NDVI)** and **0.53 (NDMI)** z-units; range across blocks 0.41–0.62 and 0.41–0.67.
- Robust SD of z within the reference: 0.89 and 0.85. About two-thirds of the baseline variability is therefore
  month-to-month noise, not persistent anomaly.

## 4. Population flow (woody strata: tree ≥ 5 m, tree 3–4 m, open short vegetation; drought episodes)
| episode | pixels | no baseline | eligible P0 | both impacted P1 | both recovered P2 | both exact P3 | converted by next epoch |
|---|---|---|---|---|---|---|---|
| E200208 | 4,165 | 80 | 4,085 | 3,129 (77 %) | 3,038 | 1,355 | 17 |
| E200610 | 4,178 | 28 | 4,150 | 2,457 (59 %) | 2,433 | 1,426 | 2 |
| E200910 | 4,178 | 0 | 4,178 | 132 (3 %) | 69 | 37 | 2 |
| E201610 | 4,314 | 0 | 4,314 | 1,557 (36 %) | 1,513 | 1,231 | 103 |
| E201809 | 4,314 | 0 | 4,314 | 2,230 (52 %) | 2,214 | 1,397 | 103 |
| **total** | 21,149 | 108 | **21,041** | **9,505** | **9,267** | **5,446** | 227 |

- **Usable trajectories:**
  - usable (both indices impacted, D bounds defined): 9,505 pixel-episodes;
  - fully resolved (both recovered): 9,267;
  - exactly identified: 5,446;
  - unusable for H1a: 11,644. Of these, 11,536 are eligible but not impacted in both indices, and 108 have no baseline.
- **Pixel-episode status:**
  - NDVI: 12,478 recovered, 457 right-censored, 8,106 not impacted;
  - NDMI: 10,574 recovered, 167 right-censored, 10,300 not impacted.
- **Right-censoring** is rare (2–4% of impacted) because most episodes have 17–24 months of follow-up.
- **Interval censoring is common in the monsoon and post-monsoon:**
  - recoveries dated September–December are exact only 21–52% of the time, with median interval width up to 4 months;
  - January–July recoveries are exact 68–99% of the time.
- **Impact rate by episode** (woody; NDVI / NDMI):
  - E200208 0.93 / 0.79;
  - E200610 0.84 / 0.61;
  - E201809 0.69 / 0.62;
  - E201610 0.48 / 0.48;
  - E200910 **0.14 / 0.06**.
- **Placebo P202010:** 0.07 / 0.03 (40 of 4,314 both impacted). E200910 is the episode IMD does not confirm,
  and its vegetation response is near placebo level. This is consistent with a weak or product-dependent episode.
- **Strata overall** (all pixels, drought episodes):
  - dense short vegetation (ambiguous) 34,837 eligible;
  - tree ≥ 5 m 17,722;
  - cropland 3,293;
  - open short vegetation 3,153;
  - built 1,791;
  - tree 3–4 m 166.

## 5. Sensitivity of the benchmark itself (woody, pooled)
| variant | P1 (both impacted) | moisture lag ≥ 2 [lower, upper] | greenness lag ≥ 2 [lower, upper] | share moisture-later / greenness-later |
|---|---|---|---|---|
| primary | 9,505 | [0.213, 0.348] | [0.190, 0.327] | 0.300 / 0.269 |
| no harmonisation | 8,849 | [0.210, 0.344] | [0.198, 0.338] | 0.290 / 0.277 |
| baseline expanding | 9,713 | [0.222, 0.368] | [0.162, 0.292] | 0.321 / 0.233 |
| baseline 5-year | 5,608 | [0.201, 0.304] | [0.153, 0.256] | 0.301 / 0.224 |
| baseline detrended | 11,418 | [0.190, 0.318] | [0.247, 0.383] | 0.261 / **0.320** |
| recovery threshold 0.0 | 9,505 | [0.213, 0.378] | [0.182, 0.339] | 0.321 / 0.258 |
| recovery −1.0 / impact −1.5 | 4,889 | [0.238, 0.364] | [0.177, 0.297] | 0.342 / 0.263 |
| persistence 1 | 9,505 | [0.234, 0.349] | [0.125, 0.231] | 0.339 / 0.213 |
| persistence 3 | 9,505 | [0.190, 0.382] | [0.250, 0.429] | 0.280 / **0.318** |
| spread floor 0.05 | 8,437 | [0.203, 0.353] | [0.176, 0.331] | 0.292 / 0.257 |
| impact −1.5 | 4,889 | [0.241, 0.372] | [0.173, 0.296] | 0.337 / 0.237 |
| impact single observation | 14,993 | [0.195, 0.324] | [0.253, 0.387] | 0.278 / **0.331** |

- The **magnitude** of discordance (20–38% of P1 with a definite lag ≥ 2 months in each direction) is stable
  across variants.
- The **direction** of the imbalance is **not stable**: three variants (detrended baseline, persistence 3,
  single-observation impact) reverse it.

## 6. Quality flags
- **Relapse flag:**
  - set for 72% (NDVI) and 63% (NDMI) of recovered pixel-episodes;
  - the flag uses a single valid observation ≤ −1 after recovery. With noise SD of about 0.55 and roughly 18
    observations per trajectory, it is dominated by noise.
  - It must be redefined with persistence before use. This is recorded as a defect, not hidden.
- **Conversion** (GLCLUC next epoch): 227 woody pixel-episodes (1.1%), concentrated in 2016–2019.
- **Evergreen-like woody pixels** (baseline Feb–Apr NDVI ≥ 0.5): 3,884 of 21,041 eligible (18%).

## 7. What the benchmark can and cannot support yet
- **It can support** descriptive, bounded statements about paired recovery timing per stratum and per episode,
  with honest denominators and noise and placebo references.
- **It cannot yet support:**
  - claims about direction;
  - area-representative prevalence (purposive sample);
  - natural vs planted woodland contrasts;
  - forecasting results (not attempted; out of phase scope).
