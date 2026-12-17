"""Feasibility test 1: how many independent meteorological drought events do the candidate regions
contain in 2013-2025, using CHIRPS v3.0 monthly precipitation and SPI (reference 1981-2010)?

Steps
1. Windowed HTTP reads of CHIRPS v3.0 monthly COGs (0.05 deg, native) over the bounding box of
   all candidate districts, 1981-01 .. 2025-12. Cached as data/intermediate/chirps_v3_monthly_bbox.npz.
2. District-mean precipitation (cell centres inside district polygons); SPI-3/6/12 per district and
   per CHIRPS cell; run-theory events (onset SPI < -1, termination after 2 months SPI >= 0,
   min duration 2 months).
3. Independence summary: per region, cell-level events are clustered into regional episodes when
   their onsets fall within +-2 months of each other; reported with the fraction of cells affected.

Outputs: data/processed/feasibility/*.csv|parquet, figures/feasibility_spi_districts.png,
reports/feasibility/chirps_drought_summary.json and a provenance manifest.

Usage: python scripts/feasibility_chirps_drought.py [--workers 8]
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
import rasterio
from rasterio.windows import from_bounds

from ecoresolve.drought import extract_events, spi
from ecoresolve.drought.events import events_frame
from ecoresolve.geospatial import cell_centre_mask, load_districts, union_bounds
from ecoresolve.provenance import write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/cogs/chirps-v3.0.{y}.{m:02d}.cog"
CFG = json.loads((ROOT / "configs" / "study_regions.json").read_text())
REF = CFG["temporal_scope"]["spi_reference"]
STUDY_START, STUDY_END = "2013-01-01", "2025-12-01"
EVENT_KW = dict(onset_threshold=-1.0, end_threshold=0.0, end_persistence=2, min_duration=2)
GDAL_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".cog",
                GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2")


def read_month(args):
    y, m, bounds = args
    with rasterio.Env(**GDAL_ENV):
        with rasterio.open("/vsicurl/" + URL.format(y=y, m=m)) as src:
            w = from_bounds(*bounds, src.transform).round_offsets().round_lengths()
            a = src.read(1, window=w).astype("float32")
            return (y, m), a, src.window_transform(w)


def fetch_stack(bounds, workers: int) -> tuple[pd.DatetimeIndex, np.ndarray, object]:
    cache = ROOT / "data" / "intermediate" / "chirps_v3_monthly_bbox.npz"
    months = pd.date_range("1981-01-01", "2025-12-01", freq="MS")
    if cache.exists():
        z = np.load(cache, allow_pickle=False)
        if tuple(z["bounds"]) == tuple(bounds) and len(z["stack"]) == len(months):
            return months, z["stack"], rasterio.Affine(*z["transform"][:6])
    jobs = [(d.year, d.month, bounds) for d in months]
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(read_month, jobs))
    stack = np.stack([r[1] for r in res])
    stack[stack < 0] = np.nan  # -9999 fill (ocean/no data)
    tr = res[0][2]
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache, stack=stack, bounds=np.array(bounds), transform=np.array(tr)[:6])
    return months, stack, tr


def regional_episodes(cell_events: pd.DataFrame, n_cells: int, tol_months: int = 2) -> pd.DataFrame:
    """Greedy clustering of cell-level event onsets into regional episodes."""
    if cell_events.empty:
        return pd.DataFrame()
    ev = cell_events.sort_values("onset").reset_index(drop=True)
    on = ev["onset"].dt.year * 12 + ev["onset"].dt.month
    episode, cur, start = [], 0, on.iloc[0]
    for v in on:
        if v - start > tol_months:
            cur += 1
            start = v
        episode.append(cur)
    ev["episode"] = episode
    agg = ev.groupby("episode").agg(onset_first=("onset", "min"), onset_last=("onset", "max"),
                                    cells=("cell", "nunique"), median_duration=("duration", "median"),
                                    median_severity=("severity", "median"), min_peak=("peak", "min"),
                                    any_right_censored=("right_censored", "any"))
    agg["fraction_cells"] = agg["cells"] / n_cells
    return agg.reset_index()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    all_names = [d for r in CFG["regions"].values() for d in r["districts"]]
    geoms = load_districts(all_names)
    bounds = tuple(round(v, 2) for v in union_bounds(geoms.values(), pad=0.1))
    months, stack, tr = fetch_stack(bounds, args.workers)
    print(f"CHIRPS stack {stack.shape}, bounds {bounds}")

    out = ROOT / "data" / "processed" / "feasibility"
    out.mkdir(parents=True, exist_ok=True)
    district_p, district_spi, ev_rows, summary = {}, {}, [], {"regions": {}}
    cell_tables = []
    for region, spec in CFG["regions"].items():
        rmask = np.zeros(stack.shape[1:], bool)
        for d in spec["districts"]:
            mask = cell_centre_mask(geoms[d], tr, stack.shape[1:])
            rmask |= mask
            p = pd.Series(np.nanmean(stack[:, mask], axis=1), index=months, name=d)
            district_p[d] = p
            for sc in (3, 6, 12):
                s = spi(p, sc, *REF)
                district_spi[(d, sc)] = s
                for e in extract_events(s.loc[:STUDY_END], **EVENT_KW):
                    if e.onset >= pd.Timestamp(STUDY_START):
                        ev_rows.append({"district": d, "region": region, "spi_scale": sc, **e.to_dict()})
        # cell-level SPI-6 events
        rows, cols = np.where(rmask)
        cev = []
        for r, c in zip(rows, cols):
            p = pd.Series(stack[:, r, c], index=months)
            if p.isna().any():
                continue
            s6 = spi(p, 6, *REF)
            for e in extract_events(s6.loc[:STUDY_END], **EVENT_KW):
                if e.onset >= pd.Timestamp(STUDY_START):
                    cev.append({"cell": f"{r}_{c}", **e.to_dict()})
        cev = pd.DataFrame(cev)
        eps = regional_episodes(cev, n_cells=len(rows))
        eps.insert(0, "region", region)
        cell_tables.append(eps)
        major = eps[eps.fraction_cells >= 0.25] if not eps.empty else eps
        summary["regions"][region] = {
            "districts": spec["districts"], "n_chirps_cells": int(len(rows)),
            "cell_events_spi6": int(len(cev)),
            "mean_events_per_cell_spi6": float(len(cev) / max(len(rows), 1)),
            "regional_episodes_spi6": int(len(eps)),
            "episodes_affecting_>=25pct_cells": int(len(major)),
            "major_episode_onsets": [str(x.date()) for x in major.onset_first] if len(major) else [],
        }
    ev = pd.DataFrame(ev_rows)
    ev.to_csv(out / "district_drought_events_2013_2025.csv", index=False)
    pd.concat(cell_tables).to_csv(out / "regional_episodes_spi6_2013_2025.csv", index=False)
    pd.DataFrame(district_p).to_parquet(out / "chirps_v3_district_monthly_precip.parquet")
    pd.DataFrame({f"{d}_spi{sc}": s for (d, sc), s in district_spi.items()}).to_parquet(out / "district_spi.parquet")
    counts = ev.groupby(["district", "spi_scale"]).size().unstack(fill_value=0) if not ev.empty else pd.DataFrame()
    summary["district_event_counts"] = {d: {int(k): int(v) for k, v in row.items()} for d, row in counts.iterrows()}
    summary["event_definition"] = EVENT_KW | {"spi_reference": REF, "study_window": [STUDY_START, STUDY_END]}

    # figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pilot = CFG["regions"]["pilot_east"]["districts"] + CFG["regions"]["pilot_central"]["districts"]
    fig, axes = plt.subplots(len(pilot), 1, figsize=(10, 1.9 * len(pilot)), sharex=True)
    for ax, d in zip(axes, pilot):
        s = district_spi[(d, 6)].loc["2010":"2025"]
        ax.fill_between(s.index, 0, s.where(s < 0), color="#b2182b", alpha=0.7, lw=0)
        ax.fill_between(s.index, 0, s.where(s >= 0), color="#2166ac", alpha=0.6, lw=0)
        ax.axhline(-1, color="k", lw=0.6, ls="--")
        ax.set_ylabel(f"{d}\nSPI-6", fontsize=8)
        ax.set_ylim(-3.2, 3.2)
    axes[0].set_title("District-mean SPI-6 from CHIRPS v3.0 (reference 1981-2010); dashed: onset threshold -1", fontsize=9)
    fig.tight_layout()
    figp = ROOT / "figures" / "feasibility_spi_districts.png"
    figp.parent.mkdir(exist_ok=True)
    fig.savefig(figp, dpi=200)

    rep = ROOT / "reports" / "feasibility"
    rep.mkdir(parents=True, exist_ok=True)
    (rep / "chirps_drought_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    write_manifest(rep / "chirps_drought_manifest.json", artefact="feasibility_chirps_drought",
                   sources=[{"name": "CHIRPS v3.0 monthly (final)", "url": URL.format(y="YYYY", m=0).replace("00", "MM"),
                             "native_resolution": "0.05 deg (~5.5 km), monthly", "licence": "CHC CHIRPS: public domain-like, citation requested (Funk et al.)",
                             "access_date": str(date.today())},
                            {"name": "geoBoundaries IND ADM2 simplified", "identifier": "IND-ADM2-76128533",
                             "licence": "ODbL-1.0", "access_date": str(date.today())}],
                   parameters={"bounds": bounds, **summary["event_definition"]},
                   outputs=list(out.glob("*")) + [figp, rep / "chirps_drought_summary.json"],
                   notes="Precipitation only; SPEI (requires PET) not yet computed. District means average ~5 km cells.")
    print(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
