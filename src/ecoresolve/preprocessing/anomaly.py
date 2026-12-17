"""Leakage-safe seasonal standardized anomalies for monthly indicator series.

Two reference modes:

* ``frozen``  - climatology computed once from observations dated <= ``cutoff`` (one value per
  calendar month), then applied to every month. Use when ``cutoff`` is the earliest forecast
  issue date of the experiment (or the train/test temporal boundary).
* ``expanding`` - for month t, climatology from observations strictly before t only
  (same calendar month, previous years). Never uses the current or future observations.

Statistics: ``standard`` (mean, std) or ``robust`` (median, 1.4826*MAD). A calendar month needs
``min_years`` valid reference values, otherwise the anomaly is NaN (insufficient reference,
NOT zero). The number of reference years used is returned for provenance/abstention.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MAD_TO_SD = 1.4826


def _centre_spread(x: np.ndarray, method: str) -> tuple[float, float]:
    if method == "standard":
        return float(np.mean(x)), float(np.std(x, ddof=1))
    if method == "robust":
        med = float(np.median(x))
        return med, float(MAD_TO_SD * np.median(np.abs(x - med)))
    raise ValueError(f"unknown method {method!r}")


def seasonal_anomaly(series: pd.Series, mode: str = "frozen", cutoff: str | pd.Timestamp | None = None,
                     method: str = "robust", min_years: int = 3, min_spread: float = 1e-6) -> pd.DataFrame:
    """Return DataFrame with columns ``value, ref_centre, ref_spread, n_ref, anomaly``."""
    if not isinstance(series.index, pd.DatetimeIndex):
        raise TypeError("series must have a DatetimeIndex (monthly)")
    s = series.sort_index()
    out = pd.DataFrame({"value": s.astype(float)})
    out["ref_centre"] = np.nan
    out["ref_spread"] = np.nan
    out["n_ref"] = 0
    months = s.index.month
    if mode == "frozen":
        if cutoff is None:
            raise ValueError("frozen mode requires an explicit cutoff (no default to full record)")
        ref = s[(s.index <= pd.Timestamp(cutoff))].dropna()
        for m in range(1, 13):
            x = ref[ref.index.month == m].to_numpy()
            sel = months == m
            out.loc[sel, "n_ref"] = len(x)
            if len(x) >= min_years:
                c, sp = _centre_spread(x, method)
                out.loc[sel, "ref_centre"] = c
                out.loc[sel, "ref_spread"] = sp
    elif mode == "expanding":
        for m in range(1, 13):
            sub = s[months == m]
            vals = sub.to_numpy(dtype=float)
            for k, ts in enumerate(sub.index):
                prev = vals[:k]
                prev = prev[~np.isnan(prev)]
                out.loc[ts, "n_ref"] = len(prev)
                if len(prev) >= min_years:
                    c, sp = _centre_spread(prev, method)
                    out.loc[ts, "ref_centre"] = c
                    out.loc[ts, "ref_spread"] = sp
    else:
        raise ValueError(f"unknown mode {mode!r}")
    spread = out["ref_spread"].where(out["ref_spread"] > min_spread)
    out["anomaly"] = (out["value"] - out["ref_centre"]) / spread
    return out
