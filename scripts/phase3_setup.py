"""Phase-3 setup (run BEFORE any international outcome is computed): reconstruct the 36 passing global cells from the
original draw, verify hashes against the screening manifests, assign development / held-out roles by biome x realm,
assert the strategist's counts, and write the Phase-3 cell table and the quarantine/lock lists used by every later
Phase-3 script.

Outputs
  data/processed/phase3/cells_phase3.csv     one row per passing cell (role, cell_id, UTM EPSG, technical-check flag)
  data/processed/phase3/lock_lists.json       held-out cells, Karnataka locks, quarantined site-periods, X11 rule
  data/processed/phase3/setup_manifest.json   provenance (hashes of every input and output)
Usage: python scripts/phase3_setup.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

import ecoresolve  # noqa: F401
from ecoresolve.provenance import sha256_file, write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
GD = ROOT / "data" / "processed" / "global_design"
OUT = ROOT / "data" / "processed" / "phase3"
EXPECTED_DEV = {"tropical_rainforest": 5, "tropical_dry_forest": 3, "savanna": 3, "mediterranean": 7,
                "temperate_forest": 4, "boreal": 2}
PREVIOUS_COMMIT = "3c3ff0c"


def cell_id(r) -> str:
    return f"{r.biome}|{r.realm}|{r.lon:+.1f}|{r.lat:+.1f}"


def utm_epsg(lon: float, lat: float) -> int:
    zone = int(np.floor((lon + 180) / 6)) + 1
    return (32600 if lat >= 0 else 32700) + zone


def verify_hashes() -> list[dict]:
    rows = []
    for man in ("global_design_manifest.json", "phase2c_screening_manifest.json"):
        m = json.loads((GD / man).read_text(encoding="utf-8"))
        for o in m["outputs"]:
            got = sha256_file(ROOT / o["path"])
            rows.append({"manifest": man, "path": o["path"], "expected": o["sha256"], "actual": got,
                         "match": got == o["sha256"]})
    bad = [r for r in rows if not r["match"]]
    if bad:
        raise SystemExit(f"hash mismatch, reconcile before extraction: {bad}")
    return rows


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    hashes = verify_hashes()
    split = json.loads((ROOT / "configs" / "phase2c_split_manifest.json").read_text(encoding="utf-8"))
    holdout = split["global"]["holdout_realms"]
    orig = pd.read_csv(GD / "candidate_cells_screened.csv")
    rs = pd.read_csv(GD / "phase2c_rescreen.csv")
    # the revised table must contain exactly the original draw (same 48 cells, same order of keys)
    k = ["lon", "lat", "biome", "realm"]
    assert len(orig) == len(rs) == 48
    assert orig[k].merge(rs[k], how="outer", indicator=True)["_merge"].eq("both").all(), "revised CSV != original draw"
    assert (orig.stage2.values == rs.stage2.values).all(), "original Stage-2 outcomes changed"
    passing = rs[rs.stage2_phase2c == "pass"].copy()
    assert len(passing) == 36, len(passing)
    passing["role"] = np.where(passing.realm == passing.biome.map(holdout), "HELD_OUT_TEST", "development")
    passing["cell_id"] = passing.apply(cell_id, axis=1)
    passing["utm_epsg"] = [utm_epsg(a, b) for a, b in zip(passing.lon, passing.lat)]
    dev = passing[passing.role == "development"]
    got = dev.biome.value_counts().to_dict()
    assert got == EXPECTED_DEV, f"development counts {got} != {EXPECTED_DEV}"
    test = passing[passing.role == "HELD_OUT_TEST"]
    assert len(test) == 12 and (test.biome.value_counts() == 2).all(), test.biome.value_counts()
    # lock by biome x realm: no development cell may share a locked stratum
    locked_strata = {(b, r) for b, r in holdout.items()}
    assert not any((b, r) in locked_strata for b, r in zip(dev.biome, dev.realm))
    # technical-check cell: one per biome, deterministic (lowest CRC32 of cell_id)
    passing["crc32"] = [zlib.crc32(c.encode()) for c in passing.cell_id]
    tc = passing[passing.role == "development"].sort_values("crc32").groupby("biome").head(1).cell_id
    passing["technical_check_cell"] = passing.cell_id.isin(tc)
    passing["tree_infeasible_planning"] = (passing.role == "development") & ~passing.can_4_tree_blocks.astype(bool) \
        if "can_4_tree_blocks" in passing else False
    au = pd.read_csv(GD / "phase2c_planning_audit.csv")[k + ["can_4_tree_blocks", "burned_share_2008", "burned_share_2018"]]
    passing = passing.drop(columns=[c for c in ("can_4_tree_blocks", "tree_infeasible_planning") if c in passing]).merge(au, on=k, how="left")
    passing["tree_infeasible_planning"] = (passing.role == "development") & ~passing.can_4_tree_blocks.astype(bool)
    passing["rain_source_phase3"] = np.where(passing.biome == "boreal", "ERA5 (Open-Meteo, model era5)", "CHIRPS v3 native 0.05 deg")
    cols = ["cell_id", "role", "biome", "realm", "ecoregion", "lon", "lat", "utm_epsg", "incl_prob", "stratum_frame_cells",
            "technical_check_cell", "tree_infeasible_planning", "can_4_tree_blocks", "burned_share_2008", "burned_share_2018",
            "rain_source_phase3", "rain_source_phase2c", "clear_per_year_2000_12", "clear_per_year_2013_22", "longest_low_obs_months"]
    passing = passing.sort_values(["role", "biome", "realm", "lon", "lat"])[cols]
    passing.to_csv(OUT / "cells_phase3.csv", index=False)
    print(passing[["cell_id", "role", "technical_check_cell", "tree_infeasible_planning"]].to_string())
    assert passing[passing.tree_infeasible_planning].shape[0] == 3, "expected 3 tree-infeasible Mediterranean cells"

    # ---- lock / quarantine lists (exact footprints and dates)
    sites = pd.read_csv(ROOT / "data" / "processed" / "feasibility" / "landsat_pilot_sites.csv")
    pairs = pd.read_csv(ROOT / "data" / "processed" / "harmonization" / "pairs.csv")
    lp = pairs[(pairs.date_a >= "2023-06-01") | (pairs.date_b >= "2023-06-01")]
    lock = {
        "temporal_lock_from": "2023-06-01",
        "phase3_extraction_end": "2022-12-31",
        "international_test_cells": [{"cell_id": c, "bounds_lonlat": [lo - .5, la - .5, lo + .5, la + .5]}
                                     for c, lo, la in zip(test.cell_id, test.lon, test.lat)],
        "locked_strata_biome_x_realm": sorted([f"{b}|{r}" for b, r in locked_strata]),
        "karnataka_locked_regions": split["locked_regions"],
        "separation_rule_km": 10,
        "separation_rule": ("Any future final-test footprint must lie >= 10 km from the full polygon of every development footprint "
                            "(Karnataka B00-B11, X00-X18 incl. X11, and every Phase-3 international block). X11 (Koppal) stays "
                            "development; Raichur pixels within 10 km of X11's polygon are excluded from final tests."),
        "quarantined_site_periods": [
            {"what": "Phase-1 site median NDVI/NDMI (data/processed/feasibility/landsat_pilot_scene_stats.parquet)",
             "class": "INSPECTED VALUES", "footprints": sites[["site", "district", "minx", "miny", "maxx", "maxy"]].to_dict("records"),
             "period": "2023-06-01 .. end of archive", "dependent_products": "none in 2B/2C/3 results; any composite or label using "
             "these site windows in the period is quarantined", "action": "exclude the whole site-period from temporal testing"},
            {"what": "Phase-2 one-day sensor pairs (data/processed/harmonization/pairs.csv, pair_pixels.parquet)",
             "class": "INSPECTED VALUES (sensor comparison)", "footprint": "pilot AOI = union bounds of Kolar + Chikkaballapura (development)",
             "scene_ids": sorted(set(lp.id_a) | set(lp.id_b)), "dates": sorted(set(lp.date_a) | set(lp.date_b)),
             "period": "2023-06-01 .. 2025-12-31", "dependent_products": "none (2B offsets fitted on 2013-04..2022-12 pairs)",
             "action": "exclude these scene dates (both sensors) over the whole pilot AOI from temporal testing; lineage of the pair "
                       "selection is not scene-complete, so the whole pilot-AOI period 2023-06..2025-12 is QUARANTINED"},
            {"what": "Pilot cache scenes 2023-06..2023-10 (data/intermediate/benchmark/block_B*.npz)", "class": "CACHED, UNINSPECTED",
             "footprint": "12 pilot blocks B00-B11", "period": "2023-06-01 .. 2023-10-31",
             "action": "not inspected and not computed into labels; never re-read without the lock filter; no claim of a pristine archive"}],
        "taluk_working_assignments": [
            {"taluk": "Kolar Gold Fields", "assigned": "Bangarapet", "blocks": ["B01"]},
            {"taluk": "Kamalapur", "assigned": "Gulbarga/Kalaburagi", "blocks": ["X15"]},
            {"taluk": "Kurugodu", "assigned": "Bellary/Ballari", "blocks": ["X16"]},
            {"taluk": "Kanakagiri; Karatagi (two names, assigned separately)", "assigned": "Gangawati/Gangavathi", "blocks": ["X11"]},
            {"taluk": "Kukunoor/Kukanoor", "assigned": "Yelburga", "blocks": ["X12"]}],
        "taluk_note": "Six names in five grouped entries; working assignments only (historical parent taluks); residual ambiguity: "
                      "post-2018 taluk carve-outs may not follow parent zone boundaries. Development roles unchanged.",
    }
    (OUT / "lock_lists.json").write_text(json.dumps(lock, indent=1), encoding="utf-8")
    pd.DataFrame(hashes).to_csv(OUT / "input_hash_check.csv", index=False)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    write_manifest(OUT / "setup_manifest.json", artefact="phase3_setup",
                   sources=[{"name": "global design draw + Phase-2C revised screening CSV", "path": "data/processed/global_design/"}],
                   parameters={"previous_commit": PREVIOUS_COMMIT, "head_at_setup": head, "expected_dev": EXPECTED_DEV,
                               "holdout_realms": holdout, "draw_seed": split["global"]["draw_seed"],
                               "config_hashes": {p: sha256_file(ROOT / p) for p in
                                                 ("configs/phase2c_split_manifest.json", "configs/expansion_regions.json")}},
                   outputs=[OUT / "cells_phase3.csv", OUT / "lock_lists.json", OUT / "input_hash_check.csv"],
                   notes="Reconstructed from the saved draw; no redraw of failed cells.")
    print("hash checks:", len(hashes), "all match; dev", len(dev), "test", len(test))
    return 0


if __name__ == "__main__":
    sys.exit(main())
