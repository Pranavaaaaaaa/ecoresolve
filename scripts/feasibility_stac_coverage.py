"""Feasibility test 2: optical/SAR observation availability over the pilot districts.

Queries the Microsoft Planetary Computer STAC API (anonymous, free) for every scene intersecting
the pilot-district bounding box, 2013-01 .. 2025-12, and tabulates per collection x month:
  * number of scenes, number with scene-level cloud cover <= 20 %, median cloud cover.
Scene-level cloud cover is only a coarse proxy for pixel-level clear observations; the pixel-level
pilot is scripts/feasibility_clear_obs_pilot.py.

Also computes ESA WorldCover 2021 class fractions per pilot district (tree cover = class 10) from a
decimated read (overview level), as a first check that sufficient tree-covered land exists.

Outputs under data/processed/feasibility/ and reports/feasibility/.
Usage: python scripts/feasibility_stac_coverage.py
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import planetary_computer as pc
import pystac_client
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

from ecoresolve.geospatial import PILOT, cell_centre_mask, load_districts, union_bounds
from ecoresolve.provenance import write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
OUT = ROOT / "data" / "processed" / "feasibility"
REP = ROOT / "reports" / "feasibility"
COLLECTIONS = {  # collection -> (cloud property or None, extra query)
    "landsat-c2-l2": ("eo:cloud_cover", {"platform": {"in": ["landsat-8", "landsat-9"]}}),
    "hls2-l30": ("eo:cloud_cover", {}),
    "hls2-s30": ("eo:cloud_cover", {}),
    "sentinel-2-l2a": ("eo:cloud_cover", {}),
    "sentinel-1-rtc": (None, {}),
    "sentinel-1-grd": (None, {}),
    "modis-09A1-061": (None, {}),
}
WORLDCOVER_CLASSES = {10: "tree", 20: "shrub", 30: "grass", 40: "crop", 50: "built", 60: "bare",
                      70: "snow", 80: "water", 90: "wetland", 95: "mangrove", 100: "moss"}


def scene_table(client, coll: str, bbox, cloud_prop, query) -> pd.DataFrame:
    rows = []
    for year in range(2013, 2026):
        search = client.search(collections=[coll], bbox=bbox, datetime=f"{year}-01-01/{year}-12-31",
                               query=query or None, limit=500)
        for it in search.items_as_dicts():
            p = it["properties"]
            rows.append({"collection": coll, "id": it["id"], "datetime": p.get("datetime") or p.get("start_datetime"),
                         "cloud": p.get(cloud_prop) if cloud_prop else np.nan,
                         "platform": p.get("platform"), "tile": p.get("s2:mgrs_tile") or p.get("landsat:wrs_path", "")})
    df = pd.DataFrame(rows)
    if not df.empty:
        df["datetime"] = pd.to_datetime(df["datetime"], utc=True, format="ISO8601")
    print(f"{coll}: {len(df)} scenes")
    return df


def worldcover_fractions(client, geoms: dict) -> pd.DataFrame:
    bbox = union_bounds(geoms.values())
    items = list(client.search(collections=["esa-worldcover"], bbox=bbox,
                               query={"esa_worldcover:product_version": {"eq": "2.0.0"}}).items())
    rows = []
    for name, g in geoms.items():
        counts = {}
        for it in items:
            ib = it.bbox
            if ib[2] < g.bounds[0] or ib[0] > g.bounds[2] or ib[3] < g.bounds[1] or ib[1] > g.bounds[3]:
                continue
            href = pc.sign(it.assets["map"].href)
            with rasterio.open(href) as src:
                b = transform_bounds("EPSG:4326", src.crs, *g.bounds)
                b = (max(b[0], src.bounds.left), max(b[1], src.bounds.bottom),
                     min(b[2], src.bounds.right), min(b[3], src.bounds.top))
                if b[0] >= b[2] or b[1] >= b[3]:
                    continue
                w = from_bounds(*b, src.transform)
                f = 8  # decimate 10 m -> ~80 m via nearest (class proportions approximately preserved)
                h, wd = max(int(w.height // f), 1), max(int(w.width // f), 1)
                a = src.read(1, window=w, out_shape=(h, wd), resampling=Resampling.nearest)
                tr = src.window_transform(w) * rasterio.Affine.scale(w.width / wd, w.height / h)
                m = cell_centre_mask(g, tr, a.shape)
                vals, cnt = np.unique(a[m], return_counts=True)
                for v, c in zip(vals, cnt):
                    counts[int(v)] = counts.get(int(v), 0) + int(c)
        tot = sum(c for v, c in counts.items() if v != 0)
        row = {"district": name, "n_samples_80m": tot}
        row.update({f"frac_{WORLDCOVER_CLASSES.get(v, v)}": c / tot for v, c in counts.items() if v != 0})
        row["tree_area_km2_approx"] = row.get("frac_tree", 0) * g.area * (111.32 ** 2) * np.cos(np.radians(g.centroid.y))
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    REP.mkdir(parents=True, exist_ok=True)
    geoms = load_districts(PILOT)
    bbox = list(union_bounds(geoms.values()))
    client = pystac_client.Client.open(STAC, modifier=pc.sign_inplace)
    inv = OUT / "stac_scene_inventory_pilot.parquet"
    if inv.exists():  # reuse the cached inventory (delete the file to re-query)
        scenes = pd.read_parquet(inv)
    else:
        tables = []
        for coll, (cloud, q) in COLLECTIONS.items():
            try:
                tables.append(scene_table(client, coll, bbox, cloud, q))
            except Exception as exc:  # record, do not hide
                print(f"{coll}: FAILED {exc!r}")
        scenes = pd.concat([t for t in tables if not t.empty], ignore_index=True)
        scenes.to_parquet(inv)
    scenes["month"] = scenes["datetime"].dt.tz_convert(None).dt.to_period("M")
    g = scenes.groupby(["collection", "month"])
    monthly = pd.DataFrame({"n_scenes": g.size(),
                            "n_cloud_le20": g["cloud"].apply(lambda s: int((s <= 20).sum()) if s.notna().any() else np.nan),
                            "median_cloud": g["cloud"].median()}).reset_index()
    monthly.to_csv(OUT / "stac_monthly_counts_pilot.csv", index=False)
    # calendar-month climatology of availability (share of months 2016-2025 with >=1 low-cloud scene)
    m2 = monthly[monthly.month >= pd.Period("2016-01", "M")].copy()
    m2["cal_month"] = m2.month.dt.month
    avail = (m2.assign(has_clear=m2.n_cloud_le20 > 0).groupby(["collection", "cal_month"])["has_clear"].mean()
             .unstack())
    avail.to_csv(OUT / "stac_lowcloud_month_availability_2016_2025.csv")
    first_last = scenes.groupby("collection")["datetime"].agg(["min", "max", "count"])
    wc = worldcover_fractions(client, geoms)
    wc.to_csv(OUT / "worldcover2021_pilot_district_fractions.csv", index=False)
    summary = {"bbox": bbox, "collections": {c: {"first": str(r["min"]), "last": str(r["max"]), "scenes": int(r["count"])}
                                             for c, r in first_last.iterrows()},
               "share_of_months_with_scene_cloud_le20_2016_2025": avail.round(2).to_dict(orient="index"),
               "worldcover_tree_fraction": dict(zip(wc.district, wc.get("frac_tree", pd.Series(dtype=float)).round(4)))}
    (REP / "stac_coverage_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    write_manifest(REP / "stac_coverage_manifest.json", artefact="feasibility_stac_coverage",
                   sources=[{"name": "Microsoft Planetary Computer STAC", "url": STAC, "access_date": str(date.today()),
                             "collections": list(COLLECTIONS) + ["esa-worldcover v2.0.0 (2021)"],
                             "licence": "per collection (Copernicus open licence, USGS/NASA public domain, ESA WorldCover CC-BY-4.0)"}],
                   parameters={"bbox": bbox, "years": [2013, 2025], "cloud_threshold": 20, "worldcover_decimation": 8},
                   outputs=list(OUT.glob("stac_*")) + [OUT / "worldcover2021_pilot_district_fractions.csv"],
                   notes="Scene-level cloud cover is a tile-level proxy, not pixel-level clear-sky availability.")
    print(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
