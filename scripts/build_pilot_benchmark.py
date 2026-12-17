"""Tier-A pilot benchmark, stage 1: block selection and Landsat C2 L2 per-scene extraction.

Design (research/benchmark_data_card.md):
* Candidate blocks: 64 x 64 Landsat pixels (1.92 km) on an EPSG:32643 grid, fully inside Kolar or
  Chikkaballapura (geoBoundaries ADM2).
* Stratification uses ONLY the GLCLUC 2000 map (earliest epoch, before every analysed episode) so the
  sample is not conditioned on later survival or conversion:
    tree blocks   : GLCLUC-2000 tree >= 5 m fraction >= 0.25          -> 4 random per district
    scrub blocks  : GLCLUC-2000 open short vegetation (11-75 %) >= 0.10 -> 2 random per district
  Random draw (seed 20261217) with >= 8 km between block centres (spatial blocks = inference clusters).
* Every pixel of a selected block is extracted; pixel strata are assigned per episode later.
* Scenes 1994-01 .. 2023-10 (baselines for the 2002 episode need pre-2000 TM; the regional episode
  E202311 and later data are RESERVED for final evaluation and are not extracted - DECISIONS D-013).
* Per scene: QA_PIXEL clear (no fill/dilated cloud/cirrus/cloud/shadow/snow/water), QA_RADSAT unsaturated
  red/NIR/SWIR1, SR within 0-1; NDVI/NDMI raw and harmonised (Jensen et al. 2026; landsat.harmonize).

Outputs: data/processed/benchmark/pilot_blocks.csv (committed), data/intermediate/benchmark/
block_<id>.npz (git-ignored cache), scenes table, manifest.
Usage: python scripts/build_pilot_benchmark.py [--workers 16]
"""
from __future__ import annotations

import argparse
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
from shapely import transform as shp_transform_coords
from shapely.geometry import box

import ecoresolve  # noqa: F401
from ecoresolve.geospatial import load_districts
from ecoresolve.landsat.extract import RES, Grid, read_scene_block
from ecoresolve.provenance import write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "benchmark"
CACHE = ROOT / "data" / "intermediate" / "benchmark"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
BLOCK_PX = 64
SEED = 20261217
MIN_SEP_M = 8000
DATES = "1994-01-01/2023-10-31"
PLATFORMS = ["landsat-5", "landsat-7", "landsat-8", "landsat-9"]
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)


def glcluc():
    z = np.load(ROOT / "data" / "intermediate" / "glcluc_pilot_epochs.npz")
    return z["codes"], rasterio.Affine(*z["transform"]), z["epochs"]


def pixel_lonlat(grid: Grid):
    px = grid.x0 + RES / 2 + RES * np.arange(grid.width)
    py = grid.y1 - RES / 2 - RES * np.arange(grid.height)
    PX, PY = np.meshgrid(px, py)
    return TO_LL.transform(PX, PY)


def sample_glcluc(grid: Grid, codes, tr) -> np.ndarray:
    lo, la = pixel_lonlat(grid)
    c = np.floor((lo - tr.c) / tr.a).astype(int)
    r = np.floor((la - tr.f) / tr.e).astype(int)
    return codes[:, r, c]  # (epochs, h, w)


def select_blocks(codes, tr) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    B = BLOCK_PX * RES
    cands = []
    for name, geom in load_districts(["Kolar", "Chikkaballapura"]).items():
        gu = shp_transform_coords(geom, lambda xy: np.column_stack(TO_UTM.transform(xy[:, 0], xy[:, 1])))
        x0, y0, x1, y1 = gu.bounds
        for x in np.arange(np.floor(x0 / B) * B, x1, B):
            for y in np.arange(np.floor(y0 / B) * B, y1, B):
                if not gu.contains(box(x, y, x + B, y + B)):
                    continue
                grid = Grid(float(x), float(y + B), BLOCK_PX, BLOCK_PX)
                a = sample_glcluc(grid, codes, tr)[0]
                cands.append({"district": name, "x0": float(x), "y1": float(y + B),
                              "tree_frac_2000": float(((a >= 27) & (a <= 48)).mean()),
                              "openshort_frac_2000": float(((a >= 2) & (a <= 18)).mean()),
                              "denseshort_frac_2000": float(((a >= 19) & (a <= 24)).mean()),
                              "cropland_frac_2000": float((a == 244).mean())})
    c = pd.DataFrame(cands)
    chosen = []

    def far(r):
        return all(np.hypot(r.x0 - q.x0, r.y1 - q.y1) >= MIN_SEP_M for q in chosen)

    for design, col, thr, k in (("tree", "tree_frac_2000", 0.25, 4), ("scrub", "openshort_frac_2000", 0.10, 2)):
        for d in ("Kolar", "Chikkaballapura"):
            pool = c[(c.district == d) & (c[col] >= thr)]
            order = rng.permutation(len(pool))
            got = 0
            for i in order:
                r = pool.iloc[i]
                if far(r):
                    chosen.append(r.copy())
                    chosen[-1]["design_stratum"] = design
                    chosen[-1]["eligible_pool_size"] = len(pool)
                    got += 1
                if got == k:
                    break
    sel = pd.DataFrame(chosen).reset_index(drop=True)
    sel.insert(0, "block_id", [f"B{i:02d}" for i in range(len(sel))])
    lo, la = TO_LL.transform(sel.x0 + B / 2, sel.y1 - B / 2)
    sel["lon"], sel["lat"] = np.round(lo, 5), np.round(la, 5)
    return sel, c


def extract_block(client, blk, workers: int) -> None:
    out = CACHE / f"block_{blk.block_id}.npz"
    if out.exists():
        return
    grid = Grid(blk.x0, blk.y1, BLOCK_PX, BLOCK_PX)
    lo, la = pixel_lonlat(grid)
    bb = [float(lo.min()), float(la.min()), float(lo.max()), float(la.max())]
    items = list(client.search(collections=["landsat-c2-l2"], bbox=bb, datetime=DATES,
                               query={"platform": {"in": PLATFORMS}, "eo:cloud_cover": {"lte": 80}}).items())
    t = time.time()
    recs, arrs = [], []

    def job(it):
        for attempt in range(3):
            try:
                return it, read_scene_block(it, grid, method="jensen_p3")
            except Exception as exc:  # transient HTTP errors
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
    ids = [a[0] for a in sorted(arrs, key=lambda a: sc.set_index("item_id").loc[a[0], "datetime"])]
    stack = np.stack([dict(arrs)[i] for i in ids]) if ids else np.zeros((0, 4, BLOCK_PX, BLOCK_PX), np.float16)
    codes, tr, epochs = glcluc()
    np.savez_compressed(out, data=stack, item_ids=np.array(ids), glcluc=sample_glcluc(grid, codes, tr),
                        glcluc_epochs=epochs, x0=blk.x0, y1=blk.y1)
    sc.to_csv(CACHE / f"scenes_{blk.block_id}.csv", index=False)
    print(f"{blk.block_id}: {len(items)} scenes, {len(ids)} with clear pixels, errors {int((sc.n_clear < 0).sum())}, "
          f"{time.time() - t:.0f}s", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--select-only", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    codes, tr, _ = glcluc()
    sel, cands = select_blocks(codes, tr)
    sel.to_csv(OUT / "pilot_blocks.csv", index=False)
    cands.describe().to_csv(OUT / "pilot_block_candidates_summary.csv")
    print(sel.to_string())
    if a.select_only:
        return 0
    client = pystac_client.Client.open(STAC)
    for _, blk in sel.iterrows():
        extract_block(client, blk, a.workers)
    scenes = pd.concat([pd.read_csv(CACHE / f"scenes_{b}.csv").assign(block_id=b) for b in sel.block_id])
    scenes.to_csv(OUT / "pilot_scene_inventory.csv", index=False)
    write_manifest(OUT / "pilot_benchmark_extraction_manifest.json", artefact="tierA_pilot_extraction",
                   sources=[{"name": "Landsat C2 L2 (Planetary Computer landsat-c2-l2)", "native_resolution": "30 m",
                             "licence": "USGS public domain", "access_date": str(date.today())},
                            {"name": "GLAD GLCLUC 2000-2020 v2", "doi": "10.3389/frsen.2022.856903", "licence": "CC BY 4.0"}],
                   parameters={"block_px": BLOCK_PX, "seed": SEED, "min_sep_m": MIN_SEP_M, "dates": DATES,
                               "scene_cloud_max": 80, "harmonisation": "jensen_p3", "crs": "EPSG:32643"},
                   outputs=[OUT / "pilot_blocks.csv", OUT / "pilot_scene_inventory.csv"],
                   notes="Per-block caches in data/intermediate/benchmark are git-ignored and regenerable.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
