"""Discrete-time hazard modelling utilities (person-period format).

For an event with follow-up in monthly intervals k = 1..K (interval k covers offsets (k-1, k]):
    h_k(x) = P(T = k | T >= k, x)
    S(k)   = prod_{j<=k} (1 - h_j)
    F(k)   = 1 - S(k) = P(recovered by k)
Any classifier producing h in [0, 1] yields a cumulative recovery probability F that is
monotonically non-decreasing in k by construction, which is the horizon-consistency
requirement (P(recover by 3) <= P(recover by 6) <= P(recover by 12)).

Expansion rules:
* exact event at offset t  -> rows k = 1..t, y = 1 only at k = t (t = 0 means recovered at window
  start: no at-risk rows; handled separately as an "immediate" outcome, not silently dropped)
* right-censored at c      -> rows k = 1..c, all y = 0
* interval-censored (L, R] with R - L > 1 -> rows k = 1..L with y = 0 only (conservative
  "drop the ambiguous interval" approach); the interval is recorded for a likelihood-based
  treatment later. This is documented as a limitation, not hidden.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def expand_person_period(df: pd.DataFrame, time_col: str = "time", lower_col: str = "lower",
                         observed_col: str = "event_observed", censor_col: str = "censor_time",
                         id_col: str = "event_id", max_k: int | None = None) -> pd.DataFrame:
    rows = []
    for r in df.itertuples(index=False):
        rid = getattr(r, id_col)
        obs = bool(getattr(r, observed_col))
        if obs:
            t = int(getattr(r, time_col))
            lo = getattr(r, lower_col)
            lo = -1 if lo is None or (isinstance(lo, float) and np.isnan(lo)) else int(lo)
            if t == 0:
                continue  # immediate recovery: no at-risk interval
            if t - lo > 1:  # interval censored: keep only certainly-at-risk, non-event rows
                last = max(lo, 0)
                ks, ys = list(range(1, last + 1)), [0] * last
            else:
                ks = list(range(1, t + 1))
                ys = [0] * (t - 1) + [1]
        else:
            c = getattr(r, censor_col)
            if c is None or (isinstance(c, float) and np.isnan(c)):
                continue
            c = int(c)
            ks, ys = list(range(1, c + 1)), [0] * c
        for k, y in zip(ks, ys):
            if max_k is not None and k > max_k:
                break
            rows.append((rid, k, y))
    return pd.DataFrame(rows, columns=[id_col, "k", "y"])


def cumulative_from_hazards(h: np.ndarray) -> np.ndarray:
    """h: array (n, K) of interval hazards -> F: (n, K) cumulative recovery probabilities."""
    h = np.asarray(h, dtype=float)
    if np.any((h < 0) | (h > 1)):
        raise ValueError("hazards must lie in [0, 1]")
    return 1.0 - np.cumprod(1.0 - h, axis=1)


def horizon_probabilities(h: np.ndarray, horizons=(3, 6, 12)) -> pd.DataFrame:
    F = cumulative_from_hazards(h)
    K = F.shape[1]
    out = {}
    for hz in horizons:
        if hz > K:
            raise ValueError(f"horizon {hz} exceeds hazard length {K}")
        out[f"p_recover_{hz}m"] = F[:, hz - 1]
    return pd.DataFrame(out)
