"""Global benchmark DESIGN screen (scope amendment 2026-12-18): a reproducible, biome-stratified draw of candidate
1-degree cells and a light screening of their feasibility. NO pixel-level outcomes are extracted anywhere.

Frame and strata
* Frame: 1 x 1 degree land cells between 60 S and 70 N whose centre falls in a RESOLVE Ecoregions 2017 polygon
  (Dinerstein et al. 2017, CC BY 4.0) of one of six target biomes:
    1 tropical moist broadleaf ("tropical_rainforest"), 2 tropical dry broadleaf ("tropical_dry_forest"),
    7 tropical/subtropical grassland-savanna-shrubland ("savanna"), 12 Mediterranean ("mediterranean"),
    4+5 temperate broadleaf/mixed + conifer ("temperate_forest"), 6 boreal forest/taiga ("boreal").
* Stratified random draw: biome x biogeographic realm, 2 cells per stratum with >= 10 frame cells
  (seed 20261218). Karnataka cells are excluded from the draw (they are the development region).
Screening per drawn cell
* Woody cover: ESA CCI / C3S land cover 2000 and 2020 (300 m; Planetary Computer esa-cci-lc), tree classes
  50-100, 160, 170 and shrub 120-122; systematic sample.
* Rainfall drought episodes: CHIRPS v3 monthly (0.05 deg, 60 S-60 N only), read from the 1/8 overview (~0.4 deg),
  SPI-6 (1981-2010, retrospective) on the overview pixels inside the cell; regional episodes with the project rule
  (>= 50 % of pixels SPI-6 < -1, merge gap 2, >= 2 months), 2000-01..2023-05. Cells north of 60 N: not screened
  (needs ERA5-Land; reported as a data gap).
* Landsat C2 L2 observation density at the cell centre (STAC metadata only): cloud-weighted expected clear
  observations per year by era, and the longest run of calendar months with < 1 expected clear observation.
Outputs: data/processed/global_design/*.csv; figure; manifest.
Usage: python scripts/global_design_screen.py [--per-stratum 2] [--workers 8]
"""
from __future__ import annotations

import argparse
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
import shapefile
from shapely import STRtree, points
from shapely.geometry import shape

import ecoresolve  # noqa: F401
from ecoresolve.drought.regional import drought_fraction, episodes_from_fraction
from ecoresolve.drought.spi import spi
from ecoresolve.provenance import write_manifest

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "global_design"
INT = ROOT / "data" / "intermediate" / "global_design"
SHP = ROOT / "data" / "raw" / "ecoregions" / "Ecoregions2017.shp"
BIOMES = {1: "tropical_rainforest", 2: "tropical_dry_forest", 7: "savanna", 12: "mediterranean",
          4: "temperate_forest", 5: "temperate_forest", 6: "boreal"}
SEED = 20261218
CHIRPS = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/cogs/chirps-v3.0.{y}.{m:02d}.cog"
GENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".cog,.tif", GDAL_HTTP_MAX_RETRY="4",
            GDAL_HTTP_RETRY_DELAY="5", GDAL_HTTP_TIMEOUT="90", GDAL_HTTP_CONNECTTIMEOUT="20")
KARNATAKA = (73.9, 11.4, 78.8, 18.6)
RAIN_HALF_WIDTH = 1.0


def frame() -> pd.DataFrame:
    r = shapefile.Reader(str(SHP), encoding="latin-1")
    geoms, attrs = [], []
    for sr in r.iterShapeRecords():
        b = int(sr.record["BIOME_NUM"] or 0)
        if b in BIOMES:
            geoms.append(shape(sr.shape.__geo_interface__))
            attrs.append((BIOMES[b], sr.record["REALM"], sr.record["ECO_NAME"]))
    tree = STRtree(geoms)
    lon, lat = np.meshgrid(np.arange(-179.5, 180, 1.0), np.arange(-59.5, 70, 1.0))
    pts = points(lon.ravel(), lat.ravel())
    pi, gi = tree.query(pts, predicate="within")
    df = pd.DataFrame({"lon": lon.ravel()[pi], "lat": lat.ravel()[pi], "biome": [attrs[g][0] for g in gi],
                       "realm": [attrs[g][1] for g in gi], "ecoregion": [attrs[g][2] for g in gi]}).drop_duplicates(["lon", "lat"])
    k = (df.lon.between(KARNATAKA[0], KARNATAKA[2])) & (df.lat.between(KARNATAKA[1], KARNATAKA[3]))
    return df[~k].reset_index(drop=True)


def draw(df: pd.DataFrame, per: int) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    rows = []
    for (b, rl), g in df.groupby(["biome", "realm"]):
        if len(g) < 10:
            continue
        pick = g.iloc[rng.permutation(len(g))[:per]].copy()
        pick["stratum_frame_cells"] = len(g)
        pick["incl_prob"] = per / len(g)
        rows.append(pick)
    return pd.concat(rows, ignore_index=True)


# ---------------------------------------------------------------------------- CHIRPS episodes
def chirps_overview_stack(workers: int):
    cache = INT / "chirps_v3_overview8.npz"
    months = pd.date_range("1981-01-01", "2023-05-01", freq="MS")
    if cache.exists():
        z = np.load(cache)
        st = z["stack"]
        st[:, ~overview_land_mask(st.shape[1:])] = np.nan
        return months, st, rasterio.Affine(*z["transform"][:6])

    mdir = INT / "chirps_overview_months"
    mdir.mkdir(parents=True, exist_ok=True)

    def read(d):  # per-month cache so an interrupted run resumes
        f = mdir / f"{d:%Y%m}.npz"
        if f.exists():
            z = np.load(f)
            return z["a"], rasterio.Affine(*z["t"][:6])
        for attempt in range(4):
            try:
                with rasterio.Env(**GENV), rasterio.open("/vsicurl/" + CHIRPS.format(y=d.year, m=d.month)) as s:
                    h, w = s.height // 8, s.width // 8
                    a = s.read(1, out_shape=(h, w), resampling=rasterio.enums.Resampling.nearest).astype("float32")
                    t = s.transform * rasterio.Affine.scale(s.width / w, s.height / h)
                np.savez_compressed(f, a=a, t=np.array(t)[:6])
                return a, t
            except Exception as exc:  # noqa: BLE001
                print(f"CHIRPS {d:%Y-%m} failed ({exc!r:.80}); retry {attempt + 1}", flush=True)
        raise RuntimeError(f"CHIRPS {d:%Y-%m} unreadable")

    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(read, months))
    st = np.stack([r[0] for r in res])
    st[st < 0] = np.nan
    st[:, ~overview_land_mask(st.shape[1:])] = np.nan
    INT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache, stack=st, transform=np.array(res[0][1])[:6])
    return months, st, res[0][1]


def overview_land_mask(shape):
    """The CHIRPS v3 COG overviews were built WITHOUT a nodata flag: ocean fill (-9999) is averaged into coastal overview
    pixels and the overviews are smoothed (checked 2026-12-18: Eyre Peninsula Jan-2020 overview 97 mm vs 26 mm at
    full resolution). Keep only overview pixels whose 8x8 full-resolution footprint AND a 2-pixel overview margin are
    entirely land (valid >= 0) in a full-resolution reference month."""
    from scipy.ndimage import minimum_filter
    f = INT / "chirps_overview_land_mask.npy"
    if f.exists():
        return np.load(f)
    with rasterio.Env(**GENV), rasterio.open("/vsicurl/" + CHIRPS.format(y=2020, m=1)) as s:
        a = s.read(1)
    land = (a >= 0)[: shape[0] * 8, : shape[1] * 8].reshape(shape[0], 8, shape[1], 8).all(axis=(1, 3))
    m = minimum_filter(land.astype(np.uint8), size=5, mode="constant", cval=0).astype(bool)
    np.save(f, m)
    return m


def cell_episodes(months, st, tr, lon, lat) -> dict:
    if abs(lat) > 59.5:
        return {"rain_screen": "outside CHIRPS (|lat| > 60): needs ERA5-Land"}
    h = RAIN_HALF_WIDTH  # a 2 x 2 degree "region" around the cell centre (~25 overview pixels, like a Karnataka region)
    c0 = int(np.floor((lon - h - tr.c) / tr.a))
    r0 = int(np.floor((lat + h - tr.f) / tr.e))
    n = int(round(2 * h / tr.a))
    sub = st[:, r0:r0 + n, c0:c0 + n].reshape(len(months), -1)
    ok = np.isfinite(sub).all(axis=0) & (np.nanmean(sub, axis=0) > 0)
    if ok.sum() < 3:
        return {"rain_screen": "insufficient CHIRPS pixels"}
    sp = pd.DataFrame({i: spi(pd.Series(sub[:, i], index=months), 6, "1981-01-01", "2010-12-01") for i in np.flatnonzero(ok)})
    fr = drought_fraction(sp, -1.0)
    ep = episodes_from_fraction(fr.loc[:"2023-05"], 0.5, 2, 2)
    ep = ep[ep.onset >= "2000-01-01"]
    dur = [(e.year - o.year) * 12 + e.month - o.month + 1 for o, e in zip(ep.onset, ep.end)]
    gaps = np.diff([o.year * 12 + o.month for o in ep.onset]) if len(ep) > 1 else []
    on = [o.year * 12 + o.month for o in ep.onset] + [2023 * 12 + 5]
    fu12 = sum(1 for i, e in enumerate(ep.end) if on[i + 1] - (e.year * 12 + e.month) >= 12)
    return {"rain_screen": "ok", "chirps_pixels": int(ok.sum()), "episodes_2000_2023": len(ep), "episodes_fu12": fu12,
            "episode_onsets": ";".join(f"{o:%Y-%m}" for o in ep.onset), "median_duration": float(np.median(dur)) if dur else np.nan,
            "min_gap_months": int(min(gaps)) if len(gaps) else np.nan,
            "annual_precip_mm": float(np.nanmean(sub[:, ok]) * 12)}


# ---------------------------------------------------------------------------- land cover and Landsat density
def landcover(client, lon, lat) -> dict:
    import planetary_computer as pc
    out = {}
    for y in (2000, 2020):
        items = list(client.search(collections=["esa-cci-lc"], intersects={"type": "Point", "coordinates": [lon, lat]},
                                   datetime=f"{y}-01-01/{y}-12-31").items())
        if not items:
            continue
        with rasterio.Env(**GENV), rasterio.open(pc.sign(items[0].assets["lccs_class"].href)) as s:
            w = rasterio.windows.from_bounds(lon - 0.5, lat - 0.5, lon + 0.5, lat + 0.5, s.transform).round_offsets().round_lengths()
            a = s.read(1, window=w, out_shape=(60, 60), resampling=rasterio.enums.Resampling.nearest)
        tree = ((a >= 50) & (a <= 100)) | np.isin(a, [160, 170])
        shrub = (a >= 120) & (a <= 122)
        out[f"tree_frac_{y}"] = float(tree.mean())
        out[f"shrub_frac_{y}"] = float(shrub.mean())
        out[f"crop_frac_{y}"] = float(((a >= 10) & (a <= 40)).mean())
    return out


def landsat_density(client, lon, lat) -> dict:
    items = list(client.search(collections=["landsat-c2-l2"], intersects={"type": "Point", "coordinates": [lon, lat]},
                               datetime="2000-01-01/2023-05-31",
                               query={"platform": {"in": ["landsat-5", "landsat-7", "landsat-8", "landsat-9"]}}).items())
    if not items:
        return {"landsat_scenes": 0}
    df = pd.DataFrame([{"t": it.datetime, "p": it.properties["platform"], "c": it.properties.get("eo:cloud_cover", 100)} for it in items])
    slc = np.where((df.p == "landsat-7") & (df.t.dt.date >= date(2003, 5, 31)), 0.78, 1.0)
    df["clear"] = (1 - df.c.clip(0, 100) / 100) * slc
    df["year"] = df.t.dt.year
    era = lambda a, b: df[(df.year >= a) & (df.year <= b)].clear.sum() / (b - a + 1)  # noqa: E731
    mon = df.groupby(df.t.dt.month).clear.sum() / 23.4
    mon = mon.reindex(range(1, 13), fill_value=0)
    low = (mon < 1.0).to_numpy()
    run = best = 0
    for v in np.r_[low, low]:  # circular year
        run = run + 1 if v else 0
        best = max(best, min(run, 12))
    return {"landsat_scenes": len(df), "clear_per_year_2000_12": round(era(2000, 2012), 1),
            "clear_per_year_2013_22": round(era(2013, 2022), 1), "longest_low_obs_months": int(best),
            "share_scenes_cloud_le_40": round(float((df.c <= 40).mean()), 2)}


def summarise(out):
    summ = out.groupby("biome").agg(cells=("lon", "size"), realms=("realm", "nunique"),
                                    episodes_median=("episodes_2000_2023", "median"), episodes_min=("episodes_2000_2023", "min"),
                                    tree2000_median=("tree_frac_2000", "median"), clear_2013_22_median=("clear_per_year_2013_22", "median"),
                                    clear_2000_12_median=("clear_per_year_2000_12", "median"),
                                    low_obs_run_median=("longest_low_obs_months", "median"))
    rain_ok = out.get("rain_screen", pd.Series("", index=out.index)) == "ok"
    rule = pd.DataFrame({
        "a_events_fu12_ge3": (out["episodes_fu12"] >= 3).where(rain_ok) if "episodes_fu12" in out else np.nan,
        "b_woody2000_ge015": (out.get("tree_frac_2000", 0) + out.get("shrub_frac_2000", 0)) >= 0.15,
        "c_clear_ge8": out.get("clear_per_year_2013_22", 0) >= 8,
        "d_lowobs_run_ok": out.get("longest_low_obs_months", 99) <= np.where(out.biome == "boreal", 7, 5)}).astype(object)
    # a rule that could not be evaluated (coastal/island/high-latitude rainfall) makes the cell UNDETERMINED, not failed
    known_fail = (rule == False).any(axis=1)  # noqa: E712
    undetermined = rule.isna().any(axis=1) & ~known_fail
    stage2 = np.where(known_fail, "fail", np.where(undetermined, "undetermined", "pass"))
    out = out.assign(**rule, stage2=stage2)
    out.to_csv(OUT / "candidate_cells_screened.csv", index=False)
    summ["stage2_pass"] = (out.stage2 == "pass").groupby(out.biome).sum()
    summ["stage2_undetermined"] = (out.stage2 == "undetermined").groupby(out.biome).sum()
    summ["fail_a_events"] = (rule.a_events_fu12_ge3 == False).groupby(out.biome).sum()  # noqa: E712
    summ["fail_b_woody"] = (rule.b_woody2000_ge015 == False).groupby(out.biome).sum()  # noqa: E712
    summ["fail_c_clear"] = (rule.c_clear_ge8 == False).groupby(out.biome).sum()  # noqa: E712
    summ["fail_d_lowobs"] = (rule.d_lowobs_run_ok == False).groupby(out.biome).sum()  # noqa: E712
    summ.to_csv(OUT / "candidate_summary_by_biome.csv")
    print(summ.round(2).to_string())
    return summ


def manifest(per_stratum):
    write_manifest(OUT / "global_design_manifest.json", artefact="global_design_screen",
                   sources=[{"name": "RESOLVE Ecoregions 2017", "doi": "10.1093/biosci/bix014", "licence": "CC BY 4.0",
                             "url": "https://storage.googleapis.com/teow2016/Ecoregions2017.zip", "access_date": str(date.today())},
                            {"name": "CHIRPS v3 monthly (1/8 overview)", "licence": "CC BY 4.0"},
                            {"name": "ESA CCI / C3S land cover 300 m (esa-cci-lc)", "licence": "ESA CCI / C3S terms"},
                            {"name": "Landsat C2 L2 STAC metadata", "licence": "USGS public domain"}],
                   parameters={"seed": SEED, "per_stratum": per_stratum, "rain_half_width_deg": RAIN_HALF_WIDTH, "biomes": BIOMES, "min_stratum_cells": 10},
                   outputs=[OUT / "candidate_cells_screened.csv", OUT / "frame_strata.csv"],
                   notes="DESIGN SCREEN ONLY: no vegetation outcomes extracted; candidate cells are proposals awaiting approval.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-stratum", type=int, default=2)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--rain-only", action="store_true", help="recompute rainfall columns of an existing screen")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.rain_only:
        months, st, tr = chirps_overview_stack(a.workers)
        out = pd.read_csv(OUT / "candidate_cells_screened.csv")
        derived = ("rain_screen", "chirps_pixels", "episodes", "episode_onsets", "median_duration", "min_gap_months",
                   "annual_precip_mm", "a_", "b_", "c_", "d_", "stage2")
        out = out.drop(columns=[c for c in out.columns if c.startswith(derived)])
        rr = pd.DataFrame([cell_episodes(months, st, tr, x, y) for x, y in zip(out.lon, out.lat)])
        out = pd.concat([out, rr], axis=1)
        out.to_csv(OUT / "candidate_cells_screened.csv", index=False)
        summarise(out)
        manifest(a.per_stratum)
        return 0
    fr = frame()
    fr.groupby(["biome", "realm"]).size().rename("frame_cells").reset_index().to_csv(OUT / "frame_strata.csv", index=False)
    cand = draw(fr, a.per_stratum)
    print("frame cells", len(fr), "candidates", len(cand), flush=True)
    months, st, tr = chirps_overview_stack(a.workers)
    import pystac_client
    import planetary_computer as pc
    client = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace, timeout=(20, 180))

    def screen(row):
        r = dict(row)
        for f in (lambda: cell_episodes(months, st, tr, row["lon"], row["lat"]), lambda: landcover(client, row["lon"], row["lat"]),
                  lambda: landsat_density(client, row["lon"], row["lat"])):
            try:
                r.update(f())
            except Exception as exc:  # noqa: BLE001
                r.setdefault("errors", "")
                r["errors"] += repr(exc)[:120] + " | "
        print(r["biome"], r["realm"], r.get("episodes_2000_2023"), r.get("clear_per_year_2013_22"), flush=True)
        return r

    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(screen, cand.to_dict("records")))
    out = pd.DataFrame(res)
    out.to_csv(OUT / "candidate_cells_screened.csv", index=False)
    summarise(out)
    manifest(a.per_stratum)
    return 0


if __name__ == "__main__":
    sys.exit(main())
