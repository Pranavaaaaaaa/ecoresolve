"""Phase-2C global screening completion (Option A) and planning audit. DESIGN/SCREENING ONLY: no Landsat pixel values
are read anywhere outside Karnataka (STAC metadata only); no vegetation outcome is computed.

Stage "rain" (research/phase2c_protocol.md section 5):
  * the 17 Stage-2 'undetermined' candidates are re-screened; original outcomes are kept, new columns are added;
  * non-boreal cells: CHIRPS v3 monthly at NATIVE 0.05 deg over the same 2 x 2 deg window; native pixels are land only
    (valid >= 0 in every month), aggregated to 0.25 deg cells (>= 13 of 25 land pixels) before SPI, so the number of
    SPI cells is comparable to a Karnataka region;
  * boreal cells (all 4, including the passing Nearctic cell, for comparability across boreal realms): ERA5 daily
    precipitation (Open-Meteo archive API, model 'era5'; anonymous; only coordinates are sent) on a 3 x 3 point grid
    (offsets -0.75, 0, +0.75 deg), land points only (inside a RESOLVE ecoregion polygon), summed to months;
    the 2 Nearctic boreal cells are ALSO screened with native CHIRPS as a data-source sensitivity;
  * SPI-6 (1981-2010 reference, retrospective screening only), episodes: >= 50 % of cells < -1, merge gap 2, >= 2 months,
    2000-01 .. 2023-05; rule (a) = >= 3 episodes with >= 12 months to the next onset or 2023-05.
Stage "audit" (cells passing Stage 2 after the re-screen):
  * ESA CCI 2000 (300 m) tree-class share in 6 x 6 px (~1.8 km) windows: can 4 'tree-proxy' blocks (>= 50 % tree classes)
    >= 8 km apart exist, plus 2 short/open and 2 mixed? (planning only; CCI tree classes are not GLCLUC 'tall tree');
  * MODIS MCD64A1 burned share of the cell in 2 sample years (2008, 2018);
  * Landsat monthly expected clear observations (STAC metadata, 2013-2022): snow/low-obs months; six-month follow-up
    observability = share of episodes with >= 2 expected clear observations in months end+1..end+6;
  * dependence: correlation of regional SPI-6 between cells, Bretherton N_eff, cross-cell episode synchrony (+-2 months).
Outputs: data/processed/global_design/phase2c_rescreen.csv, phase2c_planning_audit.csv, phase2c_dependence.json,
         phase2c_screening_manifest.json (the revised global screening manifest)
Usage: python scripts/phase2c_global_rescreen.py [--stage rain|audit|all] [--workers 16]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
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
INT = ROOT / "data" / "intermediate" / "global_design" / "phase2c"
CHIRPS = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/cogs/chirps-v3.0.{y}.{m:02d}.cog"
GENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".cog,.tif", GDAL_HTTP_MAX_RETRY="4",
            GDAL_HTTP_RETRY_DELAY="5", GDAL_HTTP_TIMEOUT="90", GDAL_HTTP_CONNECTTIMEOUT="20")
MONTHS = pd.date_range("1981-01-01", "2023-05-01", freq="MS")
UA = {"User-Agent": "ecoresolve-research/0.1"}
TREE_CLASSES = list(range(50, 101)) + [160, 170]


# ----------------------------------------------------------------------------------------------- rainfall
def chirps_native(lon, lat, workers):
    f = INT / f"chirps_native_{lon:+.1f}_{lat:+.1f}.npy"
    if f.exists():
        return np.load(f)

    def read(d):
        for attempt in range(5):
            try:
                with rasterio.Env(**GENV), rasterio.open("/vsicurl/" + CHIRPS.format(y=d.year, m=d.month)) as s:
                    w = rasterio.windows.from_bounds(lon - 1, lat - 1, lon + 1, lat + 1, s.transform).round_offsets().round_lengths()
                    return s.read(1, window=w, boundless=True, fill_value=-9999).astype("float32")
            except Exception as exc:  # noqa: BLE001
                print(f"  CHIRPS {d:%Y-%m} ({lon},{lat}) retry {attempt + 1}: {exc!r:.60}", flush=True)
                time.sleep(10 * (attempt + 1))
        raise RuntimeError("CHIRPS unreadable")

    with ThreadPoolExecutor(workers) as ex:
        st = np.stack(list(ex.map(read, MONTHS)))
    np.save(f, st)
    return st


def aggregate_native(st):
    """(T, 40, 40) native 0.05 deg -> (T, n_cells) 0.25 deg land-only means; returns (series, n_native_land)."""
    land = (st >= 0).all(axis=0)
    T, H, W = st.shape
    a = np.where(land, st, np.nan)[:, : H // 5 * 5, : W // 5 * 5].reshape(T, H // 5, 5, W // 5, 5)
    ln = land[: H // 5 * 5, : W // 5 * 5].reshape(H // 5, 5, W // 5, 5).sum(axis=(1, 3))
    m = np.nanmean(a, axis=(2, 4))
    keep = (ln >= 13).ravel()
    return m.reshape(T, -1)[:, keep], int(land.sum())


_ECO = None


def on_land(lon, lat) -> bool:
    global _ECO
    if _ECO is None:
        r = shapefile.Reader(str(ROOT / "data/raw/ecoregions/Ecoregions2017.shp"))
        geoms = [shape(s.__geo_interface__) for s in r.shapes()]
        _ECO = (STRtree(geoms), geoms)
    tree, _ = _ECO
    return len(tree.query(points(lon, lat), predicate="intersects")) > 0


def era5_point(lon, lat):
    f = INT / f"era5_{lon:+.2f}_{lat:+.2f}.json"
    if f.exists():
        d = json.loads(f.read_text())
    else:
        url = ("https://archive-api.open-meteo.com/v1/archive?latitude={:.2f}&longitude={:.2f}&start_date=1981-01-01"
               "&end_date=2023-05-31&daily=precipitation_sum&models=era5&timezone=UTC").format(lat, lon)
        for attempt in range(12):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                    d = json.loads(r.read())
                break
            except Exception as exc:  # noqa: BLE001  (429 rate limit -> wait)
                print(f"  ERA5 ({lon},{lat}) retry {attempt + 1}: {exc!r:.60}", flush=True)
                time.sleep(65)
        else:
            raise RuntimeError("ERA5 unreachable")
        f.write_text(json.dumps(d))
    s = pd.Series(d["daily"]["precipitation_sum"], index=pd.to_datetime(d["daily"]["time"]), dtype=float)
    return s.resample("MS").sum(min_count=25).reindex(MONTHS)


def era5_cell(lon, lat):
    cols = {}
    for dx in (-0.75, 0, 0.75):
        for dy in (-0.75, 0, 0.75):
            x, y = lon + dx, lat + dy
            if on_land(x, y):
                cols[f"{dx:+.2f},{dy:+.2f}"] = era5_point(round(x, 2), round(y, 2))
    return pd.DataFrame(cols)


def episodes(sub: pd.DataFrame, source: str) -> dict:
    ok = sub.notna().all() & (sub.mean() > 0)
    sub = sub.loc[:, ok]
    if sub.shape[1] < 3:
        return {f"{source}_screen": f"insufficient {source} cells ({sub.shape[1]})"}
    sp = pd.DataFrame({c: spi(sub[c], 6, "1981-01-01", "2010-12-01") for c in sub})
    fr = drought_fraction(sp, -1.0)
    ep = episodes_from_fraction(fr.loc[:"2023-05"], 0.5, 2, 2)
    ep = ep[ep.onset >= "2000-01-01"]
    on = [o.year * 12 + o.month for o in ep.onset] + [2023 * 12 + 5]
    fu12 = sum(1 for i, e in enumerate(ep.end) if on[i + 1] - (e.year * 12 + e.month) >= 12)
    return {f"{source}_screen": "ok", f"{source}_cells": int(sub.shape[1]), f"{source}_episodes_2000_2023": len(ep),
            f"{source}_episodes_fu12": fu12, f"{source}_onsets": ";".join(f"{o:%Y-%m}" for o in ep.onset),
            f"{source}_ends": ";".join(f"{e:%Y-%m}" for e in ep.end),
            f"{source}_annual_precip_mm": float(sub.mean().mean() * 12), "_spi_mean": sp.mean(axis=1)}


def stage_rain(workers):
    c = pd.read_csv(OUT / "candidate_cells_screened.csv")
    todo = c[(c.stage2 == "undetermined") | (c.biome == "boreal")]
    rows, spis = [], {}
    for i, r in todo.iterrows():
        res = {"cell_index": i}
        boreal = r.biome == "boreal"
        if not boreal or abs(r.lat) <= 59.5:
            try:
                sub, nland = aggregate_native(chirps_native(r.lon, r.lat, workers))
                e = episodes(pd.DataFrame(sub, index=MONTHS), "chirps_native")
                res["chirps_native_land_px"] = nland
                spis[f"{i}|chirps_native"] = e.pop("_spi_mean", None)
                res.update(e)
            except Exception as exc:  # noqa: BLE001
                res["chirps_native_screen"] = f"access failed: {exc!r:.60}"
        if boreal:
            try:
                e = episodes(era5_cell(r.lon, r.lat), "era5")
                spis[f"{i}|era5"] = e.pop("_spi_mean", None)
                res.update(e)
            except Exception as exc:  # noqa: BLE001
                res["era5_screen"] = f"access failed: {exc!r:.60}"
        print(r.biome, r.realm, r.lon, r.lat, {k: v for k, v in res.items() if "screen" in k or "fu12" in k}, flush=True)
        rows.append(res)
    rs = pd.DataFrame(rows).set_index("cell_index")
    out = c.join(rs, how="left")
    # rule (a) re-evaluated with the PRIMARY source for each cell (boreal: ERA5; others: native CHIRPS); original kept
    prim = np.where(out.biome == "boreal", "era5", "chirps_native")
    a_new = []
    for j, (_, r) in enumerate(out.iterrows()):
        col = f"{prim[j]}_episodes_fu12"
        if r.name in rs.index and col in out and pd.notna(r.get(col)):
            a_new.append(bool(r[col] >= 3))
        elif r.name in rs.index:
            a_new.append(np.nan)
        else:
            a_new.append(r.a_events_fu12_ge3)
    out["a_events_fu12_ge3_phase2c"] = a_new
    out["rain_source_phase2c"] = np.where(out.index.isin(rs.index), np.where(out.biome == "boreal", "ERA5 (Open-Meteo)", "CHIRPS v3 native 0.05->0.25 deg"),
                                          "CHIRPS v3 1/8 overview (original)")
    rule = out[["a_events_fu12_ge3_phase2c", "b_woody2000_ge015", "c_clear_ge8", "d_lowobs_run_ok"]].astype(object)
    rule = rule.where(rule.notna(), None).replace({"True": True, "False": False})
    fail = rule.apply(lambda s: s.map(lambda v: v is False or v == False)).any(axis=1)  # noqa: E712
    und = rule.isna().any(axis=1) & ~fail
    out["stage2_phase2c"] = np.where(fail, "fail", np.where(und, "undetermined", "pass"))
    out["stage2_changed"] = out.stage2 != out.stage2_phase2c
    out.to_csv(OUT / "phase2c_rescreen.csv", index=False)
    pd.DataFrame({k: v for k, v in spis.items() if v is not None}).to_parquet(INT / "rescreen_spi_mean.parquet")
    print(pd.crosstab(out.stage2, out.stage2_phase2c))
    return out


# ----------------------------------------------------------------------------------------------- planning audit
def cci_blocks(client, lon, lat):
    import planetary_computer as pc
    it = next(iter(client.search(collections=["esa-cci-lc"], intersects={"type": "Point", "coordinates": [lon, lat]},
                                 datetime="2000-01-01/2000-12-31").items()))
    with rasterio.Env(**GENV), rasterio.open(pc.sign(it.assets["lccs_class"].href)) as s:
        w = rasterio.windows.from_bounds(lon - 0.5, lat - 0.5, lon + 0.5, lat + 0.5, s.transform).round_offsets().round_lengths()
        a = s.read(1, window=w)
    tree = np.isin(a, TREE_CLASSES)
    shrub = (a >= 120) & (a <= 122)
    H, W = (a.shape[0] // 6) * 6, (a.shape[1] // 6) * 6
    tw = tree[:H, :W].reshape(H // 6, 6, W // 6, 6).mean(axis=(1, 3))
    sw = shrub[:H, :W].reshape(H // 6, 6, W // 6, 6).mean(axis=(1, 3))
    px_km = 111.32 / 360 * 6  # ~1.86 km per window side (latitude); longitude shrinks with cos(lat)
    sep = int(np.ceil(8 / (px_km * max(np.cos(np.radians(lat)), 0.2))))

    def greedy(mask):
        idx = np.argwhere(mask)
        chosen = []
        for r_, c_ in idx:
            if all(max(abs(r_ - a_), abs(c_ - b_)) >= sep for a_, b_ in chosen):
                chosen.append((r_, c_))
        return len(chosen)

    return {"cci_tree_windows_ge50": int((tw >= 0.5).sum()), "cci_tree_blocks_8km": greedy(tw >= 0.5),
            "cci_short_open_blocks_8km": greedy((sw >= 0.5) & (tw < 0.2)), "cci_mixed_blocks_8km": greedy((tw >= 0.2) & (tw < 0.5)),
            "cci_windows": int(tw.size)}


def burned_share(client, lon, lat):
    import planetary_computer as pc
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "+proj=sinu +R=6371007.181 +nadgrids=@null +wktext", always_xy=True)
    out = {}
    for y in (2008, 2018):
        burned, total = 0, 0
        items = list(client.search(collections=["modis-64A1-061"], bbox=[lon - 0.5, lat - 0.5, lon + 0.5, lat + 0.5],
                                   datetime=f"{y}-01-01/{y}-12-31").items())
        any_burn = None
        for it in items:
            try:
                with rasterio.Env(**GENV), rasterio.open(pc.sign(it.assets["Burn_Date"].href)) as s:
                    xs, ys = tr.transform([lon - 0.5, lon + 0.5, lon - 0.5, lon + 0.5], [lat - 0.5, lat - 0.5, lat + 0.5, lat + 0.5])
                    w = rasterio.windows.from_bounds(min(xs), min(ys), max(xs), max(ys), s.transform).intersection(
                        rasterio.windows.Window(0, 0, s.width, s.height)).round_offsets().round_lengths()
                    a = s.read(1, window=w)
                key = it.id.split(".")[2] if "." in it.id else it.id
                b = a > 0
                any_burn = b if any_burn is None or any_burn.shape != b.shape else (any_burn | b)
                total = max(total, a.size)
                burned = int(any_burn.sum())
            except Exception:  # noqa: BLE001
                continue
        out[f"burned_share_{y}"] = round(burned / total, 4) if total else np.nan
    return out


def monthly_clear(client, lon, lat):
    items = list(client.search(collections=["landsat-c2-l2"], intersects={"type": "Point", "coordinates": [lon, lat]},
                               datetime="2013-01-01/2022-12-31",
                               query={"platform": {"in": ["landsat-7", "landsat-8", "landsat-9"]}}).items())
    df = pd.DataFrame([{"t": it.datetime, "p": it.properties["platform"], "c": it.properties.get("eo:cloud_cover", 100),
                        "snow": it.properties.get("landsat:cloud_cover_land", np.nan)} for it in items])
    if df.empty:
        return pd.Series(0.0, index=range(1, 13))
    slc = np.where(df.p == "landsat-7", 0.78, 1.0)
    df["clear"] = (1 - df.c.clip(0, 100) / 100) * slc
    return (df.groupby(df.t.dt.month).clear.sum() / 10).reindex(range(1, 13), fill_value=0.0)


def follow_up_observability(mon: pd.Series, ends: list[str]):
    if not ends:
        return np.nan, 0
    ok = []
    for e in ends:
        e = pd.Timestamp(e)
        months = [(e + pd.DateOffset(months=k)).month for k in range(1, 7)]
        ok.append(sum(mon[m] for m in months) >= 2)
    return float(np.mean(ok)), len(ok)


def original_episode_ends(lon, lat):
    """Episode ends from the ORIGINAL overview screen (same logic as scripts/global_design_screen.py cell_episodes)."""
    z = np.load(ROOT / "data/intermediate/global_design/chirps_v3_overview8.npz")
    st = z["stack"]
    st[:, ~np.load(ROOT / "data/intermediate/global_design/chirps_overview_land_mask.npy")] = np.nan
    tr = rasterio.Affine(*z["transform"][:6])
    c0 = int(np.floor((lon - 1 - tr.c) / tr.a))
    r0 = int(np.floor((lat + 1 - tr.f) / tr.e))
    n = int(round(2 / tr.a))
    sub = st[:, r0:r0 + n, c0:c0 + n].reshape(len(MONTHS), -1)
    e = episodes(pd.DataFrame(sub, index=MONTHS), "chirps_overview")
    return e


def stage_audit(workers):
    import planetary_computer as pc
    import pystac_client
    rs = pd.read_csv(OUT / "phase2c_rescreen.csv")
    client = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace, timeout=(20, 180))
    feas = rs[rs.stage2_phase2c == "pass"].copy()
    spi_means = {}
    resc = pd.read_parquet(INT / "rescreen_spi_mean.parquet") if (INT / "rescreen_spi_mean.parquet").exists() else pd.DataFrame()

    def one(item):
        i, r = item
        out = {"cell_index": i}
        for fn in (cci_blocks, burned_share):
            for attempt in range(3):
                try:
                    out.update(fn(client, r.lon, r.lat))
                    break
                except Exception as exc:  # noqa: BLE001
                    print(f"  {fn.__name__} {r.lon},{r.lat}: {exc!r:.60}", flush=True)
                    time.sleep(15)
        mon = monthly_clear(client, r.lon, r.lat)
        out["months_lt1_clear"] = int((mon < 1).sum())
        out["snow_or_dark_months_est"] = int(((mon < 1) & (abs(r.lat) > 45)).sum())
        if r.rain_source_phase2c.startswith("CHIRPS v3 1/8"):
            e = original_episode_ends(r.lon, r.lat)
            ends = e.get("chirps_overview_ends", "")
            spi_means[f"{i}|chirps_overview"] = e.get("_spi_mean")
        else:
            src = "era5" if r.biome == "boreal" else "chirps_native"
            ends = r.get(f"{src}_ends", "")
            if f"{i}|{src}" in resc:
                spi_means[f"{i}|{src}"] = resc[f"{i}|{src}"]
        ends = [x for x in str(ends).split(";") if x and x != "nan"]
        out["six_month_observable_share"], out["episodes_considered"] = follow_up_observability(mon, ends)
        print(r.biome, r.realm, r.lon, r.lat, out.get("cci_tree_blocks_8km"), out.get("burned_share_2018"), out["six_month_observable_share"], flush=True)
        return out

    with ThreadPoolExecutor(min(workers, 6)) as ex:
        res = list(ex.map(one, feas.iterrows()))
    au = feas.join(pd.DataFrame(res).set_index("cell_index"))
    au["can_4_tree_blocks"] = au.cci_tree_blocks_8km >= 4
    au["can_8_blocks_2_2_4"] = (au.cci_tree_blocks_8km >= 4) & (au.cci_short_open_blocks_8km >= 2) & (au.cci_mixed_blocks_8km >= 2)
    au.to_csv(OUT / "phase2c_planning_audit.csv", index=False)

    # dependence across cells (all Stage-2 pass cells with a rainfall series)
    S = pd.DataFrame({k: v for k, v in spi_means.items() if v is not None}).loc["2000":"2023-05"].dropna(axis=1, how="all")
    dep = {}
    if S.shape[1] >= 2:
        C = S.corr().to_numpy()
        lam = np.linalg.eigvalsh(np.nan_to_num(C))
        dep["n_cells"] = int(S.shape[1])
        dep["bretherton_neff"] = float(lam.sum() ** 2 / (lam ** 2).sum())
        off = C[~np.eye(len(C), dtype=bool)]
        dep["mean_abs_pairwise_r"] = float(np.nanmean(np.abs(off)))
        dep["max_pairwise_r"] = float(np.nanmax(off))
        realm = {k: rs.loc[int(k.split("|")[0]), "realm"] for k in S.columns}
        same = [(a, b) for a in S for b in S if a < b and realm[a] == realm[b]]
        diff = [(a, b) for a in S for b in S if a < b and realm[a] != realm[b]]
        dep["mean_r_same_realm"] = float(np.mean([S[a].corr(S[b]) for a, b in same])) if same else np.nan
        dep["mean_r_different_realm"] = float(np.mean([S[a].corr(S[b]) for a, b in diff])) if diff else np.nan
    (OUT / "phase2c_dependence.json").write_text(json.dumps(dep, indent=1), encoding="utf-8")
    print(json.dumps(dep, indent=1))
    return au


def write_screening_manifest():
    rs = pd.read_csv(OUT / "phase2c_rescreen.csv")
    au = pd.read_csv(OUT / "phase2c_planning_audit.csv") if (OUT / "phase2c_planning_audit.csv").exists() else pd.DataFrame()
    write_manifest(OUT / "phase2c_screening_manifest.json", artefact="global_screening_phase2c_optionA",
                   sources=[{"name": "CHIRPS v3 monthly COGs (native 0.05 deg)", "url": CHIRPS.format(y=2000, m=1), "licence": "CC BY 4.0",
                             "access_date": str(date.today())},
                            {"name": "ERA5 daily precipitation via Open-Meteo archive API (model era5)", "url": "https://archive-api.open-meteo.com/v1/archive",
                             "licence": "ERA5: Copernicus licence; Open-Meteo data CC BY 4.0", "access_date": str(date.today())},
                            {"name": "ESA CCI LC 2000 / MODIS MCD64A1 / Landsat STAC metadata (Planetary Computer)", "access_date": str(date.today())},
                            {"name": "RESOLVE Ecoregions 2017", "licence": "CC BY 4.0"}],
                   parameters={"original_draw_seed": 20261218, "stage2_rules": "a: >=3 episodes fu12; b: woody2000 >= 0.15; c: clear >= 8/yr; d: low-obs run <= 5 (boreal 7)",
                               "holdout_realms": json.loads((ROOT / "configs/phase2c_split_manifest.json").read_text())["global"]["holdout_realms"],
                               "counts_original": rs.stage2.value_counts().to_dict(), "counts_phase2c": rs.stage2_phase2c.value_counts().to_dict(),
                               "changed": int(rs.stage2_changed.sum()), "planning_cells": len(au)},
                   outputs=[OUT / "phase2c_rescreen.csv"] + ([OUT / "phase2c_planning_audit.csv"] if len(au) else []),
                   notes="SCREENING ONLY (retrospective rainfall; not origin-safe features). No 30 m vegetation extraction outside Karnataka.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    INT.mkdir(parents=True, exist_ok=True)
    if a.stage in ("rain", "all"):
        stage_rain(a.workers)
    if a.stage in ("audit", "all"):
        stage_audit(a.workers)
    write_screening_manifest()
    return 0


if __name__ == "__main__":
    sys.exit(main())
