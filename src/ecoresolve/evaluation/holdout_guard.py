"""Access guard for the single Phase-4 geographic confirmation (research/phase4_protocol.md, configs/phase4_manifest.json).

Every network request of the Phase-4 extraction is passed through `Allowlist.check` *before* it is issued. A request is
allowed only if
- its source is one of the frozen sources,
- its bounding box lies inside exactly one allowlisted HELD-OUT cell box, expanded by the source's frozen margin
  (Landsat / GLCLUC / MODIS: 0.02 deg; rainfall windows: 0.55 deg, because the frozen cluster rule reads a 2 x 2 deg
  rainfall window around the cell centre),
- it does not intersect any forbidden box (Karnataka state envelope, every international development cell),
- its dates lie inside the source's frozen window (never on or after 2023-01-01).
Anything else raises AccessDenied. The guard never widens itself: the allowlist is read from the committed manifest.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd


class AccessDenied(PermissionError):
    """A request outside the frozen Phase-4 exception."""


Box = tuple[float, float, float, float]   # lon0, lat0, lon1, lat1


def _inside(inner: Box, outer: Box) -> bool:
    return inner[0] >= outer[0] and inner[1] >= outer[1] and inner[2] <= outer[2] and inner[3] <= outer[3]


def _intersects(a: Box, b: Box) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _expand(b: Box, m: float) -> Box:
    return (b[0] - m, b[1] - m, b[2] + m, b[3] + m)


@dataclass(frozen=True)
class Allowlist:
    cells: dict[str, Box]
    sources: dict[str, dict]                      # name -> {"start": iso, "end": iso, "margin_deg": float}
    forbidden: list[tuple[str, Box]] = field(default_factory=list)
    hard_end: str = "2022-12-31"

    @classmethod
    def from_manifest(cls, path: str | Path) -> "Allowlist":
        m = json.loads(Path(path).read_text(encoding="utf-8"))
        a = m["access_exception"]
        cells = {c["cell_id"]: tuple(float(v) for v in c["bounds_lonlat"]) for c in a["allowlisted_cells"]}
        forb = [(f["name"], tuple(float(v) for v in f["bounds_lonlat"])) for f in a["forbidden_boxes"]]
        return cls(cells=cells, sources=a["sources"], forbidden=forb, hard_end=a["hard_end"])

    def check_cell(self, cell_id: str) -> None:
        if cell_id not in self.cells:
            raise AccessDenied(f"cell not allowlisted: {cell_id}")

    def check(self, source: str, bbox: Box, start: str | None = None, end: str | None = None) -> str:
        """Return the allowlisted cell containing the request; raise AccessDenied otherwise."""
        if source not in self.sources:
            raise AccessDenied(f"source not allowlisted: {source}")
        s = self.sources[source]
        bbox = tuple(float(v) for v in bbox)
        if not (bbox[0] <= bbox[2] and bbox[1] <= bbox[3]):
            raise AccessDenied(f"malformed bbox {bbox}")
        for name, fb in self.forbidden:
            if _intersects(bbox, fb):
                raise AccessDenied(f"{source} request intersects forbidden area {name}: {bbox}")
        hits = [c for c, cb in self.cells.items() if _inside(bbox, _expand(cb, float(s["margin_deg"])))]
        if len(hits) != 1:
            raise AccessDenied(f"{source} bbox {bbox} not inside exactly one allowlisted cell (matches: {hits})")
        hard = pd.Timestamp(self.hard_end)
        for d, lim, op in ((start, s.get("start"), "start"), (end, s.get("end"), "end")):
            if d is None:
                continue
            t = pd.Timestamp(d)
            if t > hard:
                raise AccessDenied(f"{source} {op} {d} after hard end {self.hard_end}")
            if lim is not None and ((op == "start" and t < pd.Timestamp(s["start"])) or (op == "end" and t > pd.Timestamp(s["end"]))):
                raise AccessDenied(f"{source} {op} {d} outside frozen window {s.get('start')}..{s.get('end')}")
        if end is None and source in ("landsat", "modis_fire", "chirps", "era5"):
            raise AccessDenied(f"{source} request without an end date")
        return hits[0]
