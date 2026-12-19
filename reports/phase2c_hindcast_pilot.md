# Phase-2C conditional block-level hindcast: pilot scores (EXPLORATORY, development regions only)

**Run.**
- **Script:** `scripts/phase2c_hindcast.py`; the sensitivity run adds `--variant jensen`.
- **Protocol:** `research/phase2c_protocol.md` §4; **manifest:** `configs/phase2c_split_manifest.json`.
- **Outputs:** `reports/phase2c/hindcast_*.csv` and `hindcast_summary*.json`.

**Scope.** Spectral (NDVI and NDMI) recovery of block means of Landsat pixels.
- This is not ecological recovery and not validated skill.
- No final test, no locked region, no outcome ≥ 2023-06.

## 1. Preconditions (all passed, so the hindcast was run)

| check | result |
|---|---|
| P-a / P-c: row reconciliation, gap handling and cutoff unit tests | pass (`tests/test_endpoints.py`, `tests/test_trajectory.py`) |
| P-b: cutoff invariance of the full pipeline | **22,109 / 22,109** tall-tree pixels identical (see note) |
| P-d: no confirmation month ≥ 2023-06 | pass; the latest confirmation limit is 2020-04 |
| P-e: trigger is IMD SPI-6 (1951–2000 reference); all issues ≥ 2001-01 | pass (first issue 2001-12) |
| P-f: fold isolation | pass; also unit-tested in `test_hindcast_fold_isolation` |

**What P-b checked.** For every block × event, composites, baselines, anomalies, risk-set membership and issue-time
features were rebuilt **from scenes dated before the issue month only**. They were compared with the full-data run:
- risk-set membership, last-observation features and baseline months are identical;
- the regional SPI feature is read at issue − 1.

## 2. Events and folds
- **Events:** 11 eligible IMD regional events in 5 clusters (manifest).
- **Exclusions:** two NE-Dry events, because the next IMD onset falls within the 6-month horizon.
- **Issue:** end + 4 months, which covers the 2-month cessation confirmation and 1 month of data latency.

**Forward-chain test clusters, in order:**

| test cluster | training clusters |
|---|---|
| C200411 | C200104 only, so H1 is not scorable (rule: ≥ 2 training clusters) |
| C200608 | C200104, C200411 |
| C201610 | C200104, C200411, C200608 |
| C201807 | C200104, C200411, C200608, C201610 |

**LOCO** (leave one cluster out, all five) is a separate transfer diagnostic.

## 3. Target feasibility and selection losses (tall tree, GLCLUC epoch ≤ onset − 1)
- **Candidates:** 111 block-events.
- **Usable** (risk set N ≥ 10): **36**, covering all 11 events and 5 clusters.
- **Risk pixels:** 7,403. Their six-month status: **5,470 confirmed joint recovery, 1,410 observed non-recovery, 523
  unresolved (7.1%)**.
- **Main loss:** the pixel is *not impacted in both indices before issue*. For example, Eastern E201701 loses 3,328 of
  3,516 pixels this way: that IMD event was a two-month dry-season episode.
- **Second loss:** *joint recovery already confirmed before issue*. Up to 542 pixels per event (Eastern E201811);
  these drop out of the risk set and are never counted as failures.
- Competing change (next-epoch cropland/built) is negligible: ≤ 7 pixels per event.

**Per-event block-mean fractions** (from `hindcast_block_events.csv`):

| region | IMD event | usable blocks | N | lower | upper | unresolved share |
|---|---|---|---|---|---|---|
| Central | E200305 | 1 | 16 | 0.06 | 0.94 | 0.88 (14/16) |
| Central | E200610 | 2 | 399 | 0.64 | 0.76 | 0.09 |
| Central | E201611 | 4 | 458 | 0.94 | 0.94 | 0 |
| Eastern | E200210 | 9 | 2,736 | 0.71 | 0.79 | 0.12 |
| Eastern | E201701 | 3 | 174 | 0.91 | 0.99 | 0.10 |
| Eastern | E201811 | 7 | 1,633 | 0.91 | 0.91 | 0 |
| NE | E200106 | 2 | 53 | 0.00 | 0.04 | 0.02 |
| NE | E200411 | 2 | 700 | 0.62 | 0.81 | 0.18 |
| NE | E200608 | 2 | 198 | 0.42 | 0.42 | 0 |
| NE | E201612 | 1 | 16 | 0.75 | 0.75 | 0 |
| NE | E201810 | 3 | 1,020 | 0.96 | 0.96 | 0 |

- **Era effect.** Label ambiguity is concentrated in the TM/ETM+ era: every 2016+ event has 0–10% unresolved.
- Fractions are also much higher in 2016–2019 (0.91–0.96) than in 2001–2007 (0.0–0.8).
- Denser ETM+/OLI observation makes confirmation easier. So **the target's base rate is confounded with sensor era and
  observation density**, and this cannot be separated with 11 events.
- **Separate-index recovery (secondary):** G-only and M-only mid fractions are within about 0.12 of the joint fraction,
  except NE E200608 (G 0.59, M 0.72, joint 0.42).
- **Mixed vegetation (shortveg_dense), shown separately, not pooled:** 73 usable block-events, 10,615 risk pixels,
  3.2% unresolved.

## 4. Scores (event-balanced mean absolute error of the block fraction)

**Tall tree, forward chain** (7 test events in 3 clusters where H1 is scorable; 22 block-events):

| label used as truth | H0 historical rate | H1 ridge logistic |
|---|---|---|
| lower (confirmed / N) | 0.284 | 0.206 |
| upper | 0.294 | 0.210 |
| mid | 0.286 | 0.208 |
| distance to [lower, upper] | 0.275 | 0.194 |

**Per test event, H1 − H0 (AE, mid):**
- Central E200610 +0.005;
- NE E200608 **+0.132**;
- Central E201611 −0.139;
- Eastern E201701 −0.279;
- NE E201612 −0.163;
- Eastern E201811 −0.086;
- NE E201810 −0.019.

H1 is worse in 2 of 7 events. H0 alone also scored C200411: NE E200411, AE 0.291.

**Coverage:** scored H0 block-events / candidates = 24 / 111 = 0.22. H1 scored 22.

**Tall tree, LOCO** (11 events, 36 block-events): H0 0.292, H1 0.272 (mid). H1 is worse in 5 of 11 events.

**Mixed vegetation, forward chain:** H0 0.309, H1 0.197 (7 events, 50 block-events).

**Calibration:** **not supported** (fewer than 30 scored H1 tall-tree block-events).

**Sensitivity: data variant `jensen`** (published coefficients, no locally fitted offset; that offset was estimated
from 2013–2022 pairs, i.e. after early issue dates):
- tall tree: 37 usable block-events; forward H0 0.287, H1 0.207;
- the rankings are unchanged.

## 5. Ranking stability and verdict
- **Pre-declared rule:** "inconclusive if the H0/H1 ordering differs across lower, upper or mid labels, or flips when
  any single test event is removed".
  - Result: **stable, H1 better**, for tall tree and mixed vegetation, in forward and LOCO.
  - Label ambiguity did not change any ranking: unresolved shares are small.
- **Additional checks** (post hoc, reported because they bear on the claim):
  1. **Dropping a whole synchronised cluster** (the strategist asked that synchronised events be grouped):
     - tall tree, without C201610: H1 − H0 = **+0.008**, so **the ordering flips**;
     - without C200608: −0.137; without C201807: −0.089;
     - mixed vegetation does not flip (−0.068 to −0.161).
  2. **Pixel-weighted historical rate.** H0 is an event-balanced mean, while H1 is fitted with pixel weights. A
     pixel-weighted training rate, with no features, scores **0.229** against H1's 0.208 (tall tree) and 0.202
     against 0.197 (mixed).
     - **Most of H1's advantage over H0 comes from weighting, not from the spectral-deficit and rainfall features.**
     - The feature gain is about 0.02 for tall tree and about 0.005 for mixed.
- **Coefficients are unstable across folds.** The NDMI-deficit coefficient changes sign between forward and LOCO fits.

**Verdict: skill is INCONCLUSIVE.**
- By the pre-declared rule the H1 > H0 ranking is stable.
- But it rests on:
  - 7 test events in 3 clusters;
  - it flips for tall tree when the 2016–17 cluster is removed;
  - the feature contribution is small relative to a weighting choice;
  - and the base rate is confounded with sensor era.
- No claim of predictive skill is made.

## 6. Limitations
- **Block means, not pixels.** The fraction is a block-level spectral quantity. "Joint recovery" is a two-index
  threshold criterion (≥ −0.5 z for 2 consecutive valid months), not a physiological state.
- **Small sample.** 11 events in 5 clusters; 3 forward test clusters for H1.
- **Era confound.** Observation density differs between eras; see §3.
- **Feature definition.** The SPI feature is the regional mean, at about 25 km native resolution (IMD), used at block
  scale. The spectral features are risk-set means of the last valid z before issue (median lag to issue about
  1–2 months).
- **Cohort maps.** GLCLUC tall tree at 30 m, 5-year epochs, so the cohort map can be up to 5 years older than onset.
  Not natural forest.
