"""Write the frozen Phase-4 manifest (configs/phase4_manifest.json) from committed tables, and - after all Phase-4 code
is final - the freeze hash ledger (configs/phase4_freeze_hashes.json). Reads no held-out data.
Usage: python scripts/phase4_setup.py --manifest | --hashes
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from importlib import metadata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P3 = ROOT / "data" / "processed" / "phase3"
M3 = json.loads((ROOT / "configs" / "phase3_manifest.json").read_text(encoding="utf-8"))
KARNATAKA_ENVELOPE = [74.0, 11.5, 78.6, 18.5]

FROZEN_FILES = [
    "configs/phase3_manifest.json", "configs/phase4_manifest.json", "research/phase4_protocol.md",
    "data/processed/phase3/cells_phase3.csv", "data/processed/phase3/lock_lists.json", "data/processed/phase3/blocks_phase3.csv",
    "data/processed/phase3/cell_episodes.csv", "data/processed/phase3/cell_calendar.csv",
    "data/processed/benchmark/pilot_blocks.csv", "data/processed/benchmark_v2/expansion_blocks.csv",
    "scripts/phase3_extract.py", "scripts/phase3_hindcast.py", "scripts/phase2c_global_rescreen.py",
    "scripts/phase4_confirm.py", "scripts/phase4_setup.py", "tests/test_stress.py",
    "src/ecoresolve/recovery/stress.py", "src/ecoresolve/recovery/baseline.py", "src/ecoresolve/landsat/extract.py",
    "src/ecoresolve/landsat/harmonize.py", "src/ecoresolve/landsat/qa.py", "src/ecoresolve/drought/spi.py",
    "src/ecoresolve/drought/regional.py", "src/ecoresolve/evaluation/hierarchical.py",
    "src/ecoresolve/evaluation/holdout_guard.py", "src/ecoresolve/evaluation/confirmation.py",
]
FROZEN_DATA = ["data/intermediate/phase3/records.parquet", "data/intermediate/phase3/records_oli_only.parquet"]


def sha256_text_normalised(p: Path) -> str:
    """SHA-256 of the file with CRLF normalised to LF (git may rewrite line endings on Windows)."""
    b = p.read_bytes()
    if p.suffix.lower() in (".py", ".md", ".json", ".csv", ".txt"):
        b = b.replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()


def manifest() -> dict:
    cells = pd.read_csv(P3 / "cells_phase3.csv")
    test = cells[cells.role == "HELD_OUT_TEST"].sort_values(["biome", "realm", "lon", "lat"])
    dev = cells[cells.role == "development"].sort_values(["biome", "realm", "lon", "lat"])
    lock = json.loads((P3 / "lock_lists.json").read_text())
    assert len(test) == 12 and set(test.cell_id) == {c["cell_id"] for c in lock["international_test_cells"]}
    allow = [{"cell_id": r.cell_id, "biome": r.biome, "realm": r.realm, "ecoregion": r.ecoregion, "utm_epsg": int(r.utm_epsg),
              "bounds_lonlat": [r.lon - 0.5, r.lat - 0.5, r.lon + 0.5, r.lat + 0.5]} for r in test.itertuples()]
    forbidden = [{"name": "Karnataka state envelope (all Karnataka locks, quarantines and development blocks)",
                  "bounds_lonlat": KARNATAKA_ENVELOPE}]
    forbidden += [{"name": f"development cell {r.cell_id}", "bounds_lonlat": [r.lon - 0.5, r.lat - 0.5, r.lon + 0.5, r.lat + 0.5]}
                  for r in dev.itertuples()]
    return {
        "_doc": "Phase-4 single geographic confirmation (research/phase4_protocol.md). Frozen and committed before any "
                "held-out input is downloaded or any held-out value is viewed. Phase-3 design carried over unchanged except "
                "where this file says otherwise; every Phase-3 lock file is preserved.",
        "previous_commits": {"phase3_results": "f2418bc", "phase3_final": "c839a10", "phase4_dev_audit": "87d4a7a"},
        "carried_over_from": "configs/phase3_manifest.json (sections sampling, landsat, rainfall, issue_calendar, reference, "
                             "risk_set, label, features, models, evaluation; unchanged)",
        "access_exception": {
            "scope": "the ONE narrow Phase-4 exception to the Phase-3 locks: the 12 HELD_OUT_TEST international cells listed in "
                     "data/processed/phase3/cells_phase3.csv (= lock_lists.json international_test_cells), nothing else",
            "arnhem_land_member": bool((test.cell_id == "savanna|Australasia|+131.5|-13.5").any()),
            "allowlisted_cells": allow,
            "sources": {
                "landsat": {"start": "2002-06-01", "end": "2022-12-31", "margin_deg": 0.02,
                            "what": "Landsat C2 L2 (Planetary Computer) scenes intersecting a block"},
                "glcluc": {"start": None, "end": None, "margin_deg": 0.02,
                           "what": "GLAD GLCLUC epochs 2000, 2005, 2010, 2015, 2020 (frame from 2000 only; cohorts from the "
                                   "epoch <= issue year - 1; next epoch only for the separately recorded possible conversion)"},
                "modis_fire": {"start": "2010-01-01", "end": "2022-12-31", "margin_deg": 0.02, "what": "MCD64A1 v061 Burn_Date"},
                "chirps": {"start": "1981-01-01", "end": "2022-12-31", "margin_deg": 0.55,
                           "what": "CHIRPS v3 monthly native 0.05 deg, 2 x 2 deg window around the cell centre"},
                "era5": {"start": "1981-01-01", "end": "2022-12-31", "margin_deg": 0.8,
                         "what": "ERA5 daily precipitation (Open-Meteo archive, model era5): block points, and the 3 x 3 "
                                 "0.75 deg cluster lattice around the cell centre"},
            },
            "forbidden_boxes": forbidden,
            "hard_end": "2022-12-31",
            "temporal": "Landsat outcomes June 2002 .. Dec 2022 only; no 2023+ value of any source is requested; previously "
                        "cached Phase-2C rainfall series that extend to 2023-05 are truncated to 2022-12 on read",
            "karnataka": "every Karnataka lock (Northern Dry, Raichur, Davanagere, Western Ghats), the X11 buffer, quarantined "
                         "site-periods and the temporal lock stay in force; no Karnataka request is made in Phase 4",
        },
        "sampling_phase4": {
            "frame": M3["sampling"]["frame"], "screening_map": M3["sampling"]["screening_map"],
            "stratum": "tall_tree only (" + M3["sampling"]["primary_stratum"]["rule"] + "); the descriptive shrub/open stratum "
                       "was defined only for 3 development cells and is not drawn",
            "max_blocks_per_cell": 4, "seed": M3["sampling"]["seed"],
            "order": "a FRESH numpy default_rng(20261220); held-out cells in ascending (biome, realm, lon, lat); all frames "
                     "computed first; per cell one random permutation of the eligible pool; candidates taken in permutation order",
            "separation_centre_m": 8000,
            "separation_centre_scope": "geodesic centre distance to every block already chosen in Phase 4 and to every existing "
                                       "development block (Phase-3 international I000-I093, Karnataka B00-B11, X00-X18)",
            "separation_polygon_km": 10,
            "separation_polygon_rule": "conservative polygon distance = centre distance - 2 x 1.358 km (two block half-diagonals) "
                                       ">= 10 km from every development footprint polygon",
            "shortfall_rule": "record the shortfall; criteria never relaxed; no replacement cells or blocks",
            "block_ids": "H000.. in draw order", "max_primary_blocks": 48,
        },
        "technical_check_phase4": {
            "blocks": "the first drawn block of every held-out cell (12 blocks), extracted before the remaining blocks",
            "checks": ["scene dates inside 2002-06-01..2022-12-31", "array shape (n, 4, 64, 64), float16",
                       "GLCLUC epochs 2000..2020 present", "scenes found / scenes with clear pixels / read errors",
                       "valid-observation share by calendar month (masks only)", "runtime", "provenance fields"],
            "no_values": "no index value, label, risk set, stress flag, calendar decision or score is computed or viewed",
            "integrity_failure": "a scene after 2022-12-31, a request denied by the guard, or a malformed array stops the run "
                                 "(INVALID) and is reported",
            "cannot_alter_rules": "a cell with zero usable scenes is recorded as such; it continues with its other blocks and is "
                                  "never replaced; no threshold changes",
        },
        "extraction_phase4": {
            "memory": "at most 2 Landsat processes x 16 threads; caches immutable (written once, never overwritten)",
            "stac_search_attempts": 6, "scene_read_attempts": 3,
            "block_passes": "one main pass plus at most 2 retry passes for blocks without a cache file",
            "dispositions": {"ok": "cache written", "no_source_observations": "STAC returned no scene, or no scene had a valid "
                             "pixel", "failed_download": "still failing after the last retry pass", "read_errors": "per-scene "
                             "read failures after 3 attempts are counted separately from scenes without clear pixels"},
        },
        "rainfall_phase4": {
            "boreal": "ERA5 via Open-Meteo (model era5), nearest grid point to each block centre, 1981-01..2022-12",
            "non_boreal_rule": [
                "1. If a native CHIRPS v3 2 x 2 deg stack for the cell already exists locally (Phase-2C screening cache, "
                "rainfall only), use it.",
                "2. Otherwise probe the CHIRPS server ONCE per rain-stage run: up to 3 attempts, 600 s apart, each a 60 s "
                "range request for the 1981-01 COG header.",
                "3. If a probe succeeds, download the stack with the Phase-3 policy (12 attempts per month); if any month still "
                "fails, the cell uses rule 4.",
                "4. Otherwise (pre-declared outage fallback, objective equivalent of Phase-3 protocol section 8 item 6): ERA5 "
                "via Open-Meteo for every block of the cell and for its cluster episodes; source labelled 'ERA5 Open-Meteo era5 "
                "(pre-declared CHIRPS-outage fallback, Phase 4)'."],
            "spi_reference": M3["rainfall"]["spi_reference"],
            "resume": "an interrupted rain stage is rerun identically; cells already written are not changed; the probe "
                      "result of the first run is reused (logged)",
        },
        "fire_phase4": {
            "rule_text_verbatim": M3["fire"]["future_rule_for_held_out_fire_overlap"],
            "implementation": ["report the share of scored held-out records with >= 1 burned pixel and with >= 1 fire-unknown "
                               "pixel in the target window, and the pixel-level burned and unknown fractions, overall, per cell and "
                               "for Arnhem Land separately",
                               "score with fire-competing records (primary labels) and without them (records with any burned or "
                               "fire-unknown pixel removed from scoring), plus the Phase-3 fire-competing label sensitivity",
                               "no drought-only interpretation of any cell or subset whose burned share > 0.2, where burned "
                               "share is checked both as the share of scored records with >= 1 burned pixel and as the pooled "
                               "burned pixel fraction (n_burned / n_risk); either above 0.2 triggers the rule",
                               "unknown fire is never treated as unburned; no post-hoc exclusion; none of this enters the decision"],
        },
        "periods_and_training": {
            "periods": "18 half-years 2014-H1..2022-H2, assigned by the 4th target month (a growing-season issue may precede its "
                       "period); each issue uses only information through its own cutoff (issue month - 2)",
            "training_pool": "ONLY the original Phase-3 international development records (data/intermediate/phase3/records.parquet, "
                             "tall-tree, scored); no Karnataka record; no held-out record in any year",
            "training_rule": "records whose target window ends <= the earliest cutoff among the period's held-out records",
            "fit_scope": "imputation means, standardisation and coefficients are fitted on the period's development training "
                         "records only",
            "cluster_rule": "within-realm connected components of the Phase-3 development episodes (unchanged, "
                            "cell_episodes.csv) TOGETHER WITH the held-out cells' episodes built by the same rule from their own "
                            "rainfall; a development training record is removed when it shares a cluster with any held-out record "
                            "of the period; cluster labels are retrospective splitting variables and never features; "
                            "global-merge sensitivity reported (degeneracy reported if it chains to one cluster)",
            "min_training_records": 20,
        },
        "models_phase4": {
            "frozen": "M0, M1, M2a, M2b, M3, M4 exactly as configs/phase3_manifest.json models (ridge lambda 1.0, training weights "
                      "1/(blocks in cell-period x cells in period))",
            "M1_unseen_cells": "cell x window never matches a held-out cell; fallback biome x window, then window, then global, "
                               "all from development training records",
            "M2a": "the held-out block's own most recent scored midpoint fraction whose target window ended <= the issue cutoff "
                   "(a fully elapsed window; computed only from labels with target_end <= cutoff, asserted); else M1; no fitted "
                   "local recalibration",
        },
        "run_discipline": {
            "single_run": "one automated run in the stage order of scripts/phase4_confirm.py; no intermediate performance review",
            "label_separation": "the records stage writes issue-time features + eligibility and target labels to separate files; "
                                "the predict stage reads labels only through the M2a lagged-label function (target_end <= cutoff)",
            "prediction_ledger": "all prediction variants (primary, cluster refits, development-cell refits, sensitivities) and "
                                 "issue-time eligibility are written and SHA-256 hashed (reports/phase4/prediction_hash_ledger.json) "
                                 "before the score stage joins any target label; score refuses to run if a hash differs",
            "integrity_checks": ["frozen file hashes", "allowlist and forbidden boxes", "no date after 2022-12-31 in any cache",
                                 "spatial separation", "cutoff invariance (truncate and perturb) 100% identical",
                                 "training labels end by the earliest period cutoff", "no held-out cell in any training set",
                                 "unique (block, issue) keys", "label counts sum to N", "period = half-year of 4th target month",
                                 "cutoff = issue - 2", "no post-issue filtering (scored = n_risk >= 50 fixed at issue)"],
            "interruption": "resume only the identical frozen job; never change a rule after seeing held-out scores",
        },
        "decision_rule_phase4": {
            "conventions": "full precision; identical paired records; original equal weights (blocks within cell, cells within "
                           "period, periods equally); differences = M4 minus comparator (negative favours M4)",
            "comparators": "M3 (fixed scientific comparator) and the strongest midpoint baseline among M0, M1, M2a, M2b, M3 chosen "
                           "once by the Phase-3 rule (ties resolved by model order); checks 2-4 are applied to both if they differ",
            "checks": {
                "1": "M4 midpoint MAE < every registered baseline",
                "2": "M4 - comparator < 0 on lower, midpoint and upper labels (predictions fixed); midpoint difference < 0 in "
                     "every era (2014-2016, 2017-2021, 2022 as coded) with >= 3 scored periods",
                "3": "midpoint difference < 0 after removing each scored synchronized cluster, (a) deleting its scored records "
                     "and (b) excluding it from development training, refitting, and scoring without its records; a refit "
                     "identical by design is stated",
                "4": "per record d(y) = |M4 - y| - |comp - y|; the weighted aggregate of max(d(L), d(U)) < 0 (conditional on the "
                     "label rules; not a confidence interval)",
                "5": ">= 1 scored cell in each of the 6 biomes; all 18 periods represented; every mandatory check evaluable "
                     "(a NaN or missing mandatory comparison is not evaluable)"},
            "outcomes": {
                "INVALID": "any integrity failure (takes precedence)",
                "INCONCLUSIVE (coverage)": "check 5 fails (takes precedence over performance)",
                "NEGATIVE": "M4 ties or loses to the strongest baseline",
                "INCONCLUSIVE": "M4 beats the strongest baseline but another check fails",
                "POSITIVE": "all checks pass: 'limited geographic support for a small incremental gain in predicting six-month "
                            "joint spectral flags under the recorded label conventions'"},
            "after_any_non_pass": "forecasting is closed for this version; recommend monitoring with observed flags, coverage and "
                                  "uncertainty; no rescue by subset or new model; the experiment ends regardless of outcome",
            "descriptive_only": ["leave-one-held-out-cell-out", "development-cell influence (leave-one-development-cell-out refit)",
                                 "paired moving-block bootstrap over periods (L = 2, 2000 reps, seed 20261220)",
                                 "per biome / period / cell", "fire overlap", "rainfall source", "completeness decomposition "
                                 "(unresolved/N <= 0.05, retrospective)", "observation-model share", "calibration (>= 200 records)",
                                 "OLI-only", "simultaneous rule", "no cluster blocking", "global-merge clusters",
                                 "development fallback-rainfall cells removed", "well-observed subset"],
        },
        "undefined_details_for_new_regions": [
            "A held-out cell with fewer than 4 eligible blocks keeps the blocks it has; with none it has no records "
            "(disposition 'no eligible blocks'); no substitute is drawn.",
            "Cell calendars come from the cell's own blocks' 2002-12..2010-11 masks by the frozen rule; an unobservable cell has "
            "no issues (disposition 'unobservable calendar').",
            "Calendar half-years are calendar months in both hemispheres (no hemisphere shift), exactly as in Phase 3.",
            "UTM zone = the cell's utm_epsg in cells_phase3.csv; block grid aligned to multiples of 1920 m.",
            "GLCLUC tiles are named by tile_name() as in Phase 3; an unreadable tile after 4 attempts is a failed download.",
            "A realm with no development cell would still cluster its held-out episodes within the realm (none occurs: Nearctic, "
            "Australasia and Neotropic all have development cells).",
            "M1 for unseen cells falls back to biome x window from development cells of the same biome (other realms).",
            "M2a uses the block's own earlier labels from issues 2011-2022 whose window ended by the cutoff; pre-2014 records are "
            "never scored.",
            "Snow is masked as in Phase 3 (boreal); no extra mask is added.",
            "Fire: a MODIS item missing for a month leaves that month unknown (NaN), never unburned.",
            "Rainfall caches from Phase-2C screening (rainfall only, no vegetation outcome) are reused and truncated to 2022-12.",
            "A test period whose development training set has < 20 records is not scored (it would fail coverage); in Phase 3 the "
            "smallest training set was 287 records."],
        "environment": {"python": platform.python_version()},
    }


def hashes() -> dict:
    files = {f: sha256_text_normalised(ROOT / f) for f in FROZEN_FILES}
    data = {f: sha256_text_normalised(ROOT / f) for f in FROZEN_DATA}
    pk = {p: metadata.version(p) for p in ("numpy", "pandas", "scipy", "rasterio", "pystac-client", "pyproj", "planetary-computer",
                                           "pyarrow")}
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {"_doc": "SHA-256 (CRLF normalised) of every frozen Phase-4 file; scripts/phase4_confirm.py refuses to run a stage "
                    "if any differs. Written after the code was final and committed in the freeze commit.",
            "parent_commit": head, "python": platform.python_version(), "packages": pk, "files": files, "data": data,
            "seeds": {"sampling": 20261220, "bootstrap": 20261220, "invariance": 20261220}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", action="store_true")
    ap.add_argument("--hashes", action="store_true")
    a = ap.parse_args()
    if a.manifest:
        (ROOT / "configs" / "phase4_manifest.json").write_text(json.dumps(manifest(), indent=1), encoding="utf-8")
        print("wrote configs/phase4_manifest.json")
    if a.hashes:
        (ROOT / "configs" / "phase4_freeze_hashes.json").write_text(json.dumps(hashes(), indent=1), encoding="utf-8")
        print("wrote configs/phase4_freeze_hashes.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
