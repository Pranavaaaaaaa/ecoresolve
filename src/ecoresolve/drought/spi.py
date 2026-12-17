"""Standardized Precipitation Index (McKee et al., 1993) with an explicit, frozen reference period.

Leakage control: gamma parameters are fitted ONLY on accumulation totals whose end month lies
inside ``ref_start``..``ref_end``. Values outside the reference period are transformed with
those frozen parameters, so an SPI value at time t never depends on precipitation after the
reference period ends (choose ``ref_end`` <= the earliest forecast cutoff of any experiment).

Zero-precipitation handling follows the mixed distribution H(x) = q + (1 - q) G(x), where q is
the probability of zero accumulation in the reference sample, estimated with the centre-of-mass
form q = (n_zero + 1) / (2 (n + 1)) attributed to Stagge et al. (2015, Int. J. Climatol.,
doi:10.1002/joc.4267). [Formula to be re-checked against the full text: only metadata read.]
The gamma fit uses maximum likelihood (scipy, loc fixed at 0).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

SPI_CLIP = 3.09  # |SPI| bound corresponding to p ~ 0.001; avoids +-inf from extreme tails


@dataclass(frozen=True)
class GammaRef:
    month: int
    shape: float
    scale: float
    p_zero: float
    n: int


def _accumulate(precip: pd.Series, scale: int) -> pd.Series:
    if not isinstance(precip.index, pd.DatetimeIndex):
        raise TypeError("precip must be indexed by a monthly DatetimeIndex")
    if precip.index.freq is None:
        inferred = pd.infer_freq(precip.index)
        if inferred is None or not inferred.startswith("M"):
            raise ValueError("precip index must be regular monthly (no gaps)")
    return precip.rolling(scale, min_periods=scale).sum()


def fit_gamma_reference(precip: pd.Series, scale: int, ref_start: str, ref_end: str,
                        min_years: int = 20) -> dict[int, GammaRef]:
    """Fit one gamma distribution per calendar month on reference-period accumulations."""
    acc = _accumulate(precip, scale)
    ref = acc.loc[ref_start:ref_end].dropna()
    params: dict[int, GammaRef] = {}
    for m in range(1, 13):
        x = ref[ref.index.month == m].to_numpy(dtype=float)
        if len(x) < min_years:
            raise ValueError(f"month {m}: only {len(x)} reference years (< {min_years})")
        nz = x[x > 0]
        n_zero = int((x <= 0).sum())
        p_zero = (n_zero + 1) / (2 * (len(x) + 1)) if n_zero > 0 else 0.0
        if len(nz) < 3 or np.allclose(nz, nz[0]):
            shape, scale_ = np.nan, np.nan
        else:
            shape, _, scale_ = stats.gamma.fit(nz, floc=0)
        params[m] = GammaRef(m, float(shape), float(scale_), float(p_zero), len(x))
    return params


def spi(precip: pd.Series, scale: int, ref_start: str, ref_end: str, min_years: int = 20) -> pd.Series:
    """SPI-``scale`` series using gamma parameters frozen on the reference period."""
    params = fit_gamma_reference(precip, scale, ref_start, ref_end, min_years)
    acc = _accumulate(precip, scale)
    out = pd.Series(np.nan, index=acc.index, name=f"spi{scale}")
    for m, p in params.items():
        sel = (acc.index.month == m) & acc.notna().to_numpy()
        x = acc[sel].to_numpy(dtype=float)
        if np.isnan(p.shape):
            continue
        g = stats.gamma.cdf(np.clip(x, 0, None), p.shape, loc=0, scale=p.scale)
        h = p.p_zero + (1 - p.p_zero) * g
        h = np.where(x <= 0, p.p_zero, h)
        out[sel] = np.clip(stats.norm.ppf(np.clip(h, 1e-12, 1 - 1e-12)), -SPI_CLIP, SPI_CLIP)
    return out


# ---------------------------------------------------------------------------------------------
# Two explicit uses of SPI (strategist correction, 2026-12-17; research/spi_reference_audit.md):
#   A. RETROSPECTIVE characterisation of drought events (any reference period; labelled as such).
#   B. FORECAST-ORIGIN-SAFE predictors: reference statistics may only use accumulations whose end
#      month is strictly before the forecast origin, and SPI values are returned only up to the origin.
# ---------------------------------------------------------------------------------------------

class LookAheadError(ValueError):
    """Raised when a reference period would use information after the forecast origin."""


def spi_origin_safe(precip: pd.Series, scale: int, origin, ref_start: str, ref_end: str,
                    min_years: int = 20) -> pd.Series:
    """SPI values up to and including ``origin`` using a FIXED reference that ends before the origin."""
    origin = pd.Timestamp(origin)
    if pd.Timestamp(ref_end) >= origin:
        raise LookAheadError(f"reference end {ref_end} is not before forecast origin {origin.date()}")
    return spi(precip.loc[:origin], scale, ref_start, ref_end, min_years).loc[:origin]


def spi_rolling_origin_safe(precip: pd.Series, scale: int, origin, n_years: int = 30,
                            min_years: int = 25) -> pd.Series:
    """SPI up to ``origin`` with gamma parameters fitted on the ``n_years`` of accumulations that end
    strictly before the origin month (rolling, origin-specific reference)."""
    origin = pd.Timestamp(origin)
    ref_end = origin - pd.DateOffset(months=1)
    ref_start = ref_end - pd.DateOffset(years=n_years) + pd.DateOffset(months=1)
    return spi(precip.loc[:origin], scale, str(ref_start.date()), str(ref_end.date()), min_years).loc[:origin]
