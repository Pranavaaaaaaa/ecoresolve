"""Read Landsat C2 L2 scenes onto a FIXED target grid so pixel identities are stable across scenes.

The pilot area straddles UTM zones 43N/44N (WRS-2 paths 143/144 are delivered in different zones),
so every scene is warped (nearest neighbour, no value interpolation) onto a common EPSG:32643 30 m
grid. Nearest-neighbour regridding between zones can shift samples by up to ~half a pixel (<=15 m);
this is documented as a geolocation limitation.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import planetary_computer as pc
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT

from .harmonize import harmonize_scene_indices
from .qa import clear_mask, radsat_mask, reflectance

TARGET_CRS = "EPSG:32643"
RES = 30.0
GDAL_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="3",
                CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF")


@dataclass(frozen=True)
class Grid:
    """A block grid in EPSG:32643; (x0, y1) is the top-left corner in metres."""
    x0: float
    y1: float
    width: int
    height: int

    @property
    def transform(self):
        return from_origin(self.x0, self.y1, RES, RES)

    @property
    def bounds(self):
        return (self.x0, self.y1 - self.height * RES, self.x0 + self.width * RES, self.y1)


def _read(href: str, grid: Grid, fill: int, crs: str = TARGET_CRS) -> np.ndarray:
    with rasterio.open(pc.sign(href)) as src:
        with WarpedVRT(src, crs=crs, transform=grid.transform, width=grid.width, height=grid.height,
                       resampling=Resampling.nearest, src_nodata=src.nodata if src.nodata is not None else fill,
                       nodata=fill) as vrt:
            return vrt.read(1)


def read_scene_block(item, grid: Grid, method: str = "jensen_p3", crs: str = TARGET_CRS) -> dict | None:
    """Return dict with masks and raw/harmonised NDVI/NDMI on the grid, or None if nothing is clear.

    QA_PIXEL is read first; spectral bands are fetched only if at least one pixel is clear. ``crs`` is the grid's CRS
    (default EPSG:32643, Karnataka); Phase 3 passes the UTM zone of each international cell.
    """
    platform = item.properties["platform"]
    with rasterio.Env(**GDAL_ENV):
        qa = _read(item.assets["qa_pixel"].href, grid, fill=1, crs=crs)  # fill bit set outside the scene
        ok = clear_mask(qa)
        if not ok.any():
            return {"n_clear": 0}
        rs = _read(item.assets["qa_radsat"].href, grid, fill=0, crs=crs)
        ok &= radsat_mask(rs, platform)
        dn = {b: _read(item.assets[a].href, grid, fill=0, crs=crs) for b, a in
              (("red", "red"), ("nir", "nir08"), ("swir1", "swir16"))}
    sr = {b: reflectance(v) for b, v in dn.items()}
    valid = ok & np.isfinite(sr["red"]) & np.isfinite(sr["nir"]) & np.isfinite(sr["swir1"])
    # USGS C2 L2 SR valid range is DN 7273-43636, i.e. reflectance 0.0-1.0; values outside it are
    # unphysical (residual cloud, fire, artefacts) and also make the cubic harmonisation diverge.
    for b in ("red", "nir", "swir1"):
        valid &= (sr[b] > 0) & (sr[b] <= 1.0)
    idx = harmonize_scene_indices(sr["red"], sr["nir"], sr["swir1"], platform, method=method)
    for k in idx:
        idx[k][~valid] = np.nan
    return {"n_clear": int(valid.sum()), "valid": valid, **idx, "sr": sr}
