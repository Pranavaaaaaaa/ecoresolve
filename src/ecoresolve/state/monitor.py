"""Time-ordered monthly monitoring summaries for a fixed woody cohort (Phase 6; retrospective, exploratory).

Rules (frozen in configs/phase6_config.json before any summary was computed):
  * cohort: pixels with GLCLUC 2015 terra-firma trees >= 5 m (codes 27-48) on the full 64 x 64 block grid; the 2015 map
    is the latest GLCLUC epoch strictly before the January 2020 series start;
  * inputs: QA-masked Landsat C2 L2 NDVI and NDMI harmonised with the published Jensen et al. coefficients (cache bands
    0 and 1); no local calibration offset (fitted later), no smoothing, no future fit;
  * monthly composite = per-pixel median of valid scenes in the month (existing `monthly_composite`);
  * a pixel is valid in a month if both NDVI and NDMI composites are finite;
  * summaries (median, 25th and 75th percentiles over valid cohort pixels) are reported only when >= min_n valid pixels;
    otherwise counts only (never imputed, never zero);
  * anomalies: the existing past-only reference (`episode_baseline`) with a FIXED origin of 2020-01: 8 years before
    the origin (2012-01..2019-12), calendar-month pooling (m-1, m, m+1), >= 4 reference values per pixel, spread floor
    0.02; no episode exclusion. Median standardised anomaly over valid pixels that have a reference (>= min_n);
  * months since the last reportable month (>= min_n valid pixels), looking back before 2020 as needed;
  * nothing dated on or after `cutoff` (2023-01-01) enters any computation.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ecoresolve.recovery.baseline import anomalies, episode_baseline, monthly_composite


def _q(x, q):
    return float(np.quantile(x, q))


def block_month_series(dates: pd.DatetimeIndex, ndvi: np.ndarray, ndmi: np.ndarray, *, series_start="2020-01-01",
                       series_end="2022-12-01", history_start="2011-01-01", cutoff="2023-01-01", min_n=10,
                       ref_years=8, ref_min_n=4, min_spread=0.02) -> pd.DataFrame:
    """ndvi, ndmi: (n_scenes, n_cohort_pixels) QA-masked values for ONE block's cohort. Returns one row per month in
    [series_start, series_end]."""
    keep = dates < pd.Timestamp(cutoff)
    dates, ndvi, ndmi = dates[keep], ndvi[keep], ndmi[keep]
    assert len(dates) == 0 or dates.max() < pd.Timestamp(cutoff)
    months = pd.date_range(history_start, series_end, freq="MS")
    gv, nv = monthly_composite(dates, ndvi, months)
    gm, _ = monthly_composite(dates, ndmi, months)
    origin = months.get_loc(pd.Timestamp(series_start))
    cG, sG, _ = episode_baseline(gv, months, origin, ref_years, None, ref_min_n, min_spread, False)
    cM, sM, _ = episode_baseline(gm, months, origin, ref_years, None, ref_min_n, min_spread, False)
    zG, zM = anomalies(gv, months, cG, sG), anomalies(gm, months, cM, sM)
    n_cohort = ndvi.shape[1]
    valid = np.isfinite(gv) & np.isfinite(gm)
    nvalid = valid.sum(axis=1)
    key = dates.to_period("M")
    rows, last_rep = [], None
    for t, m in enumerate(months):
        rep = n_cohort >= min_n and nvalid[t] >= min_n
        if m >= pd.Timestamp(series_start):
            v = valid[t]
            r = {"month": m.strftime("%Y-%m"), "n_cohort": int(n_cohort), "n_valid": int(nvalid[t]),
                 "coverage": (float(nvalid[t] / n_cohort) if n_cohort else None),
                 "n_scenes": int((key == m.to_period("M")).sum()),
                 "months_since_last_reportable": (None if last_rep is None else int(t - last_rep)),
                 "status": ("unavailable_cohort_lt_min_n" if n_cohort < min_n else
                            "reported" if rep else "suppressed_valid_lt_min_n")}
            if rep:
                for nm, g in (("ndvi", gv), ("ndmi", gm)):
                    x = g[t, v]
                    r[f"{nm}_median"], r[f"{nm}_p25"], r[f"{nm}_p75"] = _q(x, .5), _q(x, .25), _q(x, .75)
                for nm, z in (("z_ndvi", zG), ("z_ndmi", zM)):
                    zz = z[t, v]
                    zz = zz[np.isfinite(zz)]
                    r[f"{nm}_n_ref"] = int(len(zz))
                    r[f"{nm}_median"] = float(np.median(zz)) if len(zz) >= min_n else None
            rows.append(r)
        if rep:
            last_rep = t
    return pd.DataFrame(rows)
