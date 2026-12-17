"""Regional evaluation of Landsat cross-sensor harmonisation with one-day near-coincident pairs.

Design mirrors Jensen et al. (2026): pixel pairs from acquisitions ONE day apart in the side-lap of
adjacent WRS-2 paths (here paths 143/144 over Kolar-Chikkaballapura), so surface change between the two
acquisitions is small. Pair types: ETM+ vs OLI (2013-2022), TM vs ETM+ (2000-2011), OLI vs OLI-2 (2021-).

For every pair we read both scenes onto the same EPSG:32643 30 m grid over the side-lap/pilot
intersection, keep pixels clear and unsaturated in both, thin them to every 3rd row/column (~90 m) to
reduce spatial autocorrelation, and compute per-pair statistics of the difference
(target-scale sensor minus source sensor) for NDVI and NDMI before and after harmonisation.

Leakage control for locally fitted alternatives: pairs are split by acquisition YEAR parity
(odd = calibration, even = evaluation); local fits use calibration pairs only and are reported
as a diagnostic, not adopted, unless the PI approves (DECISIONS D-012).

Outputs: data/processed/harmonization/pairs.csv, pair_pixels.parquet (thinned), summary json,
figures/harmonization_*.png, manifest.
Usage: python scripts/harmonization_diagnostics.py [--max-pairs-per-type 25] [--workers 8]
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
from shapely.ops import transform as shp_transform

import ecoresolve  # noqa: F401  (PROJ data fix)
from ecoresolve.geospatial import load_districts, union_bounds
from ecoresolve.landsat.extract import RES, Grid, read_scene_block
from ecoresolve.landsat.harmonize import HARMONIZATION_SOURCE, sensor_of
from ecoresolve.provenance import write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "harmonization"
REP = ROOT / "reports" / "harmonization"
FIG = ROOT / "figures"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
PAIR_TYPES = {("landsat-7", "landsat-8"): "ETM+_vs_OLI", ("landsat-5", "landsat-7"): "TM_vs_ETM+",
              ("landsat-8", "landsat-9"): "OLI_vs_OLI-2"}
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
MAX_BLOCK_PX = 400  # cap the pair window (12 km) to bound download volume


def find_pairs(client, aoi_ll, max_per_type: int, seed: int = 0) -> list[dict]:
    items = list(client.search(collections=["landsat-c2-l2"], bbox=list(aoi_ll.bounds), datetime="2000-01-01/2025-12-31",
                               query={"eo:cloud_cover": {"lte": 40},
                                      "platform": {"in": ["landsat-5", "landsat-7", "landsat-8", "landsat-9"]}}).items())
    print(f"{len(items)} candidate scenes")
    by_plat = {}
    for it in items:
        by_plat.setdefault(it.properties["platform"], []).append(it)
    rng = np.random.default_rng(seed)
    pairs = []
    for (pa, pb), label in PAIR_TYPES.items():
        cand = []
        for a in by_plat.get(pa, []):
            for b in by_plat.get(pb, []):
                dt = abs((a.datetime - b.datetime).total_seconds()) / 86400
                if dt > 1.5 or dt < 0.5:  # one day apart (same-day pairs do not occur between these phasings)
                    continue
                inter = shape(a.geometry).intersection(shape(b.geometry)).intersection(aoi_ll)
                if inter.area < 0.01:  # ~>100 km2
                    continue
                cand.append({"type": label, "a": a, "b": b, "dt_days": round(dt, 2), "geom": inter,
                             "year": min(a.datetime.year, b.datetime.year)})
        idx = rng.permutation(len(cand))[:max_per_type]
        pairs += [cand[i] for i in idx]
        print(f"{label}: {len(cand)} one-day pairs with overlap; using {min(len(cand), max_per_type)}")
    return pairs


def grid_for(geom_ll) -> Grid:
    g = shp_transform(lambda x, y: TO_UTM.transform(x, y), geom_ll)
    minx, miny, maxx, maxy = g.bounds
    w = min(int((maxx - minx) // RES), MAX_BLOCK_PX)
    h = min(int((maxy - miny) // RES), MAX_BLOCK_PX)
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    return Grid(x0=float(np.floor((cx - w * RES / 2) / RES) * RES), y1=float(np.ceil((cy + h * RES / 2) / RES) * RES),
                width=w, height=h)


def process_pair(p: dict) -> tuple[dict, pd.DataFrame | None]:
    rec = {"type": p["type"], "id_a": p["a"].id, "id_b": p["b"].id, "date_a": p["a"].datetime.date(),
           "date_b": p["b"].datetime.date(), "dt_days": p["dt_days"], "year": p["year"],
           "month": p["a"].datetime.month, "n_pixels": 0, "error": ""}
    try:
        grid = grid_for(p["geom"])
        A = {m: read_scene_block(p["a"], grid, method=m) for m in ("jensen_p3", "jensen_lin")}
        if A["jensen_p3"]["n_clear"] == 0:
            return rec, None
        B = read_scene_block(p["b"], grid, method="jensen_p3")
        if B["n_clear"] == 0:
            return rec, None
        both = A["jensen_p3"]["valid"] & B["valid"]
        thin = np.zeros_like(both)
        thin[::3, ::3] = True
        sel = both & thin
        rec["n_pixels"] = int(sel.sum())
        if sel.sum() < 50:
            return rec, None
        df = pd.DataFrame({
            "pair": f"{p['a'].id}|{p['b'].id}", "type": p["type"], "year": p["year"], "month": rec["month"],
            "a_ndvi_raw": A["jensen_p3"]["ndvi_raw"][sel], "a_ndmi_raw": A["jensen_p3"]["ndmi_raw"][sel],
            "a_ndvi_p3": A["jensen_p3"]["ndvi"][sel], "a_ndmi_p3": A["jensen_p3"]["ndmi"][sel],
            "a_ndvi_lin": A["jensen_lin"]["ndvi"][sel], "a_ndmi_lin": A["jensen_lin"]["ndmi"][sel],
            "b_ndvi": B["ndvi"][sel], "b_ndmi": B["ndmi"][sel],
            "b_ndvi_raw": B["ndvi_raw"][sel], "b_ndmi_raw": B["ndmi_raw"][sel]})
        return rec, df
    except Exception as exc:
        rec["error"] = repr(exc)[:300]
        return rec, None


def stats(d: pd.Series) -> dict:
    d = d.dropna()
    return {"n": int(len(d)), "mean_diff": float(d.mean()), "median_diff": float(d.median()),
            "rmse": float(np.sqrt((d ** 2).mean())), "mae": float(d.abs().mean())}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-pairs-per-type", type=int, default=25)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    for d in (OUT, REP, FIG):
        d.mkdir(parents=True, exist_ok=True)
    geoms = load_districts(["Kolar", "Chikkaballapura"])
    aoi = box(*union_bounds(geoms.values()))
    client = pystac_client.Client.open(STAC)
    pairs = find_pairs(client, aoi, args.max_pairs_per_type)
    with ThreadPoolExecutor(args.workers) as ex:
        res = list(ex.map(process_pair, pairs))
    recs = pd.DataFrame([r for r, _ in res])
    recs.to_csv(OUT / "pairs.csv", index=False)
    px = pd.concat([d for _, d in res if d is not None], ignore_index=True)
    px.to_parquet(OUT / "pair_pixels.parquet")
    print(recs.groupby("type").agg(pairs=("id_a", "size"), usable=("n_pixels", lambda s: int((s >= 50).sum())),
                                   pixels=("n_pixels", "sum")))

    # Per-pixel differences: b (target sensor) - a (source sensor, harmonised or not).
    # For ETM+_vs_OLI and TM_vs_ETM+, 'a' is the older sensor. For TM_vs_ETM+ both are pre-OLI: after
    # harmonising BOTH to OLI scale, differences should stay near zero if TM ~ ETM+.
    summary = {"source": HARMONIZATION_SOURCE, "pairing": "1-day side-lap pairs, both pixels clear & unsaturated, thinned 3x3",
               "types": {}}
    for t, g in px.groupby("type"):
        s = {"pairs_used": int(g.pair.nunique()), "pixels": int(len(g)),
             "ndvi_raw": stats(g.b_ndvi_raw - g.a_ndvi_raw), "ndmi_raw": stats(g.b_ndmi_raw - g.a_ndmi_raw)}
        if t == "ETM+_vs_OLI":
            s["ndvi_jensen_p3"] = stats(g.b_ndvi - g.a_ndvi_p3)
            s["ndmi_jensen_bandp3"] = stats(g.b_ndmi - g.a_ndmi_p3)
            s["ndvi_jensen_lin"] = stats(g.b_ndvi - g.a_ndvi_lin)
            s["ndmi_jensen_bandlin"] = stats(g.b_ndmi - g.a_ndmi_lin)
            # pair-level (cluster) view: distribution of per-pair mean differences
            pm = g.groupby("pair").apply(lambda q: pd.Series({
                "raw_ndvi": (q.b_ndvi_raw - q.a_ndvi_raw).mean(), "p3_ndvi": (q.b_ndvi - q.a_ndvi_p3).mean(),
                "raw_ndmi": (q.b_ndmi_raw - q.a_ndmi_raw).mean(), "p3_ndmi": (q.b_ndmi - q.a_ndmi_p3).mean(),
                "month": q.month.iloc[0], "year": q.year.iloc[0]}), include_groups=False)
            pm.to_csv(OUT / "etm_oli_pair_means.csv")
            s["pair_mean_diff_quantiles"] = pm[["raw_ndvi", "p3_ndvi", "raw_ndmi", "p3_ndmi"]].quantile([0.1, 0.5, 0.9]).round(4).to_dict()
            s["dry_season_JanMay"] = {"ndvi_raw": stats((g.b_ndvi_raw - g.a_ndvi_raw)[g.month <= 5]),
                                      "ndvi_p3": stats((g.b_ndvi - g.a_ndvi_p3)[g.month <= 5]),
                                      "ndmi_raw": stats((g.b_ndmi_raw - g.a_ndmi_raw)[g.month <= 5]),
                                      "ndmi_p3": stats((g.b_ndmi - g.a_ndmi_p3)[g.month <= 5])}
            # local diagnostic fit (calibration = odd years only), evaluated on even years
            cal, ev = g[g.year % 2 == 1], g[g.year % 2 == 0]
            loc = {}
            for ix in ("ndvi", "ndmi"):
                if len(cal) > 100 and len(ev) > 100:
                    c = np.polyfit(cal[f"a_{ix}_raw"], cal[f"b_{ix}"], 1)
                    pred = np.polyval(c, ev[f"a_{ix}_raw"])
                    loc[ix] = {"coef_slope_intercept": [float(c[0]), float(c[1])], "cal_pairs": int(cal.pair.nunique()),
                               "eval_pairs": int(ev.pair.nunique()), "eval_local": stats(ev[f"b_{ix}"] - pred),
                               "eval_raw": stats(ev[f"b_{ix}"] - ev[f"a_{ix}_raw"]),
                               "eval_jensen": stats(ev[f"b_{ix}"] - ev[f"a_{ix}_p3"])}
            s["local_linear_fit_diagnostic"] = loc or "insufficient pairs in one parity group"
        summary["types"][t] = s
    (REP / "harmonization_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    g = px[px.type == "ETM+_vs_OLI"]
    if len(g):
        fig, axes = plt.subplots(2, 3, figsize=(13, 8))
        for r, ix in enumerate(("ndvi", "ndmi")):
            for c, (col, lab) in enumerate(((f"a_{ix}_raw", "ETM+ raw"), (f"a_{ix}_p3", "ETM+ Jensen P3"))):
                ax = axes[r, c]
                ax.hexbin(g[col], g[f"b_{ix}"], gridsize=80, bins="log", cmap="viridis", mincnt=1)
                lo, hi = np.nanpercentile(g[f"b_{ix}"], [0.5, 99.5])
                ax.plot([lo, hi], [lo, hi], "r-", lw=0.8)
                ax.set_xlabel(f"{lab} {ix.upper()}")
                ax.set_ylabel(f"OLI {ix.upper()} (1 day apart)")
            ax = axes[r, 2]
            ax.hist(g[f"b_{ix}"] - g[f"a_{ix}_raw"], bins=120, range=(-0.3, 0.3), alpha=0.5, label="raw")
            ax.hist(g[f"b_{ix}"] - g[f"a_{ix}_p3"], bins=120, range=(-0.3, 0.3), alpha=0.5, label="Jensen P3")
            ax.axvline(0, color="k", lw=0.6)
            ax.set_xlabel(f"OLI - ETM+ {ix.upper()}")
            ax.legend(fontsize=8)
        fig.suptitle("ETM+ vs OLI one-day side-lap pairs, Kolar-Chikkaballapura (thinned 90 m)", fontsize=10)
        fig.tight_layout()
        fig.savefig(FIG / "harmonization_etm_oli_pairs.png", dpi=170)
    write_manifest(REP / "harmonization_manifest.json", artefact="harmonization_diagnostics",
                   sources=[{"name": "Landsat C2 L2 via Planetary Computer", "identifier": "landsat-c2-l2",
                             "native_resolution": "30 m", "licence": "USGS public domain", "access_date": str(date.today())},
                            {"name": "Jensen et al. 2026 Table 1", "doi": "10.1088/1748-9326/aec6b3"}],
                   parameters=vars(args) | {"scene_cloud_max": 40, "pair_dt_days": [0.5, 1.5], "thinning": 3},
                   outputs=[OUT / "pairs.csv", OUT / "pair_pixels.parquet", REP / "harmonization_summary.json"],
                   notes="Diagnostic only; local fits not adopted.")
    print(json.dumps(summary, indent=1, default=str)[:5000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
