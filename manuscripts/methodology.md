# Methodology (implemented components only)

Status 2026-12-17: describes what is implemented and unit-tested in `src/ecoresolve`. Components
not yet implemented are listed in `experimental_protocol.md`, not here.

## Meteorological drought (`ecoresolve.drought`)
SPI-k: k-month precipitation accumulation; per calendar month a two-parameter gamma
distribution (MLE, location 0) is fitted to non-zero accumulations of the reference period
1981–2010 only. Mixed distribution H(x) = q + (1 − q)G(x), with q = (n₀ + 1)/(2(n + 1)) when zeros occur
(Stagge et al. 2015 — formula to be confirmed against the full text); SPI = Φ⁻¹(H), clipped to ±3.09.
If fewer than three non-zero reference values exist for a calendar month, the SPI is undefined (NaN).
Parameters are frozen, so SPI values never depend on data after the reference period (unit-tested).
Events (run theory): onset at SPI < −1; termination at the first month of ≥ 2 consecutive months
with SPI ≥ 0; minimum duration 2 months; severity = Σ(−1 − SPI) over event months; right-censored
if the series ends before termination.

## Seasonal anomalies (`ecoresolve.preprocessing.seasonal_anomaly`)
Per calendar month, centre/spread = median and 1.4826·MAD (robust) or mean/sd, computed either
from observations ≤ a fixed cutoff ("frozen") or strictly earlier years ("expanding"). A minimum of
3 reference years is required; otherwise the anomaly is undefined (NaN, never 0).

## Spectral recovery targets (`ecoresolve.recovery`)
Given t₀ (drought termination), recovery of an index is confirmed at the first valid monthly
observation that begins a run of `persistence` valid observations with anomaly ≥ threshold, where
consecutive valid observations may be separated by at most `max_gap` missing months. Output:
event indicator, time R, left bound L (interval (L, R]), right-censoring time and reason (horizon,
end of data, confounder, no data). Joint recovery = later of the two index recoveries; if either is
censored, the joint outcome is censored at the largest offset known to precede it. Discordance
D = T_NDMI − T_NDVI, or a lower bound when one side is censored.

## Discrete-time hazard utilities (`ecoresolve.models`)
Person-period expansion (exact, right-censored, interval-censored → certainly-at-risk rows only;
immediate recovery → no rows); cumulative recovery probability F(k) = 1 − Π(1 − hⱼ), which is
monotone in k by construction (unit-tested).

## Leakage-aware splits (`ecoresolve.evaluation`)
Square spatial blocks in projected metres; k-fold block assignment with groups kept intact and
a training-set buffer around test samples; temporal split that excludes trajectories straddling
the cutoff.
