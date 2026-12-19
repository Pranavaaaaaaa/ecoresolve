"""Phase-4 single geographic confirmation on the 12 allowlisted HELD-OUT international cells.

Frozen by research/phase4_protocol.md, configs/phase4_manifest.json and configs/phase4_freeze_hashes.json. Every stage
except `dryrun` first verifies the freeze hashes and refuses to run if any frozen file changed. Every network request
passes through ecoresolve.evaluation.holdout_guard.Allowlist.check before it is issued.

Stages (run once, in this order; resumable; caches are written once and never overwritten):
  select      draw <= 4 tall-tree blocks per held-out cell (GLCLUC 2000 frame; frozen seed, order and separation)
  landsat     --batch check (first drawn block of every cell) | rest | rest_reverse | retry
  techcheck   predeclared technical check on the check batch (masks, dates, shapes, runtime; no index value or label)
  rain        frozen rainfall rule (cached native CHIRPS -> probed CHIRPS download -> pre-declared ERA5 fallback; boreal ERA5)
  fire        MODIS MCD64A1 burned / unknown (never unknown -> unburned)
  calendar    cell calendars from pre-issue masks (2002-12..2010-11)
  records     issue-time features + eligibility and target labels, written to SEPARATE files (primary + OLI-only)
  clusters    within-realm climate clusters over development + held-out episodes
  predict     train on development records only; all prediction variants; SHA-256 ledger before any label join
  invariance  cutoff invariance (truncate / perturb every post-cutoff input) on held-out blocks
  score       verify ledger, join labels, score, decide ONCE (ecoresolve.evaluation.confirmation.decide)
  dryrun      code-path check on DEVELOPMENT data only (pseudo-held-out = the 6 Phase-3 technical-check cells); not a result
Usage: python scripts/phase4_confirm.py --stage <stage> [--batch check|rest|rest_reverse|retry] [--workers 16] [--jobs 6]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
import warnings
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase3_extract as X  # noqa: E402
import phase3_hindcast as H  # noqa: E402

from ecoresolve.evaluation.confirmation import (BASELINES, MODELS, PERIODS, decide, era_of, scored_clusters,  # noqa: E402
                                                strongest_baseline)
from ecoresolve.evaluation.hierarchical import hier_mae, paired_label_bounds, weighted_decomposition  # noqa: E402
from ecoresolve.evaluation.holdout_guard import AccessDenied, Allowlist  # noqa: E402
from ecoresolve.provenance import write_manifest  # noqa: E402
from ecoresolve.recovery.stress import HORIZON, ISSUE_KEYS, issue_record, period_of  # noqa: E402

warnings.filterwarnings("ignore")
MAN4_PATH = ROOT / "configs" / "phase4_manifest.json"
MAN4 = json.loads(MAN4_PATH.read_text(encoding="utf-8"))
GUARD = Allowlist.from_manifest(MAN4_PATH)
P3, CACHE3 = H.P3, H.CACHE
P4 = ROOT / "data" / "processed" / "phase4"
C4 = ROOT / "data" / "intermediate" / "phase4"
R4 = ROOT / "reports" / "phase4"
GD_INT = X.GD_INT
START, END = "2002-06-01", "2022-12-31"
ENDTS = pd.Timestamp(END)
SEED = MAN4["sampling_phase4"]["seed"]
HALF_DIAG_M = 1358.0
FALLBACK_SRC = "ERA5 Open-Meteo era5 (pre-declared CHIRPS-outage fallback, Phase 4)"
LEDGER = R4 / "prediction_hash_ledger.json"
PRED = R4 / "predictions_phase4_unlabelled.parquet"
ELIG = R4 / "eligibility_phase4.csv"
LABEL_COLS_EXCLUDE = set(ISSUE_KEYS) | {"block_id", "cell_id", "biome", "realm", "design_stratum", "calendar", "target_end"}


# ------------------------------------------------------------------------------------------------ freeze / guard
def sha256_file(p: Path, normalise: bool = True) -> str:
    b = p.read_bytes()
    if normalise and p.suffix.lower() in (".py", ".md", ".json", ".csv", ".txt"):
        b = b.replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()


def verify_frozen() -> None:
    f = ROOT / "configs" / "phase4_freeze_hashes.json"
    if not f.exists():
        raise SystemExit("freeze ledger missing: Phase 4 is not frozen; only --stage dryrun may run")
    h = json.loads(f.read_text(encoding="utf-8"))
    bad = [p for p, s in {**h["files"], **h["data"]}.items() if sha256_file(ROOT / p) != s]
    if bad:
        raise SystemExit(f"frozen files changed since the freeze: {bad}")


def log4(row: dict) -> None:
    P4.mkdir(parents=True, exist_ok=True)
    row = {"utc": pd.Timestamp.utcnow().isoformat(timespec="seconds"), **row}
    with open(P4 / "extraction_log_phase4.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, default=str) + "\n")


def guarded(source, bbox, start=None, end=None) -> str:
    try:
        return GUARD.check(source, bbox, start, end)
    except AccessDenied as exc:
        log4({"stage": "guard", "status": "DENIED", "source": source, "bbox": list(bbox), "error": str(exc)})
        raise


def heldout_cells() -> pd.DataFrame:
    c = pd.read_csv(P3 / "cells_phase3.csv")
    c = c[c.role == "HELD_OUT_TEST"].sort_values(["biome", "realm", "lon", "lat"]).reset_index(drop=True)
    assert len(c) == 12 and set(c.cell_id) == set(GUARD.cells), "held-out cell table differs from the allowlist"
    return c


def blocks4() -> pd.DataFrame:
    b = pd.read_csv(P4 / "blocks_phase4.csv")
    assert set(b.cell_id) <= set(GUARD.cells)
    return b


def dev_footprints() -> pd.DataFrame:
    a = pd.read_csv(P3 / "blocks_phase3.csv")[["block_id", "lon", "lat"]]
    k1 = pd.read_csv(ROOT / "data" / "processed" / "benchmark" / "pilot_blocks.csv")[["block_id", "lon", "lat"]]
    k2 = pd.read_csv(ROOT / "data" / "processed" / "benchmark_v2" / "expansion_blocks.csv")[["block_id", "lon", "lat"]]
    return pd.concat([a, k1, k2], ignore_index=True)


def min_dist_m(lon, lat, lons, lats) -> float:
    if len(lons) == 0:
        return float("inf")
    _, _, d = X.GEOD.inv(np.full(len(lons), lon), np.full(len(lons), lat), np.asarray(lons, float), np.asarray(lats, float))
    return float(np.min(d))


# ------------------------------------------------------------------------------------------------ select
def stage_select() -> None:
    out = P4 / "blocks_phase4.csv"
    if out.exists():
        print("blocks already drawn (never redrawn):", out)
        return
    P4.mkdir(parents=True, exist_ok=True)
    S = MAN4["sampling_phase4"]
    cs = heldout_cells()
    frames = {}
    for _, c in cs.iterrows():
        guarded("glcluc", (c.lon - 0.5, c.lat - 0.5, c.lon + 0.5, c.lat + 0.5))
        t = time.time()
        frames[c.cell_id] = X.frame_for_cell(c)
        print(f"frame {c.cell_id}: {len(frames[c.cell_id])} blocks ({time.time() - t:.0f}s)", flush=True)
    dev = dev_footprints()
    rng = np.random.default_rng(S["seed"])
    chosen, feas = [], []
    for _, c in cs.iterrows():
        f = frames[c.cell_id]
        pool = f[f.tree >= 0.25].reset_index(drop=True)
        got, tried = 0, 0
        for i in rng.permutation(len(pool)):
            if got == S["max_blocks_per_cell"]:
                break
            tried += 1
            r = pool.iloc[i]
            d_new = min_dist_m(r.lon, r.lat, [q["lon"] for q in chosen], [q["lat"] for q in chosen])
            d_dev = min_dist_m(r.lon, r.lat, dev.lon, dev.lat)
            if d_new >= S["separation_centre_m"] and d_dev >= S["separation_centre_m"] and \
                    d_dev - 2 * HALF_DIAG_M >= 1000 * S["separation_polygon_km"]:
                chosen.append({**r.to_dict(), "design_stratum": "tall_tree", "eligible_pool_size": len(pool),
                               "incl_prob_approx": S["max_blocks_per_cell"] / len(pool) if len(pool) else np.nan,
                               "draw_rank": tried, "check_block": got == 0, "biome": c.biome, "realm": c.realm,
                               "utm_epsg": int(c.utm_epsg), "min_dist_dev_centre_km": d_dev / 1000})
                got += 1
        feas.append({"cell_id": c.cell_id, "biome": c.biome, "realm": c.realm, "frame_blocks": len(f), "eligible": len(pool),
                     "allocated": S["max_blocks_per_cell"], "drawn": got, "shortfall": S["max_blocks_per_cell"] - got,
                     "candidates_tried": tried})
        print(c.cell_id, "eligible", len(pool), "drawn", got, flush=True)
    sel = pd.DataFrame(chosen)
    sel.insert(0, "block_id", [f"H{i:03d}" for i in range(len(sel))])
    assert len(sel) <= S["max_primary_blocks"] and set(sel.cell_id) <= set(GUARD.cells)
    sel.to_csv(out, index=False)
    pd.DataFrame(feas).to_csv(P4 / "frame_feasibility_phase4.csv", index=False)
    write_manifest(P4 / "sampling_manifest_phase4.json", artefact="phase4_heldout_block_sample",
                   sources=[{"name": "GLAD GLCLUC 2000 v2", "url": X.GLCLUC.format(y=2000, tile="<tile>"), "licence": "CC BY 4.0",
                             "native_resolution": "30 m (read at ~240 m lattice)", "access_date": str(date.today())}],
                   parameters=S, outputs=[out, P4 / "frame_feasibility_phase4.csv"],
                   notes="Drawn once under the frozen Phase-4 manifest; never redrawn; shortfalls recorded without substitution.")
    log4({"stage": "select", "status": "ok", "blocks": len(sel)})


# ------------------------------------------------------------------------------------------------ landsat
def extract_block4(client, blk, workers: int) -> dict:
    out = C4 / f"block_{blk.block_id}.npz"
    if out.exists():
        return {"block_id": blk.block_id, "status": "cached"}
    lock = C4 / f"block_{blk.block_id}.lock"
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        return {"block_id": blk.block_id, "status": "cached"}
    try:
        return _extract_block4(client, blk, workers, out)
    finally:
        lock.unlink(missing_ok=True)


def _extract_block4(client, blk, workers: int, out: Path) -> dict:
    GUARD.check_cell(blk.cell_id)
    from pyproj import Transformer
    from ecoresolve.landsat.extract import RES, Grid, read_scene_block
    crs = f"EPSG:{int(blk.utm_epsg)}"
    to_ll = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    grid = Grid(blk.x0, blk.y1, X.BLOCK_PX, X.BLOCK_PX)
    px = grid.x0 + RES / 2 + RES * np.arange(grid.width)
    py = grid.y1 - RES / 2 - RES * np.arange(grid.height)
    lo, la = to_ll.transform(*np.meshgrid(px, py))
    bb = [float(lo.min()), float(la.min()), float(lo.max()), float(la.max())]
    guarded("landsat", bb, START, END)
    t0 = time.time()
    lsm = H.MAN["landsat"]
    for attempt in range(MAN4["extraction_phase4"]["stac_search_attempts"]):
        try:
            items = list(client.search(collections=["landsat-c2-l2"], bbox=bb, datetime=f"{START}/{END}",
                                       query={"platform": {"in": lsm["platforms"]},
                                              "eo:cloud_cover": {"lte": lsm["scene_cloud_max"]}}).items())
            break
        except Exception as exc:  # noqa: BLE001
            print(f"{blk.block_id}: STAC search retry {attempt + 1} ({exc!r:.60})", flush=True)
            time.sleep(20 * (attempt + 1))
    else:
        return {"block_id": blk.block_id, "status": "failed_download", "error": "STAC search"}
    items = [i for i in items if pd.Timestamp(START).date() <= i.datetime.date() <= ENDTS.date()]
    recs, arrs = [], []

    def job(it):
        err = None
        for attempt in range(MAN4["extraction_phase4"]["scene_read_attempts"]):
            try:
                return it, read_scene_block(it, grid, method="jensen_p3", crs=crs)
            except Exception as exc:  # noqa: BLE001
                err = exc
                time.sleep(3 * (attempt + 1))
        return it, {"n_clear": -1, "error": repr(err)[:200]}

    with ThreadPoolExecutor(workers) as ex:
        for fut in as_completed([ex.submit(job, it) for it in items]):
            it, r = fut.result()
            p = it.properties
            rec = {"item_id": it.id, "datetime": it.datetime.isoformat(), "platform": p["platform"],
                   "wrs_path": p.get("landsat:wrs_path"), "wrs_row": p.get("landsat:wrs_row"),
                   "scene_cloud": p.get("eo:cloud_cover"), "n_clear": r["n_clear"], "error": r.get("error", "")}
            recs.append(rec)
            if r["n_clear"] > 0:
                arrs.append((rec["item_id"], np.stack([r[k] for k in ("ndvi", "ndmi", "ndvi_raw", "ndmi_raw")]).astype(np.float16)))
    sc = pd.DataFrame(recs).sort_values("datetime").reset_index(drop=True) if recs else pd.DataFrame(
        columns=["item_id", "datetime", "platform", "n_clear", "error"])
    order = sc.set_index("item_id").datetime if len(sc) else pd.Series(dtype=str)
    ids = [a[0] for a in sorted(arrs, key=lambda a: order.loc[a[0]])]
    stack = np.stack([dict(arrs)[i] for i in ids]) if ids else np.zeros((0, 4, X.BLOCK_PX, X.BLOCK_PX), np.float16)
    guarded("glcluc", (bb[0] - 0.001, bb[1] - 0.001, bb[2] + 0.001, bb[3] + 0.001))
    gl = X.glcluc_block(grid, to_ll, blk.lon, blk.lat)
    np.savez_compressed(out, data=stack, item_ids=np.array(ids), glcluc=gl, glcluc_epochs=np.array(X.EPOCHS), x0=blk.x0,
                        y1=blk.y1, epsg=int(blk.utm_epsg))
    sc.to_csv(C4 / f"scenes_{blk.block_id}.csv", index=False)
    n_err = int((sc.n_clear < 0).sum()) if len(sc) else 0
    status = "ok" if ids else "no_source_observations"
    res = {"block_id": blk.block_id, "cell_id": blk.cell_id, "status": status, "scenes": len(items), "scenes_with_clear": len(ids),
           "scenes_without_clear": int((sc.n_clear == 0).sum()) if len(sc) else 0, "read_errors": n_err,
           "seconds": round(time.time() - t0)}
    print(res, flush=True)
    return res


def retry_passes_used() -> int:
    f = P4 / "extraction_log_phase4.jsonl"
    if not f.exists():
        return 0
    return sum(1 for line in f.open(encoding="utf-8") if json.loads(line).get("stage") == "landsat_retry_pass")


def stage_landsat(batch: str, workers: int) -> None:
    C4.mkdir(parents=True, exist_ok=True)
    sel = blocks4()
    if batch == "check":
        sel = sel[sel.check_block]
    else:
        tc = R4 / "technical_check_phase4.json"
        if not tc.exists() or not json.loads(tc.read_text())["integrity_ok"]:
            raise SystemExit("technical check not passed: remaining blocks are not extracted")
        if batch == "rest":
            sel = sel[~sel.check_block]
        elif batch == "rest_reverse":
            sel = sel[~sel.check_block].iloc[::-1]
        elif batch == "retry":
            if retry_passes_used() >= 2:
                raise SystemExit("frozen retry limit reached (2 retry passes)")
            sel = sel[[not (C4 / f"block_{b}.npz").exists() for b in sel.block_id]]
            log4({"stage": "landsat_retry_pass", "pass": retry_passes_used() + 1, "blocks": list(sel.block_id)})
        else:
            raise SystemExit(f"unknown batch {batch}")
    import planetary_computer as pc  # noqa: F401
    import pystac_client
    client = pystac_client.Client.open(X.STAC)
    for _, blk in sel.iterrows():
        try:
            r = extract_block4(client, blk, workers)
        except AccessDenied:
            raise
        except Exception as exc:  # noqa: BLE001
            r = {"block_id": blk.block_id, "cell_id": blk.cell_id, "status": "failed_download", "error": repr(exc)[:200]}
            print(r, flush=True)
        if r["status"] != "cached":
            log4({"stage": "landsat", **r})


# ------------------------------------------------------------------------------------------------ technical check
def stage_techcheck() -> None:
    R4.mkdir(parents=True, exist_ok=True)
    sel = blocks4()
    sel = sel[sel.check_block]
    rows, months = [], []
    integrity = True
    for _, b in sel.iterrows():
        f = C4 / f"block_{b.block_id}.npz"
        if not f.exists():
            rows.append({"block_id": b.block_id, "cell_id": b.cell_id, "status": "not extracted (failed download)"})
            continue
        z = np.load(f, allow_pickle=False)
        ids = z["item_ids"]
        dates = pd.to_datetime([i.split("_")[3] for i in ids], format="%Y%m%d") if len(ids) else pd.DatetimeIndex([])
        data = z["data"]
        sc = pd.read_csv(C4 / f"scenes_{b.block_id}.csv")
        ok_dates = len(dates) == 0 or (dates.min() >= pd.Timestamp(START) and dates.max() <= ENDTS)
        ok_shape = data.ndim == 4 and data.shape[1:] == (4, X.BLOCK_PX, X.BLOCK_PX) and data.dtype == np.float16
        ok_gl = z["glcluc"].shape[0] == 5 and list(z["glcluc_epochs"]) == X.EPOCHS
        ok_sc = len(sc) == 0 or pd.to_datetime(sc.datetime, utc=True).max().tz_localize(None) <= ENDTS + pd.Timedelta(days=1)
        integrity &= bool(ok_dates and ok_shape and ok_gl and ok_sc)
        valid = (np.isfinite(data[:, 0]) & np.isfinite(data[:, 1])).reshape(len(ids), -1).mean(axis=1) if len(ids) else np.array([])
        vs = pd.Series(valid, index=dates)
        for m in range(1, 13):
            s = vs[vs.index.month == m]
            months.append({"block_id": b.block_id, "cell_id": b.cell_id, "month": m, "scenes_with_clear": len(s),
                           "mean_valid_share": float(s.mean()) if len(s) else np.nan})
        rows.append({"block_id": b.block_id, "cell_id": b.cell_id, "biome": b.biome, "status": "ok",
                     "scenes_found": len(sc), "scenes_with_clear": len(ids), "scenes_without_clear": int((sc.n_clear == 0).sum()),
                     "read_errors": int((sc.n_clear < 0).sum()), "first_scene": str(dates.min().date()) if len(ids) else "",
                     "last_scene": str(dates.max().date()) if len(ids) else "",
                     "platforms": ";".join(sorted(sc.platform.dropna().unique())) if len(sc) else "",
                     "dates_inside_window": bool(ok_dates and ok_sc), "array_shape_ok": bool(ok_shape), "glcluc_ok": bool(ok_gl)})
    denied = 0
    lf = P4 / "extraction_log_phase4.jsonl"
    if lf.exists():
        denied = sum(1 for line in lf.open(encoding="utf-8") if json.loads(line).get("status") == "DENIED")
    integrity &= denied == 0
    pd.DataFrame(rows).to_csv(R4 / "technical_check_phase4_blocks.csv", index=False)
    pd.DataFrame(months).to_csv(R4 / "technical_check_phase4_months.csv", index=False)
    res = {"integrity_ok": bool(integrity), "blocks_checked": len(rows), "guard_denials": denied,
           "note": "masks, dates, shapes, GLCLUC presence and runtime only; no index value, label, risk set, stress flag or "
                   "calendar decision computed; checks cannot alter rules"}
    (R4 / "technical_check_phase4.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    print(pd.DataFrame(rows).to_string())


# ------------------------------------------------------------------------------------------------ rain
RMONTHS = pd.date_range("1981-01-01", END[:8] + "01", freq="MS")


def era5_point4(lon: float, lat: float, ndp: int) -> pd.Series:
    """ERA5 monthly totals 1981-01..2022-12; Phase-2C / Phase-3 caches reused (truncated), new requests end 2022-12-31."""
    fmt = f"{{:+.{ndp}f}}"
    names = [GD_INT / f"era5_{fmt.format(lon)}_{fmt.format(lat)}.json", CACHE3 / f"era5_{fmt.format(lon)}_{fmt.format(lat)}.json",
             C4 / f"era5_{fmt.format(lon)}_{fmt.format(lat)}.json"]
    hit = next((f for f in names if f.exists()), None)
    if hit is not None:
        d = json.loads(hit.read_text())
    else:
        guarded("era5", (lon, lat, lon, lat), "1981-01-01", END)
        url = ("https://archive-api.open-meteo.com/v1/archive?latitude={:.%df}&longitude={:.%df}&start_date=1981-01-01"
               "&end_date=%s&daily=precipitation_sum&models=era5&timezone=UTC" % (ndp, ndp, END)).format(lat, lon)
        for attempt in range(12):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=X.UA), timeout=180) as r:
                    d = json.loads(r.read())
                break
            except Exception as exc:  # noqa: BLE001
                print(f"  ERA5 ({lon},{lat}) retry {attempt + 1}: {exc!r:.60}", flush=True)
                time.sleep(65)
        else:
            raise RuntimeError("ERA5 unreachable")
        names[2].write_text(json.dumps(d))
    s = pd.Series(d["daily"]["precipitation_sum"], index=pd.to_datetime(d["daily"]["time"]), dtype=float)
    s = s[s.index <= ENDTS]
    return s.resample("MS").sum(min_count=25).reindex(RMONTHS)


def chirps_probe() -> dict:
    f = P4 / "chirps_probe_phase4.json"
    if f.exists():
        return json.loads(f.read_text())
    url = X.CHIRPS.format(y=1981, m=1)
    att = []
    ok = False
    for k in range(3):
        try:
            req = urllib.request.Request(url, headers={**X.UA, "Range": "bytes=0-1023"})
            with urllib.request.urlopen(req, timeout=60) as r:
                r.read()
            ok = True
            att.append({"attempt": k + 1, "utc": pd.Timestamp.utcnow().isoformat(timespec="seconds"), "result": "ok"})
            break
        except Exception as exc:  # noqa: BLE001
            att.append({"attempt": k + 1, "utc": pd.Timestamp.utcnow().isoformat(timespec="seconds"), "result": repr(exc)[:120]})
            if k < 2:
                time.sleep(600)
    res = {"url": url, "available": ok, "attempts": att}
    f.write_text(json.dumps(res, indent=1))
    log4({"stage": "chirps_probe", **res})
    return res


def chirps_stack4(lon: float, lat: float) -> np.ndarray | None:
    for f in (GD_INT / f"chirps_native_{lon:+.1f}_{lat:+.1f}.npy", C4 / f"chirps_native_{lon:+.1f}_{lat:+.1f}.npy"):
        if f.exists():
            return np.load(f)[: len(RMONTHS)]
    if not chirps_probe()["available"]:
        return None
    guarded("chirps", (lon - 1, lat - 1, lon + 1, lat + 1), "1981-01-01", END)
    import rasterio
    from rasterio.windows import from_bounds
    parts = C4 / "chirps_parts" / f"{lon:+.1f}_{lat:+.1f}"
    parts.mkdir(parents=True, exist_ok=True)

    def read(d):
        pf = parts / f"{d:%Y%m}.npy"
        if pf.exists():
            return np.load(pf)
        for attempt in range(12):
            try:
                with rasterio.Env(**X.GENV), rasterio.open("/vsicurl/" + X.CHIRPS.format(y=d.year, m=d.month)) as s:
                    w = from_bounds(lon - 1, lat - 1, lon + 1, lat + 1, s.transform).round_offsets().round_lengths()
                    a = s.read(1, window=w, boundless=True, fill_value=-9999).astype("float32")
                np.save(pf, a)
                return a
            except Exception:  # noqa: BLE001
                time.sleep(min(90, 10 * (attempt + 1)))
        return None

    with ThreadPoolExecutor(8) as ex:
        got = list(ex.map(read, RMONTHS))
    if any(g is None for g in got):
        return None
    st = np.stack(got)
    np.save(C4 / f"chirps_native_{lon:+.1f}_{lat:+.1f}.npy", st)
    return st


def cell_rain_source(c) -> str:
    """Frozen per-cell source decision (written once to rain_sources_phase4.csv)."""
    if c.biome == "boreal":
        return "era5"
    return "chirps" if chirps_stack4(c.lon, c.lat) is not None else "era5_fallback"


def stage_rain() -> None:
    C4.mkdir(parents=True, exist_ok=True)
    sel = blocks4()
    cl = heldout_cells().set_index("cell_id")
    srcf = P4 / "rain_sources_phase4.csv"
    done = pd.read_csv(srcf).set_index("cell_id").source.to_dict() if srcf.exists() else {}
    for cid, g in sel.groupby("cell_id"):
        c = cl.loc[cid]
        c = c.copy()
        c["cell_id"] = cid
        src = done.get(cid) or cell_rain_source(c)
        done[cid] = src
        pd.DataFrame({"cell_id": list(done), "source": list(done.values())}).to_csv(srcf, index=False)
        if all((C4 / f"rain_{b}.csv").exists() for b in g.block_id):
            continue
        if src in ("era5", "era5_fallback"):
            lab = "ERA5 Open-Meteo era5" if src == "era5" else FALLBACK_SRC
            for _, b in g.iterrows():
                s = era5_point4(round(b.lon, 3), round(b.lat, 3), 3)
                pd.DataFrame({"month": RMONTHS.strftime("%Y-%m-%d"), "precip_mm": s.values, "source": lab}).to_csv(
                    C4 / f"rain_{b.block_id}.csv", index=False)
        else:
            st = chirps_stack4(c.lon, c.lat)
            from rasterio.transform import Affine
            tr = Affine(0.05, 0.0, c.lon - 1, 0.0, -0.05, c.lat + 1)
            for _, b in g.iterrows():
                ci, ri = int((b.lon - tr.c) / tr.a), int((b.lat - tr.f) / tr.e)
                v = st[:, ri, ci].astype(float)
                v[v < 0] = np.nan
                pd.DataFrame({"month": RMONTHS.strftime("%Y-%m-%d"), "precip_mm": v, "source": "CHIRPS v3 native 0.05 deg",
                              "pixel_row": ri, "pixel_col": ci}).to_csv(C4 / f"rain_{b.block_id}.csv", index=False)
        log4({"stage": "rain", "cell_id": cid, "status": "ok", "source": src, "blocks": len(g)})
        print("rain", cid, src, len(g), flush=True)


# ------------------------------------------------------------------------------------------------ fire
def stage_fire(workers: int) -> None:
    import planetary_computer as pc
    import pystac_client
    import rasterio
    from pyproj import Transformer
    from rasterio.windows import from_bounds
    from ecoresolve.landsat.extract import RES
    sel = blocks4()
    client = pystac_client.Client.open(X.STAC, modifier=pc.sign_inplace)
    sinu = Transformer.from_crs("EPSG:4326", "+proj=sinu +R=6371007.181 +nadgrids=@null +wktext", always_xy=True)
    FM = X.FIRE_MONTHS
    thin = H.THIN
    for cid, g in sel.groupby("cell_id"):
        todo = [b for _, b in g.iterrows() if not (C4 / f"fire_{b.block_id}.npz").exists()]
        if not todo:
            continue
        pts, lls = {}, []
        for b in todo:
            to_ll = Transformer.from_crs(f"EPSG:{int(b.utm_epsg)}", "EPSG:4326", always_xy=True)
            px = b.x0 + RES / 2 + RES * np.arange(0, X.BLOCK_PX, thin)
            py = b.y1 - RES / 2 - RES * np.arange(0, X.BLOCK_PX, thin)
            lo, la = to_ll.transform(*np.meshgrid(px, py))
            lls.append((lo.min(), la.min(), lo.max(), la.max()))
            pts[b.block_id] = sinu.transform(lo.ravel(), la.ravel())
        bbox = (min(a[0] for a in lls) - 0.01, min(a[1] for a in lls) - 0.01, max(a[2] for a in lls) + 0.01, max(a[3] for a in lls) + 0.01)
        guarded("modis_fire", bbox, f"{FM[0]:%Y-%m-%d}", END)
        items = None
        for attempt in range(5):
            try:
                items = list(client.search(collections=["modis-64A1-061"], bbox=list(bbox), datetime=f"{FM[0]:%Y-%m-%d}/{END}").items())
                break
            except Exception:  # noqa: BLE001
                time.sleep(20)
        if items is None:
            log4({"stage": "fire", "cell_id": cid, "status": "failed_download", "error": "STAC search failed"})
            continue
        by_month = {}
        for it in items:
            m = X._item_month(it)
            if m <= ENDTS:
                by_month.setdefault(m, []).append(it)
        out = {bid: np.full((len(FM), len(p[0])), np.nan, np.float32) for bid, p in pts.items()}
        allx = np.concatenate([np.asarray(x) for x, _ in pts.values()])
        ally = np.concatenate([np.asarray(y) for _, y in pts.values()])
        bnds = (allx.min() - 1000, ally.min() - 1000, allx.max() + 1000, ally.max() + 1000)

        def read(it):
            for attempt in range(3):
                try:
                    with rasterio.Env(**X.GENV), rasterio.open(it.assets["Burn_Date"].href) as s:
                        w = from_bounds(*bnds, s.transform).round_offsets().round_lengths()
                        a = s.read(1, window=w, boundless=True, fill_value=-1)
                        return it, a, s.window_transform(w), a.shape
                except Exception:  # noqa: BLE001
                    time.sleep(5)
            return it, None, None, None

        n_fail = 0
        with ThreadPoolExecutor(workers) as ex:
            res = list(ex.map(read, [it for its in by_month.values() for it in its]))
        for it, a, tr, shp in res:
            if a is None:
                n_fail += 1
                continue
            m = X._item_month(it)
            if m not in FM:
                continue
            k = FM.get_loc(m)
            for bid, (x, y) in pts.items():
                col = np.floor((np.asarray(x) - tr.c) / tr.a).astype(int)
                row = np.floor((np.asarray(y) - tr.f) / tr.e).astype(int)
                inside = (col >= 0) & (col < shp[1]) & (row >= 0) & (row < shp[0])
                v = np.full(len(col), np.nan)
                vv = a[row[inside], col[inside]].astype(float)
                v[inside] = np.where(vv > 0, 1.0, np.where(vv == 0, 0.0, np.nan))
                cur = out[bid][k]
                out[bid][k] = np.where(np.isnan(v), cur, np.where(np.isnan(cur), v, np.maximum(cur, v)))
        for bid, arr in out.items():
            np.savez_compressed(C4 / f"fire_{bid}.npz", fire=arr, months=FM.strftime("%Y-%m").to_numpy().astype("U7"))
        known = float(np.mean([np.isfinite(v).mean() for v in out.values()]))
        log4({"stage": "fire", "cell_id": cid, "status": "ok", "blocks": len(out), "items": len(items), "item_read_failures": n_fail,
              "known_share": round(known, 3)})
        print("fire", cid, len(items), "items; known share", round(known, 3), flush=True)


# ------------------------------------------------------------------------------------------------ calendar / records
def arrays4(block_id: str):
    return H.load_arrays(C4 / f"block_{block_id}.npz", C4 / f"rain_{block_id}.csv", C4 / f"fire_{block_id}.npz")


def available4() -> pd.DataFrame:
    b = blocks4()
    return b[[(C4 / f"block_{x}.npz").exists() for x in b.block_id]]


def stage_calendar() -> None:
    from ecoresolve.recovery.stress import cell_calendar
    out = P4 / "cell_calendar_phase4.csv"
    if out.exists():
        print("calendar exists (immutable):", out)
        return
    blocks = available4()
    rows = []
    for cid, g in blocks.groupby("cell_id"):
        fy = np.stack([H.block_observable(arrays4(b)) for b in g.block_id])
        med = np.median(fy, axis=0)
        obs = med >= 0.5
        cal = cell_calendar(obs)
        rows.append({"cell_id": cid, "biome": g.biome.iloc[0], "n_blocks": len(g), "kind": cal["kind"],
                     "start_months": ";".join(map(str, cal["start_months"])), "h1_observable": cal["h1"], "h2_observable": cal["h2"],
                     "observable_months": "".join("1" if o else "0" for o in obs),
                     **{f"yearshare_m{m + 1:02d}": round(float(med[m]), 3) for m in range(12)}})
    c = pd.DataFrame(rows)
    c.to_csv(out, index=False)
    print(c[["cell_id", "kind", "start_months", "observable_months"]].to_string())


def _rec4(args):
    block_id, meta, cal_row, sensor_filter = args
    b = arrays4(block_id)
    gs = cal_row["kind"] == "growing_season"
    rows = []
    for (y, m) in H.issues_for(pd.Series(cal_row)):
        i = H.YM.index((y, m))
        r = issue_record(b, i, growing_season=gs, min_risk=H.MAN["risk_set"]["min_risk_pixels"], sensor_filter=sensor_filter)
        rows.append({**meta, "calendar": cal_row["kind"], **r})
    return rows


def split_records(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    lab_cols = [c for c in d.columns if c not in LABEL_COLS_EXCLUDE]
    feat_cols = [c for c in d.columns if c not in lab_cols] + ["issue"]
    feat_cols = list(dict.fromkeys(feat_cols))
    return d[feat_cols].copy(), d[["block_id", "issue", "target_end"] + [c for c in lab_cols if c != "issue"]].copy()


def stage_records(jobs: int) -> None:
    if (C4 / "features_phase4.parquet").exists():
        print("records exist (immutable)")
        return
    blocks = available4()
    cal = pd.read_csv(P4 / "cell_calendar_phase4.csv").set_index("cell_id")
    for name, sf in (("phase4", None), ("phase4_oli_only", "oli_only")):
        tasks = []
        for _, b in blocks.iterrows():
            if b.cell_id not in cal.index:
                continue
            meta = {k: b[k] for k in ("block_id", "cell_id", "biome", "realm", "design_stratum")}
            tasks.append((b.block_id, meta, cal.loc[b.cell_id].to_dict(), sf))
        with ProcessPoolExecutor(jobs) as ex:
            rows = [r for rs in ex.map(_rec4, tasks) for r in rs]
        d = pd.DataFrame(rows)
        d["target_end"] = (pd.to_datetime(d.issue) + pd.DateOffset(months=HORIZON - 1)).dt.strftime("%Y-%m-%d")
        assert (pd.to_datetime(d.target_end) <= ENDTS).all()
        f, lab = split_records(d)
        f.to_parquet(C4 / f"features_{name}.parquet", index=False)
        lab.to_parquet(C4 / f"labels_{name}.parquet", index=False)
        print(name, len(f), "records,", int(f.scored.sum()), "scored (issue-time eligibility only)", flush=True)


# ------------------------------------------------------------------------------------------------ clusters
def cell_episodes4(c, source: str) -> list[dict]:
    sys.path.insert(0, str(ROOT / "scripts"))
    import phase2c_global_rescreen as rs
    from ecoresolve.drought.regional import drought_fraction, episodes_from_fraction
    from ecoresolve.drought.spi import spi
    if source in ("era5", "era5_fallback"):
        cols = {}
        for dx in (-0.75, 0, 0.75):
            for dy in (-0.75, 0, 0.75):
                x, y = c.lon + dx, c.lat + dy
                if rs.on_land(x, y):
                    cols[f"{dx:+.2f},{dy:+.2f}"] = era5_point4(round(x, 2), round(y, 2), 2)
        sub = pd.DataFrame(cols)
    else:
        st = chirps_stack4(c.lon, c.lat)
        ser, _ = rs.aggregate_native(st)
        sub = pd.DataFrame(ser, index=RMONTHS[: len(ser)])
    sub = sub.loc[:"2022-12-01"]
    ok = sub.notna().all() & (sub.mean() > 0)
    sub = sub.loc[:, ok]
    sp = pd.DataFrame({k: spi(sub[k], 6, *H.MAN["rainfall"]["spi_reference"]) for k in sub})
    ep = episodes_from_fraction(drought_fraction(sp, -1.0), 0.5, 2, 2)
    ep = ep[(ep.end >= "2008-01-01")]
    return [{"cell_id": c.cell_id, "biome": c.biome, "realm": c.realm, "source": source, "role": "held_out",
             "onset": f"{e.onset:%Y-%m-%d}", "end": f"{e.end:%Y-%m-%d}"} for _, e in ep.iterrows()]


def union_clusters(ep: pd.DataFrame, within_realm: bool, prefix: str) -> list[str]:
    on = pd.to_datetime(ep.onset).dt.to_period("M").astype(int).to_numpy()
    en = pd.to_datetime(ep.end).dt.to_period("M").astype(int).to_numpy()
    rl = ep.realm.to_numpy()
    parent = list(range(len(ep)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(ep)):
        for j in range(i + 1, len(ep)):
            if (on[i] - 2 <= en[j] + 2) and (on[j] - 2 <= en[i] + 2) and (not within_realm or rl[i] == rl[j]):
                parent[find(i)] = find(j)
    roots = [find(i) for i in range(len(ep))]
    order = sorted(set(roots), key=lambda r: (min(on[k] for k in range(len(ep)) if roots[k] == r), r))
    lab = {r: f"{prefix}{k:02d}" for k, r in enumerate(order)}
    return [lab[r] for r in roots]


def stage_clusters() -> None:
    out = P4 / "cell_episodes_phase4.csv"
    if out.exists():
        print("episodes exist (immutable)")
        return
    src = pd.read_csv(P4 / "rain_sources_phase4.csv").set_index("cell_id").source.to_dict()
    rows = []
    for _, c in heldout_cells().iterrows():
        if c.cell_id in src:
            rows += cell_episodes4(c, src[c.cell_id])
    dev = pd.read_csv(P3 / "cell_episodes.csv").rename(columns={"cluster": "phase3_cluster",
                                                                 "cluster_global_merge": "phase3_cluster_global_merge"})
    dev["role"] = "development"
    ep = pd.concat([dev, pd.DataFrame(rows)], ignore_index=True)
    ep["cluster"] = union_clusters(ep, True, "Q")
    ep["cluster_global_merge"] = union_clusters(ep, False, "GQ")
    ep.to_csv(out, index=False)
    d = ep[ep.role == "development"]
    merged = int((d.groupby("cluster").phase3_cluster.nunique() > 1).sum())
    summ = {"episodes_development": int((ep.role == "development").sum()), "episodes_held_out": int((ep.role == "held_out").sum()),
            "clusters_within_realm": int(ep.cluster.nunique()), "clusters_global_merge": int(ep.cluster_global_merge.nunique()),
            "global_merge_degenerate": bool(ep.cluster_global_merge.nunique() == 1),
            "phase4_clusters_joining_several_phase3_development_clusters": merged,
            "held_out_clusters_shared_with_development": int(len(set(ep[ep.role == "held_out"].cluster) & set(d.cluster))),
            "note": "climate only (SPI-6, reference 1981-2010, retrospective episode definition); development episodes unchanged "
                    "from Phase 3; no vegetation outcome used"}
    (P4 / "clusters_summary_phase4.json").write_text(json.dumps(summ, indent=1))
    print(summ)


def attach4(d: pd.DataFrame, ep: pd.DataFrame, col: str) -> pd.DataFrame:
    s = pd.to_datetime(d.issue).dt.to_period("M").astype(int)
    e = s + HORIZON - 1
    by = {k: g for k, g in ep.groupby("cell_id")}
    out = []
    for cid, a, b in zip(d.cell_id, s, e):
        g = by.get(cid)
        if g is None:
            out.append("")
            continue
        o = pd.to_datetime(g.onset).dt.to_period("M").astype(int).to_numpy()
        n = pd.to_datetime(g.end).dt.to_period("M").astype(int).to_numpy()
        out.append(";".join(sorted(set(g[col].to_numpy()[(o <= b) & (n >= a)]))))
    d = d.copy()
    d[col + "s"] = out
    return d


# ------------------------------------------------------------------------------------------------ forecasting core
def prep(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["window"] = np.where(d.calendar == "growing_season", "GS", np.where(d.month == 1, "H1", "H2"))
    d["season_H2"] = (d.window == "H2").astype(float)
    d["season_GS"] = (d.window == "GS").astype(float)
    return d


def month_end(s) -> pd.Series:
    return pd.to_datetime(s) + pd.offsets.MonthEnd(0)


def persistence4(lagged: pd.DataFrame, te: pd.DataFrame, ycol: str, fallback: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """M2a: the block's own most recent scored label whose target window ended <= the issue cutoff (Phase-3 rule)."""
    out = fallback.copy()
    used = np.zeros(len(te), bool)
    by = {k: g for k, g in lagged[lagged.scored].groupby("block_id")}
    for i, (_, r) in enumerate(te.iterrows()):
        g = by.get(r.block_id)
        if g is None:
            continue
        lim = pd.Timestamp(r.cutoff + "-01") + pd.offsets.MonthEnd(0)
        h = g[pd.to_datetime(g.target_end) <= lim]
        if len(h):
            assert (pd.to_datetime(h.target_end) <= lim).all() and (h.issue < r.issue).all()
            out[i] = h.sort_values("issue")[ycol].iloc[-1]
            used[i] = True
    return out, used


def forecast(dev: pd.DataFrame, test: pd.DataFrame, lagged: pd.DataFrame, ycol: str = "lab_mid", cluster_block: bool = True,
             cluster_col: str = "clusters", periods=PERIODS) -> tuple[pd.DataFrame, list[dict]]:
    """Train on development records only; predict held-out records period by period. Returns (predictions, period log)."""
    assert not set(dev.cell_id) & set(test.cell_id), "a held-out cell is in the development training pool"
    dev, test = prep(dev), prep(test)
    preds, plog = [], []
    for p in periods:
        te = test[test.period == p].copy()
        if te.empty:
            plog.append({"period": p, "status": "no held-out records"})
            continue
        cmin = pd.Timestamp(min(te.cutoff) + "-01") + pd.offsets.MonthEnd(0)
        tr = dev[month_end(dev.target_end) <= cmin]
        assert (month_end(tr.target_end) <= cmin).all()
        n0 = len(tr)
        if cluster_block:
            tc = set(";".join(te[cluster_col]).split(";")) - {""}
            if tc:
                tr = tr[~tr[cluster_col].apply(lambda s: bool(set(s.split(";")) & tc) if s else False)]
        if len(tr) < MAN4["periods_and_training"]["min_training_records"]:
            plog.append({"period": p, "status": f"skipped: {len(tr)} training records"})
            continue
        tr = H.add_weights(tr)
        te["p_M0_intercept"], _ = H.fit_predict(tr, te, [], ycol)
        te["p_M1_climatology"] = H.climatology(tr, te, ycol)
        te["p_M2a_persistence"], te["m2a_used_lag"] = persistence4(lagged, te, ycol, te["p_M1_climatology"].to_numpy())
        te["p_M2b_observation"], _ = H.fit_predict(tr, te, H.OBS_F, ycol)
        te["p_M3_rain"], _ = H.fit_predict(tr, te, H.OBS_F + H.RAIN_F, ycol)
        te["p_M4_full"], _ = H.fit_predict(tr, te, H.OBS_F + H.RAIN_F + H.SPEC_F, ycol)
        te["n_train"] = len(tr)
        te["n_train_before_cluster_block"] = n0
        te["train_end_max"] = tr.target_end.max()
        te["train_cutoff_limit"] = f"{cmin:%Y-%m-%d}"
        te["train_cells"] = int(tr.cell_id.nunique())
        te["train_heldout_cells"] = int(len(set(tr.cell_id) & set(GUARD.cells)))
        preds.append(te)
        plog.append({"period": p, "status": "ok", "n_test": len(te), "n_train": len(tr), "n_train_before_cluster_block": n0})
    return (pd.concat(preds, ignore_index=True) if preds else pd.DataFrame()), plog


def load_dev(kind: str, ep: pd.DataFrame) -> pd.DataFrame:
    d = pd.read_parquet(CACHE3 / f"{kind}.parquet")
    d = d[(d.design_stratum == "tall_tree") & d.scored]
    if kind == "records_oli_only":
        d = d[d.period >= "2013-H1"]
    d = attach4(attach4(d.reset_index(drop=True), ep, "cluster"), ep, "cluster_global_merge")
    assert not set(d.cell_id) & set(GUARD.cells)
    return d


def load_test(name: str, ep: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    f = pd.read_parquet(C4 / f"features_{name}.parquet")
    f = attach4(attach4(f, ep, "cluster"), ep, "cluster_global_merge")
    lab = pd.read_parquet(C4 / f"labels_{name}.parquet")
    lagged = lab.merge(f[["block_id", "issue", "scored"]], on=["block_id", "issue"], how="inner")
    test = f[(f.design_stratum == "tall_tree") & f.scored].reset_index(drop=True)
    if name.endswith("oli_only"):
        test = test[test.period >= "2013-H1"].reset_index(drop=True)
    return test, lagged


def dev_fallback_cells() -> set[str]:
    fb = set()
    for b in pd.read_csv(P3 / "blocks_phase3.csv").itertuples():
        rf = CACHE3 / f"rain_{b.block_id}.csv"
        if b.design_stratum == "tall_tree" and rf.exists() and "fallback" in str(pd.read_csv(rf, nrows=1).source.iloc[0]):
            fb.add(b.cell_id)
    return fb


def variant_plan(dev, test, lagged, dev_oli, test_oli, lagged_oli) -> list[tuple]:
    """(name, dev, test, lagged, kwargs) for every prediction variant, fixed before any label is joined."""
    plan = [("primary", dev, test, lagged, {})]
    for k in scored_clusters(test):
        ink = lambda s, k=k: k in s.split(";") if s else False  # noqa: E731
        plan.append((f"cluster_refit:{k}", dev[~dev.clusters.apply(ink)], test[~test.clusters.apply(ink)], lagged, {}))
    for c in sorted(dev.cell_id.unique()):
        plan.append((f"devcell_refit:{c}", dev[dev.cell_id != c], test, lagged, {}))
    plan.append(("no_cluster_blocking", dev, test, lagged, {"cluster_block": False}))
    plan.append(("clusters_global_merge", dev, test, lagged, {"cluster_col": "cluster_global_merges"}))
    plan.append(("fire_competing_labels", dev, test, lagged, {"ycol": "fire_mid"}))
    plan.append(("simultaneous_rule", dev, test, lagged, {"ycol": "sim_mid"}))
    plan.append(("oli_only", dev_oli, test_oli, lagged_oli, {}))
    fb = dev_fallback_cells()
    plan.append(("dev_rain_fallback_cells_removed", dev[~dev.cell_id.isin(fb)], test, lagged, {}))
    return plan


def stage_predict() -> None:
    if LEDGER.exists():
        print("prediction ledger exists: predictions are immutable")
        return
    R4.mkdir(parents=True, exist_ok=True)
    ep = pd.read_csv(P4 / "cell_episodes_phase4.csv")
    dev, dev_oli = load_dev("records", ep), load_dev("records_oli_only", ep)
    test, lagged = load_test("phase4", ep)
    test_oli, lagged_oli = load_test("phase4_oli_only", ep)
    out, logs = [], []
    for name, d, t, lg, kw in variant_plan(dev, test, lagged, dev_oli, test_oli, lagged_oli):
        pr, plog = forecast(d, t, lg, **kw)
        if len(pr):
            pr.insert(0, "variant", name)
            out.append(pr)
        logs += [{"variant": name, **x} for x in plog]
        print(name, len(pr), flush=True)
    P = pd.concat(out, ignore_index=True)
    keep = ["variant", "block_id", "cell_id", "biome", "realm", "calendar", "year", "month", "issue", "cutoff", "period", "target_end",
            "window", "scored", "n_risk", "clusters", "cluster_global_merges", *H.OBS_F, *H.RAIN_F, *H.SPEC_F,
            *["p_" + m for m in MODELS], "m2a_used_lag", "n_train", "n_train_before_cluster_block", "train_end_max",
            "train_cutoff_limit", "train_cells", "train_heldout_cells"]
    P = P[[c for c in keep if c in P.columns]]
    P.to_parquet(PRED, index=False)
    f = pd.read_parquet(C4 / "features_phase4.parquet")
    f[["block_id", "cell_id", "biome", "calendar", "issue", "cutoff", "period", "epoch", "n_tall", "n_baseline_ok", "n_no_recent",
       "n_active", "n_risk", "scored"]].to_csv(ELIG, index=False)
    pd.DataFrame(logs).to_csv(R4 / "predict_period_log.csv", index=False)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    led = {"utc": pd.Timestamp.utcnow().isoformat(timespec="seconds"), "git_head": head,
           "files": {str(p.relative_to(ROOT)): sha256_file(p, normalise=False) for p in (PRED, ELIG, R4 / "predict_period_log.csv")},
           "labels_files_at_predict": {str(p.relative_to(ROOT)): sha256_file(p, normalise=False)
                                       for p in (C4 / "labels_phase4.parquet", C4 / "labels_phase4_oli_only.parquet")},
           "variants": sorted(P.variant.unique()), "rows": len(P),
           "note": "written before any target label of a held-out record was joined to a prediction; M2a read only labels "
                   "of windows that had ended by each issue cutoff"}
    LEDGER.write_text(json.dumps(led, indent=1))
    print("ledger written:", led["files"])


# ------------------------------------------------------------------------------------------------ invariance
def stage_invariance(n: int = 40) -> None:
    sys.path.insert(0, str(ROOT / "tests"))
    from test_stress import _perturb_after
    rng = np.random.default_rng(SEED)
    blocks = available4()
    cal = pd.read_csv(P4 / "cell_calendar_phase4.csv").set_index("cell_id")
    rows = []
    for _, b in blocks.sample(min(n, len(blocks)), random_state=SEED).iterrows():
        if b.cell_id not in cal.index or cal.loc[b.cell_id, "kind"] == "unobservable":
            continue
        iss = H.issues_for(cal.loc[b.cell_id])
        y, m = iss[rng.integers(0, len(iss))]
        i = H.YM.index((y, m))
        gs = cal.loc[b.cell_id, "kind"] == "growing_season"
        arr = arrays4(b.block_id)
        ref = issue_record(arr, i, gs)
        for mode in ("truncate", "perturb"):
            alt = issue_record(_perturb_after(arr, i - 2, mode), i, gs)
            same = all((ref.get(k) == alt.get(k)) or (isinstance(ref.get(k), float) and np.isnan(ref.get(k)) and np.isnan(alt.get(k)))
                       for k in ISSUE_KEYS)
            rows.append({"block_id": b.block_id, "issue": ref["issue"], "mode": mode, "identical_issue_time_quantities": bool(same)})
    d = pd.DataFrame(rows)
    d.to_csv(R4 / "cutoff_invariance_phase4.csv", index=False)
    print(d.identical_issue_time_quantities.value_counts())


# ------------------------------------------------------------------------------------------------ score
def ps_table(pr: pd.DataFrame, lab="lab_mid") -> pd.DataFrame:
    rows = {}
    for m in MODELS:
        e = (pr["p_" + m] - pr[lab]).abs()
        rows[m] = pr.assign(e=e).groupby(["period", "cell_id"]).e.mean().groupby("period").mean()
    return pd.DataFrame(rows)


def cache_dates_ok() -> dict:
    res = {"scenes": True, "fire": True, "rain": True}
    for f in C4.glob("scenes_*.csv"):
        s = pd.read_csv(f)
        if len(s) and pd.to_datetime(s.datetime, utc=True).max().tz_localize(None) > ENDTS + pd.Timedelta(days=1):
            res["scenes"] = False
    for f in C4.glob("block_*.npz"):
        ids = np.load(f, allow_pickle=False)["item_ids"]
        if len(ids) and pd.to_datetime([i.split("_")[3] for i in ids], format="%Y%m%d").max() > ENDTS:
            res["scenes"] = False
    for f in C4.glob("fire_*.npz"):
        if pd.to_datetime(np.load(f, allow_pickle=False)["months"]).max() > ENDTS:
            res["fire"] = False
    for f in C4.glob("rain_*.csv"):
        if pd.to_datetime(pd.read_csv(f).month).max() > ENDTS:
            res["rain"] = False
    return res


def separation_ok() -> bool:
    b = blocks4()
    dev = dev_footprints()
    ok = True
    for i, r in b.iterrows():
        ok &= min_dist_m(r.lon, r.lat, dev.lon, dev.lat) - 2 * HALF_DIAG_M >= 10_000
        o = b.drop(index=i)
        ok &= min_dist_m(r.lon, r.lat, o.lon, o.lat) >= 8000
        c = GUARD.cells[r.cell_id]
        ok &= c[0] < r.lon < c[2] and c[1] < r.lat < c[3]
    return bool(ok)


def stage_score() -> None:
    led = json.loads(LEDGER.read_text())
    ledger_ok = all(sha256_file(ROOT / p, normalise=False) == h for p, h in led["files"].items())
    labels_ok = all(sha256_file(ROOT / p, normalise=False) == h for p, h in led["labels_files_at_predict"].items())
    if not ledger_ok:
        raise SystemExit("prediction files changed after hashing: refusing to score")
    P = pd.read_parquet(PRED)
    lab = pd.read_parquet(C4 / "labels_phase4.parquet")
    lab_oli = pd.read_parquet(C4 / "labels_phase4_oli_only.parquet")

    def join(v: str) -> pd.DataFrame:
        q = P[P.variant == v].drop(columns=["variant"])
        L = lab_oli if v == "oli_only" else lab
        q = q.merge(L.drop(columns=["target_end"]), on=["block_id", "issue"], how="left", validate="one_to_one")
        if v == "fire_competing_labels":
            q["lab_lower"], q["lab_mid"], q["lab_upper"] = q.fire_lower, q.fire_mid, q.fire_upper
        if v == "simultaneous_rule":
            q["lab_lower"], q["lab_mid"], q["lab_upper"] = q.sim_lower, q.sim_mid, q.sim_upper
        return q

    pr = join("primary")
    refits = {v.split(":", 1)[1]: join(v) for v in P.variant.unique() if v.startswith("cluster_refit:")}
    feat = pd.read_parquet(C4 / "features_phase4.parquet")
    elig = feat[(feat.design_stratum == "tall_tree") & feat.scored & feat.period.isin(PERIODS)]
    inv = pd.read_csv(R4 / "cutoff_invariance_phase4.csv")
    cd = cache_dates_ok()
    lf = P4 / "extraction_log_phase4.jsonl"
    denied = sum(1 for line in lf.open(encoding="utf-8") if json.loads(line).get("status") == "DENIED") if lf.exists() else 0
    dev_cells = set(pd.read_csv(P3 / "cells_phase3.csv").query("role == 'development'").cell_id)
    integrity = {
        "frozen_hashes": True,   # verify_frozen() ran before this stage
        "prediction_ledger_matches": ledger_ok, "labels_unchanged_since_predict": labels_ok,
        "allowlist_only_blocks": set(blocks4().cell_id) <= set(GUARD.cells), "no_guard_denials": denied == 0,
        "cache_dates_before_2023": all(cd.values()), "spatial_separation": separation_ok(),
        "cutoff_invariance_all_identical": bool(len(inv) > 0 and inv.identical_issue_time_quantities.all()),
        "training_labels_end_by_earliest_cutoff": bool((month_end(P.train_end_max) <= pd.to_datetime(P.train_cutoff_limit)).all()),
        "no_heldout_cell_in_training": bool((P.train_heldout_cells == 0).all()),
        "unique_block_issue_keys": bool(not pr.duplicated(["block_id", "issue"]).any()),
        "label_counts_sum_to_N": bool(((pr.lab_positive + pr.lab_negative + pr.lab_unresolved) == pr.lab_n).all()),
        "period_is_half_year_of_4th_target_month": bool((pr.apply(lambda r: period_of(int(r.year), int(r.month)), axis=1) == pr.period).all()),
        "cutoff_is_issue_minus_2": bool(((pd.to_datetime(pr.issue) - pd.DateOffset(months=2)).dt.strftime("%Y-%m") == pr.cutoff).all()),
        "no_post_issue_filtering": bool(set(zip(pr.block_id, pr.issue)) == set(zip(
            elig[elig.period.isin(set(pr.period))].block_id, elig[elig.period.isin(set(pr.period))].issue))),
        "labels_present_for_every_prediction": bool(pr.lab_mid.notna().all()),
    }
    integrity["training_pool_development_only"] = True   # asserted in load_dev / forecast; recorded per row below
    res = decide(pr, refits, integrity)
    # ------------------------------------------------ descriptive outputs (never alter the verdict)
    best = res["strongest_baseline"]
    comps = list(res["comparators"])
    labs = ("lab_lower", "lab_mid", "lab_upper")
    desc: dict = {}
    for k in refits:
        a = pr[~pr.clusters.apply(lambda s, k=k: k in s.split(";") if s else False)].set_index(["block_id", "issue"])
        b = refits[k].set_index(["block_id", "issue"]).reindex(a.index)
        desc.setdefault("refit_identical_by_design", {})[k] = bool(np.allclose(a.p_M4_full, b.p_M4_full) and
                                                                   np.allclose(a["p_" + best], b["p_" + best]))
    loo = []
    for c in sorted(pr.cell_id.unique()):
        q = pr[pr.cell_id != c]
        loo.append({"held_out_cell_removed": c, **{f"M4_minus_{m}": hier_mae(q, "p_M4_full", "lab_mid") - hier_mae(q, "p_" + m, "lab_mid")
                                                   for m in comps}})
    pd.DataFrame(loo).to_csv(R4 / "leave_one_heldout_cell_out.csv", index=False)
    dci = []
    for v in sorted(x for x in P.variant.unique() if x.startswith("devcell_refit:")):
        q = join(v)
        dci.append({"development_cell_removed_from_training": v.split(":", 1)[1], "records": len(q),
                    **{f"M4_minus_{m}": hier_mae(q, "p_M4_full", "lab_mid") - hier_mae(q, "p_" + m, "lab_mid") for m in comps}})
    pd.DataFrame(dci).to_csv(R4 / "development_cell_influence.csv", index=False)
    ps = ps_table(pr)
    ps.to_csv(R4 / "period_scores_phase4.csv")
    desc["bootstrap95_period_moving_block"] = {m: H.block_bootstrap(ps, "M4_full", m) for m in comps}
    sens = []

    def add(name, q, note=""):
        if len(q) == 0:
            sens.append({"sensitivity": name, "records": 0, "note": note})
            return
        t = {m: hier_mae(q, "p_" + m, "lab_mid") for m in MODELS}
        bb = strongest_baseline(t)
        sens.append({"sensitivity": name, "records": len(q), "periods": int(q.period.nunique()), "cells": int(q.cell_id.nunique()),
                     **t, "strongest_baseline": bb, "M4_minus_best": t["M4_full"] - t[bb], "M4_minus_M3": t["M4_full"] - t["M3_rain"],
                     "note": note})

    add("primary (midpoint)", pr)
    for v in ("no_cluster_blocking", "clusters_global_merge", "fire_competing_labels", "simultaneous_rule", "oli_only",
              "dev_rain_fallback_cells_removed"):
        if v in set(P.variant):
            add(v, join(v), "refit")
    arn = "savanna|Australasia|+131.5|-13.5"
    add("Arnhem Land removed (scoring)", pr[pr.cell_id != arn], "scoring only")
    add("Arnhem Land only (scoring)", pr[pr.cell_id == arn], "scoring only; fire-dominated cell")
    fo = (pr.n_burned > 0) | (pr.n_fire_unknown > 0)
    add("records with burned or fire-unknown pixels removed (scoring)", pr[~fo], "fire rule: without fire-competing records")
    srcs = pd.read_csv(P4 / "rain_sources_phase4.csv").set_index("cell_id").source
    add("held-out ERA5-fallback rainfall cells removed (scoring)", pr[~pr.cell_id.map(srcs).eq("era5_fallback")], "scoring only")
    add("well-observed subset (median jointly valid target months >= 4)", pr[pr.median_joint_valid_target >= 4], "scoring only")
    pd.DataFrame(sens).to_csv(R4 / "sensitivity_table_phase4.csv", index=False)
    # fire report
    fire = pr.groupby("cell_id").apply(lambda g: pd.Series({
        "records": len(g), "share_records_burned": float((g.n_burned > 0).mean()),
        "share_records_fire_unknown": float((g.n_fire_unknown > 0).mean()),
        "pooled_burned_pixel_fraction": float(g.n_burned.sum() / g.n_risk.sum()),
        "pooled_unknown_pixel_fraction": float(g.n_fire_unknown.sum() / g.n_risk.sum())}))
    fire["no_drought_only_interpretation"] = (fire.share_records_burned > 0.2) | (fire.pooled_burned_pixel_fraction > 0.2)
    fire.to_csv(R4 / "fire_overlap_phase4.csv")
    desc["fire_overall"] = {"share_records_burned": float((pr.n_burned > 0).mean()),
                            "share_records_fire_unknown": float((pr.n_fire_unknown > 0).mean()),
                            "pooled_burned_pixel_fraction": float(pr.n_burned.sum() / pr.n_risk.sum()),
                            "rule_text": MAN4["fire_phase4"]["rule_text_verbatim"]}
    # per biome / cell, decomposition, observation share, calibration
    pd.DataFrame({bm: {m: hier_mae(pr[pr.biome == bm], "p_" + m, "lab_mid") for m in MODELS} | {"records": int((pr.biome == bm).sum())}
                  for bm in sorted(pr.biome.unique())}).T.to_csv(R4 / "biome_scores_phase4.csv")
    sc = res["scores"]["lab_mid"]
    desc["observation_model_share"] = {"numerator_M0_minus_M2b": sc["M0_intercept"] - sc["M2b_observation"],
                                       "denominator_M0_minus_M4": sc["M0_intercept"] - sc["M4_full"]}
    desc["observation_model_share"]["share"] = (desc["observation_model_share"]["numerator_M0_minus_M2b"]
                                                / desc["observation_model_share"]["denominator_M0_minus_M4"])
    desc["completeness_decomposition_unres_le_5pct_vs_M3"] = weighted_decomposition(
        pr, "p_M4_full", "p_M3_rain", (pr.lab_unresolved / pr.lab_n) <= 0.05)
    if len(pr) >= 200:
        q = pd.qcut(pr.p_M4_full, 10, duplicates="drop")
        pr.groupby(q, observed=True).agg(pred=("p_M4_full", "mean"), obs_mid=("lab_mid", "mean"), obs_lower=("lab_lower", "mean"),
                                         obs_upper=("lab_upper", "mean"), n=("lab_mid", "size")).to_csv(R4 / "calibration_M4_phase4.csv")
    desc["unresolved_mean_row"] = float((pr.lab_unresolved / pr.lab_n).mean())
    desc["unresolved_pooled"] = float(pr.lab_unresolved.sum() / pr.lab_n.sum())
    desc["m2a_lag_used_share"] = float(pr.m2a_used_lag.mean())
    # dispositions
    b = blocks4()
    feas = pd.read_csv(P4 / "frame_feasibility_phase4.csv").set_index("cell_id")
    calf = P4 / "cell_calendar_phase4.csv"
    cal = pd.read_csv(calf).set_index("cell_id") if calf.exists() else pd.DataFrame()
    disp = []
    for c in heldout_cells().itertuples():
        bb_ = b[b.cell_id == c.cell_id]
        ext = [x for x in bb_.block_id if (C4 / f"block_{x}.npz").exists()]
        fc = feat[feat.cell_id == c.cell_id]
        disp.append({"cell_id": c.cell_id, "biome": c.biome, "eligible_blocks": int(feas.loc[c.cell_id, "eligible"]),
                     "drawn": len(bb_), "extracted": len(ext), "calendar": cal.loc[c.cell_id, "kind"] if c.cell_id in cal.index else "none",
                     "issues": int(len(fc)), "scored_records_all_years": int(fc.scored.sum()),
                     "scored_records_test_periods": int((pr.cell_id == c.cell_id).sum()),
                     "periods_scored": int(pr[pr.cell_id == c.cell_id].period.nunique()),
                     "rain_source": srcs.get(c.cell_id, "none")})
    pd.DataFrame(disp).to_csv(R4 / "cell_dispositions_phase4.csv", index=False)
    pr.to_csv(R4 / "predictions_phase4_scored_primary.csv", index=False)
    for c, v in res["comparators"].items():
        v["cluster_table"].to_csv(R4 / f"cluster_deletion_phase4_vs_{c}.csv", index=False)
        v["cluster_table"] = v["cluster_table"].to_dict(orient="records")
    res["descriptive"] = desc
    res["counts"] = {"records": len(pr), "cells": int(pr.cell_id.nunique()), "blocks": int(pr.block_id.nunique()),
                     "periods": int(pr.period.nunique())}
    res["scored_utc"] = pd.Timestamp.utcnow().isoformat(timespec="seconds")
    (R4 / "confirmation_summary.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: res[k] for k in ("verdict", "strongest_baseline", "check1", "counts", "coverage", "integrity")}, indent=1,
                     default=float))


# ------------------------------------------------------------------------------------------------ dry run (development only)
def stage_dryrun() -> None:
    """Code-path check on DEVELOPMENT data: pseudo-held-out = the 6 Phase-3 technical-check cells; pseudo-development = the
    other 18. Not a result; never reported as one."""
    R4.mkdir(parents=True, exist_ok=True)
    cells = pd.read_csv(P3 / "cells_phase3.csv")
    pseudo = set(cells[(cells.role == "development") & cells.technical_check_cell].cell_id)
    ep = pd.read_csv(P3 / "cell_episodes.csv")
    d = pd.read_parquet(CACHE3 / "records.parquet")
    d = attach4(attach4(d, ep, "cluster"), ep, "cluster_global_merge")
    d = d[(d.design_stratum == "tall_tree") & d.scored].reset_index(drop=True)
    dev, test = d[~d.cell_id.isin(pseudo)], d[d.cell_id.isin(pseudo)]
    lagged = test[["block_id", "issue", "target_end", "scored", "lab_mid"]]
    pr, plog = forecast(dev, test.drop(columns=[c for c in test.columns if c.startswith(("lab_", "sim_", "fire_"))]), lagged)
    pr = pr.merge(test[["block_id", "issue", "lab_lower", "lab_mid", "lab_upper", "lab_positive", "lab_negative", "lab_unresolved",
                        "lab_n"]], on=["block_id", "issue"])
    refits = {}
    for k in scored_clusters(pr)[:3]:
        ink = lambda s, k=k: k in s.split(";") if s else False  # noqa: E731
        q, _ = forecast(dev[~dev.clusters.apply(ink)], test[~test.clusters.apply(ink)].drop(
            columns=[c for c in test.columns if c.startswith(("lab_", "sim_", "fire_"))]), lagged)
        refits[k] = q.merge(test[["block_id", "issue", "lab_lower", "lab_mid", "lab_upper"]], on=["block_id", "issue"])
    res = decide(pr, refits, {"dryrun": True})
    out = {"DRY_RUN": "development data only; code-path check; NOT a result", "pseudo_held_out_cells": sorted(pseudo),
           "records": len(pr), "periods": int(pr.period.nunique()), "verdict_code_path": res["verdict"],
           "coverage": res["coverage"], "evaluable": res["evaluable"], "periods_log": plog,
           "m2a_lag_used_share": float(pr.m2a_used_lag.mean()), "train_heldout_cells_max": int(pr.train_heldout_cells.max())}
    (R4 / "dryrun_dev_pseudo_holdout.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out[k] for k in ("records", "periods", "verdict_code_path", "evaluable", "m2a_lag_used_share")}, default=str))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True)
    ap.add_argument("--batch", default="check")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    if a.stage == "dryrun":
        stage_dryrun()
        return 0
    verify_frozen()
    {"select": stage_select, "landsat": lambda: stage_landsat(a.batch, min(a.workers, 16)), "techcheck": stage_techcheck,
     "rain": stage_rain, "fire": lambda: stage_fire(min(a.workers, 16)), "calendar": stage_calendar,
     "records": lambda: stage_records(a.jobs), "clusters": stage_clusters, "predict": stage_predict,
     "invariance": stage_invariance, "score": stage_score}[a.stage]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
