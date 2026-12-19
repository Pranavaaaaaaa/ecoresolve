# Phase 3 decision summary: one page

**Question.** Do pre-issue observations predict the share of a block's tall-tree pixels that will *newly* show joint
NDVI+NDMI spectral stress within 6 months?

**Design and scope.**
- 22 international development cells in 6 biomes; 88 blocks; issues 2014–2022.
- Single frozen run; development cells only.
- Details: `reports/phase3_hindcast_results.md`.

## Frozen decision: **POSITIVE (ADVANCE) by the pre-declared rule, but the effect is small and fragile**
| | value |
|---|---|
| Strongest baseline | M3: observation controls + rainfall, MAE 0.151 |
| Full model M4 (+ NDVI/NDMI anomalies and trends) | MAE 0.146 |
| Gain, midpoint labels (bootstrap 95%) | **−0.005** (−0.008 to −0.002); about 3% of baseline error |
| Gain under lower / upper labels | −0.003 / −0.007 |
| Worst-case gain over admissible labels | −0.016 to **+0.006** (includes 0) |
| Periods won | 13 of 18 |
| Cluster dependence | Deleting any of the 24 test clusters, or retraining without it, leaves the gain in −0.0058 to −0.0047 |
| Cell dependence | Retraining without any one cell leaves it in −0.0060 to −0.0040 |
| Eras (2014–16, 2017–21) | Gain in both |
| Single-sensor (OLI-only) check | **Uninformative.** Median 1 valid target month, 90% of each label unresolved; an intercept wins |

## Coverage
- **Cells.** 24 development cells, of which 22 have tall-tree samples. Two Mediterranean cells had no tall-tree
  eligible block; they were recorded, not substituted.
- **Records.** 1,740 of 1,772 issues were scorable; 1,304 test records.
- **Rainfall.** 28 blocks (7 cells) use the pre-declared ERA5 fallback because the CHIRPS server was unreachable.
  Removing those cells increases the gain to −0.0065.
- **Mean label ambiguity** (unresolved share) by biome:

  | biome | unresolved share |
  |---|---|
  | Mediterranean | 0.08 |
  | savanna | 0.13 |
  | tropical dry forest | 0.27 |
  | temperate forest | 0.29 |
  | rainforest | 0.35 |
  | boreal | 0.38 |

## Where the skill is
- **Observation opportunity.** 84% of the improvement over an intercept comes from observation-opportunity features
  alone: season, OLI share, prior valid months and reference opportunity. Mostly, the models learn how *observable*
  new stress will be.
- **Rainfall** adds about 0.001.
- **Spectral state** adds about 0.005, consistently across clusters and cells.
- **By biome,** the spectral gain is largest in tropical dry forest, savanna and Mediterranean (−0.007 to −0.008). It is
  smaller in temperate forest and rainforest (−0.003) and **absent in boreal** (+0.0004).

## Biomes that are effectively unobservable or weakly observable
- **Boreal.** Observable only from May to September; one growing-season issue per year; 9 test periods; highest
  ambiguity; no spectral gain.
- **Rainforest and temperate forest.** Usable, but about a third of each label is unresolved.
- No development cell was unobservable under the frozen calendar rule.

## Recommendation (for the strategist)
1. **Do not expand into recovery or impact forecasting on this evidence alone.** The pre-declared rule is met, but the
   increment is about 0.005 MAE, the worst-case label bound includes zero, and the single-sensor confirmation could not
   be made.
2. **If one confirmatory step is authorised,** it should be a single, frozen, untouched test on the 12 held-out cells:
   - the same M3 vs M4 comparison and code;
   - the decision rule extended to require that the worst-case label range excludes zero;
   - Arnhem Land fire handled by the frozen overlap rule.

   This needs explicit approval; the locked cells have not been read.
3. **Otherwise, use the monitoring-only fallback.** Publish observability calendars, unresolved shares and
   observation-only expectations as a monitoring baseline, with no claim of vegetation-state forecasting skill.
