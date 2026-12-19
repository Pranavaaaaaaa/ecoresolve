"""Phase-4 section 4: development-only rainfall sensitivity for the 7 international DEVELOPMENT cells that used the
pre-declared ERA5 CHIRPS-outage fallback in Phase 3. Same frozen design; native CHIRPS v3 replaces the fallback for
those cells' block SPI features AND their cluster episodes; every other input is unchanged. Originals are preserved:
everything is written to data/intermediate/phase4_rainsens/ and reports/phase4/rain_sensitivity_*.
No held-out cell is read (asserted).

Stages: download | rain | records | evaluate | all
Usage: python scripts/phase4_rain_sensitivity.py --stage all [--jobs 6]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase3_extract as X  # noqa: E402
import phase3_hindcast as H  # noqa: E402
from ecoresolve.evaluation.hierarchical import hier_mae, paired_label_bounds  # noqa: E402

OUT = ROOT / "data" / "intermediate" / "phase4_rainsens"
REP = ROOT / "reports" / "phase4"
RMONTHS = pd.date_range("1981-01-01", "2022-12-01", freq="MS")
LABS = ("lab_lower", "lab_mid", "lab_upper")


def fallback_cells() -> pd.DataFrame:
    cl = pd.read_csv(H.P3 / "cells_phase3.csv").set_index("cell_id")
    b = pd.read_csv(H.P3 / "blocks_phase3.csv")
    ids = sorted({r.cell_id for r in b.itertuples()
                  if "fallback" in str(pd.read_csv(H.CACHE / f"rain_{r.block_id}.csv", nrows=1).source.iloc[0])})
    c = cl.loc[ids].reset_index()
    assert (c.role == "development").all(), "rain sensitivity must touch development cells only"
    return c


def stack_path(lon, lat) -> Path:
    return OUT / f"chirps_native_{lon:+.1f}_{lat:+.1f}.npy"


def stage_download() -> None:
    import rasterio
    from rasterio.windows import from_bounds
    OUT.mkdir(parents=True, exist_ok=True)
    log = []
    cells = [c for c in fallback_cells().itertuples() if not stack_path(c.lon, c.lat).exists()]
    parts = {c.cell_id: OUT / "chirps_parts" / f"{c.lon:+.1f}_{c.lat:+.1f}" for c in cells}
    for p in parts.values():
        p.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    def read_month(d):
        """Open each monthly global COG once and read every cell's 2 x 2 deg window (same window rule as Phase 3)."""
        todo = [c for c in cells if not (parts[c.cell_id] / f"{d:%Y%m}.npy").exists()]
        if not todo:
            return True
        for attempt in range(12):
            try:
                with rasterio.Env(**X.GENV), rasterio.open("/vsicurl/" + X.CHIRPS.format(y=d.year, m=d.month)) as s:
                    for c in todo:
                        w = from_bounds(c.lon - 1, c.lat - 1, c.lon + 1, c.lat + 1, s.transform).round_offsets().round_lengths()
                        a = s.read(1, window=w, boundless=True, fill_value=-9999).astype("float32")
                        np.save(parts[c.cell_id] / f"{d:%Y%m}.npy", a)
                return True
            except Exception:  # noqa: BLE001
                time.sleep(min(90, 10 * (attempt + 1)))
        return False

    with ThreadPoolExecutor(8) as ex:
        ok = list(ex.map(read_month, RMONTHS))
    print("months unreadable:", ok.count(False), round(time.time() - t0), "s", flush=True)
    for c in cells:
        fs = [parts[c.cell_id] / f"{d:%Y%m}.npy" for d in RMONTHS]
        miss = sum(not f.exists() for f in fs)
        if miss:
            log.append({"cell_id": c.cell_id, "status": f"incomplete ({miss} months unreadable)"})
            continue
        np.save(stack_path(c.lon, c.lat), np.stack([np.load(f) for f in fs]))
        log.append({"cell_id": c.cell_id, "status": "ok", "seconds_all_cells": round(time.time() - t0)})
    p = REP / "rain_sensitivity_download_log.json"
    old = json.loads(p.read_text()) if p.exists() else []
    p.write_text(json.dumps(old + log, indent=1))


def stage_rain() -> None:
    from rasterio.transform import Affine
    b = pd.read_csv(H.P3 / "blocks_phase3.csv")
    for c in fallback_cells().itertuples():
        st = np.load(stack_path(c.lon, c.lat))
        tr = Affine(0.05, 0.0, c.lon - 1, 0.0, -0.05, c.lat + 1)
        for r in b[b.cell_id == c.cell_id].itertuples():
            ci, ri = int((r.lon - tr.c) / tr.a), int((r.lat - tr.f) / tr.e)
            v = st[:, ri, ci].astype(float)
            v[v < 0] = np.nan
            pd.DataFrame({"month": RMONTHS.strftime("%Y-%m-%d"), "precip_mm": v, "source": "CHIRPS v3 native 0.05 deg (Phase-4 sensitivity)",
                          "pixel_row": ri, "pixel_col": ci}).to_csv(OUT / f"rain_{r.block_id}.csv", index=False)


def _rec(args):
    block_id, meta, cal_row = args
    b = H.load_arrays(H.CACHE / f"block_{block_id}.npz", OUT / f"rain_{block_id}.csv", H.CACHE / f"fire_{block_id}.npz")
    gs = cal_row["kind"] == "growing_season"
    rows = []
    for (y, m) in H.issues_for(pd.Series(cal_row)):
        r = H.issue_record(b, H.YM.index((y, m)), growing_season=gs, min_risk=H.MAN["risk_set"]["min_risk_pixels"])
        rows.append({**meta, "calendar": cal_row["kind"], **r})
    return rows


def stage_records(jobs: int) -> None:
    rec = pd.read_parquet(H.CACHE / "records.parquet")
    fb = set(fallback_cells().cell_id)
    blocks = pd.read_csv(H.P3 / "blocks_phase3.csv")
    blocks = blocks[blocks.cell_id.isin(fb)]
    cal = pd.read_csv(H.P3 / "cell_calendar.csv").set_index("cell_id")
    tasks = [(b.block_id, {k: getattr(b, k) for k in ("block_id", "cell_id", "biome", "realm", "design_stratum")},
              cal.loc[b.cell_id].to_dict()) for b in blocks.itertuples() if b.cell_id in cal.index]
    with ProcessPoolExecutor(jobs) as ex:
        new = pd.DataFrame([r for rs in ex.map(_rec, tasks) for r in rs])
    new["target_end"] = (pd.to_datetime(new.issue) + pd.DateOffset(months=H.HORIZON - 1)).dt.strftime("%Y-%m-%d")
    old = rec[rec.cell_id.isin(fb)].set_index(["block_id", "issue"]).sort_index()
    nn = new.set_index(["block_id", "issue"]).sort_index()[old.columns]
    same_cols = [c for c in old.columns if c not in ("spi3_cutoff", "spi6_cutoff")]
    diff = [c for c in same_cols if not old[c].equals(nn[c]) and not np.allclose(
        pd.to_numeric(old[c], errors="coerce").fillna(-999), pd.to_numeric(nn[c], errors="coerce").fillna(-999))]
    assert not diff, f"only rainfall features may change: {diff}"
    out = pd.concat([rec[~rec.cell_id.isin(fb)], nn.reset_index()[rec.columns]], ignore_index=True)
    out.to_parquet(OUT / "records_rainsens.parquet", index=False)
    print("records rebuilt; only spi3/spi6 changed;", len(nn), "records in fallback cells", flush=True)


def episodes_rainsens() -> pd.DataFrame:
    import phase2c_global_rescreen as rs
    import phase4_confirm as C
    from ecoresolve.drought.regional import drought_fraction, episodes_from_fraction
    from ecoresolve.drought.spi import spi
    ep = pd.read_csv(H.P3 / "cell_episodes.csv")
    fb = fallback_cells()
    keep = ep[~ep.cell_id.isin(fb.cell_id)][["cell_id", "biome", "realm", "source", "onset", "end"]]
    rows = []
    for c in fb.itertuples():
        ser, _ = rs.aggregate_native(np.load(stack_path(c.lon, c.lat)))
        sub = pd.DataFrame(ser, index=RMONTHS[: len(ser)]).loc[:"2022-12-01"]
        sub = sub.loc[:, sub.notna().all() & (sub.mean() > 0)]
        sp = pd.DataFrame({k: spi(sub[k], 6, *H.MAN["rainfall"]["spi_reference"]) for k in sub})
        e = episodes_from_fraction(drought_fraction(sp, -1.0), 0.5, 2, 2)
        e = e[e.end >= "2008-01-01"]
        rows += [{"cell_id": c.cell_id, "biome": c.biome, "realm": c.realm, "source": "chirps_native_phase4_sensitivity",
                  "onset": f"{x.onset:%Y-%m-%d}", "end": f"{x.end:%Y-%m-%d}"} for x in e.itertuples()]
    ep2 = pd.concat([keep, pd.DataFrame(rows)], ignore_index=True)
    ep2["cluster"] = C.union_clusters(ep2, True, "R")
    ep2["cluster_global_merge"] = C.union_clusters(ep2, False, "GR")
    return ep2


def summarise(pr: pd.DataFrame) -> dict:
    sc = {lab: {m: hier_mae(pr, "p_" + m, lab) for m in H.MODELS} for lab in LABS}
    base = [m for m in H.MODELS if m != "M4_full"]
    best = min(base, key=lambda m: sc["lab_mid"][m])
    out = {"records": len(pr), "cells": int(pr.cell_id.nunique()), "periods": int(pr.period.nunique()), "scores": sc,
           "strongest_baseline": best}
    for comp in sorted({best, "M3_rain"}):
        d = {lab: sc[lab]["M4_full"] - sc[lab][comp] for lab in LABS}
        lo, hi = paired_label_bounds(pr, "p_M4_full", "p_" + comp)
        era = {}
        for name, m in {"2014-2016": pr.period < "2017", "2017-2021": (pr.period >= "2017") & (pr.period < "2022"),
                        "2022": pr.period >= "2022"}.items():
            q = pr[m]
            era[name] = {"periods": int(q.period.nunique()),
                         "diff_mid": hier_mae(q, "p_M4_full", "lab_mid") - hier_mae(q, "p_" + comp, "lab_mid")}
        out[f"M4_minus_{comp}"] = {"diff": d, "worst_case": [lo, hi], "eras": era,
                                   "bootstrap95": H.block_bootstrap(H.period_scores(pr), "M4_full", comp)}
    return out


def stage_evaluate() -> None:
    rec0 = pd.read_parquet(H.CACHE / "records.parquet")
    rec0 = H.attach_clusters(H.attach_clusters(rec0, "cluster"), "cluster_global_merge")
    prim0 = rec0[(rec0.design_stratum == "tall_tree") & rec0.scored].reset_index(drop=True)
    pr0 = H.run_forward(prim0)
    ref = pd.read_csv(H.REP / "predictions_primary.csv")
    reproduced = bool(len(pr0) == len(ref) and np.allclose(pr0.sort_values(["block_id", "issue"]).p_M4_full.to_numpy(),
                                                           ref.sort_values(["block_id", "issue"]).p_M4_full.to_numpy()))
    ep2 = episodes_rainsens()
    ep2.to_csv(OUT / "cell_episodes_rainsens.csv", index=False)
    import phase4_confirm as C
    rec1 = pd.read_parquet(OUT / "records_rainsens.parquet")
    rec1 = C.attach4(C.attach4(rec1, ep2, "cluster"), ep2, "cluster_global_merge")
    prim1 = rec1[(rec1.design_stratum == "tall_tree") & rec1.scored].reset_index(drop=True)
    pr1 = H.run_forward(prim1)
    pr1.to_csv(REP / "rain_sensitivity_predictions.csv", index=False)
    s0, s1 = summarise(pr0), summarise(pr1)
    best1 = s1["strongest_baseline"]
    cl = sorted(set(";".join(prim1.clusters).split(";")) - {""})
    rows = []
    for k in cl:
        ink = pr1.clusters.apply(lambda s, k=k: k in s.split(";"))
        if not ink.any():
            continue
        q = pr1[~ink]
        pr2 = H.run_forward(prim1[~prim1.clusters.apply(lambda s, k=k: k in s.split(";"))])
        rows.append({"cluster": k, "scored_records": int(ink.sum()),
                     "delete_scored_diff": hier_mae(q, "p_M4_full", "lab_mid") - hier_mae(q, "p_" + best1, "lab_mid"),
                     "retrain_diff": (hier_mae(pr2, "p_M4_full", "lab_mid") - hier_mae(pr2, "p_" + best1, "lab_mid")) if len(pr2) else np.nan})
    cd = pd.DataFrame(rows)
    cd.to_csv(REP / "rain_sensitivity_cluster_deletion.csv", index=False)
    ep0 = pd.read_csv(H.P3 / "cell_episodes.csv")
    fb = set(fallback_cells().cell_id)
    res = {"_doc": "Phase-4 section 4 DEVELOPMENT-only rainfall sensitivity (not a confirmation; Phase-3 decision unchanged)",
           "fallback_cells": sorted(fb), "original_reproduced_from_code": reproduced,
           "episodes_fallback_cells": {"phase3_era5": int(ep0.cell_id.isin(fb).sum()), "chirps": int(ep2.cell_id.isin(fb).sum())},
           "clusters_within_realm": {"phase3": int(ep0.cluster.nunique()), "rainsens": int(ep2.cluster.nunique())},
           "clusters_global_merge": {"phase3": int(ep0.cluster_global_merge.nunique()), "rainsens": int(ep2.cluster_global_merge.nunique())},
           "original": s0, "chirps_for_fallback_cells": s1,
           "cluster_deletion_rainsens": {"clusters": len(cd), "all_delete_negative": bool((cd.delete_scored_diff < 0).all()) if len(cd) else None,
                                         "all_retrain_negative": bool((cd.retrain_diff.dropna() < 0).all()) if len(cd) else None,
                                         "max_delete": float(cd.delete_scored_diff.max()) if len(cd) else None,
                                         "max_retrain": float(cd.retrain_diff.max()) if len(cd) else None}}
    (REP / "rain_sensitivity_summary.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: res[k] for k in ("original_reproduced_from_code", "episodes_fallback_cells", "clusters_within_realm",
                                          "cluster_deletion_rainsens")}, indent=1, default=float))
    for name, s in (("original", s0), ("rainsens", s1)):
        print(name, s["strongest_baseline"], {k: v["diff"]["lab_mid"] for k, v in s.items() if k.startswith("M4_minus")})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    REP.mkdir(parents=True, exist_ok=True)
    if a.stage in ("download", "all"):
        stage_download()
    if a.stage in ("rain", "all"):
        stage_rain()
    if a.stage in ("records", "all"):
        stage_records(a.jobs)
    if a.stage in ("evaluate", "all"):
        stage_evaluate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
