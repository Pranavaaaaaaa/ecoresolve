"""Phase-3 international development extraction under configs/phase3_manifest.json (frozen; research/phase3_protocol.md).

Stages (resumable; every requested / usable / failed block is logged):
  select   draw tall-tree (and descriptive shrub/open) blocks from GLCLUC 2000 in the 24 DEVELOPMENT cells
  landsat  Landsat C2 L2 2002-06..2022-12 per block (--cells check|rest|all)
  rain     CHIRPS v3 native 0.05 deg pixel series per block (non-boreal) / ERA5 point series (boreal), 1981-01..2022-12
  fire     MODIS MCD64A1 monthly burned flags per block pixel, 2010-01..2022-12 (unmapped/missing -> unknown)
Never touches a HELD_OUT_TEST cell, a locked stratum or any date >= 2023-01-01 (asserted).

Outputs: data/processed/phase3/blocks_phase3.csv, frame_feasibility.csv, extraction_log.csv, *_manifest.json
         data/intermediate/phase3/block_<id>.npz, scenes_<id>.csv, rain_<id>.csv, fire_<id>.npz
Usage: python scripts/phase3_extract.py --stage select|landsat|rain|fire [--cells check|rest|all] [--workers 20]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pystac_client
import rasterio
from pyproj import Geod, Transformer
from rasterio.windows import from_bounds

import ecoresolve  # noqa: F401
from ecoresolve.landsat.extract import RES, Grid, read_scene_block
from ecoresolve.provenance import write_manifest

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
MAN = json.loads((ROOT / "configs" / "phase3_manifest.json").read_text(encoding="utf-8"))
P3 = ROOT / "data" / "processed" / "phase3"
CACHE = ROOT / "data" / "intermediate" / "phase3"
GD_INT = ROOT / "data" / "intermediate" / "global_design" / "phase2c"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
GLCLUC = "https://storage.googleapis.com/earthenginepartners-hansen/GLCLU2000-2020/v2/{y}/{tile}.tif"
CHIRPS = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/cogs/chirps-v3.0.{y}.{m:02d}.cog"
EPOCHS = [2000, 2005, 2010, 2015, 2020]
S = MAN["sampling"]
BLOCK_PX, BLOCK_M = S["block_px"], S["block_m"]
START, END = MAN["temporal"]["extraction_start"], MAN["temporal"]["extraction_end"]
GENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_CHUNK_SIZE="8388608", GDAL_HTTP_MAX_RETRY="5",
            GDAL_HTTP_RETRY_DELAY="5", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF,.cog", GDAL_HTTP_TIMEOUT="120")
UA = {"User-Agent": "ecoresolve-research/0.1"}
GEOD = Geod(ellps="WGS84")
assert pd.Timestamp(END) < pd.Timestamp(MAN["temporal"]["lock_from"])


def cells() -> pd.DataFrame:
    c = pd.read_csv(P3 / "cells_phase3.csv")
    return c[c.role == "development"].sort_values(["biome", "realm", "lon", "lat"]).reset_index(drop=True)


def tile_name(lon: float, lat: float) -> str:
    top = int(np.ceil(lat / 10) * 10)
    left = int(np.floor(lon / 10) * 10)
    return f"{abs(top):02d}{'N' if top >= 0 else 'S'}_{abs(left):03d}{'E' if left >= 0 else 'W'}"


def log(row: dict) -> None:
    """Append one JSON line per requested / usable / failed item (schema varies by stage)."""
    row = {"utc": pd.Timestamp.utcnow().isoformat(timespec="seconds"), **row}
    with open(P3 / "extraction_log.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, default=str) + "\n")


# ------------------------------------------------------------------------------------------------ select
def frame_for_cell(cell) -> pd.DataFrame:
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{cell.utm_epsg}", always_xy=True)
    to_ll = Transformer.from_crs(f"EPSG:{cell.utm_epsg}", "EPSG:4326", always_xy=True)
    lo0, la0, lo1, la1 = cell.lon - 0.5, cell.lat - 0.5, cell.lon + 0.5, cell.lat + 0.5
    with rasterio.Env(**GENV), rasterio.open("/vsicurl/" + GLCLUC.format(y=2000, tile=tile_name(cell.lon, cell.lat))) as s:
        w = from_bounds(lo0, la0, lo1, la1, s.transform).round_offsets().round_lengths()
        step = 8
        h, wd = int(w.height // step), int(w.width // step)
        a = s.read(1, window=w, out_shape=(h, wd), resampling=rasterio.enums.Resampling.nearest)
        tr = s.window_transform(w) * rasterio.Affine.scale(w.width / wd, w.height / h)
    xs, ys = to_utm.transform([lo0, lo1, lo0, lo1], [la0, la0, la1, la1])
    rows = []
    off = (np.arange(8) + 0.5) * BLOCK_M / 8
    for x in np.arange(np.floor(min(xs) / BLOCK_M) * BLOCK_M, max(xs), BLOCK_M):
        for y in np.arange(np.floor(min(ys) / BLOCK_M) * BLOCK_M, max(ys), BLOCK_M):
            cx, cy = to_ll.transform([x, x + BLOCK_M, x, x + BLOCK_M], [y, y, y + BLOCK_M, y + BLOCK_M])
            if not (min(cx) > lo0 and max(cx) < lo1 and min(cy) > la0 and max(cy) < la1):
                continue
            X, Y = np.meshgrid(x + off, y + BLOCK_M - off)
            lo, la = to_ll.transform(X, Y)
            ci = np.clip(np.floor((lo - tr.c) / tr.a).astype(int), 0, a.shape[1] - 1)
            ri = np.clip(np.floor((la - tr.f) / tr.e).astype(int), 0, a.shape[0] - 1)
            v = a[ri, ci]
            clo, cla = to_ll.transform(x + BLOCK_M / 2, y + BLOCK_M / 2)
            rows.append({"cell_id": cell.cell_id, "x0": float(x), "y1": float(y + BLOCK_M), "lon": round(clo, 5), "lat": round(cla, 5),
                         "tree": float(((v >= 27) & (v <= 48)).mean()), "openshort": float(((v >= 2) & (v <= 18)).mean()),
                         "water_or_ocean": float(((v >= 200) & (v <= 211) | (v == 254)).mean())})
    return pd.DataFrame(rows)


def stage_select() -> None:
    out = P3 / "blocks_phase3.csv"
    if out.exists():
        print("blocks already drawn (never redrawn):", out)
        return
    rng = np.random.default_rng(S["seed"])
    test = pd.read_csv(P3 / "cells_phase3.csv")
    test = test[test.role == "HELD_OUT_TEST"]
    cs = cells()
    frames = {}
    for _, c in cs.iterrows():
        t = time.time()
        frames[c.cell_id] = frame_for_cell(c)
        print(f"frame {c.cell_id}: {len(frames[c.cell_id])} blocks ({time.time() - t:.0f}s)", flush=True)
    chosen, feas = [], []

    def far_enough(lon, lat):
        if any(GEOD.inv(lon, lat, q["lon"], q["lat"])[2] < S["min_separation_m"] for q in chosen):
            return False
        for _, t_ in test.iterrows():   # >= 10 km from every held-out cell box (+ block half-diagonal)
            nx, ny = np.clip(lon, t_.lon - .5, t_.lon + .5), np.clip(lat, t_.lat - .5, t_.lat + .5)
            if GEOD.inv(lon, lat, nx, ny)[2] - 1400 < 1000 * MAN["extraction_permission"]["separation_km_from_test_cells"]:
                return False
        return True

    plan = [("tall_tree", lambda f: f.tree >= 0.25, S["primary_stratum"]["max_blocks_per_cell"], None),
            ("shrub_open_descriptive", lambda f: f.openshort >= 0.10, S["descriptive_stratum"]["max_blocks_per_cell"],
             set(cs[cs.tree_infeasible_planning].cell_id))]
    for stratum, rule, k, only in plan:
        for _, c in cs.iterrows():
            if only is not None and c.cell_id not in only:
                continue
            f = frames[c.cell_id]
            pool = f[rule(f)].reset_index(drop=True)
            if stratum == "shrub_open_descriptive":
                pool = pool[~pool.set_index(["x0", "y1"]).index.isin([(q["x0"], q["y1"]) for q in chosen if q["cell_id"] == c.cell_id])]
                pool = pool.reset_index(drop=True)
            got, tried = 0, 0
            for i in rng.permutation(len(pool)):
                if got == k:
                    break
                tried += 1
                r = pool.iloc[i]
                if far_enough(r.lon, r.lat):
                    chosen.append({**r.to_dict(), "design_stratum": stratum, "eligible_pool_size": len(pool),
                                   "incl_prob_approx": k / len(pool) if len(pool) else np.nan, "draw_rank": tried})
                    got += 1
            feas.append({"cell_id": c.cell_id, "biome": c.biome, "realm": c.realm, "stratum": stratum, "frame_blocks": len(f),
                         "eligible": len(pool), "allocated": k, "drawn": got, "shortfall": k - got,
                         "median_tree_share": float(f.tree.median()) if len(f) else np.nan})
            print(c.cell_id, stratum, "eligible", len(pool), "drawn", got, flush=True)
    sel = pd.DataFrame(chosen)
    cmeta = cs.set_index("cell_id")
    sel["biome"] = cmeta.loc[sel.cell_id, "biome"].values
    sel["realm"] = cmeta.loc[sel.cell_id, "realm"].values
    sel["utm_epsg"] = cmeta.loc[sel.cell_id, "utm_epsg"].values
    sel["technical_check_cell"] = cmeta.loc[sel.cell_id, "technical_check_cell"].values
    sel.insert(0, "block_id", [f"I{i:03d}" for i in range(len(sel))])
    assert (sel.design_stratum == "tall_tree").sum() <= S["max_primary_blocks"]
    sel.to_csv(out, index=False)
    pd.DataFrame(feas).to_csv(P3 / "frame_feasibility.csv", index=False)
    pd.concat(frames.values()).groupby("cell_id")[["tree", "openshort", "water_or_ocean"]].describe().to_csv(P3 / "frame_summary.csv")
    write_manifest(P3 / "sampling_manifest.json", artefact="phase3_block_sample",
                   sources=[{"name": "GLAD GLCLUC 2000 v2", "url": GLCLUC.format(y=2000, tile="<tile>"), "licence": "CC BY 4.0",
                             "native_resolution": "30 m (read at ~240 m lattice)", "access_date": str(date.today())}],
                   parameters={k: S[k] for k in S}, outputs=[out, P3 / "frame_feasibility.csv"],
                   notes="Drawn once under the frozen manifest; never redrawn. Shortfalls recorded, criteria unchanged.")
    print(sel.groupby(["biome", "design_stratum"]).size())


# ------------------------------------------------------------------------------------------------ landsat
def glcluc_block(grid: Grid, to_ll, lon, lat) -> np.ndarray:
    px = grid.x0 + RES / 2 + RES * np.arange(grid.width)
    py = grid.y1 - RES / 2 - RES * np.arange(grid.height)
    lo, la = to_ll.transform(*np.meshgrid(px, py))
    out = []
    for y in EPOCHS:
        for attempt in range(4):
            try:
                with rasterio.Env(**GENV), rasterio.open("/vsicurl/" + GLCLUC.format(y=y, tile=tile_name(lon, lat))) as s:
                    w = from_bounds(lo.min() - 0.001, la.min() - 0.001, lo.max() + 0.001, la.max() + 0.001, s.transform).round_offsets().round_lengths()
                    a = s.read(1, window=w)
                    tr = s.window_transform(w)
                break
            except Exception:  # noqa: BLE001
                time.sleep(10 * (attempt + 1))
        else:
            raise RuntimeError("GLCLUC unreadable")
        c = np.clip(np.floor((lo - tr.c) / tr.a).astype(int), 0, a.shape[1] - 1)
        r = np.clip(np.floor((la - tr.f) / tr.e).astype(int), 0, a.shape[0] - 1)
        out.append(a[r, c])
    return np.stack(out)


def extract_block(client, blk, workers: int) -> dict:
    out = CACHE / f"block_{blk.block_id}.npz"
    if out.exists():
        return {"block_id": blk.block_id, "status": "cached"}
    lock = CACHE / f"block_{blk.block_id}.lock"
    try:   # allow several extraction processes to share the queue
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        return {"block_id": blk.block_id, "status": "cached"}
    try:
        return _extract_block(client, blk, workers, out)
    finally:
        lock.unlink(missing_ok=True)


def _extract_block(client, blk, workers: int, out: Path) -> dict:
    cl = pd.read_csv(P3 / "cells_phase3.csv").set_index("cell_id")
    assert cl.loc[blk.cell_id, "role"] == "development", "attempt to extract outside a development cell"
    crs = f"EPSG:{int(blk.utm_epsg)}"
    to_ll = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    grid = Grid(blk.x0, blk.y1, BLOCK_PX, BLOCK_PX)
    px = grid.x0 + RES / 2 + RES * np.arange(grid.width)
    py = grid.y1 - RES / 2 - RES * np.arange(grid.height)
    lo, la = to_ll.transform(*np.meshgrid(px, py))
    bb = [float(lo.min()), float(la.min()), float(lo.max()), float(la.max())]
    t0 = time.time()
    for attempt in range(6):
        try:
            items = list(client.search(collections=["landsat-c2-l2"], bbox=bb, datetime=f"{START}/{END}",
                                       query={"platform": {"in": MAN["landsat"]["platforms"]},
                                              "eo:cloud_cover": {"lte": MAN["landsat"]["scene_cloud_max"]}}).items())
            break
        except Exception as exc:  # noqa: BLE001
            print(f"{blk.block_id}: STAC search retry {attempt + 1} ({exc!r:.60})", flush=True)
            time.sleep(20 * (attempt + 1))
    else:
        return {"block_id": blk.block_id, "status": "failed_stac"}
    items = [i for i in items if i.datetime.date() <= pd.Timestamp(END).date()]
    recs, arrs = [], []

    def job(it):
        err = None
        for attempt in range(3):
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
    sc = pd.DataFrame(recs).sort_values("datetime").reset_index(drop=True) if recs else pd.DataFrame(columns=["item_id", "datetime"])
    order = sc.set_index("item_id").datetime if len(sc) else pd.Series(dtype=str)
    ids = [a[0] for a in sorted(arrs, key=lambda a: order.loc[a[0]])]
    stack = np.stack([dict(arrs)[i] for i in ids]) if ids else np.zeros((0, 4, BLOCK_PX, BLOCK_PX), np.float16)
    np.savez_compressed(out, data=stack, item_ids=np.array(ids), glcluc=glcluc_block(grid, to_ll, blk.lon, blk.lat),
                        glcluc_epochs=np.array(EPOCHS), x0=blk.x0, y1=blk.y1, epsg=int(blk.utm_epsg))
    sc.to_csv(CACHE / f"scenes_{blk.block_id}.csv", index=False)
    n_err = int((sc.n_clear < 0).sum()) if len(sc) else 0
    res = {"block_id": blk.block_id, "status": "ok", "scenes": len(items), "scenes_with_clear": len(ids), "read_errors": n_err,
           "seconds": round(time.time() - t0)}
    print(res, flush=True)
    return res


def stage_landsat(which: str, workers: int) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    sel = pd.read_csv(P3 / "blocks_phase3.csv")
    if which == "check":
        sel = sel[sel.technical_check_cell]
    elif which == "rest":
        sel = sel[~sel.technical_check_cell]
    elif which == "check_spread":   # last block of each check cell first, then the remaining check blocks, then the rest
        chk = sel[sel.technical_check_cell].copy()
        chk["shr"] = chk.design_stratum != "tall_tree"
        chk["k"] = chk.sort_values("block_id").groupby(["cell_id", "shr"]).cumcount(ascending=False)
        chk = chk.sort_values(["shr", "k", "block_id"]).drop(columns=["k", "shr"])
        sel = pd.concat([chk, sel[~sel.technical_check_cell]])
    elif which == "rest_reverse":
        sel = sel[~sel.technical_check_cell].iloc[::-1]
    import planetary_computer as pc  # noqa: F401
    client = pystac_client.Client.open(STAC)
    for _, blk in sel.iterrows():
        try:
            r = extract_block(client, blk, workers)
        except Exception as exc:  # noqa: BLE001
            r = {"block_id": blk.block_id, "status": "failed", "error": repr(exc)[:200]}
            print(r, flush=True)
        if r["status"] != "cached":
            log({"stage": "landsat", **r})


# ------------------------------------------------------------------------------------------------ rain
MONTHS = pd.date_range("1981-01-01", "2022-12-01", freq="MS")


def chirps_stack(lon, lat, workers=8):
    f = GD_INT / f"chirps_native_{lon:+.1f}_{lat:+.1f}.npy"
    if f.exists():
        st = np.load(f)
        return st[: len(MONTHS)]
    g = CACHE / f"chirps_native_{lon:+.1f}_{lat:+.1f}.npy"
    if g.exists():
        return np.load(g)

    parts = CACHE / "chirps_parts" / f"{lon:+.1f}_{lat:+.1f}"   # per-month cache so a failure is resumable
    parts.mkdir(parents=True, exist_ok=True)

    def read(d):
        pf = parts / f"{d:%Y%m}.npy"
        if pf.exists():
            return np.load(pf)
        for attempt in range(12):
            try:
                with rasterio.Env(**GENV), rasterio.open("/vsicurl/" + CHIRPS.format(y=d.year, m=d.month)) as s:
                    w = from_bounds(lon - 1, lat - 1, lon + 1, lat + 1, s.transform).round_offsets().round_lengths()
                    a = s.read(1, window=w, boundless=True, fill_value=-9999).astype("float32")
                np.save(pf, a)
                return a
            except Exception:  # noqa: BLE001
                time.sleep(min(90, 10 * (attempt + 1)))
        raise RuntimeError(f"CHIRPS unreadable {d:%Y-%m}")

    with ThreadPoolExecutor(workers) as ex:
        st = np.stack(list(ex.map(read, MONTHS)))
    np.save(g, st)
    return st


def era5_series(lon, lat):
    f = CACHE / f"era5_{lon:+.3f}_{lat:+.3f}.json"
    if f.exists():
        d = json.loads(f.read_text())
    else:
        url = ("https://archive-api.open-meteo.com/v1/archive?latitude={:.3f}&longitude={:.3f}&start_date=1981-01-01"
               "&end_date=2022-12-31&daily=precipitation_sum&models=era5&timezone=UTC").format(lat, lon)
        for attempt in range(12):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                    d = json.loads(r.read())
                break
            except Exception:  # noqa: BLE001
                time.sleep(65)
        else:
            raise RuntimeError("ERA5 unreachable")
        f.write_text(json.dumps(d))
    s = pd.Series(d["daily"]["precipitation_sum"], index=pd.to_datetime(d["daily"]["time"]), dtype=float)
    return s.resample("MS").sum(min_count=25).reindex(MONTHS), (d.get("latitude"), d.get("longitude"))


def chirps_cached(lon, lat) -> bool:
    return (GD_INT / f"chirps_native_{lon:+.1f}_{lat:+.1f}.npy").exists() or (CACHE / f"chirps_native_{lon:+.1f}_{lat:+.1f}.npy").exists()


def stage_rain(fallback: str | None = None) -> None:
    """fallback='era5': pre-declared rule (protocol section 8 item 6) for non-boreal cells whose CHIRPS stack is
    unavailable because the CHIRPS server is unreachable."""
    sel = pd.read_csv(P3 / "blocks_phase3.csv")
    cl = pd.read_csv(P3 / "cells_phase3.csv").set_index("cell_id")
    for cid, g in sel.groupby("cell_id"):
        c = cl.loc[cid]
        if all((CACHE / f"rain_{b}.csv").exists() for b in g.block_id):
            continue
        use_era5 = c.biome == "boreal" or (fallback == "era5" and not chirps_cached(c.lon, c.lat))
        if use_era5:
            src = "ERA5 Open-Meteo era5" if c.biome == "boreal" else "ERA5 Open-Meteo era5 (pre-declared CHIRPS-outage fallback)"
            for _, b in g.iterrows():
                s, grid_pt = era5_series(b.lon, b.lat)
                pd.DataFrame({"month": MONTHS.strftime("%Y-%m-%d"), "precip_mm": s.values, "source": src,
                              "grid_lat": grid_pt[0], "grid_lon": grid_pt[1]}).to_csv(CACHE / f"rain_{b.block_id}.csv", index=False)
        else:
            st = chirps_stack(c.lon, c.lat)
            # the 2 x 2 deg window on the 0.05 deg CHIRPS grid starts exactly at (lon - 1, lat + 1); verified against the
            # 34 series written with the server-derived transform (0 mismatches), so no server call is needed here
            from rasterio.transform import Affine
            tr = Affine(0.05, 0.0, c.lon - 1, 0.0, -0.05, c.lat + 1)
            for _, b in g.iterrows():
                ci, ri = int((b.lon - tr.c) / tr.a), int((b.lat - tr.f) / tr.e)
                v = st[:, ri, ci].astype(float)
                v[v < 0] = np.nan
                pd.DataFrame({"month": MONTHS.strftime("%Y-%m-%d"), "precip_mm": v, "source": "CHIRPS v3 native 0.05 deg",
                              "pixel_row": ri, "pixel_col": ci}).to_csv(CACHE / f"rain_{b.block_id}.csv", index=False)
        log({"stage": "rain", "cell_id": cid, "status": "ok", "blocks": len(g)})
        print("rain", cid, len(g), flush=True)


# ------------------------------------------------------------------------------------------------ fire
FIRE_MONTHS = pd.date_range("2010-01-01", "2022-12-01", freq="MS")


def _item_month(it) -> pd.Timestamp:
    """MCD64A1 items carry start_datetime/end_datetime and datetime=None."""
    d = it.datetime or pd.Timestamp(it.properties["start_datetime"])
    return pd.Timestamp(pd.Timestamp(d).date()).to_period("M").to_timestamp()


def stage_fire(workers: int) -> None:
    import planetary_computer as pc
    sel = pd.read_csv(P3 / "blocks_phase3.csv")
    client = pystac_client.Client.open(STAC, modifier=pc.sign_inplace)
    sinu = Transformer.from_crs("EPSG:4326", "+proj=sinu +R=6371007.181 +nadgrids=@null +wktext", always_xy=True)
    for cid, g in sel.groupby("cell_id"):
        todo = [b for _, b in g.iterrows() if not (CACHE / f"fire_{b.block_id}.npz").exists()]
        if not todo:
            continue
        pts = {}
        for b in todo:
            to_ll = Transformer.from_crs(f"EPSG:{int(b.utm_epsg)}", "EPSG:4326", always_xy=True)
            px = b.x0 + RES / 2 + RES * np.arange(0, BLOCK_PX, MAN["sampling"]["analysis_thinning"])
            py = b.y1 - RES / 2 - RES * np.arange(0, BLOCK_PX, MAN["sampling"]["analysis_thinning"])
            lo, la = to_ll.transform(*np.meshgrid(px, py))
            pts[b.block_id] = sinu.transform(lo.ravel(), la.ravel())
        lon, lat = float(g.lon.mean()), float(g.lat.mean())
        items = None
        for attempt in range(5):
            try:
                items = list(client.search(collections=["modis-64A1-061"], bbox=[lon - .6, lat - .6, lon + .6, lat + .6],
                                           datetime=f"{FIRE_MONTHS[0]:%Y-%m-%d}/{END}").items())
                break
            except Exception:  # noqa: BLE001
                time.sleep(20)
        if items is None:   # never cache an all-unknown series because the catalogue was unreachable
            log({"stage": "fire", "cell_id": cid, "status": "failed", "error": "STAC search failed"})
            print("fire", cid, "search failed", flush=True)
            continue
        by_month = {}
        for it in items:
            by_month.setdefault(_item_month(it), []).append(it)
        out = {bid: np.full((len(FIRE_MONTHS), len(p[0])), np.nan, np.float32) for bid, p in pts.items()}

        allx = np.concatenate([np.asarray(x) for x, _ in pts.values()])
        ally = np.concatenate([np.asarray(y) for _, y in pts.values()])
        bnds = (allx.min() - 1000, ally.min() - 1000, allx.max() + 1000, ally.max() + 1000)   # window only, not the tile

        def read(it):
            for attempt in range(3):
                try:
                    with rasterio.Env(**GENV), rasterio.open(it.assets["Burn_Date"].href) as s:
                        w = from_bounds(*bnds, s.transform).round_offsets().round_lengths()
                        a = s.read(1, window=w, boundless=True, fill_value=-1)
                        return it, a, s.window_transform(w), a.shape
                except Exception:  # noqa: BLE001
                    time.sleep(5)
            return it, None, None, None

        with ThreadPoolExecutor(workers) as ex:
            res = list(ex.map(read, [it for its in by_month.values() for it in its]))
        for it, a, tr, shp in res:
            if a is None:
                continue
            m = _item_month(it)
            if m not in FIRE_MONTHS:
                continue
            k = FIRE_MONTHS.get_loc(m)
            for bid, (x, y) in pts.items():
                col = np.floor((np.asarray(x) - tr.c) / tr.a).astype(int)
                row = np.floor((np.asarray(y) - tr.f) / tr.e).astype(int)
                inside = (col >= 0) & (col < shp[1]) & (row >= 0) & (row < shp[0])
                v = np.full(len(col), np.nan)
                vv = a[row[inside], col[inside]].astype(float)
                v[inside] = np.where(vv > 0, 1.0, np.where(vv == 0, 0.0, np.nan))   # -1 unmapped, -2 water -> unknown
                cur = out[bid][k]
                out[bid][k] = np.where(np.isnan(v), cur, np.where(np.isnan(cur), v, np.maximum(cur, v)))
        for bid, arr in out.items():
            np.savez_compressed(CACHE / f"fire_{bid}.npz", fire=arr, months=FIRE_MONTHS.strftime("%Y-%m").to_numpy().astype("U7"))
        known = float(np.mean([np.isfinite(v).mean() for v in out.values()]))
        log({"stage": "fire", "cell_id": cid, "status": "ok", "blocks": len(out), "items": len(items), "known_share": round(known, 3)})
        print("fire", cid, len(items), "items; known share", round(known, 3), flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True)
    ap.add_argument("--rain-fallback", default=None, choices=[None, "era5"])
    ap.add_argument("--cells", default="all")
    ap.add_argument("--workers", type=int, default=20)
    a = ap.parse_args()
    P3.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    {"select": stage_select, "landsat": lambda: stage_landsat(a.cells, a.workers), "rain": lambda: stage_rain(a.rain_fallback),
     "fire": lambda: stage_fire(a.workers)}[a.stage]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
