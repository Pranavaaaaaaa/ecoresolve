"""Leakage-aware data splits for spatiotemporal event data (Roberts et al., 2017, Ecography).

* ``spatial_block_ids``: assign each sample to a square block in a projected CRS (metres).
* ``spatial_block_folds``: k folds over blocks; training samples within ``buffer_m`` of any test
  sample are removed (buffered leave-block-out) so adjacent pixels cannot leak.
* ``temporal_split``: train on events whose ENTIRE follow-up window ends before ``cutoff``
  (no overlapping recovery trajectories across the boundary); test on events starting at or
  after ``cutoff``. Events straddling the cutoff are excluded from both and reported.
* Group integrity: all samples sharing a ``group`` id (e.g. a drought event footprint, or a
  repeated location) are always placed on the same side of a split.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree


def spatial_block_ids(x_m: np.ndarray, y_m: np.ndarray, block_size_m: float) -> np.ndarray:
    bx = np.floor(np.asarray(x_m) / block_size_m).astype(np.int64)
    by = np.floor(np.asarray(y_m) / block_size_m).astype(np.int64)
    return bx * 1_000_003 + by


def spatial_block_folds(x_m, y_m, block_size_m: float, n_folds: int = 5, buffer_m: float = 0.0,
                        groups=None, seed: int = 0):
    """Yield (train_idx, test_idx) with buffered spatial blocking. Groups never straddle folds:
    a group is assigned to the fold of its first block (deterministic)."""
    x_m, y_m = np.asarray(x_m, float), np.asarray(y_m, float)
    blocks = spatial_block_ids(x_m, y_m, block_size_m)
    if groups is None:
        unit = blocks
    else:
        g = pd.Series(np.asarray(groups))
        first_block = pd.Series(blocks).groupby(g).transform("first").to_numpy()
        unit = first_block
    uniq = np.unique(unit)
    rng = np.random.default_rng(seed)
    fold_of = dict(zip(uniq, rng.permutation(len(uniq)) % n_folds))
    fold = np.array([fold_of[u] for u in unit])
    pts = np.column_stack([x_m, y_m])
    for f in range(n_folds):
        test = np.where(fold == f)[0]
        train = np.where(fold != f)[0]
        if buffer_m > 0 and len(test) and len(train):
            d, _ = cKDTree(pts[test]).query(pts[train], k=1)
            train = train[d > buffer_m]
        yield train, test


def temporal_split(df: pd.DataFrame, cutoff, start_col: str = "t0", end_col: str = "followup_end"):
    cutoff = pd.Timestamp(cutoff)
    start = pd.to_datetime(df[start_col])
    end = pd.to_datetime(df[end_col])
    train = df.index[end < cutoff]
    test = df.index[start >= cutoff]
    straddle = df.index[(end >= cutoff) & (start < cutoff)]
    return train, test, straddle
