"""Area-of-interest management based on geoBoundaries ADM2 (ODbL 1.0) district polygons."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from shapely import contains_xy
from shapely.geometry import shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_BOUNDARIES = ROOT / "data" / "raw" / "boundaries" / "geoBoundaries-IND-ADM2_simplified.geojson"

# Study-design groups (configs/study_regions.json is the source of truth; duplicated here only as
# a fallback for tests). geoBoundaries spellings: 'Tumkur' (=Tumakuru), 'Chikmagalur', 'Shimoga'.
PILOT = ["Kolar", "Chikkaballapura", "Tumkur", "Chitradurga"]


def load_districts(names: list[str], path: str | Path = DEFAULT_BOUNDARIES) -> dict:
    g = json.loads(Path(path).read_text(encoding="utf-8"))
    found = {f["properties"]["shapeName"]: shape(f["geometry"]) for f in g["features"]
             if f["properties"]["shapeName"] in names}
    missing = set(names) - set(found)
    if missing:
        raise KeyError(f"districts not found in boundary file: {sorted(missing)}")
    return found


def union_bounds(geoms, pad: float = 0.0) -> tuple[float, float, float, float]:
    minx, miny, maxx, maxy = unary_union(list(geoms)).bounds
    return minx - pad, miny - pad, maxx + pad, maxy + pad


def cell_centre_mask(geom, transform, shape_hw: tuple[int, int]) -> np.ndarray:
    """Boolean mask of grid cells whose centre lies inside ``geom`` (geographic grid)."""
    h, w = shape_hw
    cols, rows = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    xs = transform.c + cols * transform.a + rows * transform.b
    ys = transform.f + cols * transform.d + rows * transform.e
    return contains_xy(geom, xs, ys)
