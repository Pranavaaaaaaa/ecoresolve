"""Hierarchically weighted block-fraction scores (Phase 3 frozen hierarchy; used unchanged in Phase 4).

Rows are block x issue records. The frozen aggregation weights blocks equally within a (period, cell), cells equally
within a period, and periods equally overall. The explicit per-row weight is

    w = 1 / (n_blocks(period, cell) * n_cells(period) * n_periods),

which sums to 1 and reproduces the nested means of ``scripts/phase3_hindcast.score``.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def hier_weights(df: pd.DataFrame, period="period", cell="cell_id") -> np.ndarray:
    nb = df.groupby([period, cell])[period].transform("size").to_numpy(float)
    nc = df.groupby(period)[cell].transform("nunique").to_numpy(float)
    npd = float(df[period].nunique())
    return 1.0 / (nb * nc * npd)


def hier_mean(df: pd.DataFrame, values, period="period", cell="cell_id") -> float:
    """Nested mean: blocks -> cells -> periods (equal weights at each level)."""
    v = pd.Series(np.asarray(values, float), index=df.index)
    t = df.assign(_v=v).groupby([period, cell])._v.mean().groupby(level=0).mean()
    return float(t.mean())


def hier_mae(df: pd.DataFrame, pred: str, label: str) -> float:
    return hier_mean(df, (df[pred] - df[label]).abs())


def paired_label_bounds(df: pd.DataFrame, a: str, b: str, lower="lab_lower", upper="lab_upper") -> tuple[float, float]:
    """Range of the aggregated paired loss difference d(y) = |a - y| - |b - y| when each row's label may take any value
    in [lower, upper] independently. d is piecewise linear and monotone in y, so per-row extremes lie at the endpoints;
    the aggregate minimum/maximum is the weighted sum of per-row minima/maxima (rows are independent)."""
    dl = (df[a] - df[lower]).abs() - (df[b] - df[lower]).abs()
    du = (df[a] - df[upper]).abs() - (df[b] - df[upper]).abs()
    return hier_mean(df, np.minimum(dl, du)), hier_mean(df, np.maximum(dl, du))


def weighted_decomposition(df: pd.DataFrame, a: str, b: str, mask, label="lab_mid") -> dict:
    """Full-weight contribution of rows in `mask` and its complement to the aggregated paired difference (no
    renormalisation). Retrospective diagnostic only."""
    w = hier_weights(df)
    g = ((df[a] - df[label]).abs() - (df[b] - df[label]).abs()).to_numpy(float)
    m = np.asarray(mask, bool)
    return {"rows_in": int(m.sum()), "weight_in": float(w[m].sum()), "contribution_in": float((w * g)[m].sum()),
            "contribution_out": float((w * g)[~m].sum()), "total": float((w * g).sum())}
