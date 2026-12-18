"""Phase-2B expansion benchmark: pre-specified stratified block sample in the development regions + extraction.

Sampling design (fixed before extraction; DECISIONS D-019; research/geographical_expansion_plan.md)
* Frame: 64 x 64 Landsat-pixel blocks (1.92 km) on the EPSG:32643 grid, fully inside a development district
  (geoBoundaries ADM2). Screening variables from GLAD GLCLUC **2000** only (no later information), sampled on a
  systematic 240 m lattice (8 x 8 points per block):
    tree   : tree >= 5 m fraction >= 0.25
    scrub  : open short vegetation fraction >= 0.10            (exploratory stratum; definition uncertain)
    mixed  : dense short vegetation >= 0.50 and tree < 0.05     ('uncertain mixed vegetation')
  Strata are not exclusive in the frame; a block is drawn for the first stratum that selects it.
* Allocation (blocks): central_dry tree 4 / scrub 2 / mixed 2; ne_dry tree 3 / scrub 4 / mixed 2;
  eastern_dry (pilot region) mixed 2 (the pilot drew only tree and scrub blocks).
* Within region x stratum: simple random order (seed 20261218) with a >= 8 km minimum distance to every block
  already chosen (pilot blocks included). Approximate inclusion probability = n_drawn / N_eligible (the spacing
  rule makes it approximate; recorded, not used for weighting in this exploratory phase).
* Extraction: Landsat C2 L2, 1994-01-01 .. 2023-05-31 (all outcomes from 2023-06 are LOCKED in every region),
  scene cloud <= 80 %, same QA/harmonisation as the pilot. GLCLUC 2000-2020 per block at 30 m.

Usage: python scripts/build_expansion_benchmark.py [--select-only] [--workers 16]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pystac_client
import rasterio
from pyproj import Transformer
from rasterio.windows import from_bounds
from shapely import transform as shp_transform_coords
from shapely.geometry import box, shape

import ecoresolve  # noqa: F401
from ecoresolve.landsat.extract import RES, Grid, read_scene_block
from ecoresolve.provenance import write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "configs" / "expansion_regions.json").read_text(encoding="utf-8"))
OUT = ROOT / "data" / "processed" / "benchmark_v2"
CACHE = ROOT / "data" / "intermediate" / "benchmark"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
GLCLUC_URL = "https://storage.googleapis.com/earthenginepartners-hansen/GLCLU2000-2020/v2/{y}/20N_070E.tif"
EPOCHS = [2000, 2005, 2010, 2015, 2020]
BLOCK_PX = 64
SEED = 20261218
MIN_SEP_M = 8000
DATES = "1994-01-01/2023-05-31"
PLATFORMS = ["landsat-5", "landsat-7", "landsat-8", "landsat-9"]
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)
ALLOC = {"dev_central_dry": {"tree": 4, "scrub": 2, "mixed": 2},
         "dev_ne_dry": {"tree": 3, "scrub": 4, "mixed": 2},
         "dev_eastern_dry": {"mixed": 2}}
RULES = {"tree": lambda f: f["tree"] >= 0.25, "scrub": lambda f: f["openshort"] >= 0.10,
         "mixed": lambda f: (f["denseshort"] >= 0.50) & (f["tree"] < 0.05)}
GENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_CHUNK_SIZE="8388608", GDAL_HTTP_MAX_RETRY="4")


def districts():
    g = json.loads((ROOT / "data" / "raw" / "boundaries" / "geoBoundaries-IND-ADM2_simplified.geojson").read_text(encoding="utf-8"))
    out = {}
    for f in g["features"]:
        s = shape(f["geometry"])
        if 73.9 < s.centroid.x < 78.8 and 11.4 < s.centroid.y < 18.6:
            out.setdefault(f["properties"]["shapeName"], s)
    return out


def screening_map(bounds, step=8):
    with rasterio.Env(**GENV), rasterio.open("/vsicurl/" + GLCLUC_URL.format(y=2000)) as s:
        w = from_bounds(*bounds, s.transform).round_offsets().round_lengths()
        h, wd = int(w.height // step), int(w.width // step)
        a = s.read(1, window=w, out_shape=(h, wd), resampling=rasterio.enums.Resampling.nearest)
        tr = s.window_transform(w) * rasterio.Affine.scale(w.width / wd, w.height / h)
    return a, tr


def block_fractions(x0, y1, a, tr):
    off = (np.arange(8) + 0.5) * BLOCK_PX * RES / 8
    X, Y = np.meshgrid(x0 + off, y1 - off)
    lo, la = TO_LL.transform(X, Y)
    c = np.clip(np.floor((lo - tr.c) / tr.a).astype(int), 0, a.shape[1] - 1)
    r = np.clip(np.floor((la - tr.f) / tr.e).astype(int), 0, a.shape[0] - 1)
    v = a[r, c]
    return {"tree": float(((v >= 27) & (v <= 48)).mean()), "openshort": float(((v >= 2) & (v <= 18)).mean()),
            "denseshort": float(((v >= 19) & (v <= 24)).mean()), "cropland": float((v == 244).mean())}


def select(dist) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(SEED)
    B = BLOCK_PX * RES
    pilot = pd.read_csv(ROOT / "data" / "processed" / "benchmark" / "pilot_blocks.csv")
    chosen = [r for _, r in pilot.iterrows()]
    frames, rows = [], []
    for reg, alloc in ALLOC.items():
        names = CFG["regions"][reg]["districts"]
        from shapely.ops import unary_union
        a, tr = screening_map(unary_union([dist[n] for n in names]).bounds)
        cands = []
        for n in names:
            gu = shp_transform_coords(dist[n], lambda xy: np.column_stack(TO_UTM.transform(xy[:, 0], xy[:, 1])))
            x0, y0, x1, y1 = gu.bounds
            for x in np.arange(np.floor(x0 / B) * B, x1, B):
                for y in np.arange(np.floor(y0 / B) * B, y1, B):
                    if gu.contains(box(x, y, x + B, y + B)):
                        cands.append({"region": reg, "district": n, "x0": float(x), "y1": float(y + B),
                                      **block_fractions(float(x), float(y + B), a, tr)})
        c = pd.DataFrame(cands)
        frames.append(c)
        for stratum, k in alloc.items():
            pool = c[RULES[stratum](c)]
            got = 0
            for i in rng.permutation(len(pool)):
                r = pool.iloc[i]
                if all(np.hypot(r.x0 - q.x0, r.y1 - q.y1) >= MIN_SEP_M for q in chosen):
                    rr = r.copy()
                    rr["design_stratum"] = stratum
                    rr["eligible_pool_size"] = len(pool)
                    rr["incl_prob_approx"] = k / len(pool) if len(pool) else np.nan
                    chosen.append(rr)
                    rows.append(rr)
                    got += 1
                if got == k:
                    break
            print(reg, stratum, "eligible", len(pool), "drawn", got, flush=True)
    sel = pd.DataFrame(rows).reset_index(drop=True)
    sel.insert(0, "block_id", [f"X{i:02d}" for i in range(len(sel))])
    lo, la = TO_LL.transform(sel.x0 + B / 2, sel.y1 - B / 2)
    sel["lon"], sel["lat"] = np.round(lo, 5), np.round(la, 5)
    return sel, pd.concat(frames, ignore_index=True)


def glcluc_block(grid: Grid) -> np.ndarray:
    px = grid.x0 + RES / 2 + RES * np.arange(grid.width)
    py = grid.y1 - RES / 2 - RES * np.arange(grid.height)
    PX, PY = np.meshgrid(px, py)
    lo, la = TO_LL.transform(PX, PY)
    out = []
    for y in EPOCHS:
        with rasterio.Env(**GENV), rasterio.open("/vsicurl/" + GLCLUC_URL.format(y=y)) as s:
            w = from_bounds(lo.min() - 0.001, la.min() - 0.001, lo.max() + 0.001, la.max() + 0.001, s.transform).round_offsets().round_lengths()
            a = s.read(1, window=w)
            tr = s.window_transform(w)
        c = np.clip(np.floor((lo - tr.c) / tr.a).astype(int), 0, a.shape[1] - 1)
        r = np.clip(np.floor((la - tr.f) / tr.e).astype(int), 0, a.shape[0] - 1)
        out.append(a[r, c])
    return np.stack(out)


def extract_block(client, blk, workers: int) -> None:
    out = CACHE / f"block_{blk.block_id}.npz"
    if out.exists():
        return
    grid = Grid(blk.x0, blk.y1, BLOCK_PX, BLOCK_PX)
    px = grid.x0 + RES / 2 + RES * np.arange(grid.width)
    py = grid.y1 - RES / 2 - RES * np.arange(grid.height)
    lo, la = TO_LL.transform(*np.meshgrid(px, py))
    bb = [float(lo.min()), float(la.min()), float(lo.max()), float(la.max())]
    for attempt in range(5):  # STAC pages occasionally break mid-transfer
        try:
            items = list(client.search(collections=["landsat-c2-l2"], bbox=bb, datetime=DATES,
                                       query={"platform": {"in": PLATFORMS}, "eo:cloud_cover": {"lte": 80}}).items())
            break
        except Exception as exc:  # noqa: BLE001
            print(f"{blk.block_id}: STAC search failed ({exc!r:.80}); retry {attempt + 1}", flush=True)
            time.sleep(20 * (attempt + 1))
    else:
        raise RuntimeError(f"STAC search failed for {blk.block_id}")
    t = time.time()
    recs, arrs = [], []

    def job(it):
        err = None
        for attempt in range(3):
            try:
                return it, read_scene_block(it, grid, method="jensen_p3")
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
    sc = pd.DataFrame(recs).sort_values("datetime").reset_index(drop=True)
    order = sc.set_index("item_id").datetime
    ids = [a[0] for a in sorted(arrs, key=lambda a: order.loc[a[0]])]
    stack = np.stack([dict(arrs)[i] for i in ids]) if ids else np.zeros((0, 4, BLOCK_PX, BLOCK_PX), np.float16)
    np.savez_compressed(out, data=stack, item_ids=np.array(ids), glcluc=glcluc_block(grid),
                        glcluc_epochs=np.array(EPOCHS), x0=blk.x0, y1=blk.y1)
    sc.to_csv(CACHE / f"scenes_{blk.block_id}.csv", index=False)
    print(f"{blk.block_id}: {len(items)} scenes, {len(ids)} with clear pixels, errors {int((sc.n_clear < 0).sum())}, "
          f"{time.time() - t:.0f}s", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--select-only", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    sel_path = OUT / "expansion_blocks.csv"
    if sel_path.exists():
        sel = pd.read_csv(sel_path)  # the draw is made once; never redrawn
    else:
        sel, frame = select(districts())
        sel.to_csv(sel_path, index=False)
        frame.groupby("region")[["tree", "openshort", "denseshort", "cropland"]].describe().T.to_csv(OUT / "expansion_frame_summary.csv")
        summ = []
        for reg, alloc in ALLOC.items():
            c = frame[frame.region == reg]
            for s_, k in alloc.items():
                summ.append({"region": reg, "stratum": s_, "frame_blocks": len(c), "eligible": int(RULES[s_](c).sum()), "allocated": k,
                             "drawn": int(((sel.region == reg) & (sel.design_stratum == s_)).sum())})
        pd.DataFrame(summ).to_csv(OUT / "expansion_sampling_summary.csv", index=False)
    print(sel.to_string())
    if a.select_only:
        return 0
    client = pystac_client.Client.open(STAC)
    for _, blk in sel.iterrows():
        extract_block(client, blk, a.workers)
    scenes = pd.concat([pd.read_csv(CACHE / f"scenes_{b}.csv").assign(block_id=b) for b in sel.block_id])
    scenes.to_csv(OUT / "expansion_scene_inventory.csv", index=False)
    write_manifest(OUT / "expansion_extraction_manifest.json", artefact="tierA_expansion_extraction",
                   sources=[{"name": "Landsat C2 L2 (Planetary Computer landsat-c2-l2)", "native_resolution": "30 m",
                             "licence": "USGS public domain", "access_date": str(date.today())},
                            {"name": "GLAD GLCLUC 2000-2020 v2", "url": GLCLUC_URL, "licence": "CC BY 4.0"}],
                   parameters={"alloc": ALLOC, "seed": SEED, "min_sep_m": MIN_SEP_M, "dates": DATES, "block_px": BLOCK_PX,
                               "screening": "GLCLUC 2000, 240 m systematic lattice"},
                   outputs=[sel_path, OUT / "expansion_scene_inventory.csv"],
                   notes="Locked: no data from 2023-06 onward; no blocks in held-out or external regions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
