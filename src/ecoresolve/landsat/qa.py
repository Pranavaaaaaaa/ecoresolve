"""Collection 2 Level-2 surface-reflectance scaling and pixel masks.

Verified 2026-12-17 from Planetary Computer STAC item metadata (raster:bands, classification:bitfields)
for LT05, LE07, LC08 and LC09 C2 L2 items:
* SR = DN * 2.75e-5 - 0.2, nodata DN = 0 (uint16).
* QA_PIXEL bits: 0 fill, 1 dilated cloud, 2 cirrus, 3 cloud, 4 cloud shadow, 5 snow, 6 clear, 7 water,
  8-9 cloud confidence, 10-11 shadow confidence, 12-13 snow confidence, 14-15 cirrus confidence.
* QA_RADSAT: bit (band_number - 1) flags saturation of that band; bit 11 = terrain occlusion (OLI).
  Band numbers differ by sensor: red/NIR/SWIR1 = B3/B4/B5 (TM, ETM+) and B4/B5/B6 (OLI, OLI-2).
Landsat 7 SLC-off gaps appear as fill (QA bit 0 / DN 0) and are therefore masked as missing, never
interpolated.
"""
from __future__ import annotations

import numpy as np

SCALE = 2.75e-5
VALID_DN = (7273, 43636)  # USGS C2 L2 SR valid range -> reflectance 0.0 .. 1.0
OFFSET = -0.2
QA_EXCLUDE_BITS = (0, 1, 2, 3, 4, 5, 7)  # fill, dilated cloud, cirrus, cloud, shadow, snow, water
_QA_EXCLUDE = sum(1 << b for b in QA_EXCLUDE_BITS)
RADSAT_OCCLUSION_BIT = 11


def sensor_band_numbers(platform: str) -> dict[str, int]:
    p = platform.lower()
    if p in ("landsat-5", "landsat-7", "landsat-4"):
        return {"blue": 1, "green": 2, "red": 3, "nir": 4, "swir1": 5, "swir2": 7}
    if p in ("landsat-8", "landsat-9"):
        return {"blue": 2, "green": 3, "red": 4, "nir": 5, "swir1": 6, "swir2": 7}
    raise ValueError(f"unsupported platform {platform!r}")


def reflectance(dn: np.ndarray) -> np.ndarray:
    """DN -> surface reflectance (float32); DN 0 (nodata) -> NaN."""
    dn = np.asarray(dn)
    out = dn.astype("float32") * SCALE + OFFSET
    out[dn == 0] = np.nan
    return out


def clear_mask(qa_pixel: np.ndarray) -> np.ndarray:
    """True where the pixel is usable: none of fill/dilated cloud/cirrus/cloud/shadow/snow/water set."""
    qa = np.asarray(qa_pixel).astype(np.uint32)
    return (qa & _QA_EXCLUDE) == 0


def radsat_mask(qa_radsat: np.ndarray, platform: str, bands=("red", "nir", "swir1")) -> np.ndarray:
    """True where NONE of the listed bands is saturated and the pixel is not terrain-occluded."""
    nums = sensor_band_numbers(platform)
    bad = sum(1 << (nums[b] - 1) for b in bands) | (1 << RADSAT_OCCLUSION_BIT)
    return (np.asarray(qa_radsat).astype(np.uint32) & bad) == 0
