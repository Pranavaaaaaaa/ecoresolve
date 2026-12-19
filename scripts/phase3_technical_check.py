"""Phase-3 technical check on the technical-check cells (one per biome), BEFORE any label, risk set or stress flag is
computed (research/phase3_protocol.md section 2). Checks masks, near-coincident ETM+/OLI agreement (2013-04..2016-12;
reported only, nothing fitted), missingness by calendar month, geography, runtime and provenance.
Outputs: reports/phase3/technical_check_blocks.csv, technical_check_sensor_pairs.csv, technical_check_months.csv
Usage: python scripts/phase3_technical_check.py [--cells check|all]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase3_hindcast as H  # noqa: E402

ROOT = H.ROOT
REP = H.REP


def read_log() -> pd.DataFrame:
    """Landsat rows from the extraction logs (legacy mixed-schema CSV + JSON lines)."""
    import csv
    import json
    rows = []
    f = H.P3 / "extraction_log.csv"
    if f.exists():
        for r in csv.reader(f.open(encoding="utf-8")):
            if len(r) >= 8 and r[1] == "landsat" and r[3] == "ok":
                rows.append({"block_id": r[2], "seconds": float(r[7])})
    g = H.P3 / "extraction_log.jsonl"
    if g.exists():
        for line in g.open(encoding="utf-8"):
            d = json.loads(line)
            if d.get("stage") == "landsat" and d.get("status") == "ok":
                rows.append({"block_id": d["block_id"], "seconds": float(d.get("seconds", float("nan")))})
    return pd.DataFrame(rows, columns=["block_id", "seconds"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", default="check")
    a = ap.parse_args()
    sel = H.available_blocks()
    if a.cells == "check":
        sel = sel[sel.technical_check_cell]
    lg = read_log()
    rows, pairs, months = [], [], []
    for _, b in sel.iterrows():
        z = np.load(H.CACHE / f"block_{b.block_id}.npz", allow_pickle=False)
        sc = pd.read_csv(H.CACHE / f"scenes_{b.block_id}.csv")
        ids = z["item_ids"]
        dates = pd.to_datetime([i.split("_")[3] for i in ids], format="%Y%m%d")
        data = z["data"].astype("float32")
        valid = np.isfinite(data[:, 0]) & np.isfinite(data[:, 1])
        gl = z["glcluc"]
        arr = H.intl_arrays(b.block_id)
        obs = H.block_observable(arr)
        l = lg[lg.block_id == b.block_id]
        plat = pd.Series([i[:4] for i in ids]).value_counts().to_dict()
        rows.append({"block_id": b.block_id, "cell_id": b.cell_id, "biome": b.biome, "stratum": b.design_stratum,
                     "lon": b.lon, "lat": b.lat, "epsg": int(z["epsg"]), "scenes_searched": len(sc),
                     "scenes_with_clear": len(ids), "read_errors": int((sc.n_clear < 0).sum()) if len(sc) else 0,
                     "first_scene": str(dates.min().date()) if len(ids) else "", "last_scene": str(dates.max().date()) if len(ids) else "",
                     "runtime_s": float(l.seconds.iloc[-1]) if "seconds" in l and len(l) else np.nan,
                     "mean_clear_px_share_per_scene": float(valid.mean()) if len(ids) else 0.0,
                     "glcluc2000_tall_share_30m": float(((gl[0] >= 27) & (gl[0] <= 48)).mean()),
                     "lattice_tall_share": float(b.tree), "glcluc2020_tall_share_30m": float(((gl[4] >= 27) & (gl[4] <= 48)).mean()),
                     "months_with_valid_2013_2022": float(np.mean(arr.extra["valid_share"][H.MONTHS.year >= 2013] > 0)),
                     "observable_calendar_months_2003_2010": int((obs >= 0.5).sum()),
                     **{f"n_{k}": v for k, v in plat.items()}})
        for m in range(12):
            months.append({"block_id": b.block_id, "cell_id": b.cell_id, "biome": b.biome, "month": m + 1, "yearshare_2003_2010": obs[m]})
        # near-coincident ETM+ / OLI pairs (<= 8 days), 2013-04..2016-12, >= 100 common valid pixels
        etm = [k for k, i in enumerate(ids) if i.startswith("LE07") and pd.Timestamp("2013-04-01") <= dates[k] <= pd.Timestamp("2016-12-31")]
        oli = [k for k, i in enumerate(ids) if i.startswith("LC08") and pd.Timestamp("2013-04-01") <= dates[k] <= pd.Timestamp("2016-12-31")]
        for e in etm:
            for o in oli:
                dt = abs((dates[o] - dates[e]).days)
                if dt > 8:
                    continue
                cv = valid[e] & valid[o]
                if cv.sum() < 100:
                    continue
                pairs.append({"block_id": b.block_id, "biome": b.biome, "etm": ids[e], "oli": ids[o], "dt_days": dt, "n_px": int(cv.sum()),
                              "dNDVI_raw": float(np.median(data[o, 2][cv] - data[e, 2][cv])),
                              "dNDVI_harm": float(np.median(data[o, 0][cv] - data[e, 0][cv])),
                              "dNDMI_raw": float(np.median(data[o, 3][cv] - data[e, 3][cv])),
                              "dNDMI_harm": float(np.median(data[o, 1][cv] - data[e, 1][cv]))})
    H.REP.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(REP / f"technical_check_blocks{'' if a.cells == 'check' else '_all'}.csv", index=False)
    pd.DataFrame(pairs).to_csv(REP / f"technical_check_sensor_pairs{'' if a.cells == 'check' else '_all'}.csv", index=False)
    pd.DataFrame(months).to_csv(REP / f"technical_check_months{'' if a.cells == 'check' else '_all'}.csv", index=False)
    print(pd.DataFrame(rows).to_string())
    p = pd.DataFrame(pairs)
    if len(p):
        print(p.groupby("biome")[["dNDVI_raw", "dNDVI_harm", "dNDMI_raw", "dNDMI_harm"]].median().round(4), p.groupby("biome").size())
    return 0


if __name__ == "__main__":
    sys.exit(main())
