"""Phase 5 preflight (before any proximity score or ranking): metadata, registration, aggregation, missingness, ties,
class definitions and lock intersections. Writes the aligned 30 m design grids used by the frozen run.

Computes NO crop-tree proximity value and NO per-block crop or tree statistic. Pooled (all-block) class shares and
validity counts only.

Outputs:
  data/intermediate/phase5/grids_{block}.npz       aligned 64 x 64 codes: glcluc2020, wc2020, wc2021 (+ modal shares)
  data/processed/phase5/preflight.json              everything below
  data/processed/phase5/footprints.csv              block footprints (UTM + lon/lat), lock distances
Usage: python scripts/phase5_preflight.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import box, shape
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase5_acquire as A  # noqa: E402
from ecoresolve.planning import survey as SV  # noqa: E402

INT = ROOT / "data" / "intermediate" / "phase5"
PROC = ROOT / "data" / "processed" / "phase5"
BENCH = ROOT / "data" / "intermediate" / "benchmark"
TO_LL = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def cached_glcluc2020(bid: str):
    z = np.load(BENCH / f"block_{bid}.npz", allow_pickle=False)
    ep = list(z["glcluc_epochs"])
    return z["glcluc"][ep.index(2020)], float(z["x0"]), float(z["y1"])


def glcluc_nearest(native, tr, x0, y1):
    """Same nearest rule as the Phase-2 block builder (pixel centre -> containing native pixel)."""
    px = x0 + 15 + 30 * np.arange(64)
    py = y1 - 15 - 30 * np.arange(64)
    PX, PY = np.meshgrid(px, py)
    lo, la = TO_LL.transform(PX, PY)
    c = np.floor((lo - tr[2]) / tr[0]).astype(int)
    r = np.floor((la - tr[5]) / tr[4]).astype(int)
    ok = (r >= 0) & (r < native.shape[0]) & (c >= 0) & (c < native.shape[1])
    out = np.full((64, 64), 255, np.uint8)
    out[ok] = native[r[ok], c[ok]]
    return out, int((~ok).sum())


def locked_polygons():
    split = json.loads((ROOT / "configs" / "phase2c_split_manifest.json").read_text(encoding="utf-8"))
    gj = json.loads((ROOT / "data/raw/boundaries/geoBoundaries-IND-ADM2_simplified.geojson").read_text(encoding="utf-8"))
    names = {d: r for r, v in split["locked_regions"].items() for d in v["districts"]}
    out = {}
    for f in gj["features"]:
        n = f["properties"].get("shapeName")
        if n in names:
            out[n] = (names[n], shape(f["geometry"]))
    return out, sorted(set(names) - set(out))


def main() -> int:
    b = A.blocks()
    pre = {"products": {}, "registration": {}, "aggregation": {}, "locks": {}, "class_definitions": {}}
    # ---------------------------------------------------------------- source metadata
    meta = {}
    for prod in ("wc2020", "wc2021"):
        items, crs, px = set(), set(), set()
        for bid in b.block_id:
            z = np.load(INT / f"{prod}_{bid}.npz", allow_pickle=False)
            items |= set(z["items"].tolist())
            crs.add(str(z["crs"]))
            t = z["transform"]
            px.add((round(float(t[0]), 12), round(float(t[4]), 12)))
            assert str(z["version"]) == A.ALLOWED[prod]
        meta[prod] = {"items": sorted(items), "crs": sorted(crs), "pixel_deg": sorted(px)}
    pre["products"] = {
        "glcluc2020": {"name": "GLAD GLCLUC 2000-2020 v2, 2020 map", "tile": "20N_070E", "url": A.GLCLUC_URL,
                       "native": "0.00025 deg (~27.6 m) EPSG:4326", "licence": "CC BY 4.0",
                       "source_date": "map year 2020; cropland layer from the 2016-2019 four-year epoch (GLAD: 'cropland mapping "
                                      "was performed for two four-year epochs, 2000-2003 and 2016-2019'; a pixel is cropland if a "
                                      "growing crop was detected in any year of the interval); tree height ~2020",
                       "grid_source": "cached Phase-2 block grids data/intermediate/benchmark/block_*.npz (nearest pixel-centre lookup)"},
        "wc2020": {"name": "ESA WorldCover 2020 v100", "native": "~10 m (0.0000833 deg) EPSG:4326", "licence": "CC BY 4.0",
                   "source_date": "2020 (Sentinel-1/2 of 2020)", **meta["wc2020"]},
        "wc2021": {"name": "ESA WorldCover 2021 v200 (descriptive stress test only)", "native": "~10 m EPSG:4326",
                   "licence": "CC BY 4.0", "source_date": "2021; different algorithm version from v100: differences mix real "
                   "change and algorithm change (ESA data-access page)", **meta["wc2021"]},
    }
    pre["class_definitions"] = {
        "glcluc_tree": "codes 27-48 = terra-firma trees 5 m ... >25 m (legend.xlsx rows 27-48); 25-26 (3-4 m) excluded; "
                       "wetland trees 125-148 excluded (not terrestrial)",
        "glcluc_crop": "244 cropland",
        "glcluc_invalid": "255 no data and every 'not used' value",
        "wc_tree": "10 tree cover (a different class definition from GLCLUC >= 5 m trees; not forced equivalent)",
        "wc_crop": "40 cropland",
        "wc_invalid": "0 no data; aggregated TIE (254) = unresolved modal tie -> unknown",
        "excluded_from_crop": "water, built-up, wetland, grass, shrub, bare, snow, moss, short vegetation are never crop",
    }
    # ---------------------------------------------------------------- registration check (GLCLUC)
    for bid in ("B00", "X00"):
        f = INT / f"glcluc2020_native_{bid}.npz"
        z = np.load(f)
        cached, x0, y1 = cached_glcluc2020(bid)
        fresh, outside = glcluc_nearest(z["data"], z["transform"], x0, y1)
        pre["registration"][bid] = {"pixels": 4096, "identical": int((fresh == cached).sum()), "outside_window": outside}
    # ---------------------------------------------------------------- aggregate WorldCover to the block grid
    pooled = {p: {} for p in ("glcluc2020", "wc2020", "wc2021")}
    agg = {"tie_cells": {}, "missing_cells": {}, "mixed_cells_modal_share_lt_1": {}, "modal_share_quantiles": {}}
    shares_all = {"wc2020": [], "wc2021": []}
    fp_rows = []
    for r in b.itertuples():
        g, x0, y1 = cached_glcluc2020(r.block_id)
        assert (x0, y1) == (r.x0, r.y1), "block origin mismatch"
        out = {"glcluc2020": g}
        for prod in ("wc2020", "wc2021"):
            z = np.load(INT / f"{prod}_{r.block_id}.npz", allow_pickle=False)
            codes, share, nod = SV.modal_aggregate(z["data"], tuple(z["transform"]), r.x0, r.y1, TO_LL.transform)
            out[prod], out[prod + "_modal_share"], out[prod + "_nodata_share"] = codes, share, nod
            agg["tie_cells"][prod] = agg["tie_cells"].get(prod, 0) + int((codes == SV.TIE).sum())
            agg["missing_cells"][prod] = agg["missing_cells"].get(prod, 0) + int((codes == SV.MISSING).sum())
            agg["mixed_cells_modal_share_lt_1"][prod] = agg["mixed_cells_modal_share_lt_1"].get(prod, 0) + int(
                ((share < 1) & (codes != SV.MISSING)).sum())
            shares_all[prod].append(share[codes != SV.MISSING])
        np.savez_compressed(INT / f"grids_{r.block_id}.npz", **out, x0=r.x0, y1=r.y1)
        for prod, prodkey in (("glcluc2020", "glcluc"), ("wc2020", "worldcover"), ("wc2021", "worldcover")):
            cat = SV.category(out[prod], prodkey)
            for k, v in zip(*np.unique(cat, return_counts=True)):
                pooled[prod][k] = pooled[prod].get(k, 0) + int(v)
        lo, la = TO_LL.transform([r.x0, r.x0 + 1920, r.x0, r.x0 + 1920], [r.y1, r.y1, r.y1 - 1920, r.y1 - 1920])
        fp_rows.append({"block_id": r.block_id, "district": r.district, "x0_utm43n": r.x0, "y1_utm43n": r.y1,
                        "lon_min": min(lo), "lat_min": min(la), "lon_max": max(lo), "lat_max": max(la)})
    for prod in shares_all:
        s = np.concatenate(shares_all[prod])
        agg["modal_share_quantiles"][prod] = {q: float(np.quantile(s, q)) for q in (0.05, 0.25, 0.5)}
    agg["method"] = ("30 x 30 equally spaced sample points per 30 m cell (1 m spacing) -> containing native 10 m pixel; "
                     "modal class by point count = area weights at 1 m sampling; exact tie of the two largest counts -> "
                     "unknown; any nodata -> missing")
    agg["pre_freeze_note"] = ("a first pass with 10 x 10 points (3 m) produced 548 (2020) / 606 (2021) tie cells from count "
                              "quantisation and left 8/31 blocks >= 90% common support; the sampling was refined to 1 m "
                              "BEFORE any proximity score was computed (support is a validity statistic, not a score)")
    pre["aggregation"] = agg
    pre["pooled_category_cells_all_31_blocks"] = pooled
    # ---------------------------------------------------------------- locks
    polys, missing = locked_polygons()
    fp = pd.DataFrame(fp_rows)
    d = []
    for r in fp.itertuples():
        bx = box(r.lon_min - A.MARGIN_DEG, r.lat_min - A.MARGIN_DEG, r.lon_max + A.MARGIN_DEG, r.lat_max + A.MARGIN_DEG)
        to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True).transform
        bu = transform(to_utm, bx)
        dist = {n: transform(to_utm, p).distance(bu) / 1000 for n, (reg, p) in polys.items()}
        n = min(dist, key=dist.get)
        d.append({"read_box_intersects_locked": any(v == 0 for v in dist.values()), "nearest_locked_district": n,
                  "nearest_locked_region": polys[n][0], "read_box_distance_km": round(dist[n], 2)})
    fp = pd.concat([fp, pd.DataFrame(d)], axis=1)
    fp.to_csv(PROC / "footprints.csv", index=False)
    pre["locks"] = {"locked_districts_missing_from_boundaries": missing,
                    "read_boxes_intersecting_locked_districts": int(fp.read_box_intersects_locked.sum()),
                    "min_read_box_distance_km": float(fp.read_box_distance_km.min()),
                    "closest": fp.sort_values("read_box_distance_km").iloc[0][["block_id", "nearest_locked_district",
                                                                                 "read_box_distance_km"]].to_dict(),
                    "x11_rule": "X11 stays a development block; Raichur pixels within 10 km of X11 remain excluded from final "
                                "testing (D-031); Phase 5 reads only inside X11's own footprint + 250 m",
                    "temporal": "no Landsat outcome after 2022-12 is used; land-cover maps 2020/2021 are cross-sectional "
                                "design inputs, never historical cohorts"}
    pre["fingerprints"] = {p.name: sha(p) for p in sorted(INT.glob("wc20*_*.npz"))}
    pre["fingerprints"].update({f"block_{bid}.npz": sha(BENCH / f"block_{bid}.npz") for bid in b.block_id})
    pre["fingerprints"]["glcluc_legend.xlsx"] = sha(ROOT / "data/raw/glcluc/legend.xlsx")
    (PROC / "preflight.json").write_text(json.dumps(pre, indent=1, default=str))
    print(json.dumps({k: pre[k] for k in ("registration", "aggregation", "locks")}, indent=1, default=str))
    print(json.dumps(pre["pooled_category_cells_all_31_blocks"], indent=0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
