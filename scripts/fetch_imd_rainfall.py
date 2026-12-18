"""Download IMD 0.25 deg daily gridded rainfall (Pai et al. 2014, MAUSAM 65:1-18) and aggregate to monthly totals.

Source: https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html (public form, POST RF25=<year>;
NetCDF-3 classic, one file per year). Raw yearly files are kept in data/raw/imd_rf25/ (git-ignored;
not redistributed). Output: data/intermediate/imd_rf25_monthly_bbox.npz (monthly totals, mm, for the
bounding box of all candidate districts) and a provenance manifest.

Usage: python scripts/fetch_imd_rainfall.py --start 1951 --end 2024
"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy.io import netcdf_file

import ecoresolve  # noqa: F401
from ecoresolve.provenance import write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "imd_rf25"
URL = "https://imdpune.gov.in/cmpg/Griddata/RF25.php"
BBOX = (74.0, 12.0, 79.0, 15.8)  # lon/lat box covering all candidate districts (+ margin)


def fetch(year: int) -> Path:
    p = RAW / f"RF25_{year}.nc"
    if p.exists() and p.stat().st_size > 1_000_000:
        return p
    for attempt in range(4):
        try:
            r = requests.post(URL, data={"RF25": str(year)}, timeout=600)
            if r.status_code == 200 and r.content[:3] == b"CDF":
                p.write_bytes(r.content)
                return p
        except requests.RequestException:
            pass
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"IMD download failed for {year}")


def monthly(path: Path, year: int, BBOX=BBOX):
    with netcdf_file(path, "r", mmap=False) as nc:
        names = {k.lower(): k for k in nc.variables}
        lat = np.array(nc.variables[names.get("lat", names.get("latitude"))][:], float)
        lon = np.array(nc.variables[names.get("lon", names.get("longitude"))][:], float)
        var = [k for k in nc.variables if nc.variables[k].dimensions and len(nc.variables[k].dimensions) == 3][0]
        rf = np.array(nc.variables[var][:], float)  # (time, lat, lon)
        fill = getattr(nc.variables[var], "_FillValue", None)
    rf[(rf < 0) | (rf > 2000)] = np.nan  # IMD missing value is -999 (land mask outside India)
    if fill is not None:
        rf[rf == fill] = np.nan
    yi = (lat >= BBOX[1]) & (lat <= BBOX[3])
    xi = (lon >= BBOX[0]) & (lon <= BBOX[2])
    rf = rf[:, yi][:, :, xi]
    days = pd.date_range(f"{year}-01-01", periods=rf.shape[0], freq="D")
    out = np.stack([np.nansum(rf[days.month == m], axis=0) for m in range(1, 13)])
    allnan = np.all(np.isnan(rf), axis=0)
    out[:, allnan] = np.nan
    return out, lat[yi], lon[xi]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1951)
    ap.add_argument("--end", type=int, default=2024)
    ap.add_argument("--bbox", default=",".join(map(str, BBOX)), help="lon_min,lat_min,lon_max,lat_max")
    ap.add_argument("--out", default="imd_rf25_monthly_bbox.npz", help="file name under data/intermediate")
    a = ap.parse_args()
    bbox = tuple(float(v) for v in a.bbox.split(","))
    RAW.mkdir(parents=True, exist_ok=True)
    stacks, lat, lon = [], None, None
    for y in range(a.start, a.end + 1):
        m, lat, lon = monthly(fetch(y), y, bbox)
        stacks.append(m)
        print(y, m.shape, float(np.nanmean(m.sum(axis=0))), flush=True)
    stack = np.concatenate(stacks)
    out = ROOT / "data" / "intermediate" / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, stack=stack, lat=lat, lon=lon, start=f"{a.start}-01-01")
    write_manifest(ROOT / "reports" / "spi" / a.out.replace(".npz", "_manifest.json"), artefact="imd_rf25_monthly",
                   sources=[{"name": "IMD 0.25 deg gridded daily rainfall (Pai et al. 2014)", "url": URL,
                             "native_resolution": "0.25 deg, daily", "licence": "No explicit licence published; cite Pai et al. 2014; site disclaimer: not to be reproduced without prior permission. Raw data NOT redistributed.",
                             "access_date": str(date.today())}],
                   parameters={"years": [a.start, a.end], "bbox": bbox},
                   outputs=[out], notes="Monthly totals = sum of daily values; months with all-missing cells are NaN.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
