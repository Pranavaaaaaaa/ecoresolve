"""Historical monitoring context for planning blocks (Phase 5): observed NDVI/NDMI joint recovery flags of the
existing woody cohort, from the Karnataka development pipeline (threshold method M0, primary data variant).

Context only: never a selection input, never imputed, never a zero inferred from absence. A share is reported only
when its denominator is at least `min_n`; otherwise the counts are given and the share is suppressed.
"""
from __future__ import annotations

import pandas as pd

JOINT = {
    ("recovered", "recovered"): "both_recovered",
    ("recovered", "right_censored"): "ndvi_recovered_ndmi_censored",
    ("right_censored", "recovered"): "ndmi_recovered_ndvi_censored",
    ("right_censored", "right_censored"): "both_censored",
}


def joint_flags(rows: pd.DataFrame, min_n: int = 10) -> dict:
    """rows: pixel-level outcomes for ONE block x episode (columns G_status, M_status, baseline_ok).

    Denominators: cohort pixels; pixels with a usable baseline; pixels impacted in BOTH indices (both statuses in
    {recovered, right_censored}). Shares are of the impacted-in-both pixels. 'unresolved' = at least one index
    right-censored."""
    n_cohort = int(len(rows))
    ok = rows[rows["baseline_ok"].astype(bool)] if n_cohort else rows
    imp = ok[ok.G_status.isin(["recovered", "right_censored"]) & ok.M_status.isin(["recovered", "right_censored"])]
    out = {"n_cohort": n_cohort, "n_baseline_ok": int(len(ok)), "n_impacted_both": int(len(imp))}
    counts = {v: 0 for v in JOINT.values()}
    for (g, m), lab in JOINT.items():
        counts[lab] = int(((imp.G_status == g) & (imp.M_status == m)).sum())
    out["counts"] = counts
    out["n_unresolved"] = int(len(imp)) - counts["both_recovered"]
    if n_cohort == 0:
        out["status"] = "unavailable_no_cohort"
        out["shares"] = None
    elif len(imp) < min_n:
        out["status"] = f"suppressed_n_impacted_lt_{min_n}"
        out["shares"] = None
    else:
        out["status"] = "reported"
        out["shares"] = {k: v / len(imp) for k, v in counts.items()}
        out["shares"]["unresolved"] = out["n_unresolved"] / len(imp)
    return out
