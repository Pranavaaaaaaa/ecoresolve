"""Vegetation-strata audit (Phase 2B, strategist section 8) on every cached benchmark block (pilot B*, expansion X*).

Per 30 m pixel (thinned 2x):
* GLAD GLCLUC 2000 and 2020 (from the block cache) -> project strata (tree_tall, tree_short, shortveg_open,
  shortveg_dense, cropland, built, other);
* ESA WorldCover 2021 v200 (10 m, mode to 30 m) - DESCRIPTIVE contemporary label;
* ESA CCI / C3S land cover 2000 and 2020 (300 m, nearest to 30 m) - alternative historical product;
* dry-season NDVI: median Jensen-harmonised NDVI over Feb-Apr scenes 2000-2012 (pre-dates every analysed recovery
  window except 2002-04 and 2004-05 / 2006-07 / 2009-10 / 2011-12 baselines; used only descriptively here).
Outputs data/processed/strata_v2/: crosstabs, agreement summary, proposed observable strata counts per region.
Usage: python scripts/vegetation_strata_audit.py
"""
from __future__ import annotations

import sys
import warnings
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import planetary_computer as pc
import pystac_client
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT

import ecoresolve  # noqa: F401
from ecoresolve.provenance import write_manifest

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "intermediate" / "benchmark"
OUT = ROOT / "data" / "processed" / "strata_v2"
THIN = 2
N = 64
EPOCHS = [2000, 2005, 2010, 2015, 2020]
DS_THR = 0.5  # pre-specified dry-season-green threshold (sensitivity 0.45 / 0.55)
WC = {10: "tree", 20: "shrubland", 30: "grassland", 40: "cropland", 50: "built", 60: "bare", 80: "water", 90: "wetland",
      0: "nodata"}
TO_LL = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)


def glcluc_stratum(c):
    s = np.full(c.shape, "other", object)
    s[(c >= 2) & (c <= 18)] = "shortveg_open"
    s[(c >= 19) & (c <= 24)] = "shortveg_dense"
    s[(c >= 25) & (c <= 26)] = "tree_short"
    s[(c >= 27) & (c <= 48)] = "tree_tall"
    s[c == 244] = "cropland"
    s[c == 250] = "built"
    return s


def cci_group(c):
    s = np.full(c.shape, "other", object)
    s[(c >= 10) & (c <= 30)] = "cropland_or_mosaic_crop"
    s[c == 40] = "mosaic_natural>50%"
    s[((c >= 50) & (c <= 100)) | np.isin(c, [160, 170])] = "tree"
    s[(c >= 120) & (c <= 122)] = "shrubland"
    s[c == 130] = "grassland"
    s[(c >= 150) & (c <= 153)] = "sparse"
    s[c == 190] = "urban"
    return s


def read_to_grid(href, x0, y1, resampling):
    with rasterio.open(href) as src, WarpedVRT(src, crs="EPSG:32643", transform=from_origin(x0, y1, 30, 30), width=N, height=N,
                                               resampling=resampling, nodata=0) as v:
        return v.read(1)


def block_bbox(x0, y1):
    lo, la = TO_LL.transform([x0, x0 + N * 30], [y1 - N * 30, y1])
    return [min(lo), min(la), max(lo), max(la)]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cl = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
    pilot = pd.read_csv(ROOT / "data/processed/benchmark/pilot_blocks.csv").assign(region="dev_eastern_dry")
    expn = pd.read_csv(ROOT / "data/processed/benchmark_v2/expansion_blocks.csv")
    blocks = pd.concat([pilot[["block_id", "region", "district"]], expn[["block_id", "region", "district"]]])
    rows = []
    for _, b in blocks.iterrows():
        f = CACHE / f"block_{b.block_id}.npz"
        sc = CACHE / f"scenes_{b.block_id}.csv"
        if not f.exists():
            continue
        z = np.load(f)
        x0, y1 = float(z["x0"]), float(z["y1"])
        bb = block_bbox(x0, y1)
        wc = np.zeros((N, N), np.uint8)
        for it in cl.search(collections=["esa-worldcover"], bbox=bb, query={"esa_worldcover:product_version": {"eq": "2.0.0"}}).items():
            a = read_to_grid(it.assets["map"].href, x0, y1, Resampling.mode)
            wc = np.where(wc == 0, a, wc)
        cci = {}
        for y in (2000, 2020):
            it = next(iter(cl.search(collections=["esa-cci-lc"], bbox=bb, datetime=f"{y}-01-01/{y}-12-31").items()))
            cci[y] = read_to_grid(it.assets["lccs_class"].href, x0, y1, Resampling.nearest)
        s = pd.read_csv(sc).set_index("item_id")
        dt = pd.to_datetime(s.loc[z["item_ids"], "datetime"], utc=True).dt.tz_localize(None)
        sel = (dt.dt.month.isin([2, 3, 4]) & (dt.dt.year <= 2012)).to_numpy()
        ndvi = z["data"][sel, 0].astype("float32")
        ds = np.nanmedian(ndvi, axis=0) if sel.any() else np.full((N, N), np.nan)
        g = z["glcluc"]
        sl = (slice(None, None, THIN), slice(None, None, THIN))
        rows.append(pd.DataFrame({
            "block_id": b.block_id, "region": b.region, "district": b.district,
            "glcluc2000": glcluc_stratum(g[0][sl].ravel()), "glcluc2020": glcluc_stratum(g[EPOCHS.index(2020)][sl].ravel()),
            "worldcover2021": [WC.get(int(v), "other") for v in wc[sl].ravel()],
            "cci2000": cci_group(cci[2000][sl].ravel()), "cci2020": cci_group(cci[2020][sl].ravel()),
            "dry_season_ndvi": ds[sl].ravel()}))
        print(b.block_id, "done", flush=True)
    px = pd.concat(rows, ignore_index=True)
    px.to_parquet(ROOT / "data/intermediate/strata_v2_pixels.parquet")
    pd.crosstab(px.glcluc2020, px.worldcover2021, normalize="index").round(3).to_csv(OUT / "crosstab_glcluc2020_worldcover2021_rowpct.csv")
    pd.crosstab(px.glcluc2020, px.worldcover2021).to_csv(OUT / "crosstab_glcluc2020_worldcover2021_counts.csv")
    pd.crosstab(px.glcluc2000, px.cci2000, normalize="index").round(3).to_csv(OUT / "crosstab_glcluc2000_cci2000_rowpct.csv")
    pd.crosstab(px.glcluc2000, px.cci2000).to_csv(OUT / "crosstab_glcluc2000_cci2000_counts.csv")
    woody = px.glcluc2000.isin(["tree_tall", "tree_short", "shortveg_open", "shortveg_dense"])
    px["proposed_stratum"] = np.select(
        [woody & px.glcluc2000.isin(["tree_tall", "tree_short", "shortveg_open"]) & (px.dry_season_ndvi >= DS_THR),
         px.glcluc2000 == "tree_tall", px.glcluc2000 == "tree_short", px.glcluc2000 == "shortveg_open",
         px.glcluc2000 == "shortveg_dense"],
        ["dry_season_green_woody", "tall_tree", "other_tree", "probable_short_woody", "uncertain_mixed"], "not_eligible")
    for thr in (0.45, 0.55):
        px[f"dsg_at_{thr}"] = woody & px.glcluc2000.isin(["tree_tall", "tree_short", "shortveg_open"]) & (px.dry_season_ndvi >= thr)
    summ = px.groupby(["region", "proposed_stratum"]).size().unstack(fill_value=0)
    summ.to_csv(OUT / "proposed_strata_counts_by_region.csv")
    ds = px.groupby("glcluc2000").dry_season_ndvi.describe(percentiles=[.1, .5, .9]).round(3)
    ds.to_csv(OUT / "dry_season_ndvi_by_glcluc2000.csv")
    agree = pd.DataFrame({
        "tree_tall -> WorldCover tree": [(px.worldcover2021[px.glcluc2020 == "tree_tall"] == "tree").mean()],
        "WorldCover tree -> GLCLUC tree_tall": [(px.glcluc2020[px.worldcover2021 == "tree"] == "tree_tall").mean()],
        "shortveg_open -> WorldCover shrubland": [(px.worldcover2021[px.glcluc2020 == "shortveg_open"] == "shrubland").mean()],
        "WorldCover shrubland -> GLCLUC shortveg_open": [(px.glcluc2020[px.worldcover2021 == "shrubland"] == "shortveg_open").mean()],
        "tree_tall(2000) -> CCI tree(2000)": [(px.cci2000[px.glcluc2000 == "tree_tall"] == "tree").mean()],
        "shortveg_dense(2000) -> CCI cropland/mosaic(2000)": [(px.cci2000[px.glcluc2000 == "shortveg_dense"].isin(
            ["cropland_or_mosaic_crop", "mosaic_natural>50%"])).mean()],
        "dsg share @0.45/0.50/0.55 of woody": [f"{px['dsg_at_0.45'][woody].mean():.3f}/"
                                               f"{(px.proposed_stratum == 'dry_season_green_woody')[woody].mean():.3f}/"
                                               f"{px['dsg_at_0.55'][woody].mean():.3f}"],
        "pixels": [len(px)]}).T
    agree.to_csv(OUT / "agreement_summary.csv", header=["value"])
    print(agree.to_string())
    print(summ.to_string())
    print(ds.to_string())
    write_manifest(OUT / "strata_v2_manifest.json", artefact="vegetation_strata_audit_v2",
                   sources=[{"name": "GLAD GLCLUC 2000-2020 v2", "licence": "CC BY 4.0"},
                            {"name": "ESA WorldCover 2021 v200", "licence": "CC BY 4.0", "note": "descriptive only"},
                            {"name": "ESA CCI / C3S land cover 300 m (esa-cci-lc)", "licence": "ESA CCI / C3S terms",
                             "native_resolution": "300 m (nearest-resampled to 30 m: NOT fine-scale information)"}],
                   parameters={"thin": THIN, "dry_season_months": [2, 3, 4], "dry_season_years": "<=2012", "ds_threshold": DS_THR},
                   outputs=sorted(OUT.glob("*.csv")), notes=f"access {date.today()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
