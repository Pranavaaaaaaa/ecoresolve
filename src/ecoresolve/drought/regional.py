"""Regional drought episodes from gridded SPI (unit of temporal independence for validation).

A regional episode is a run of months in which the FRACTION of a region's grid cells with
SPI < ``cell_threshold`` is >= ``area_fraction``; runs separated by <= ``merge_gap`` months are merged and
runs shorter than ``min_duration`` months are dropped. District-level droughts that fall inside the
same regional episode are therefore one temporal replicate, not several.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def drought_fraction(spi_cells: pd.DataFrame, cell_threshold: float = -1.0) -> pd.Series:
    """spi_cells: DataFrame (time x cells). Returns the fraction of valid cells below threshold."""
    valid = spi_cells.notna()
    frac = (spi_cells < cell_threshold).sum(axis=1) / valid.sum(axis=1).replace(0, np.nan)
    return frac.rename("drought_fraction")


def _runs(on: np.ndarray, merge_gap: int) -> list[list[int]]:
    runs, i, n = [], 0, len(on)
    while i < n:
        if not on[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and on[j + 1]:
            j += 1
        runs.append([i, j])
        i = j + 1
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] - 1 <= merge_gap:
            merged[-1][1] = r[1]
        else:
            merged.append(list(r))
    return merged


def episodes_from_fraction(frac: pd.Series, area_fraction: float = 0.5, merge_gap: int = 2,
                           min_duration: int = 2) -> pd.DataFrame:
    """Episode onset/end months from a precomputed regional drought-fraction series."""
    merged = [r for r in _runs((frac >= area_fraction).to_numpy(), merge_gap) if r[1] - r[0] + 1 >= min_duration]
    return pd.DataFrame({"onset": [frac.index[a] for a, _ in merged], "end": [frac.index[b] for _, b in merged]})


def regional_episodes(spi_cells: pd.DataFrame, cell_threshold: float = -1.0, area_fraction: float = 0.25,
                      merge_gap: int = 2, min_duration: int = 2) -> pd.DataFrame:
    frac = drought_fraction(spi_cells, cell_threshold)
    on = (frac >= area_fraction).to_numpy()
    idx = frac.index
    n = len(on)
    merged = _runs(on, merge_gap)
    rows = []
    mean_spi = spi_cells.mean(axis=1)
    for a, b in merged:
        if b - a + 1 < min_duration:
            continue
        seg = frac.iloc[a:b + 1]
        rows.append({"onset": idx[a], "end": idx[b], "duration": b - a + 1,
                     "peak_fraction": float(seg.max()), "peak_month": seg.idxmax(),
                     "mean_fraction": float(seg.mean()),
                     "min_regional_mean_spi": float(mean_spi.iloc[a:b + 1].min()),
                     "severity": float(np.clip(cell_threshold - spi_cells.iloc[a:b + 1], 0, None).mean(axis=1).sum()),
                     "right_censored": b == n - 1})
    ep = pd.DataFrame(rows)
    if not ep.empty:
        ep.insert(0, "episode_id", [f"E{d:%Y%m}" for d in ep.onset])
        ep["next_onset"] = ep["onset"].shift(-1)
    return ep
