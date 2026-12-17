"""Monthly compositing and event-specific, origin-safe seasonal baselines for pixel time series.

All arrays are (n_months, n_pixels) on a regular monthly index.

Baseline for an episode with onset month ``onset`` (an integer month index):
* reference months: the ``ref_years`` years strictly before onset (or all earlier months, 'expanding'),
  excluding months flagged in ``exclude`` (earlier drought episodes and their aftermath), so the
  reference describes non-drought conditions known BEFORE the episode (no look-ahead);
* calendar-month pooling: values from calendar months m-1, m, m+1 form the reference for month m
  (sparse monsoon observations otherwise leave most months undefined);
* centre = median, spread = 1.4826 * MAD, floored at ``min_spread`` (near-zero spreads, e.g. NDMI near
  zero in the dry season, would otherwise inflate anomalies - cf. the baseline artefact reported for the
  Mongolian plateau, doi:10.1016/j.ecolind.2026.115683);
* optional linear detrending: a per-pixel trend of the deseasonalised reference values is extrapolated
  over the episode (sensitivity analysis only; it can absorb genuine drought signal if over-fitted).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def monthly_composite(dates: pd.DatetimeIndex, values: np.ndarray, months: pd.DatetimeIndex):
    """Median of valid observations per month. values: (n_obs, n_px). Returns (median, count)."""
    key = dates.to_period("M")
    pos = pd.Index(months.to_period("M")).get_indexer(key)
    out = np.full((len(months), values.shape[1]), np.nan, dtype="float32")
    cnt = np.zeros((len(months), values.shape[1]), dtype="int16")
    for m in np.unique(pos[pos >= 0]):
        v = values[pos == m].astype("float32")
        c = np.isfinite(v).sum(axis=0)
        with np.errstate(all="ignore"):
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                out[m] = np.nanmedian(v, axis=0)
        cnt[m] = c
    return out, cnt


def episode_baseline(x: np.ndarray, months: pd.DatetimeIndex, onset: int, ref_years: int | None = 8,
                     exclude: np.ndarray | None = None, min_n: int = 4, min_spread: float = 0.02,
                     detrend: bool = False):
    """Return (centre, spread) arrays of shape (12, n_px) indexed by calendar month 0..11 and, if
    ``detrend``, a (slope_per_month, t_ref) tuple; reference strictly before ``onset``."""
    lo = 0 if ref_years is None else max(0, onset - 12 * ref_years)
    sel = np.zeros(len(months), bool)
    sel[lo:onset] = True
    if exclude is not None:
        sel &= ~exclude
    cal = months.month.to_numpy() - 1
    centre = np.full((12, x.shape[1]), np.nan, "float32")
    spread = np.full((12, x.shape[1]), np.nan, "float32")
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for m in range(12):
            pool = sel & np.isin(cal, [(m - 1) % 12, m, (m + 1) % 12])
            v = x[pool]
            n = np.isfinite(v).sum(axis=0)
            med = np.nanmedian(v, axis=0) if pool.any() else np.full(x.shape[1], np.nan)
            mad = np.nanmedian(np.abs(v - med), axis=0) * 1.4826 if pool.any() else np.full(x.shape[1], np.nan)
            ok = n >= min_n
            centre[m] = np.where(ok, med, np.nan)
            spread[m] = np.where(ok, np.maximum(mad, min_spread), np.nan)
    trend = None
    if detrend:
        resid = x[sel] - centre[cal[sel]]
        tt = np.flatnonzero(sel).astype(float)
        slope = np.full(x.shape[1], np.nan, "float32")
        for j in range(x.shape[1]):
            f = np.isfinite(resid[:, j])
            if f.sum() >= 12 and np.ptp(tt[f]) >= 36:
                slope[j] = np.polyfit(tt[f], resid[f, j], 1)[0]
        trend = (np.nan_to_num(slope), float(np.mean(tt)) if len(tt) else float(onset))
    return centre, spread, trend


def anomalies(x: np.ndarray, months: pd.DatetimeIndex, centre: np.ndarray, spread: np.ndarray,
              trend=None) -> np.ndarray:
    cal = months.month.to_numpy() - 1
    z = (x - centre[cal]) / spread[cal]
    if trend is not None:
        slope, tref = trend
        t = np.arange(len(months), dtype=float)[:, None]
        z = (x - centre[cal] - slope[None, :] * (t - tref)) / spread[cal]
    return z
