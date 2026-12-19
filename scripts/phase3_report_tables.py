"""Attrition and coverage tables for the Phase-3 hindcast report, from saved outputs only.

Writes reports/phase3/attrition_table.csv, coverage_by_biome.csv, label_status_by_biome.csv,
descriptive_shrub_open.csv.
Usage: python scripts/phase3_report_tables.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P3 = ROOT / "data" / "processed" / "phase3"
CACHE = ROOT / "data" / "intermediate" / "phase3"
REP = ROOT / "reports" / "phase3"


def main() -> int:
    cells = pd.read_csv(P3 / "cells_phase3.csv")
    dev = cells[cells.role == "development"]
    ff = pd.read_csv(P3 / "frame_feasibility.csv")
    blocks = pd.read_csv(P3 / "blocks_phase3.csv")
    blocks["extracted"] = [(CACHE / f"block_{b}.npz").exists() for b in blocks.block_id]
    cal = pd.read_csv(P3 / "cell_calendar.csv")
    rec = pd.read_parquet(CACHE / "records.parquet")
    pr = pd.read_csv(REP / "predictions_primary.csv") if (REP / "predictions_primary.csv").exists() else pd.DataFrame()
    tt = blocks[blocks.design_stratum == "tall_tree"]
    rt = rec[rec.design_stratum == "tall_tree"]
    rows = []
    for bm, g in dev.groupby("biome"):
        cid = set(g.cell_id)
        b = tt[tt.cell_id.isin(cid)]
        c = cal[cal.cell_id.isin(cid)]
        r = rt[rt.cell_id.isin(cid)]
        p = pr[pr.cell_id.isin(cid)] if len(pr) else pr
        rows.append({
            "biome": bm, "dev_cells": len(g),
            "cells_with_eligible_frame": int((ff[ff.cell_id.isin(cid) & (ff.stratum == "tall_tree")].eligible > 0).sum()),
            "blocks_drawn": len(b), "blocks_extracted": int(b.extracted.sum()),
            "cells_calendar_observable": int((c.kind != "unobservable").sum()),
            "cells_growing_season": int((c.kind == "growing_season").sum()),
            "issues_attempted": len(r), "issues_scored": int(r.scored.sum()),
            "scored_share": round(float(r.scored.mean()), 3) if len(r) else np.nan,
            "median_risk_px_scored": float(r[r.scored].n_risk.median()) if r.scored.any() else np.nan,
            "test_records": len(p), "test_cells": int(p.cell_id.nunique()) if len(p) else 0,
            "test_periods": int(p.period.nunique()) if len(p) else 0})
    att = pd.DataFrame(rows)
    tot = att.drop(columns="biome").sum(numeric_only=True)
    tot["scored_share"] = round(float(rt.scored.mean()), 3)
    tot["median_risk_px_scored"] = float(rt[rt.scored].n_risk.median())
    tot["test_cells"] = int(pr.cell_id.nunique()) if len(pr) else 0
    tot["test_periods"] = int(pr.period.nunique()) if len(pr) else 0
    att = pd.concat([att, pd.DataFrame([{"biome": "TOTAL", **tot.to_dict()}])], ignore_index=True)
    att.to_csv(REP / "attrition_table.csv", index=False)
    print(att.to_string())
    # reasons an issue is not scored (pixel-level attrition, summed over attempted issues)
    px = rt.groupby("biome")[["n_tall", "n_baseline_ok", "n_no_recent", "n_active", "n_risk"]].sum()
    px.to_csv(REP / "pixel_attrition_by_biome.csv")
    # label status among scored records
    s = rt[rt.scored]
    lab = s.groupby("biome").agg(records=("lab_mid", "size"), mean_lower=("lab_lower", "mean"), mean_mid=("lab_mid", "mean"),
                                 mean_upper=("lab_upper", "mean"),
                                 mean_unresolved=("lab_upper", lambda x: float((x - s.loc[x.index, "lab_lower"]).mean())),
                                 median_joint_valid_target=("median_joint_valid_target", "median"))
    lab.to_csv(REP / "label_status_by_biome.csv")
    print(lab.round(3).to_string())
    # descriptive shrub/open blocks (never scored, never pooled)
    so = rec[rec.design_stratum != "tall_tree"]
    if len(so):
        d = so.groupby(["cell_id", "block_id"]).agg(issues=("issue", "size"), scored=("scored", "sum"),
                                                    mean_mid=("lab_mid", "mean"), mean_unresolved=("lab_upper", "mean")).reset_index()
        d["mean_unresolved"] = so.groupby(["cell_id", "block_id"]).apply(lambda x: float((x.lab_upper - x.lab_lower).mean())).to_numpy()
        d.to_csv(REP / "descriptive_shrub_open.csv", index=False)
        print(d.round(3).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
