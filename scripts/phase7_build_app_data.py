"""Phase 7: reproducible offline data build for the ECORESOLVE application (read-only toward research data).

The application never reads research files directly. This build replays the frozen Phase-6 evidence through the
existing state engine in an ISOLATED temporary store, projects the derived state at each of the 39 replay stages into
an allowlisted, versioned JSON contract, re-derives every displayed decision value with the existing planning code,
renders verified overlay grids, and writes a manifest of SHA-256 hashes that the local server checks at start-up.

Outputs: app/data/  (base.json, stages/<stage>.json, grids/{archive,A,B}/<block>.json, manifest.json)
Usage:   python scripts/phase7_build_app_data.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer
import shapely
from shapely.geometry import box, shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from ecoresolve.planning import regret_bounds as RB  # noqa: E402
from ecoresolve.planning import replan as RP  # noqa: E402
from ecoresolve.planning import survey as SV  # noqa: E402
from ecoresolve.state import cli as CLI  # noqa: E402
from ecoresolve.state import store as ST  # noqa: E402
from ecoresolve.state import views as VW  # noqa: E402

APP_DATA_VERSION = "7.0.0"
P5 = ROOT / "data/processed/phase5"
P6 = ROOT / "data/processed/phase6"
EV = P6 / "evidence"
INT5 = ROOT / "data/intermediate/phase5"
BENCH = ROOT / "data/intermediate/benchmark"
OUT = ROOT / "app/data"
ORDER = ["retrospective.jsonl", "monitoring.jsonl", "map.jsonl", "decisions.jsonl", "corrections.jsonl", "late.jsonl"]
RT = "2026-12-19T00:00:00+00:00"
SHORTLIST = ["B03", "X05", "X06", "X07", "X17"]
PX_HA = 0.09
SCEN_LABEL = {"glcluc_60m": "GLCLUC 2020 · 60 m", "glcluc_120m": "GLCLUC 2020 · 120 m",
              "wc2020_60m": "WorldCover 2020 · 60 m", "wc2020_120m": "WorldCover 2020 · 120 m",
              "wc2021_60m": "WorldCover 2021 · 60 m", "wc2021_120m": "WorldCover 2021 · 120 m"}
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def F(x):
    """Exact fraction -> {exact, pct} (pct rounded only for display; exact kept)."""
    if x is None:
        return None
    x = Fraction(x)
    return {"exact": f"{x.numerator}/{x.denominator}", "pct": round(float(x) * 100, 4)}


def load(name):
    return [json.loads(l) for l in (EV / name).read_text(encoding="utf-8").splitlines() if l.strip()]


def stage_kind(sid: str) -> str:
    return {"S00_archive": "archive", "A_design_maps": "design", "B_wc2021": "later_map"}.get(sid, "month")


# ------------------------------------------------------------------------------------------------ geometry / base
def build_base(con, fp: pd.DataFrame, design: pd.DataFrame, hashes: dict) -> dict:
    stages = [dict(r) for r in con.execute("SELECT * FROM stages ORDER BY ord")]
    blocks = []
    for r in fp.itertuples():
        x0, y1 = float(r.x0_utm43n), float(r.y1_utm43n)
        cx, cy = x0 + 960, y1 - 960
        lon, lat = TO_LL.transform(cx, cy)
        blocks.append({"id": r.block_id, "district": r.district,
                       "group": design.set_index("block_id").loc[r.block_id, "region"],
                       "utm_origin": [x0, y1], "size_m": 1920, "centroid_utm": [cx, cy],
                       "centroid_lonlat": [round(lon, 5), round(lat, 5)],
                       "polygon_utm": [[x0, y1], [x0 + 1920, y1], [x0 + 1920, y1 - 1920], [x0, y1 - 1920]]})
    # district context (geoBoundaries ADM2 2021 simplified; ODbL), clipped to the study extent, projected, generalised
    lon0, lon1 = fp.lon_min.min() - 0.6, fp.lon_max.max() + 0.6
    lat0, lat1 = fp.lat_min.min() - 0.6, fp.lat_max.max() + 0.6
    clip = box(lon0, lat0, lon1, lat1)
    g = json.loads((ROOT / "data/raw/boundaries/geoBoundaries-IND-ADM2_simplified.geojson").read_text(encoding="utf-8"))
    with_blocks = set(fp.district)
    alias = {"Tumkur": "Tumkur", "Gulbarga": "Gulbarga", "Bellary": "Bellary", "Chikkaballapura": "Chikkaballapura"}
    districts = []
    for f in g["features"]:
        geom = shape(f["geometry"])
        if not geom.intersects(clip):
            continue
        gi = shapely.transform(geom.intersection(clip), lambda a: np.column_stack(TO_UTM.transform(a[:, 0], a[:, 1]))).simplify(250)
        if gi.is_empty:
            continue
        polys = [gi] if gi.geom_type == "Polygon" else [p for p in getattr(gi, "geoms", []) if p.geom_type == "Polygon"]
        rings = [[[round(x / 10) * 10, round(y / 10) * 10] for x, y in p.exterior.coords] for p in polys if p.area > 4e6]
        name = f["properties"]["shapeName"]
        lp = gi.representative_point()
        districts.append({"name": name, "has_blocks": alias.get(name, name) in with_blocks, "rings": rings,
                          "label_utm": [round(lp.x), round(lp.y)]})
    # graticule every 0.5 degree, densified
    grat = []
    for lon in np.arange(np.floor(lon0 * 2) / 2, lon1 + 0.01, 0.5):
        pts = [TO_UTM.transform(lon, la) for la in np.linspace(lat0, lat1, 40)]
        grat.append({"kind": "meridian", "value": float(lon), "label": f"{lon:.1f}°E", "line": [[round(x), round(y)] for x, y in pts]})
    for lat in np.arange(np.floor(lat0 * 2) / 2, lat1 + 0.01, 0.5):
        pts = [TO_UTM.transform(lo, lat) for lo in np.linspace(lon0, lon1, 40)]
        grat.append({"kind": "parallel", "value": float(lat), "label": f"{lat:.1f}°N", "line": [[round(x), round(y)] for x, y in pts]})
    ex0, ey0 = TO_UTM.transform(lon0, lat0)
    ex1, ey1 = TO_UTM.transform(lon1, lat1)
    xs = [b["centroid_utm"][0] for b in blocks]
    ys = [b["centroid_utm"][1] for b in blocks]
    conv = {b["id"]: round(float(np.degrees(np.arctan2(*np.subtract(TO_UTM.transform(b["centroid_lonlat"][0], b["centroid_lonlat"][1] + 0.01),
                                                                      TO_UTM.transform(*b["centroid_lonlat"]))[::1]))), 3)
            for b in blocks}
    return {
        "app_data_version": APP_DATA_VERSION, "crs": "EPSG:32643 (WGS 84 / UTM zone 43N)",
        "title": "ECORESOLVE", "subtitle": "Survey planning in Karnataka",
        "status": "Historical research prototype: replay and decision support. Field verification unknown.",
        # stage list WITHOUT content descriptions: earlier views must not reveal what a later stage contains
        "stages": [{"id": s["stage_id"], "ord": s["ord"], "kind": stage_kind(s["stage_id"]), "short": short_label(s["stage_id"])}
                   for s in stages],
        "default_stage": "B_wc2021",
        "blocks": blocks,
        "extent_utm": {"blocks": [min(xs) - 1920, min(ys) - 1920, max(xs) + 1920, max(ys) + 1920],
                       "context": [ex0, ey0, ex1, ey1]},
        "districts": districts, "graticule": grat,
        "grid_north_note": "North arrow shows grid north (UTM 43N). Grid convergence at the blocks is "
                           f"{min(abs(v) for v in conv.values()):.2f}°–{max(abs(v) for v in conv.values()):.2f}°.",
        "context_source": "District outlines: geoBoundaries IND ADM2 (2021), simplified, ODbL 1.0 "
                          "(© geoBoundaries contributors). Generalised context only; not an official boundary.",
        "pixel_ha": PX_HA,
    }


def short_label(sid: str) -> str:
    return {"S00_archive": "Archive", "A_design_maps": "Stage A · design maps", "B_wc2021": "Stage B · later map"}.get(sid, sid[1:])


def stage_meta(con, sid: str, hashes: dict) -> dict:
    r = dict(con.execute("SELECT * FROM stages WHERE stage_id=?", (sid,)).fetchone())
    return {"id": sid, "ord": r["ord"], "kind": stage_kind(sid), "short": short_label(sid), "label": r["label"],
            "anchor": r["anchor"], "convention": r["convention"], "snapshot_hash": hashes[sid]}


def sources_at(ord_: int, order: dict) -> list[dict]:
    """Source/version table filtered to what is in hand at this stage (no later product is named earlier)."""
    return [{k: v for k, v in x.items() if k != "from"} for x in sources() if ord_ >= order[x["from"]]]


def sources() -> list[dict]:
    return [
        {"from": "S00_archive", "name": "GLAD GLCLUC 2000-2020 (2015 epoch)", "version": "v2; 2015 tree-height classes (cohort of trees >= 5 m)",
         "observation": "2015", "publication": "release date unverified", "acquisition": "Phase 2 block-grid cache",
         "replay": "archive (cohort definition; replay convention)", "licence": "see GLAD dataset page"},
        {"from": "A_design_maps", "name": "GLAD GLCLUC 2000-2020 (2020 map)", "version": "v2; 2020 map, cropland epoch 2016-2019",
         "observation": "2020", "publication": "release date unverified", "acquisition": "Phase 2 block-grid cache",
         "replay": "Stage A (design maps)", "licence": "see GLAD dataset page"},
        {"from": "A_design_maps", "name": "ESA WorldCover 2020", "version": "v100", "observation": "2020",
         "publication": "2021-10-20, Zenodo record 5571936 (strategist-supplied reference; not fetched)",
         "acquisition": "2026-12-19 (Phase 5, Planetary Computer STAC)", "replay": "A_design_maps", "licence": "CC BY 4.0"},
        {"from": "B_wc2021", "name": "ESA WorldCover 2021", "version": "v200 (algorithm changed with the year)", "observation": "2021",
         "publication": "2022-10-28, Zenodo record 7254221 (strategist-supplied reference; not fetched)",
         "acquisition": "2026-12-19 (Phase 5, Planetary Computer STAC)", "replay": "B_wc2021", "licence": "CC BY 4.0"},
        {"from": "S00_archive", "name": "Landsat Collection 2 Level 2", "version": "Landsat 7, 8, 9; QA-masked; Jensen et al. published harmonisation",
         "observation": "2011-2022 (2020-2022 shown; 2012-2019 anomaly reference)", "publication": "USGS archive",
         "acquisition": "Phase 2 block cache (scenes after 2022-12 removed before any computation)",
         "replay": "end of each observation month (convention; release lag unknown)", "licence": "USGS public domain"},
        {"from": "S00_archive", "name": "geoBoundaries IND ADM2", "version": "2021, simplified", "observation": "—", "publication": "geoboundaries.org",
         "acquisition": "Phase 1", "replay": "context only", "licence": "ODbL 1.0"},
    ]


# ------------------------------------------------------------------------------------------------ per-stage projection
def monitoring_rows(facts: list[dict]) -> dict:
    by = {}
    for f in facts:
        if f["stream"] != "monitoring":
            continue
        k = (f["block_id"], f["obs_start"][:7])
        by.setdefault(k, {})[f["variable"]] = f
    out = {}
    for (b, m), v in sorted(by.items()):
        st = v["ndvi_median"]["quality_flag"]
        prev = v["months_since_last_reportable"]["value"]
        rep = st == "reported"
        row = {"month": m, "status": st, "n_cohort": int(v["n_valid"]["support"]), "n_valid": int(v["n_valid"]["value"]),
               "n_scenes": int(v["n_scenes"]["value"]),
               "months_since_previous_reportable": None if prev is None else int(prev),
               "age_of_latest_reportable": 0 if rep else (None if prev is None else int(prev))}
        for nm in ("ndvi", "ndmi"):
            x = v[f"{nm}_median"]
            row[nm] = None if x["value"] is None else [round(x["value"], 4), round(x["value_lo"], 4), round(x["value_hi"], 4)]
            z = v[f"z_{nm}_median"]
            row[f"z_{nm}"] = None if z["value"] is None else round(z["value"], 3)
        out.setdefault(b, []).append(row)
    return out


def retro_rows(facts: list[dict]) -> list[dict]:
    by = {}
    for f in facts:
        if f["stream"] != "retrospective_label":
            continue
        by.setdefault((f["block_id"], f["scenario"]), {})[f["variable"]] = f
    out = []
    for (b, ep), v in sorted(by.items()):
        n = v["n_impacted_both"]
        s1, s2 = v["share_both_recovered"], v["share_unresolved"]
        out.append({"block_id": b, "episode": ep, "label": n["label"], "onset": n["obs_start"], "follow_up_end": n["obs_end"],
                    "cohort_px": int(n["support"]), "n_impacted_both": int(n["value"]),
                    "share_both_recovered": s1["value"], "share_unresolved": s2["value"],
                    "status": "reported" if s1["value"] is not None else (s1["missing_reason"] or "suppressed")})
    return out


def design_view(state: dict, items: dict) -> dict:
    facts = state["facts"]
    pi = VW.planning_inputs(state)
    blocks = {}
    for f in facts:
        if f["stream"] != "map":
            continue
        b = blocks.setdefault(f["block_id"], {"maps": {}})
        if f["variable"] == "eligible":
            b["eligible"] = f["value"] == 1.0
            b["exclusion"] = None if f["label"] == "eligible" else f["label"]
            b["support_px"] = int(f["support"])
            b["support_ha"] = round(f["support"] * PX_HA, 2)
        elif f["variable"] == "support_frac":
            b["support_frac"] = round(f["value"], 4)
        elif f["variable"] == "crop_tree_proximity_px":
            s = f["scenario"]
            rec = {"source": f["source"], "version": f["source_version"], "ref_year": 2021 if s.startswith("wc2021") else 2020,
                   "px": None if f["value"] is None else int(f["value"]),
                   "lo_px": None if f["value_lo"] is None else int(f["value_lo"]),
                   "hi_px": None if f["value_hi"] is None else int(f["value_hi"]),
                   "missing_reason": f["missing_reason"]}
            rec["ha"] = None if rec["px"] is None else round(rec["px"] * PX_HA, 2)
            if rec["lo_px"] is not None:
                rec["lo_ha"], rec["hi_ha"] = round(rec["lo_px"] * PX_HA, 2), round(rec["hi_px"] * PX_HA, 2)
                rec["undetermined_px"] = rec["hi_px"] - rec["lo_px"]
            b["maps"][s] = rec
    for f in facts:
        if f["stream"] == "decision" and f["variable"] == "planned_visit_k5":
            blocks[f["block_id"]]["planned_k5"] = f["value"] == 1.0
    for bid, b in blocks.items():
        b["lineage"] = {"glcluc2020": items[(bid, "glcluc2020")], "wc2020": items[(bid, "wc2020")]}
        if any(s.startswith("wc2021") for s in b["maps"]):
            b["lineage"]["wc2021"] = items[(bid, "wc2021")]
        b["field_status"] = "unknown"
    U, D = pi["universe"], pi["design"]
    V = [[D[s][i] for s in RP.DESIGN] for i in range(len(U))]
    e = RB.exact_minimax(U, V, 5)
    pos = {b: i for i, b in enumerate(U)}
    per_s = {}
    for s in RP.DESIGN:
        vec = D[s]
        top = sorted(range(len(U)), key=lambda i: (-vec[i], U[i]))[:5]
        per_s[s] = {"label": SCEN_LABEL[s], "best5_px": RB.topk_sum(vec, 5), "best5_example": sorted(U[i] for i in top),
                    "plan_px": sum(vec[pos[b]] for b in e["winner"]),
                    "regret": F(RB.regret([pos[b] for b in e["winner"]], vec, 5))}
    return {"blocks": blocks, "universe": U, "plan": e["winner"], "plan_max_regret": F(e["max_regret"]),
            "plan_unique": e["ties_at_optimum"] == 1, "n_sets": e["n_sets"], "runner_up": e["runner_up"],
            "runner_up_max_regret": F(e["runner_up_max_regret"]), "per_scenario": per_s,
            "matches_recorded_plan": e["winner"] == pi["planned_k5"]}


def decision_view(con, state: dict, sbx_rows: list[dict]) -> dict:
    pi = VW.planning_inputs(state)
    rows = RP.evaluate(RP.candidates(pi["planned_k5"], pi["universe"]), pi["universe"], pi["design"],
                       pi["later_lo"], pi["later_hi"], 5)
    out = []
    for r in rows:
        L = r["losses"]
        design = [L[s] for s in RP.DESIGN]
        lower = max(design + [L[s + "_min"] for s in RP.LATER])
        upper = max(design + [L[s + "_max"] for s in RP.LATER])
        six = {s: L[s] for s in RP.DESIGN}
        six.update({s + "_max": L[s + "_max"] for s in RP.LATER})
        binding = max(six, key=lambda k: (six[k], k))
        out.append({"rank": r["rank"], "blocks": r["blocks"], "out": r["out"], "in": r["in"], "swaps": r["swaps"],
                    "design": {s: F(L[s]) for s in RP.DESIGN},
                    "later": {s: {"min": F(L[s + "_min"]), "max": F(L[s + "_max"])} for s in RP.LATER},
                    "max_loss": F(r["max_loss"]), "mean_loss": F(r["mean_loss"]), "limiting": binding.replace("_max", ""),
                    "lower_bound": F(lower), "upper_bound": F(upper)})
    keep = out[0]
    assert keep["swaps"] == 0
    swaps = [x for x in out if x["swaps"] == 1]
    lo = min(swaps, key=lambda x: (Fraction(x["lower_bound"]["exact"]), x["blocks"]))
    pos = {b: i for i, b in enumerate(pi["universe"])}
    latest = {}
    for s in RP.LATER:
        okk, top, info = RB.identified_topk(pi["later_lo"][s], pi["later_hi"][s], 5)
        latest[s] = {"identified": okk, "top5": sorted(pi["universe"][i] for i in top), **info}
    t5 = latest["wc2021_60m"]["top5"]
    alt_row = next(x for x in out if x["blocks"] == t5)
    blocks_2021 = {b: {s: {"lo_px": pi["later_lo"][s][pos[b]], "hi_px": pi["later_hi"][s][pos[b]]} for s in RP.LATER}
                   for b in pi["universe"]}
    best_by = {s: RB.topk_sum(pi["later_lo"][s], 5) for s in RP.LATER}
    # superseded and correcting records (shown in provenance only; never in the recommendation)
    rows_all = ST.visible(con, "B_wc2021")
    sup_ids = {r["supersedes"] for r in rows_all if r.get("supersedes")}
    corr = [{"scenario": r["scenario"], "source": r["source"], "lo": r["value_lo"], "hi": r["value_hi"],
             "status": "superseded (not used)" if r["evidence_id"] in sup_ids else "current",
             "label": r["label"], "evidence_id": r["evidence_id"], "supersedes": r["supersedes"]}
            for r in rows_all if r["variable"] == "k5_minimax_regret_wc2021"]
    return {
        "universe": pi["universe"], "kept_plan": pi["planned_k5"], "alternatives": out,
        "kept": {"max_loss": keep["max_loss"], "limiting": keep["limiting"]},
        "conservative_best_swap": {"rank": out[1]["rank"], "blocks": out[1]["blocks"], "out": out[1]["out"], "in": out[1]["in"],
                                   "max_loss": out[1]["max_loss"], "mean_loss": out[1]["mean_loss"],
                                   "tied_with": [f"{x['out']}→{x['in']}" for x in swaps
                                                 if x["max_loss"]["exact"] == out[1]["max_loss"]["exact"] and x is not out[1]]},
        "difference_pp": round(float(Fraction(out[1]["max_loss"]["exact"]) - Fraction(keep["max_loss"]["exact"])) * 100, 4),
        "separation": {"keep_upper": keep["upper_bound"], "smallest_swap_lower": lo["lower_bound"],
                       "smallest_swap_lower_move": f"{lo['out']}→{lo['in']}",
                       "gap_pp": round(float(Fraction(lo["lower_bound"]["exact"]) - Fraction(keep["upper_bound"]["exact"])) * 100, 4),
                       "all_swaps_separated": all(Fraction(x["lower_bound"]["exact"]) > Fraction(keep["upper_bound"]["exact"])
                                                  for x in swaps)},
        "latest_map_only": {"by_radius": latest, "top5": t5, "rank_in_111": alt_row["rank"],
                            "zero_2021_regret": all(alt_row["later"][s]["max"]["pct"] == 0 for s in RP.LATER),
                            "original_map_max": max((alt_row["design"][s] for s in RP.DESIGN), key=lambda d: d["pct"])},
        "wc2021_blocks": blocks_2021, "wc2021_best5_lower_px": best_by,
        "x05_unavailable": sbx_rows,
        "corrections": corr,
    }


def items_by_block() -> dict:
    """Corrected site-specific lineage (Phase 6 errata E5, partA_lineage.csv): one row per block x product."""
    out = {}
    for r in pd.read_csv(P6 / "partA_lineage.csv").itertuples():
        out[(r.block_id, r.product)] = {"item": r.item, "read_utc": None if pd.isna(r.read_utc) else r.read_utc}
    return out


# ------------------------------------------------------------------------------------------------ grids
CAT_CHAR = {"crop": "c", "tree": "t", "shrub": "s", "short_tree": "u", "shortveg": "v", "grass": "g", "built": "b",
            "water": "w", "wetland": "e", "bare": "r", "tie": "x", "missing": "?", "other": "o"}


def bits(m: np.ndarray) -> str:
    return "".join("1" if v else "0" for v in np.asarray(m, bool).ravel())


def cats(codes, product) -> str:
    return "".join(CAT_CHAR[c] for c in SV.category(codes, product).ravel())


def build_grids(design: pd.DataFrame, stress: pd.DataFrame, mon_cohort: dict, fp: pd.DataFrame) -> dict:
    checks = {"cohort": 0, "design": 0, "wc2021": 0, "blocks": 0, "origin_matches_footprint": 0}
    f = fp.set_index("block_id")
    d = design.set_index("block_id")
    s = stress.set_index("block_id")
    for bid in d.index:
        z = np.load(INT5 / f"grids_{bid}.npz")
        g = {"glcluc": z["glcluc2020"], "wc2020": z["wc2020"], "wc2021": z["wc2021"]}
        bz = np.load(BENCH / f"block_{bid}.npz")
        ep = list(bz["glcluc_epochs"])
        cohort = np.isin(bz["glcluc"][ep.index(2015)], np.arange(27, 49))
        assert int(cohort.sum()) == mon_cohort[bid], (bid, int(cohort.sum()), mon_cohort[bid])
        assert float(bz["x0"]) == float(z["x0"]) and float(bz["y1"]) == float(z["y1"])
        assert float(f.loc[bid, "x0_utm43n"]) == float(z["x0"]) and float(f.loc[bid, "y1_utm43n"]) == float(z["y1"])
        checks["cohort"] += 1
        checks["origin_matches_footprint"] += 1
        common = {"block_id": bid, "grid": "64 x 64 x 30 m, EPSG:32643, origin upper-left", "origin_utm": [float(z["x0"]), float(z["y1"])]}
        dump(OUT / "grids/archive" / f"{bid}.json", {**common, "layer_stage": "S00_archive",
                                                      "cohort_2015": bits(cohort), "cohort_px": int(cohort.sum())})
        sc = SV.score_block(bid, {"glcluc": g["glcluc"], "wc2020": g["wc2020"]}, {"glcluc": "glcluc", "wc2020": "worldcover"})
        for scen, opp in sc.opportunity.items():
            exp = d.loc[bid, f"v_{scen}_px"]
            assert int(opp.sum()) == int(exp), (bid, scen)
        assert int(sc.support.sum()) == int(d.loc[bid, "support_pixels"])
        checks["design"] += 1
        dump(OUT / "grids/A" / f"{bid}.json", {**common, "layer_stage": "A_design_maps",
                                                "interior": bits(SV.interior_mask()), "support": bits(sc.support),
                                                "glcluc2020": cats(g["glcluc"], "glcluc"), "wc2020": cats(g["wc2020"], "worldcover"),
                                                **{f"opp_{k}": bits(v) for k, v in sc.opportunity.items()}})
        crop, tree, valid = SV.masks(g["wc2021"], "worldcover")
        layers = {}
        for rad in (60, 120):
            offs = SV.offsets(rad)
            c, t = crop & valid, tree & valid
            one = c & SV._shift_any(t, offs) & sc.support
            zero = ((valid & ~crop) | (c & ~SV._shift_any(t, offs) & SV._shift_all(valid, offs))) & sc.support
            und = sc.support & ~one & ~zero
            assert int(one.sum()) == int(s.loc[bid, f"wc2021_{rad}m_lo_px"])
            assert int(one.sum() + und.sum()) == int(s.loc[bid, f"wc2021_{rad}m_hi_px"])
            layers[f"opp_wc2021_{rad}m_definite"] = bits(one)
            layers[f"opp_wc2021_{rad}m_undetermined"] = bits(und)
        checks["wc2021"] += 1
        dump(OUT / "grids/B" / f"{bid}.json", {**common, "layer_stage": "B_wc2021", "wc2021": cats(g["wc2021"], "worldcover"),
                                                **layers})
        checks["blocks"] += 1
    return checks


# ------------------------------------------------------------------------------------------------ main
def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    fp = pd.read_csv(P5 / "footprints.csv")
    design = pd.read_csv(P5 / "per_block_design.csv")
    stress = pd.read_csv(P5 / "per_block_stress_wc2021.csv")
    items = items_by_block()
    tmp = Path(tempfile.mkdtemp(prefix="p7build_"))
    try:
        con = CLI.open_db(tmp / "app_build.db")
        seq_before_late = None
        for f in ORDER:
            if f == "late.jsonl":
                seq_before_late = con.execute("SELECT COALESCE(MAX(seq),0) FROM arrivals").fetchone()[0]
            ST.ingest(con, load(f), recorded_time=RT)
        order = ST.stage_order(con)
        stages = sorted(order, key=order.get)
        hashes = {s: ST.state_hash(ST.derive(ST.visible(con, s))) for s in stages}
        rr = json.loads((P6 / "replay_results.json").read_text())
        assert hashes["A_design_maps"] == rr["snapshots"]["A_design_maps"]["content_hash"]
        assert hashes["B_wc2021"] == rr["snapshots"]["B_wc2021"]["content_hash"]
        base = build_base(con, fp, design, hashes)
        dump(OUT / "base.json", base)
        # sandbox: X05 unavailable, via the existing engine on an isolated copy
        shutil.copy(tmp / "app_build.db", tmp / "sandbox.db")
        sbx = ST.connect(tmp / "sandbox.db")
        sim = CLI.simulate(sbx, "B_wc2021", ["X05"])
        sbx.close()
        sbx_rows = [{"rank_feasible": n + 1, "blocks": r["blocks"], "in": r["in"],
                     "max_loss": F(Fraction(r["max_loss"])), "mean_loss_pct": round(r["mean_loss_f"] * 100, 4)}
                    for n, r in enumerate(sim)]
        mon_all = None
        for s in stages:
            state = ST.derive(ST.visible(con, s))
            facts = state["facts"]
            streams = {}
            for f in facts:
                streams[f["stream"]] = streams.get(f["stream"], 0) + 1
            proj = {"stage": stage_meta(con, s, hashes), "sources": sources_at(order[s], order), "app_data_version": APP_DATA_VERSION,
                    "counts": {"evidence_visible": state["n_evidence_visible"], "facts": len(facts),
                               "superseded": state["n_superseded"], "by_stream": streams},
                    "monitoring": monitoring_rows(facts), "retrospective": retro_rows(facts),
                    "design": None, "decision": None, "late_arrival": None}
            if order[s] >= order["A_design_maps"]:
                proj["design"] = design_view(state, items)
            if order[s] >= order["B_wc2021"]:
                proj["decision"] = decision_view(con, state, sbx_rows)
            if order[s] >= order["M2021-06"]:
                before = ST.derive(ST.visible(con, "M2021-06", seq_before_late))
                bm = monitoring_rows(before["facts"]).get("B03", [])
                am = monitoring_rows(ST.derive(ST.visible(con, "M2021-06"))["facts"]).get("B03", [])
                first_late = con.execute("SELECT MIN(seq), MAX(seq) FROM arrivals WHERE outcome='inserted' AND seq > ?",
                                         (seq_before_late,)).fetchone()
                proj["late_arrival"] = {
                    "block": "B03", "month": "2021-06", "observed": "2021-06-01 to 2021-06-30",
                    "replay_visible_from": "M2021-06 (end of June 2021, replay convention)",
                    "imported": f"arrival sequence {first_late[0]}–{first_late[1]} of {first_late[1]} (imported last)",
                    "rows_known_before_import": sum(1 for x in bm if x["month"] == "2021-06"),
                    "rows_known_after_import": sum(1 for x in am if x["month"] == "2021-06"),
                    "row_after": next((x for x in am if x["month"] == "2021-06"), None)}
            dump(OUT / "stages" / f"{s}.json", proj)
            mon_all = proj["monitoring"]
        con.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    cohort = {b: rows[0]["n_cohort"] for b, rows in mon_all.items()}
    (OUT / "cards").mkdir()
    for b in SHORTLIST:  # Phase-5 field-card maps (stage-A content only: GLCLUC 2020, WorldCover 2020); shown from stage A
        shutil.copyfile(ROOT / "reports/phase5/maps" / f"{b}_map.png", OUT / "cards" / f"{b}.png")
    checks = build_grids(design, stress, cohort, fp)
    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    manifest = {"app_data_version": APP_DATA_VERSION, "built_from": "Phase-6 evidence (commit 51fb7c7) via ecoresolve.state",
                "grid_checks": checks,
                "inputs": {str(p.relative_to(ROOT)).replace("\\", "/"): sha_bytes(p.read_bytes())
                           for p in [*(EV / f for f in ORDER), P5 / "footprints.csv", P5 / "per_block_design.csv",
                                     P5 / "per_block_stress_wc2021.csv", P6 / "partA_lineage.csv",
                                     P6 / "replay_results.json", ROOT / "configs/phase6_config.json"]},
                "files": {str(p.relative_to(OUT)).replace("\\", "/"): sha_bytes(p.read_bytes()) for p in files}}
    dump(OUT / "manifest.json", manifest)
    tot = sum(p.stat().st_size for p in files)
    print(json.dumps({"files": len(files), "bytes": tot, "grid_checks": checks}, indent=1))


if __name__ == "__main__":
    main()
