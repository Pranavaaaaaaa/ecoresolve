"""Phase-2B NDMI (and NDVI) cross-sensor harmonisation validation, ETM+ vs OLI (research/ndmi_harmonization_validation.md).

Design (pre-specified before any fit; DECISIONS D-018)
* Data: one-day side-lap ETM+/OLI pairs (scene cloud <= 40 %, 2013-04..2022-12) over the DEVELOPMENT regions only
  (Eastern Dry, Central Dry, North-Eastern Dry). Both pixels clear and unsaturated, SR in (0, 1]; thinned 3x3 (90 m).
  Per pixel we keep red/NIR/SWIR1 surface reflectance of both sensors, NDVI/NDMI raw and Jensen-harmonised,
  location, a cross-track view-angle proxy for each sensor and the scene sun elevations.
* Split: CALIBRATION = Eastern+Central Dry pairs in ODD years. VALIDATION sets: (T) same regions, even years
  (temporal transfer); (G) North-Eastern Dry, odd years (geographic transfer); (GT) North-Eastern Dry, even years.
* Candidates (target = OLI scale): raw; Jensen et al. 2026 (NDVI I-P3, NDMI from band-P3); local index-level
  linear fit on raw ETM+ index; local index-level offset on top of Jensen; local reflectance-level per-band linear
  fit (NIR, SWIR1, red) then index. Local fits use calibration pixels only; never refitted on validation data.
* Assessment unit = pair (cluster). Mean pair-level bias with a pair-bootstrap 95 % CI; pixel RMSE; residual bias
  by NDVI/NDMI magnitude, season, sun-elevation difference, view-angle difference and year (L7 orbit drift after 2017).
Coefficients are fitted to minimise cross-sensor error only; recovery outcomes are never consulted.

Usage: python scripts/ndmi_harmonization_validation.py [--pairs-per-region 30] [--workers 6]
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
import pystac_client
from pyproj import Transformer
from shapely.geometry import box, shape
from shapely.ops import transform as shp_transform, unary_union

import ecoresolve  # noqa: F401
from ecoresolve.landsat.extract import RES, Grid, read_scene_block
from ecoresolve.landsat.harmonize import BAND_P3, INDEX_P3, apply_band_p3, apply_index_p3, nd
from ecoresolve.provenance import write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "configs" / "expansion_regions.json").read_text(encoding="utf-8"))
OUT = ROOT / "data" / "processed" / "harmonization_v2"
INT = ROOT / "data" / "intermediate" / "harmonization_v2"
REP = ROOT / "reports" / "harmonization"
FIG = ROOT / "figures"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)
MAX_PX = 400
GROUPS = {"eastern_dry": "dev_eastern_dry", "central_dry": "dev_central_dry", "ne_dry": "dev_ne_dry"}
CAL_GROUPS = {"eastern_dry", "central_dry"}
ORBIT_KM = 705.0


def districts():
    g = json.loads((ROOT / "data" / "raw" / "boundaries" / "geoBoundaries-IND-ADM2_simplified.geojson").read_text(encoding="utf-8"))
    out = {}
    for f in g["features"]:
        s = shape(f["geometry"])
        if 73.9 < s.centroid.x < 78.8 and 11.4 < s.centroid.y < 18.6:
            out.setdefault(f["properties"]["shapeName"], s)
    return out


def find_pairs(client, aoi, label, k, seed):
    items = list(client.search(collections=["landsat-c2-l2"], bbox=list(aoi.bounds), datetime="2013-04-01/2022-12-31",
                               query={"eo:cloud_cover": {"lte": 40}, "platform": {"in": ["landsat-7", "landsat-8"]}}).items())
    l7 = [i for i in items if i.properties["platform"] == "landsat-7"]
    l8 = [i for i in items if i.properties["platform"] == "landsat-8"]
    cand = []
    for a in l7:
        for b in l8:
            dt = abs((a.datetime - b.datetime).total_seconds()) / 86400
            if not 0.5 <= dt <= 1.5:
                continue
            inter = shape(a.geometry).intersection(shape(b.geometry)).intersection(aoi)
            if inter.area >= 0.01:
                cand.append({"group": label, "a": a, "b": b, "geom": inter, "dt_days": round(dt, 2)})
    rng = np.random.default_rng(seed)
    pick = [cand[i] for i in rng.permutation(len(cand))[:k]]
    print(label, "candidate pairs", len(cand), "used", len(pick), flush=True)
    return pick


def grid_for(geom_ll) -> Grid:
    g = shp_transform(lambda x, y: TO_UTM.transform(x, y), geom_ll)
    minx, miny, maxx, maxy = g.bounds
    w, h = min(int((maxx - minx) // RES), MAX_PX), min(int((maxy - miny) // RES), MAX_PX)
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    return Grid(float(np.floor((cx - w * RES / 2) / RES) * RES), float(np.ceil((cy + h * RES / 2) / RES) * RES), w, h)


def view_proxy(item, lon, lat):
    """Signed cross-track distance (km) of pixels from the scene centre line -> view zenith proxy (deg).
    The WRS-2 descending track is approximated by the scene footprint's long axis through its centroid."""
    g = shape(item.geometry)
    cx, cy = g.centroid.x, g.centroid.y
    coords = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]
    edges = np.diff(np.vstack([coords, coords[:1]]), axis=0)
    long_edge = edges[np.argmax(np.hypot(edges[:, 0] * np.cos(np.radians(cy)), edges[:, 1]))]
    ux, uy = long_edge[0] * np.cos(np.radians(cy)), long_edge[1]
    n = np.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    dx, dy = (lon - cx) * 111.32 * np.cos(np.radians(cy)), (lat - cy) * 110.57
    cross = dx * uy - dy * ux
    return np.degrees(np.arctan(np.abs(cross) / ORBIT_KM)), cross


def process(p):
    rec = {"group": p["group"], "id_l7": p["a"].id, "id_l8": p["b"].id, "date_l7": str(p["a"].datetime.date()),
           "year": p["a"].datetime.year, "month": p["a"].datetime.month, "n_pixels": 0, "error": "",
           "sun_elev_l7": p["a"].properties.get("view:sun_elevation"), "sun_elev_l8": p["b"].properties.get("view:sun_elevation")}
    try:
        grid = grid_for(p["geom"])
        A = read_scene_block(p["a"], grid, "jensen_p3")
        if A["n_clear"] == 0:
            return rec, None
        B = read_scene_block(p["b"], grid, "jensen_p3")
        if B["n_clear"] == 0:
            return rec, None
        sel = A["valid"] & B["valid"]
        thin = np.zeros_like(sel)
        thin[::3, ::3] = True
        sel &= thin
        rec["n_pixels"] = int(sel.sum())
        if sel.sum() < 50:
            return rec, None
        rr, cc = np.nonzero(sel)
        x = grid.x0 + RES * (cc + 0.5)
        y = grid.y1 - RES * (rr + 0.5)
        lon, lat = TO_LL.transform(x, y)
        va, ca = view_proxy(p["a"], lon, lat)
        vb, cb = view_proxy(p["b"], lon, lat)
        df = pd.DataFrame({"pair": f"{p['a'].id}|{p['b'].id}", "group": p["group"], "year": rec["year"], "month": rec["month"],
                           "lon": lon.astype("float32"), "lat": lat.astype("float32"),
                           **{f"l7_{b}": A["sr"][b][sel].astype("float32") for b in ("red", "nir", "swir1")},
                           **{f"l8_{b}": B["sr"][b][sel].astype("float32") for b in ("red", "nir", "swir1")},
                           "l7_ndvi_raw": A["ndvi_raw"][sel], "l7_ndmi_raw": A["ndmi_raw"][sel],
                           "l7_ndvi_jensen": A["ndvi"][sel], "l7_ndmi_jensen": A["ndmi"][sel],
                           "l8_ndvi": B["ndvi_raw"][sel], "l8_ndmi": B["ndmi_raw"][sel],
                           "vza_l7": va.astype("float32"), "vza_l8": vb.astype("float32"),
                           "xtrack_l7_km": ca.astype("float32"), "xtrack_l8_km": cb.astype("float32"),
                           "sun_elev_l7": rec["sun_elev_l7"], "sun_elev_l8": rec["sun_elev_l8"]})
        return rec, df
    except Exception as exc:  # noqa: BLE001
        rec["error"] = repr(exc)[:300]
        return rec, None


# --------------------------------------------------------------------------- candidate corrections
def fit_candidates(cal: pd.DataFrame) -> dict:
    """Fit local corrections on calibration pixels only (ordinary least squares, ETM+ -> OLI)."""
    fits = {}
    for ix in ("ndvi", "ndmi"):
        fits[f"local_index_linear_{ix}"] = np.polyfit(cal[f"l7_{ix}_raw"], cal[f"l8_{ix}"], 1).tolist()
        fits[f"local_offset_on_jensen_{ix}"] = float((cal[f"l8_{ix}"] - cal[f"l7_{ix}_jensen"]).groupby(cal.pair).mean().mean())
    for b in ("red", "nir", "swir1"):
        fits[f"local_band_linear_{b}"] = np.polyfit(cal[f"l7_{b}"], cal[f"l8_{b}"], 1).tolist()
    return fits


def apply_candidates(d: pd.DataFrame, fits: dict) -> dict[str, dict[str, np.ndarray]]:
    band = {b: np.polyval(fits[f"local_band_linear_{b}"], d[f"l7_{b}"]) for b in ("red", "nir", "swir1")}
    return {
        "raw": {"ndvi": d.l7_ndvi_raw.to_numpy(), "ndmi": d.l7_ndmi_raw.to_numpy()},
        "jensen": {"ndvi": d.l7_ndvi_jensen.to_numpy(), "ndmi": d.l7_ndmi_jensen.to_numpy()},
        "local_index_linear": {ix: np.polyval(fits[f"local_index_linear_{ix}"], d[f"l7_{ix}_raw"]) for ix in ("ndvi", "ndmi")},
        "jensen_plus_local_offset": {ix: d[f"l7_{ix}_jensen"].to_numpy() + fits[f"local_offset_on_jensen_{ix}"] for ix in ("ndvi", "ndmi")},
        "local_band_linear": {"ndvi": nd(band["nir"], band["red"]), "ndmi": nd(band["nir"], band["swir1"])},
    }


def pair_boot(diff: pd.Series, pair: pd.Series, n=1000, seed=0):
    pm = diff.groupby(pair).mean()
    rng = np.random.default_rng(seed)
    bs = [pm.iloc[rng.integers(0, len(pm), len(pm))].mean() for _ in range(n)]
    return float(pm.mean()), float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975)), int(len(pm))


def evaluate(px: pd.DataFrame, fits: dict) -> pd.DataFrame:
    sets = {"calibration(E+C,odd)": px[px.group.isin(CAL_GROUPS) & (px.year % 2 == 1)],
            "T:temporal(E+C,even)": px[px.group.isin(CAL_GROUPS) & (px.year % 2 == 0)],
            "G:geographic(NE,odd)": px[(px.group == "ne_dry") & (px.year % 2 == 1)],
            "GT:geo+temporal(NE,even)": px[(px.group == "ne_dry") & (px.year % 2 == 0)]}
    rows = []
    for sname, d in sets.items():
        if d.empty:
            continue
        cands = apply_candidates(d, fits)
        for cname, v in cands.items():
            for ix in ("ndvi", "ndmi"):
                diff = pd.Series(d[f"l8_{ix}"].to_numpy() - v[ix], index=d.index)
                m, lo, hi, npairs = pair_boot(diff, d.pair)
                rows.append({"set": sname, "candidate": cname, "index": ix, "pairs": npairs, "pixels": len(d),
                             "mean_bias_OLI_minus_corrected": round(m, 4), "ci95_lo": round(lo, 4), "ci95_hi": round(hi, 4),
                             "pixel_rmse": round(float(np.sqrt((diff ** 2).mean())), 4),
                             "pixel_mad": round(float((diff - diff.median()).abs().median() * 1.4826), 4)})
    return pd.DataFrame(rows)


def residual_strata(px: pd.DataFrame, fits: dict) -> pd.DataFrame:
    """Residual NDMI/NDVI bias after Jensen and after the reflectance-level local fit, on all VALIDATION pixels."""
    v = px[~(px.group.isin(CAL_GROUPS) & (px.year % 2 == 1))].copy()
    c = apply_candidates(v, fits)
    for cname in ("raw", "jensen", "local_band_linear", "jensen_plus_local_offset"):
        for ix in ("ndvi", "ndmi"):
            v[f"res_{cname}_{ix}"] = v[f"l8_{ix}"] - c[cname][ix]
    # bin by the MEAN of both sensors' raw values: binning on the target sensor alone induces
    # regression-to-the-mean residuals (noise in the binning variable) that look like magnitude dependence
    v["ndvi_bin"] = pd.cut((v.l8_ndvi + v.l7_ndvi_raw) / 2, [-1, 0.2, 0.3, 0.4, 0.5, 0.6, 1])
    v["ndmi_bin"] = pd.cut((v.l8_ndmi + v.l7_ndmi_raw) / 2, [-1, -0.2, -0.1, 0, 0.1, 0.2, 1])
    v["season"] = np.select([v.month.between(1, 5), v.month.between(6, 9)], ["dry_Jan-May", "monsoon_Jun-Sep"], "post-monsoon_Oct-Dec")
    v["dsun_bin"] = pd.cut(v.sun_elev_l8 - v.sun_elev_l7, [-30, -4, -1, 1, 4, 30])
    v["dvza_bin"] = pd.cut(v.vza_l8 - v.vza_l7, [-10, -4, -1, 1, 4, 10])
    v["era"] = np.where(v.year <= 2016, "2013-2016", "2017-2022 (L7 drift)")
    rows = []
    for by in ("ndvi_bin", "ndmi_bin", "season", "dsun_bin", "dvza_bin", "era", "group"):
        g = v.groupby([by], observed=True)
        for k, q in g:
            r = {"by": by, "level": str(k[0] if isinstance(k, tuple) else k), "pairs": q.pair.nunique(), "pixels": len(q)}
            for col in [c_ for c_ in q.columns if c_.startswith("res_")]:
                r[col.replace("res_", "")] = round(float(q.groupby("pair")[col].mean().mean()), 4)
            rows.append(r)
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs-per-region", type=int, default=30)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    for d in (OUT, INT, REP, FIG):
        d.mkdir(parents=True, exist_ok=True)
    cache = INT / "pair_pixels_v2.parquet"
    if cache.exists():
        px = pd.read_parquet(cache)
        recs = pd.read_csv(OUT / "pairs_v2.csv")
    else:
        dist = districts()
        client = pystac_client.Client.open(STAC)
        pairs = []
        for i, (lab, reg) in enumerate(GROUPS.items()):
            aoi = unary_union([dist[n] for n in CFG["regions"][reg]["districts"]])
            pairs += find_pairs(client, aoi, lab, a.pairs_per_region, seed=20261218 + i)
        with ThreadPoolExecutor(a.workers) as ex:
            res = list(ex.map(process, pairs))
        recs = pd.DataFrame([r for r, _ in res])
        recs.to_csv(OUT / "pairs_v2.csv", index=False)
        px = pd.concat([d for _, d in res if d is not None], ignore_index=True)
        px.to_parquet(cache)
    print(recs.groupby("group").agg(pairs=("id_l7", "size"), usable=("n_pixels", lambda s: int((s >= 50).sum())), pixels=("n_pixels", "sum")))
    cal = px[px.group.isin(CAL_GROUPS) & (px.year % 2 == 1)]
    fits = fit_candidates(cal)
    ev = evaluate(px, fits)
    ev.to_csv(OUT / "ndmi_harmonization_candidates.csv", index=False)
    rs = residual_strata(px, fits)
    rs.to_csv(OUT / "ndmi_residual_by_stratum.csv", index=False)
    (OUT / "local_fits_calibration_only.json").write_text(json.dumps(fits, indent=2), encoding="utf-8")
    # pair-level table for plots
    pm = px.groupby("pair").agg(group=("group", "first"), year=("year", "first"), month=("month", "first"),
                                raw_ndmi=("l8_ndmi", "mean"), n=("l8_ndmi", "size"))
    for cname, v in apply_candidates(px, fits).items():
        px[f"d_{cname}"] = px.l8_ndmi - v["ndmi"]
        pm[f"bias_{cname}"] = px.groupby("pair")[f"d_{cname}"].mean()
    pm.to_csv(OUT / "pair_level_ndmi_bias.csv")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(14, 4.2))
    cols = ["bias_raw", "bias_jensen", "bias_local_band_linear"]
    for c_, lab in zip(cols, ["raw", "Jensen 2026", "local band-level (cal. only)"]):
        ax[0].scatter(pm.year + pm.month / 12, pm[c_], s=12, label=lab)
    ax[0].axhline(0, c="k", lw=0.6)
    ax[0].set_ylabel("pair mean NDMI bias (OLI - corrected ETM+)")
    ax[0].set_xlabel("acquisition date")
    ax[0].legend(fontsize=7)
    for c_, lab in zip(cols, ["raw", "Jensen", "local band"]):
        ax[1].scatter(pm.month, pm[c_], s=12, label=lab)
    ax[1].axhline(0, c="k", lw=0.6)
    ax[1].set_xlabel("month")
    sub = ev[(ev["index"] == "ndmi")]
    for i, s in enumerate(sub.set.unique()):
        q = sub[sub.set == s]
        ax[2].errorbar(np.arange(len(q)) + i * 0.15, q.mean_bias_OLI_minus_corrected,
                       yerr=[q.mean_bias_OLI_minus_corrected - q.ci95_lo, q.ci95_hi - q.mean_bias_OLI_minus_corrected],
                       fmt="o", ms=4, label=s)
    ax[2].set_xticks(np.arange(len(q)))
    ax[2].set_xticklabels(q.candidate, rotation=35, ha="right", fontsize=7)
    ax[2].axhline(0, c="k", lw=0.6)
    ax[2].legend(fontsize=6)
    ax[2].set_title("NDMI bias by validation set (pair bootstrap 95% CI)", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "ndmi_harmonization_validation.png", dpi=160)
    write_manifest(OUT / "ndmi_validation_manifest.json", artefact="ndmi_harmonization_validation",
                   sources=[{"name": "Landsat C2 L2 via Planetary Computer", "identifier": "landsat-c2-l2", "access_date": str(date.today())},
                            {"name": "Jensen et al. 2026", "doi": "10.1088/1748-9326/aec6b3", "coefficients": {"INDEX_P3": str(INDEX_P3), "BAND_P3": str(BAND_P3)}}],
                   parameters=vars(a) | {"calibration": "Eastern+Central Dry, odd years", "thinning": 3, "max_px": MAX_PX},
                   outputs=[OUT / "ndmi_harmonization_candidates.csv", OUT / "ndmi_residual_by_stratum.csv",
                            OUT / "local_fits_calibration_only.json"],
                   notes="Pixel-level pair data are cached (git-ignored) in data/intermediate/harmonization_v2.")
    print(ev.to_string())
    print(rs.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
