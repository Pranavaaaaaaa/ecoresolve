"""Phase 8: independent projection fixture for the browser map-geometry tests (test-only; not shipped).

Projects graticule intersections and block centres from longitude/latitude to UTM 43N (EPSG:32643) with pyproj,
independently of the app's data build, and writes app/e2e/fixtures/projection_points.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
T = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
base = json.loads((ROOT / "app/data/base.json").read_text(encoding="utf-8"))
mer = sorted(g["value"] for g in base["graticule"] if g["kind"] == "meridian")
par = sorted(g["value"] for g in base["graticule"] if g["kind"] == "parallel")
pts = []
for lon in mer[1:-1]:
    for lat in par[1:-1]:
        x, y = T.transform(lon, lat)
        pts.append({"lon": lon, "lat": lat, "x": x, "y": y})
cent = []
for b in base["blocks"]:
    x, y = T.transform(*b["centroid_lonlat"])
    cent.append({"id": b["id"], "lon": b["centroid_lonlat"][0], "lat": b["centroid_lonlat"][1], "x": x, "y": y,
                 "dx_vs_bundle_m": x - b["centroid_utm"][0], "dy_vs_bundle_m": y - b["centroid_utm"][1]})
out = {"crs": "EPSG:32643", "tool": "pyproj " + __import__("pyproj").__version__, "graticule_intersections": pts, "block_centres": cent,
       "max_centre_offset_m": max(max(abs(c["dx_vs_bundle_m"]), abs(c["dy_vs_bundle_m"])) for c in cent)}
(ROOT / "app/e2e/fixtures/projection_points.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(len(pts), "intersections;", len(cent), "centres; max centre offset vs bundle (m):", round(out["max_centre_offset_m"], 2))
