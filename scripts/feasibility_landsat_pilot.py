"""Feasibility test 3 (pixel-level pilot): clear-sky observation density and NDVI/NDMI trajectories at
tree-dense sites from Landsat Collection 2 Level-2 (Landsat 5 TM, 7 ETM+, 8/9 OLI), 2000-2025.

Why Landsat C2 L2 and not HLS: Planetary Computer's hls2-l30/hls2-s30 start on 2020-01-01 (checked
2026-12-17); the full HLS archive requires a NASA Earthdata login (BLOCKERS B-6). Landsat C2 L2 is
anonymous and covers the 2000-2012 droughts needed for event counts (feasibility_report.md).

Site selection: ESA WorldCover 2021 (v200) read at ~50 m (decimated nearest); 1.5 km x 1.5 km blocks
ranked by tree-cover fraction; top ``--sites-per-district`` blocks per pilot district, >= 10 km apart.

For every Landsat scene intersecting a site (scene cloud cover <= 90 %): read QA_PIXEL in the site
window; if any clear pixel exists, read red/NIR/SWIR1 and record clear-pixel medians of NDVI, NDMI
and the number of clear pixels. Clear = not fill, dilated cloud, cloud, cloud shadow, snow, water
(QA_PIXEL bits 0,1,3,4,5,7). SR scale: DN * 2.75e-5 - 0.2 (USGS C2 L2).

NO cross-sensor harmonisation is applied here (raw per-sensor values, sensor recorded); TM/ETM+ vs
OLI differences must be harmonised with verified coefficients before any benchmark use.

Outputs: data/processed/feasibility/landsat_pilot_sites.csv, landsat_pilot_scene_stats.parquet,
reports/feasibility/landsat_pilot_summary.json, figures/feasibility_landsat_pilot.png, manifest.
Usage: python scripts/feasibility_landsat_pilot.py [--sites-per-district 1] [--workers 16]
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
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

from ecoresolve.geospatial import PILOT, cell_centre_mask, load_districts
from ecoresolve.provenance import write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
OUT = ROOT / "data" / "processed" / "feasibility"
REP = ROOT / "reports" / "feasibility"
BLOCK_DEG = 1.5 / 111.0  # ~1.5 km
QA_BAD = (1 << 0) | (1 << 1) | (1 << 3) | (1 << 4) | (1 << 5) | (1 << 7)


def select_sites(client, geoms: dict, per_district: int) -> pd.DataFrame:
    rows = []
    for name, g in geoms.items():
        items = list(client.search(collections=["esa-worldcover"], bbox=list(g.bounds),
                                   query={"esa_worldcover:product_version": {"eq": "2.0.0"}}).items())
        cands = []
        for it in items:
            with rasterio.open(pc.sign(it.assets["map"].href)) as src:
                b = (max(g.bounds[0], src.bounds.left), max(g.bounds[1], src.bounds.bottom),
                     min(g.bounds[2], src.bounds.right), min(g.bounds[3], src.bounds.top))
                if b[0] >= b[2] or b[1] >= b[3]:
                    continue
                w = from_bounds(*b, src.transform)
                f = 5
                h, wd = int(w.height // f), int(w.width // f)
                a = src.read(1, window=w, out_shape=(h, wd), resampling=Resampling.nearest)
                tr = src.window_transform(w) * rasterio.Affine.scale(w.width / wd, w.height / h)
                inside = cell_centre_mask(g, tr, a.shape)
                k = max(int(round(BLOCK_DEG / abs(tr.a))), 1)
                H, W = a.shape[0] // k, a.shape[1] // k
                tree = ((a == 10) & inside)[:H * k, :W * k].reshape(H, k, W, k).mean(axis=(1, 3))
                ins = inside[:H * k, :W * k].reshape(H, k, W, k).mean(axis=(1, 3))
                for r, c in zip(*np.where((ins > 0.99) & (tree > 0.5))):
                    x0, y0 = tr * (c * k, r * k)
                    x1, y1 = tr * ((c + 1) * k, (r + 1) * k)
                    cands.append((tree[r, c], min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
        cands.sort(reverse=True)
        chosen = []
        for tf, *bb in cands:
            cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
            if all(np.hypot((cx - s[1]) * 111 * np.cos(np.radians(cy)), (cy - s[2]) * 111) >= 10 for s in chosen):
                chosen.append((tf, cx, cy, bb))
            if len(chosen) >= per_district:
                break
        for i, (tf, cx, cy, bb) in enumerate(chosen):
            rows.append({"site": f"{name[:4].upper()}{i + 1}", "district": name, "lon": cx, "lat": cy,
                         "minx": bb[0], "miny": bb[1], "maxx": bb[2], "maxy": bb[3], "tree_fraction_wc2021": tf})
        print(f"{name}: {len(cands)} candidate blocks with tree fraction > 0.5; chose {len(chosen)}")
    return pd.DataFrame(rows)


def scene_stats(job):
    site, item = job
    out = {"site": site["site"], "id": item.id, "datetime": item.datetime, "platform": item.properties.get("platform"),
           "scene_cloud": item.properties.get("eo:cloud_cover"), "n_pixels": 0, "n_clear": 0,
           "ndvi_med": np.nan, "ndmi_med": np.nan, "error": ""}
    try:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2"):
            with rasterio.open(pc.sign(item.assets["qa_pixel"].href)) as src:
                b = transform_bounds("EPSG:4326", src.crs, site["minx"], site["miny"], site["maxx"], site["maxy"])
                w = from_bounds(*b, src.transform).round_offsets().round_lengths()
                qa = src.read(1, window=w, boundless=True, fill_value=1)
            clear = (qa & QA_BAD) == 0
            out["n_pixels"], out["n_clear"] = int(qa.size), int(clear.sum())
            if clear.sum() == 0:
                return out
            bands = {}
            for name in ("red", "nir08", "swir16"):
                with rasterio.open(pc.sign(item.assets[name].href)) as src:
                    bands[name] = src.read(1, window=w, boundless=True, fill_value=0).astype("float32") * 2.75e-5 - 0.2
            valid = clear & (bands["red"] > 0) & (bands["nir08"] > 0) & (bands["swir16"] > 0)
            if valid.sum() == 0:
                out["n_clear"] = 0
                return out
            r, n, s = bands["red"][valid], bands["nir08"][valid], bands["swir16"][valid]
            out["n_clear"] = int(valid.sum())
            out["ndvi_med"] = float(np.median((n - r) / (n + r)))
            out["ndmi_med"] = float(np.median((n - s) / (n + s)))
    except Exception as exc:  # recorded, not hidden
        out["error"] = repr(exc)[:200]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sites-per-district", type=int, default=1)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--start", default="2000-01-01")
    ap.add_argument("--end", default="2025-12-31")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    REP.mkdir(parents=True, exist_ok=True)
    client = pystac_client.Client.open(STAC)
    sites_path = OUT / "landsat_pilot_sites.csv"
    if sites_path.exists():
        sites = pd.read_csv(sites_path)
    else:
        sites = select_sites(client, load_districts(PILOT), args.sites_per_district)
        sites.to_csv(sites_path, index=False)
    print(sites.to_string())
    jobs = []
    for _, s in sites.iterrows():
        items = list(client.search(collections=["landsat-c2-l2"], intersects={"type": "Point", "coordinates": [s.lon, s.lat]},
                                   datetime=f"{args.start}/{args.end}",
                                   query={"platform": {"in": ["landsat-5", "landsat-7", "landsat-8", "landsat-9"]},
                                          "eo:cloud_cover": {"lte": 90}}).items())
        print(f"site {s.site}: {len(items)} scenes")
        jobs += [(s.to_dict(), it) for it in items]
    with ThreadPoolExecutor(args.workers) as ex:
        res = list(ex.map(scene_stats, jobs))
    df = pd.DataFrame(res)
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True).dt.tz_convert(None)
    df.to_parquet(OUT / "landsat_pilot_scene_stats.parquet")

    df["clear_frac"] = df.n_clear / df.n_pixels.replace(0, np.nan)
    usable = df[df.clear_frac >= 0.5].copy()  # >= half the site window clear
    usable["month"] = usable.datetime.dt.to_period("M")
    all_months = pd.period_range(args.start[:7], args.end[:7], freq="M")
    summ = {"n_scenes_total": int(len(df)), "n_errors": int((df.error != "").sum()),
            "usable_definition": "scene with >= 50 % of the 1.5 km site window clear (QA_PIXEL)", "sites": {}}
    for site, g in usable.groupby("site"):
        mon = g.groupby("month").size().reindex(all_months, fill_value=0)
        by_period = {}
        for lab, (a, b) in {"2000-2012": ("2000-01", "2012-12"), "2013-2025": ("2013-01", "2025-12")}.items():
            m = mon[(mon.index >= pd.Period(a, "M")) & (mon.index <= pd.Period(b, "M"))]
            by_period[lab] = {"share_months_with_usable_obs": round(float((m > 0).mean()), 3),
                              "usable_scenes": int(m.sum())}
        cal = (mon > 0).groupby(mon.index.month).mean().round(2)
        gaps = (mon == 0).astype(int)
        runs = gaps.groupby((gaps != gaps.shift()).cumsum()).sum()
        summ["sites"][site] = {"periods": by_period, "share_by_calendar_month": cal.to_dict(),
                               "longest_gap_months": int(runs.max()),
                               "platform_counts": g.platform.value_counts().to_dict()}
    (REP / "landsat_pilot_summary.json").write_text(json.dumps(summ, indent=2, default=str), encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sites_list = sorted(usable.site.unique())
    fig, axes = plt.subplots(len(sites_list), 1, figsize=(11, 2.0 * len(sites_list)), sharex=True, squeeze=False)
    for ax, site in zip(axes[:, 0], sites_list):
        g = usable[usable.site == site].sort_values("datetime")
        for plat, mk in [("landsat-5", "o"), ("landsat-7", "s"), ("landsat-8", "^"), ("landsat-9", "v")]:
            gg = g[g.platform == plat]
            ax.plot(gg.datetime, gg.ndvi_med, mk, ms=2.5, color="#1b7837", alpha=0.7)
            ax.plot(gg.datetime, gg.ndmi_med, mk, ms=2.5, color="#2166ac", alpha=0.7)
        ax.set_ylabel(site, fontsize=8)
    axes[0, 0].set_title("Landsat C2 L2 clear-sky site medians (green: NDVI, blue: NDMI; marker = sensor; NOT harmonised)", fontsize=9)
    fig.tight_layout()
    figp = ROOT / "figures" / "feasibility_landsat_pilot.png"
    fig.savefig(figp, dpi=200)
    write_manifest(REP / "landsat_pilot_manifest.json", artefact="feasibility_landsat_pilot",
                   sources=[{"name": "Landsat Collection 2 Level-2 (USGS) via Microsoft Planetary Computer",
                             "identifier": "landsat-c2-l2", "native_resolution": "30 m", "licence": "USGS public domain",
                             "access_date": str(date.today())},
                            {"name": "ESA WorldCover 2021 v200", "native_resolution": "10 m", "licence": "CC-BY-4.0",
                             "access_date": str(date.today())}],
                   parameters=vars(args) | {"qa_bad_bits": [0, 1, 3, 4, 5, 7], "scene_cloud_max": 90},
                   outputs=[sites_path, OUT / "landsat_pilot_scene_stats.parquet", REP / "landsat_pilot_summary.json", figp],
                   notes="No cross-sensor harmonisation. Site windows ~1.5 km; medians over clear pixels of all classes.")
    print(json.dumps(summ, indent=2, default=str)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
