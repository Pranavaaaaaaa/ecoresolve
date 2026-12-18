"""Phase-2B regional feasibility audit across Karnataka agro-climatic regions (configs/expansion_regions.json).

Stages (run in order; each caches its inputs):
  rain       CHIRPS v3 (retrospective, 1981-2010 ref) and IMD 0.25 deg (1901-1950 / 1951-2000 / 1981-2010 refs)
             SPI-6 per cell -> regional and district drought fractions -> episodes (primary rule of D-011:
             SPI-6 < -1 on >= 50 % of cells, merge gap 2, >= 2 months), 2000-01..2025-12; local (cell) event
             counts; cross-region synchronisation (episode clusters, Bretherton effective N); CHIRPS-IMD agreement;
             consensus / IMD-only / CHIRPS-only episode sets; forecast-origin audit of the IMD 1951-2000 reference.
  landcover  GLAD GLCLUC 2000/2010/2020 stratum fractions per district (systematic 240 m sample of the 30 m map).
  landsat    Landsat C2 L2 scene inventory (Planetary Computer STAC) at systematic sample points per district:
             scenes, cloud-weighted expected clear observations per year and calendar month, sensor mix.
Only rainfall and land cover are screened in LOCKED regions; no Landsat outcome is computed anywhere here.

Usage: python scripts/regional_feasibility.py --stage rain|landcover|landsat [--workers 8]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds
from shapely.geometry import shape

import ecoresolve  # noqa: F401
from ecoresolve.drought.regional import drought_fraction, episodes_from_fraction
from ecoresolve.drought.spi import spi
from ecoresolve.drought.events import extract_events
from ecoresolve.geospatial.aoi import cell_centre_mask
from ecoresolve.provenance import write_manifest

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "configs" / "expansion_regions.json").read_text(encoding="utf-8"))
OUT = ROOT / "data" / "processed" / "expansion"
INT = ROOT / "data" / "intermediate"
FIG = ROOT / "figures"
BBOX = (73.9, 11.4, 78.8, 18.6)
KA_BOX = (73.9, 11.4, 78.8, 18.6)
CHIRPS_URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/cogs/chirps-v3.0.{y}.{m:02d}.cog"
GDAL_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".cog,.tif",
                GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2")
RULE = dict(scale=6, cell_threshold=-1.0, area_fraction=0.5, merge_gap=2, min_duration=2)
WINDOW = ("2000-01-01", "2025-12-01")
LOCK = pd.Timestamp(CFG["temporal_lock"]["locked_from"])
DEV = ["dev_eastern_dry", "dev_central_dry", "dev_ne_dry"]


def karnataka_districts() -> dict:
    g = json.loads((ROOT / "data" / "raw" / "boundaries" / "geoBoundaries-IND-ADM2_simplified.geojson").read_text(encoding="utf-8"))
    out = {}
    for f in g["features"]:
        geom = shape(f["geometry"])
        c = geom.centroid
        if KA_BOX[0] < c.x < KA_BOX[2] and KA_BOX[1] < c.y < KA_BOX[3]:
            out.setdefault(f["properties"]["shapeName"], geom)  # 'Bijapur' (Karnataka) vs Chhattisgarh by location
    return out


def region_geoms():
    d = karnataka_districts()
    from shapely.ops import unary_union
    return {r: unary_union([d[n] for n in v["districts"]]) for r, v in CFG["regions"].items()}, d


# ----------------------------------------------------------------------------------------- rainfall
def chirps_stack(workers: int):
    cache = INT / "chirps_v3_monthly_karnataka.npz"
    months = pd.date_range("1981-01-01", "2025-12-01", freq="MS")
    if cache.exists():
        z = np.load(cache)
        return months, z["stack"], rasterio.Affine(*z["transform"][:6])

    def read(d):
        with rasterio.Env(**GDAL_ENV), rasterio.open("/vsicurl/" + CHIRPS_URL.format(y=d.year, m=d.month)) as src:
            w = from_bounds(*BBOX, src.transform).round_offsets().round_lengths()
            return src.read(1, window=w).astype("float32"), src.window_transform(w)

    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(read, months))
    stack = np.stack([r[0] for r in res])
    stack[stack < 0] = np.nan
    np.savez_compressed(cache, stack=stack, transform=np.array(res[0][1])[:6])
    return months, stack, res[0][1]


def imd_stack():
    p = INT / "imd_rf25_monthly_karnataka.npz"
    if not p.exists():
        return None
    z = np.load(p)
    months = pd.date_range(str(z["start"]), periods=len(z["stack"]), freq="MS")
    lat, lon = z["lat"], z["lon"]
    # geographic transform for cell-centre masks (IMD grid is cell-centred, ascending latitude)
    tr = rasterio.Affine(lon[1] - lon[0], 0, lon[0] - (lon[1] - lon[0]) / 2, 0, lat[1] - lat[0], lat[0] - (lat[1] - lat[0]) / 2)
    return months, z["stack"], tr


def cells_in(geom, stack, tr, thin: int = 1) -> list[tuple[int, int]]:
    m = cell_centre_mask(geom, tr, stack.shape[1:]) & np.isfinite(stack).all(axis=0)
    if thin > 1:
        keep = np.zeros_like(m)
        keep[::thin, ::thin] = True
        m &= keep
    return list(zip(*np.nonzero(m)))


def spi_cells(months, stack, cells, ref, scale=6) -> pd.DataFrame:
    return pd.DataFrame({f"{r}_{c}": spi(pd.Series(stack[:, r, c], index=months), scale, *ref) for r, c in cells})


def episodes(frac: pd.Series) -> pd.DataFrame:
    ep = episodes_from_fraction(frac.loc[:WINDOW[1]], RULE["area_fraction"], RULE["merge_gap"], RULE["min_duration"])
    ep = ep[(ep.onset >= WINDOW[0])].reset_index(drop=True)
    if len(ep):
        ep["episode_id"] = [f"E{d:%Y%m}" for d in ep.onset]
        ep["duration"] = [(e.year - o.year) * 12 + e.month - o.month + 1 for o, e in zip(ep.onset, ep.end)]
        ep["peak_fraction"] = [float(frac.loc[o:e].max()) for o, e in zip(ep.onset, ep.end)]
        ep["locked"] = ep.onset >= LOCK - pd.DateOffset(months=0)
        nxt = list(ep.onset.iloc[1:]) + [pd.NaT]
        fu_end = [min(e + pd.DateOffset(months=24 + RULE["merge_gap"] + 1),
                      (n - pd.DateOffset(months=1)) if pd.notna(n) else pd.Timestamp("2099-01-01"),
                      LOCK - pd.DateOffset(months=1)) for e, n in zip(ep.end, nxt)]
        ep["follow_up_months"] = [max(0, (f.year - e.year) * 12 + f.month - e.month - RULE["merge_gap"]) for e, f in zip(ep.end, fu_end)]
        ep["forecast_origin"] = [e + pd.DateOffset(months=RULE["merge_gap"] + 2) for e in ep.end]
    return ep


def overlaps(a, b, tol=2) -> bool:
    return a.onset <= b.end + pd.DateOffset(months=tol) and b.onset <= a.end + pd.DateOffset(months=tol)


def clusters(ep_by_region: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Union-find over episodes of different regions that overlap in time (+-2 months)."""
    rows = [(r, e) for r, df in ep_by_region.items() for _, e in df.iterrows()]
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            if overlaps(rows[i][1], rows[j][1]):
                parent[find(i)] = find(j)
    out = pd.DataFrame([{"region": r, "episode_id": e.episode_id, "onset": e.onset, "end": e.end, "cluster": find(i)}
                        for i, (r, e) in enumerate(rows)])
    if len(out):
        first = out.groupby("cluster").onset.min()
        out["cluster_id"] = out.cluster.map(lambda c: f"C{first[c]:%Y%m}")
        out = out.drop(columns="cluster")
    return out


def bretherton_neff(df: pd.DataFrame) -> float:
    c = df.dropna().corr().to_numpy()
    lam = np.linalg.eigvalsh(c)
    return float(lam.sum() ** 2 / (lam ** 2).sum())


def stage_rain(workers: int) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    regions, dists = region_geoms()
    months, cst, ctr = chirps_stack(workers)
    imd = imd_stack()
    products = {"chirps_ref1981_2010": (months, cst, ctr, ("1981-01-01", "2010-12-01"), 2)}
    if imd is not None:
        im, ist, itr = imd
        for ref in (("1901-01-01", "1950-12-01"), ("1951-01-01", "2000-12-01"), ("1981-01-01", "2010-12-01")):
            if im[0] <= pd.Timestamp(ref[0]):
                products[f"imd_ref{ref[0][:4]}_{ref[1][:4]}"] = (im, ist, itr, ref, 1)
    fr_rows, ep_rows, cell_rows, mean_spi = [], [], [], {}
    units = {**{r: g for r, g in regions.items()}, **{f"district:{n}": dists[n] for v in CFG["regions"].values()
                                                       for n in v["districts"]}}
    for pname, (mo, st, tr, ref, thin) in products.items():
        for uname, geom in units.items():
            cells = cells_in(geom, st, tr, thin)
            if len(cells) < 3:
                continue
            sp = spi_cells(mo, st, cells, ref).loc["1990-01-01":]
            frac = drought_fraction(sp, RULE["cell_threshold"])
            fr_rows.append(frac.rename(f"{pname}|{uname}"))
            mean_spi[f"{pname}|{uname}"] = sp.mean(axis=1)
            ep = episodes(frac)
            ep.insert(0, "unit", uname)
            ep.insert(0, "product", pname)
            ep["n_cells"] = len(cells)
            ep_rows.append(ep)
            if not uname.startswith("district:"):
                # local events: cell-level SPI-6 events (onset < -1, end >= 0 for 2 months) in 2000..2025
                n_ev = [len([e for e in extract_events(sp[c].loc["1999-07-01":], -1.0, 0.0, 2, 2)
                             if e.onset >= pd.Timestamp(WINDOW[0])]) for c in sp.columns]
                cell_rows.append({"product": pname, "region": uname, "n_cells": len(cells),
                                  "local_events_median": float(np.median(n_ev)), "local_events_q10": float(np.quantile(n_ev, 0.1)),
                                  "local_events_q90": float(np.quantile(n_ev, 0.9))})
            print(pname, uname, len(cells), len(ep), flush=True)
    frac_df = pd.concat(fr_rows, axis=1)
    frac_df.to_parquet(OUT / "drought_fraction_by_unit.parquet")
    pd.DataFrame(mean_spi).to_parquet(OUT / "mean_spi6_by_unit.parquet")
    ep = pd.concat(ep_rows, ignore_index=True)
    ep.to_csv(OUT / "regional_episodes_by_product.csv", index=False)
    pd.DataFrame(cell_rows).to_csv(OUT / "local_event_counts.csv", index=False)

    # synchronisation and effective number of independent episodes (unlocked, 2000-01 .. 2023-05)
    syn = []
    for pname in products:
        e = ep[(ep["product"] == pname) & ~ep.unit.str.startswith("district:") & ~ep.locked]
        for scope, regs in (("eastern_dry_only", ["dev_eastern_dry"]), ("all_development", DEV),
                            ("development+later", DEV + ["later_southern_dry"]),
                            ("all_screened", list(CFG["regions"]))):
            sub = {r: e[e.unit == r] for r in regs if r in set(e.unit)}
            cl = clusters(sub)
            ms = pd.DataFrame({r: mean_spi.get(f"{pname}|{r}") for r in regs if f"{pname}|{r}" in mean_spi}).loc["2000":"2023-05"]
            syn.append({"product": pname, "scope": scope, "regions": len(sub),
                        "regional_episodes": int(sum(len(v) for v in sub.values())),
                        "independent_clusters": int(cl.cluster_id.nunique()) if len(cl) else 0,
                        "clusters": ";".join(sorted(cl.cluster_id.unique())) if len(cl) else "",
                        "bretherton_neff_spi6": round(bretherton_neff(ms), 2) if ms.shape[1] > 1 else 1.0,
                        "mean_pairwise_r_spi6": round(float(ms.corr().to_numpy()[np.triu_indices(ms.shape[1], 1)].mean()), 3) if ms.shape[1] > 1 else np.nan})
            if scope == "all_screened":
                cl.to_csv(OUT / f"episode_clusters_{pname}.csv", index=False)
    pd.DataFrame(syn).to_csv(OUT / "episode_synchronisation.csv", index=False)

    # CHIRPS vs IMD agreement per region (IMD 1951-2000 reference): consensus / single-product episodes
    agree = []
    ip = "imd_ref1951_2000"
    if ip in products:
        for r in CFG["regions"]:
            a = ep[(ep["product"] == "chirps_ref1981_2010") & (ep.unit == r)]
            b = ep[(ep["product"] == ip) & (ep.unit == r)]
            used_b = set()
            for _, x in a.iterrows():
                m = [y.episode_id for _, y in b.iterrows() if overlaps(x, y, 0)]
                used_b |= set(m)
                agree.append({"region": r, "chirps_episode": x.episode_id, "imd_episode": ";".join(m) or None,
                              "class": "consensus" if m else "chirps_only", "locked": bool(x.locked)})
            for _, y in b.iterrows():
                if y.episode_id not in used_b:
                    agree.append({"region": r, "chirps_episode": None, "imd_episode": y.episode_id, "class": "imd_only",
                                  "locked": bool(y.locked)})
            ka = mean_spi.get(f"chirps_ref1981_2010|{r}")
            kb = mean_spi.get(f"{ip}|{r}")
            if ka is not None and kb is not None:
                agree.append({"region": r, "class": "spi6_correlation_2000_2023",
                              "value": round(float(pd.concat([ka, kb], axis=1).loc["2000":"2023"].corr().iloc[0, 1]), 3)})
        pd.DataFrame(agree).to_csv(OUT / "chirps_imd_agreement.csv", index=False)
    # forecast-origin audit for the IMD 1951-2000 reference
    dev_ep = ep[ep.unit.isin(DEV)]
    audit = {"earliest_forecast_origin_development": str(dev_ep.forecast_origin.min().date()) if len(dev_ep) else None,
             "imd_reference_end": "2000-12-01",
             "reference_precedes_all_origins": bool(len(dev_ep) == 0 or dev_ep.forecast_origin.min() > pd.Timestamp("2000-12-01"))}
    (OUT / "spi_reference_origin_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    write_manifest(OUT / "rain_manifest.json", artefact="regional_feasibility_rain",
                   sources=[{"name": "CHIRPS v3.0 monthly", "url": CHIRPS_URL, "native_resolution": "0.05 deg (analysed every 2nd cell)",
                             "licence": "CC BY 4.0", "access_date": str(date.today())},
                            {"name": "IMD 0.25 deg gridded rainfall (Pai et al. 2014)", "native_resolution": "0.25 deg",
                             "licence": "no explicit licence; cite Pai et al. 2014; raw data not redistributed"}],
                   parameters={"rule": RULE, "window": WINDOW, "lock": str(LOCK.date()), "products": list(products)},
                   outputs=[OUT / "regional_episodes_by_product.csv", OUT / "episode_synchronisation.csv",
                            OUT / "local_event_counts.csv"], notes="Retrospective drought characterisation (use A).")
    print(pd.DataFrame(syn).to_string())


# ----------------------------------------------------------------------------------------- land cover
GLCLUC_URL = "https://storage.googleapis.com/earthenginepartners-hansen/GLCLU2000-2020/v2/{y}/20N_070E.tif"


def stratum_of(a: np.ndarray) -> np.ndarray:
    s = np.full(a.shape, "other", object)
    for name, lo, hi in (("tree_tall", 27, 48), ("tree_short", 25, 26), ("shortveg_open", 2, 18),
                         ("shortveg_dense", 19, 24), ("sparse", 0, 1), ("water", 200, 207), ("wetland", 100, 148)):
        s[(a >= lo) & (a <= hi)] = name
    s[a == 244] = "cropland"
    s[a == 250] = "built"
    return s


def stage_landcover(step: int = 8) -> None:
    _, dists = region_geoms()
    rows = []
    for y in (2000, 2010, 2020):
        env = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_CHUNK_SIZE="8388608")
        with rasterio.Env(**env), rasterio.open("/vsicurl/" + GLCLUC_URL.format(y=y)) as s:
            w = from_bounds(*BBOX, s.transform).round_offsets().round_lengths()
            h, wd = int(w.height // step), int(w.width // step)
            a = s.read(1, window=w, out_shape=(h, wd), resampling=rasterio.enums.Resampling.nearest)
            tr = s.window_transform(w) * rasterio.Affine.scale(w.width / wd, w.height / h)
        st = stratum_of(a)
        for role, v in CFG["regions"].items():
            for n in v["districts"]:
                m = cell_centre_mask(dists[n], tr, a.shape)
                vals, cnt = np.unique(st[m], return_counts=True)
                for k, c in zip(vals, cnt):
                    rows.append({"epoch": y, "region": role, "district": n, "stratum": k, "fraction": c / m.sum(), "n_sample": int(m.sum())})
        print("glcluc", y, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "glcluc_strata_by_district_karnataka.csv", index=False)
    piv = df.pivot_table(index=["region", "district", "epoch"], columns="stratum", values="fraction", fill_value=0)
    print(piv.round(3).to_string())
    write_manifest(OUT / "landcover_manifest.json", artefact="regional_feasibility_landcover",
                   sources=[{"name": "GLAD GLCLUC 2000-2020 v2", "url": GLCLUC_URL, "native_resolution": "30 m",
                             "licence": "CC BY 4.0", "access_date": str(date.today())}],
                   parameters={"systematic_sample_step_px": step}, outputs=[OUT / "glcluc_strata_by_district_karnataka.csv"])


# ----------------------------------------------------------------------------------------- landsat density
def stage_landsat(points_per_district: int = 12) -> None:
    import pystac_client
    regions, dists = region_geoms()
    client = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", timeout=(20, 180))
    rng = np.random.default_rng(20261218)
    rows = []
    for role, v in CFG["regions"].items():
        if role.startswith("external"):
            continue
        for n in v["districts"]:
            g = dists[n]
            minx, miny, maxx, maxy = g.bounds
            pts = []
            while len(pts) < points_per_district:
                x, y = rng.uniform(minx, maxx), rng.uniform(miny, maxy)
                if g.contains(shape({"type": "Point", "coordinates": (x, y)})):
                    pts.append((x, y))
            dc = ROOT / "data" / "intermediate" / "landsat_density" / f"{n.replace(' ', '_')}.parquet"
            if dc.exists():  # per-district cache (points are still drawn above, so the RNG stream is unchanged)
                rows += pd.read_parquet(dc).to_dict("records")
                continue
            for attempt in range(5):
                try:
                    items = list(client.search(collections=["landsat-c2-l2"], bbox=list(g.bounds), datetime="2000-01-01/2023-05-31",
                                               query={"platform": {"in": ["landsat-5", "landsat-7", "landsat-8", "landsat-9"]}}).items())
                    break
                except Exception as exc:  # noqa: BLE001
                    print(f"{n}: STAC search failed ({exc!r:.80}); retry {attempt + 1}", flush=True)
                    time.sleep(20 * (attempt + 1))
            else:
                raise RuntimeError(f"STAC search failed for {n}")
            geoms = [(shape(it.geometry), it.properties["platform"], it.datetime, it.properties.get("eo:cloud_cover", 100)) for it in items]
            drow = []
            for k, (x, y) in enumerate(pts):
                p = shape({"type": "Point", "coordinates": (x, y)})
                for gg, plat, dt, cc in geoms:
                    if gg.contains(p):
                        slc = 0.78 if (plat == "landsat-7" and dt.date() >= date(2003, 5, 31)) else 1.0
                        drow.append({"region": role, "district": n, "point": k, "platform": plat, "year": dt.year,
                                     "month": dt.month, "cloud": cc, "expected_clear": (1 - cc / 100) * slc})
            dc.parent.mkdir(parents=True, exist_ok=True)
            pd.DataFrame(drow).to_parquet(dc)
            rows += drow
            print("stac", n, len(items), flush=True)
    df = pd.DataFrame(rows)
    df.to_parquet(OUT / "landsat_point_inventory.parquet")
    per_pt = df.groupby(["region", "district", "point", "year"]).expected_clear.sum().reset_index()
    per_pt["era"] = pd.cut(per_pt.year, [1999, 2012, 2023], labels=["2000-12", "2013-23"])
    dens = per_pt.groupby(["region", "district", "era"], observed=True).expected_clear.median().unstack().round(1)
    npts = df.drop_duplicates(["region", "district", "point"]).groupby("region").size()  # points = district x point
    tot = df.groupby(["region", "month"]).expected_clear.sum()
    mon = tot / npts.reindex(tot.index.get_level_values(0)).to_numpy() / 23.4
    dens.to_csv(OUT / "landsat_expected_clear_per_point_year.csv")
    mon.rename("expected_clear_per_point_per_calendar_month_per_year").reset_index().to_csv(OUT / "landsat_expected_clear_by_month.csv", index=False)
    print(dens.to_string())
    write_manifest(OUT / "landsat_density_manifest.json", artefact="regional_feasibility_landsat_density",
                   sources=[{"name": "Landsat C2 L2 STAC metadata (Planetary Computer)", "access_date": str(date.today())}],
                   parameters={"points_per_district": points_per_district, "seed": 20261218, "slc_off_factor": 0.78,
                               "period": "2000-01-01/2023-05-31"},
                   outputs=[OUT / "landsat_point_inventory.parquet"],
                   notes="Scene metadata only (cloud-weighted expected clear observations); no pixels read.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["rain", "landcover", "landsat"])
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    {"rain": lambda: stage_rain(a.workers), "landcover": stage_landcover, "landsat": stage_landsat}[a.stage]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
