"""Phase-2C lock-integrity and lineage audit (metadata only: NO locked vegetation outcome is opened).

What is read: scene inventories (dates, ids), block corner coordinates, district polygons, script date constants,
file modification times, and row counts / date columns of earlier exploratory tables. Index VALUES (ndvi/ndmi columns)
of locked-period records are never read: tables are loaded with `usecols` restricted to identifiers and dates.

Outputs (reports/phase2c/):
  lock_block_footprints.csv   every cached block: region, district, distance to the nearest locked district (km)
  lock_cached_scenes.csv      per block: scenes cached before / from 2023-06-01 (footprint & cache, not labels)
  lock_exposure_register.csv  every known contact with the locked period or locked footprints, classified
  lock_script_guards.csv      date constants in each extraction/analysis script
  lineage_file_dates.csv      modification time + size of every committed derived artefact used in Phase 2C
  lock_audit_summary.json
Usage: python scripts/phase2c_lock_audit.py
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import box, shape
from shapely.ops import transform  # noqa: shapely 2.2 deprecation warning is harmless here

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "phase2c"
CACHE = ROOT / "data" / "intermediate" / "benchmark"
LOCK = pd.Timestamp("2023-06-01")
SPLIT = json.loads((ROOT / "configs" / "phase2c_split_manifest.json").read_text(encoding="utf-8"))
BLOCK_M = 64 * 30.0


def locked_polygons():
    gj = json.loads((ROOT / "data/raw/boundaries/geoBoundaries-IND-ADM2_simplified.geojson").read_text(encoding="utf-8"))
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True).transform
    names = {d: r for r, v in SPLIT["locked_regions"].items() for d in v["districts"]}
    out = {}
    for f in gj["features"]:
        n = f["properties"].get("shapeName")
        if n in names:
            out[n] = (names[n], transform(tr, shape(f["geometry"])))
    missing = set(names) - set(out)
    return out, missing


def blocks():
    p = pd.read_csv(ROOT / "data/processed/benchmark/pilot_blocks.csv").assign(region="dev_eastern_dry")
    e = pd.read_csv(ROOT / "data/processed/benchmark_v2/expansion_blocks.csv")
    return pd.concat([p[["block_id", "region", "district", "x0", "y1"]], e[["block_id", "region", "district", "x0", "y1"]]],
                     ignore_index=True)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    polys, missing = locked_polygons()
    b = blocks()
    rows = []
    for _, r in b.iterrows():
        fp = box(r.x0, r.y1 - BLOCK_M, r.x0 + BLOCK_M, r.y1)
        d = {n: fp.distance(g) / 1000 for n, (_, g) in polys.items()}
        n = min(d, key=d.get)
        rows.append({"block_id": r.block_id, "region": r.region, "district": r.district, "nearest_locked_district": n,
                     "nearest_locked_region": polys[n][0], "distance_km": round(d[n], 2),
                     "inside_locked_footprint": d[n] == 0.0, "within_buffer": d[n] < SPLIT["spatial_buffer_km"],
                     "cache_file_present": (CACHE / f"block_{r.block_id}.npz").exists()})
    fp = pd.DataFrame(rows)
    fp.to_csv(OUT / "lock_block_footprints.csv", index=False)

    sc_rows = []
    for _, r in b.iterrows():
        f = CACHE / f"scenes_{r.block_id}.csv"
        if not f.exists():
            continue
        s = pd.read_csv(f, usecols=["item_id", "datetime"])
        dt = pd.to_datetime(s.datetime, utc=True).dt.tz_localize(None)
        sc_rows.append({"block_id": r.block_id, "scenes_total": len(s), "scenes_from_lock": int((dt >= LOCK).sum()),
                        "first_scene": str(dt.min().date()), "last_scene": str(dt.max().date())})
    sc = pd.DataFrame(sc_rows)
    sc.to_csv(OUT / "lock_cached_scenes.csv", index=False)

    # earlier artefacts that touched the locked period: identifiers / dates only
    exp = []
    pairs = pd.read_csv(ROOT / "data/processed/harmonization/pairs.csv", usecols=["id_a", "id_b", "date_a"])
    npost = int((pd.to_datetime(pairs.date_a) >= LOCK).sum())
    exp.append({"artefact": "data/processed/harmonization/pairs.csv + pair_pixels.parquet (Phase 2)", "footprint": "pilot AOI (Kolar/Chikkaballapura, development)",
                "locked_period_records": npost, "content": "same-day ETM+/OLI pixel NDVI/NDMI (sensor comparison, not recovery labels)",
                "class": "INSPECTED VALUES (locked period, development footprint)",
                "used_in_2B_or_2C_results": "no: 2B offsets fitted on 2013-04..2022-12 pairs only (scripts/ndmi_harmonization_validation.py)",
                "final_test_action": "exclude these scene dates (both sensors) from any 2023-06+ temporal test in dev_eastern_dry"})
    st = pd.read_parquet(ROOT / "data/processed/feasibility/landsat_pilot_scene_stats.parquet", columns=["site", "datetime"])
    dts = pd.to_datetime(st.datetime, utc=True).dt.tz_localize(None)
    exp.append({"artefact": "data/processed/feasibility/landsat_pilot_scene_stats.parquet (Phase 1)", "footprint": "4 sites x 1.5 km: KOLA1, CHIK1, TUMK1, CHIT1 (development districts)",
                "locked_period_records": int((dts >= LOCK).sum()), "content": "per-scene site median NDVI/NDMI and clear-pixel counts",
                "class": "INSPECTED VALUES (locked period, development footprint; scene-level summaries)",
                "used_in_2B_or_2C_results": "no (feasibility only)",
                "final_test_action": "exclude the 4 site windows (1.5 km) from any 2023-06+ temporal test"})
    oa = pd.read_parquet(ROOT / "reports/benchmark/observation_availability.parquet", columns=["block_id", "month"])
    exp.append({"artefact": "reports/benchmark/observation_availability.parquet (Phase 2)", "footprint": "12 pilot blocks",
                "locked_period_records": int((pd.to_datetime(oa.month) >= LOCK).sum()), "content": "monthly valid-pixel share and sensors (missingness, no index values)",
                "class": "MISSINGNESS ONLY (no vegetation values)", "used_in_2B_or_2C_results": "no",
                "final_test_action": "none required (observation availability is not an outcome)"})
    exp.append({"artefact": "data/intermediate/benchmark/block_B*.npz (Phase 2 pilot cache)", "footprint": "12 pilot blocks",
                "locked_period_records": int(sc[sc.block_id.str.startswith("B")].scenes_from_lock.sum()),
                "content": "cached scene arrays 2023-06..2023-10",
                "class": "CACHED, NOT COMPUTED INTO LABELS: Phase-2 follow-up ended <= 2023-03 (reports/benchmark/analysed_episodes.csv); 2B/2C loaders drop dates >= 2023-06 (load_block)",
                "used_in_2B_or_2C_results": "no", "final_test_action": "treat as untouched; never re-read without the lock filter"})
    exp.append({"artefact": "Phase-1 STAC inventories / Phase-2B regional_feasibility landsat stage", "footprint": "all 8 Karnataka regions incl. locked districts",
                "locked_period_records": np.nan, "content": "scene metadata (cloud cover, expected clear observations); no pixel values",
                "class": "FOOTPRINT METADATA ONLY", "used_in_2B_or_2C_results": "feasibility tables only", "final_test_action": "none"})
    exp.append({"artefact": "rainfall (CHIRPS, IMD) SPI and episode tables", "footprint": "all regions incl. locked",
                "locked_period_records": np.nan, "content": "meteorological indices; locked episodes flagged",
                "class": "NOT A VEGETATION OUTCOME", "used_in_2B_or_2C_results": "episode definitions (unlocked only)", "final_test_action": "none"})
    exp.append({"artefact": "data/processed/expansion/glcluc_strata_by_district_karnataka.csv", "footprint": "all districts incl. locked",
                "locked_period_records": np.nan, "content": "GLCLUC land-cover fractions 2000-2020",
                "class": "LAND COVER (not a spectral recovery outcome)", "used_in_2B_or_2C_results": "feasibility only", "final_test_action": "none"})
    for _, r in fp[fp.within_buffer].iterrows():  # Phase-2B sampling enforced block separation, not the locked-district buffer
        exp.append({"artefact": f"block {r.block_id} ({r.district})", "footprint": f"{r.distance_km} km from {r.nearest_locked_district} (simplified ADM2 boundary)",
                    "locked_period_records": 0, "content": "development block inside the 10 km buffer of a locked district",
                    "class": "BUFFER BREACH (no locked outcome read)", "used_in_2B_or_2C_results": "yes (development block)",
                    "final_test_action": f"exclude {r.nearest_locked_district} pixels within 10 km of the {r.block_id} footprint from final testing"})
    pd.DataFrame(exp).to_csv(OUT / "lock_exposure_register.csv", index=False)

    guards = []
    for f in sorted((ROOT / "scripts").glob("*.py")):
        txt = f.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r'(DATES\s*=\s*"[^"]+"|MONTHS\s*=\s*pd\.date_range\([^)]*\)|datetime="[^"]+")', txt):
            guards.append({"script": f"scripts/{f.name}", "constant": m.group(1)[:90]})
    pd.DataFrame(guards).to_csv(OUT / "lock_script_guards.csv", index=False)

    lin = []
    for pat in ("data/processed/benchmark_v2/*", "data/processed/expansion/*", "reports/benchmark_v2/*", "reports/synthetic/*",
                "data/processed/global_design/*", "data/processed/strata_v2/*"):
        for f in sorted(ROOT.glob(pat)):
            if f.is_file():
                lin.append({"path": f.relative_to(ROOT).as_posix(), "bytes": f.stat().st_size,
                            "modified_utc": datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d %H:%M")})
    pd.DataFrame(lin).to_csv(OUT / "lineage_file_dates.csv", index=False)

    summ = {"locked_districts_found": sorted(polys), "locked_districts_missing_in_boundaries": sorted(missing),
            "blocks": len(fp), "blocks_inside_locked_footprint": int(fp.inside_locked_footprint.sum()),
            "blocks_within_buffer": fp[fp.within_buffer].block_id.tolist(),
            "min_distance_km": float(fp.distance_km.min()),
            "cached_scenes_from_lock": int(sc.scenes_from_lock.sum()),
            "blocks_with_cached_lock_scenes": sc[sc.scenes_from_lock > 0].block_id.tolist(),
            "expansion_blocks_last_scene_max": sc[sc.block_id.str.startswith("X")].last_scene.max(),
            "exposures_with_inspected_values": int(sum("INSPECTED" in e["class"] for e in exp))}
    (OUT / "lock_audit_summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print(json.dumps(summ, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
