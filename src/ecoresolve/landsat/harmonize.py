"""Cross-sensor harmonisation of Landsat Collection 2 Level-2 to the OLI scale.

Coefficients: Jensen, E.R., Brooks, A.C., Albano, C.M., McGwire, K.C., Morton, C., Arab, S.,
Crawford, C.J., Huntington, J.L. (2026). Cross-sensor differences in Landsat Collection 2 spectral
vegetation indices alter environmental inference. Environ. Res. Lett. 21, 234033.
doi:10.1088/1748-9326/aec6b3 (open access; Table 1 read 2026-12-17 and cross-checked against the
Climate Engine "Landsat 5/7/8/9 Harmonized SR" page, which reproduces the same third-order values).

Facts from the source that constrain use (see research/sensor_harmonization_report.md):
* Table 1 predicts OLI from ETM+ (OLI = a0 + a1 x + a2 x^2 + a3 x^3), x = ETM+ C2 L2 SR or index.
* Fitted on CONUS ETM+/OLI pixel pairs one day apart in swath overlaps, April-October 2013-2021;
  the authors intend them for growing-season CONUS use and ask others to validate locally.
* No coefficients for NDMI or other SWIR indices; TM was not evaluated (Climate Engine applies the
  ETM+ coefficients to TM, an assumption we evaluate with local TM/ETM+ one-day pairs).
* OLI-2 (Landsat 9) is treated as OLI (not evaluated in the paper; checked locally with L8/L9 pairs).

Policy here: NDVI -> index-P3 (lowest error in Table 1). NDMI -> computed from band-P3-corrected NIR
and SWIR1 (no published index coefficients). Both choices are evaluated in the regional diagnostic.
"""
from __future__ import annotations

import numpy as np

HARMONIZATION_SOURCE = "Jensen et al. 2026 ERL 21:234033 doi:10.1088/1748-9326/aec6b3, Table 1 (ETM+->OLI)"

# (a0, a1, a2, a3), ETM+ -> OLI, third-order polynomial (Table 1, I-P3 and B-P3)
INDEX_P3 = {
    "ndvi": (0.0055, 1.2289, -0.3197, 0.0575),
    "evi": (0.0174, 1.0812, -0.1660, 0.0271),
    "msavi": (0.0128, 1.1343, -0.2337, 0.0140),
}
BAND_P3 = {
    "blue": (0.0085, 0.4979, 5.4321, -20.7359),
    "green": (0.0105, 0.7583, 1.2129, -2.5844),
    "red": (0.0043, 0.8382, 0.7587, -1.5247),
    "nir": (0.0142, 1.0444, -0.2235, 0.0833),
    "swir1": (0.0249, 0.7908, 0.6207, -0.8181),
    "swir2": (0.0082, 0.9638, 0.0762, -0.4148),
}
# Linear variants (Table 1, B-Lin / I-Lin) kept for sensitivity analysis
INDEX_LIN = {"ndvi": (0.0451, 0.9690), "evi": (0.0303, 0.9734), "msavi": (0.0308, 0.9776)}
BAND_LIN = {"blue": (0.0018, 0.8837), "green": (0.0054, 0.9139), "red": (0.0013, 0.9387),
            "nir": (0.0264, 0.9407), "swir1": (0.0167, 0.9271), "swir2": (0.0111, 0.9384)}

PRE_OLI = {"landsat-5", "landsat-7"}


def sensor_of(platform: str) -> str:
    return {"landsat-5": "TM", "landsat-7": "ETM+", "landsat-8": "OLI", "landsat-9": "OLI-2"}[platform.lower()]


def _poly(x, c):
    x = np.asarray(x, dtype="float64")
    return (c[0] + c[1] * x + c[2] * x ** 2 + c[3] * x ** 3).astype("float32")


def apply_index_p3(values, index: str, platform: str):
    """Harmonise an index to the OLI scale; OLI/OLI-2 values are returned unchanged."""
    if platform.lower() not in PRE_OLI:
        return np.asarray(values, dtype="float32")
    return _poly(values, INDEX_P3[index])


def apply_band_p3(sr, band: str, platform: str):
    if platform.lower() not in PRE_OLI:
        return np.asarray(sr, dtype="float32")
    return _poly(sr, BAND_P3[band])


def nd(a, b):
    a = np.asarray(a, dtype="float32")
    b = np.asarray(b, dtype="float32")
    with np.errstate(invalid="ignore", divide="ignore"):
        out = (a - b) / (a + b)
    out[~np.isfinite(out)] = np.nan
    return out


def harmonize_scene_indices(red, nir, swir1, platform: str, method: str = "jensen_p3") -> dict:
    """Return raw and harmonised NDVI/NDMI for one scene.

    method: 'none' | 'jensen_p3' (NDVI index-P3, NDMI from band-P3 NIR/SWIR1) |
            'jensen_lin' (linear variants: NDVI index-Lin, NDMI from band-Lin).
    """
    ndvi_raw, ndmi_raw = nd(nir, red), nd(nir, swir1)
    p = platform.lower()
    if method == "none" or p not in PRE_OLI:
        return {"ndvi_raw": ndvi_raw, "ndmi_raw": ndmi_raw, "ndvi": ndvi_raw, "ndmi": ndmi_raw}
    if method == "jensen_p3":
        ndvi = _poly(ndvi_raw, INDEX_P3["ndvi"])
        ndmi = nd(_poly(nir, BAND_P3["nir"]), _poly(swir1, BAND_P3["swir1"]))
    elif method == "jensen_lin":
        a, b = INDEX_LIN["ndvi"]
        ndvi = (a + b * ndvi_raw).astype("float32")
        an, bn = BAND_LIN["nir"]
        as_, bs = BAND_LIN["swir1"]
        ndmi = nd(an + bn * np.asarray(nir), as_ + bs * np.asarray(swir1))
    else:
        raise ValueError(method)
    return {"ndvi_raw": ndvi_raw, "ndmi_raw": ndmi_raw, "ndvi": ndvi, "ndmi": ndmi}
