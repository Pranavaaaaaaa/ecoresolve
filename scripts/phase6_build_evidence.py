"""Phase 6: build evidence records (JSONL) for the landscape-state engine from hash-verified Phase-5 records and the
cached development Landsat composites. Offline; no network.

Streams written to data/processed/phase6/evidence/:
  map.jsonl             GLCLUC 2020 / WorldCover 2020 design opportunity (stage A) and WorldCover 2021 intervals (stage B),
                        eligibility and support for all 31 blocks (real records from Phase-5 tables)
  decisions.jsonl       the frozen Phase-5 plan (stage A) and the Phase-5 published 2021 regret supplement (stage B)
  corrections.jsonl     Phase-6 corrections that SUPERSEDE the published supplement (conservative interval regrets)
  retrospective.jsonl   the 37 archived M0 joint-flag rows (RETROSPECTIVE labels; 10 reported, 27 suppressed)
  monitoring.jsonl      monthly 2020-01..2022-12 woody-cohort summaries for 31 blocks (real cached Landsat; past-only)
  late.jsonl            one block-month (B03, 2021-06) held back to demonstrate a late arrival
Usage: python scripts/phase6_build_evidence.py [maps|monitoring|all]
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
from ecoresolve.planning import regret_bounds as RB  # noqa: E402
from ecoresolve.state import monitor as MON  # noqa: E402
from ecoresolve.state.store import canonical, evidence_id  # noqa: E402

CFG = json.loads((ROOT / "configs/phase6_config.json").read_text(encoding="utf-8"))
P5 = ROOT / "data/processed/phase5"
EV = ROOT / "data/processed/phase6/evidence"
CACHE = ROOT / "data/intermediate/benchmark"
SCEN = ["glcluc_60m", "glcluc_120m", "wc2020_60m", "wc2020_120m"]
LATE = ("B03", "2021-06")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verified(name: str) -> Path:
    """Return a Phase-5 file path after checking its SHA-256 against the Phase-5 manifests (or git HEAD for files
    without a manifest entry)."""
    p = P5 / name
    for m in ("phase5_design_manifest", "phase5_stress_manifest", "phase5_cards_manifest"):
        for o in json.loads((P5 / f"{m}.json").read_text())["outputs"]:
            if o["path"].endswith("/" + name):
                assert sha(p) == o["sha256"], f"{name}: hash mismatch with {m}"
                return p
    import subprocess
    blob = subprocess.run(["git", "show", f"HEAD:data/processed/phase5/{name}"], cwd=ROOT, capture_output=True).stdout
    assert blob.replace(b"\r\n", b"\n") == p.read_bytes().replace(b"\r\n", b"\n"), f"{name}: differs from git HEAD"
    return p


def write(name: str, recs: list[dict]) -> None:
    EV.mkdir(parents=True, exist_ok=True)
    (EV / name).write_text("".join(canonical(r) + "\n" for r in recs), encoding="utf-8")
    print(name, len(recs))


def grid_ref(x0, y1) -> str:
    return f"EPSG:32643 x0={x0:.0f} y1={y1:.0f} 64x64x30m"


def base(stream, bid, gref, source, version, stage, variable, unit, prov, **kw):
    r = {"stream": stream, "block_id": bid, "grid_ref": gref, "source": source, "source_version": version,
         "available_stage": stage, "availability_known": 0, "variable": variable, "unit": unit, "quality_flag": "ok",
         "provenance": canonical(prov), "synthetic": 0}
    r.update(kw)
    return r


def items_by_block() -> dict:
    out = {}
    for l in (P5 / "acquisition_log.jsonl").read_text().splitlines():
        r = json.loads(l)
        if r.get("step") == "read" and r["status"] == "ok" and r["product"] in ("wc2020", "wc2021"):
            out[(r["block"], r["product"])] = r["item"]
    return out


def build_maps() -> None:
    t = pd.read_csv(verified("per_block_design.csv"))
    st = pd.read_csv(verified("per_block_stress_wc2021.csv")).set_index("block_id")
    fp = pd.read_csv(P5 / "footprints.csv").set_index("block_id")
    items = items_by_block()
    fz = json.loads(verified("frozen_shortlists.json").read_text())
    fz_hash = (P5 / "frozen_shortlists.sha256").read_text().strip()
    recs, dec = [], []
    for r in t.itertuples():
        g = grid_ref(fp.loc[r.block_id, "x0_utm43n"], fp.loc[r.block_id, "y1_utm43n"])
        pv = {"file": "data/processed/phase5/per_block_design.csv", "phase": "5", "frozen_sha256": fz_hash}
        recs.append(base("map", r.block_id, g, "phase5_design_support", "phase5-0ab5db3", "A_design_maps", "eligible",
                         "indicator", pv, value=float(bool(r.eligible)),
                         missing_reason=None, label=(r.exclusion if isinstance(r.exclusion, str) and r.exclusion else "eligible"),
                         support=float(r.support_pixels), support_unit="interior pixels with complete 120 m support in both design maps"))
        recs.append(base("map", r.block_id, g, "phase5_design_support", "phase5-0ab5db3", "A_design_maps", "support_frac",
                         "fraction of 3136 interior pixels", pv, value=float(r.support_frac)))
        for s in SCEN:
            prod, rad = s.split("_")
            src = {"glcluc": ("GLAD GLCLUC 2000-2020 v2", "2020 map; cropland epoch 2016-2019"),
                   "wc2020": ("ESA WorldCover", "v100 (2020)")}[prod]
            pp = {**pv, "grid_source": ("cached Phase-2 block grid data/intermediate/benchmark/block_*.npz, tile 20N_070E"
                                        if prod == "glcluc" else f"STAC item {items[(r.block_id, 'wc2020')]}")}
            v = getattr(r, f"v_{s}_px")
            recs.append(base("map", r.block_id, g, src[0], src[1], "A_design_maps", "crop_tree_proximity_px", "pixels (0.09 ha)",
                             pp, ref_year=2020, scenario=s, value=None if pd.isna(v) else float(v),
                             missing_reason=None if not pd.isna(v) else "no common support",
                             support=float(r.support_pixels), support_unit="common-support pixels"))
        for rad in (60, 120):
            lo, hi, und = (int(st.loc[r.block_id, f"wc2021_{rad}m_{x}"]) for x in ("lo_px", "hi_px", "undetermined_px"))
            recs.append(base("map", r.block_id, g, "ESA WorldCover", "v200 (2021)", "B_wc2021", "crop_tree_proximity_px",
                             "pixels (0.09 ha)", {"file": "data/processed/phase5/per_block_stress_wc2021.csv", "phase": "5",
                                                  "grid_source": f"STAC item {items[(r.block_id, 'wc2021')]}"},
                             ref_year=2021, scenario=f"wc2021_{rad}m", value=(float(lo) if lo == hi else None),
                             value_lo=float(lo), value_hi=float(hi),
                             missing_reason=(None if lo == hi else f"{und} pixels undetermined (unknown 2021 tie labels)"),
                             support=float(st.loc[r.block_id, "support_pixels"]), support_unit="design common-support pixels",
                             quality_flag=("ok" if lo == hi else "interval")))
    write("map.jsonl", recs)
    # ---- decisions: the frozen plan (stage A) and the published Phase-5 supplement (stage B)
    sel = set(fz["main"]["budgets"]["5"]["minimax"])
    for b in fz["main"]["eligible_ids"]:
        g = grid_ref(fp.loc[b, "x0_utm43n"], fp.loc[b, "y1_utm43n"])
        dec.append(base("decision", b, g, "phase5_frozen_shortlist", fz_hash[:16], "A_design_maps", "planned_visit_k5",
                        "indicator", {"file": "data/processed/phase5/frozen_shortlists.json", "sha256": fz_hash},
                        value=float(b in sel), label="historical planning prototype (not an instruction)"))
    sst = pd.read_csv(verified("per_scenario_stress_wc2021.csv"))
    pub = {}
    for rad in (60, 120):
        x = sst[(sst.universe == "main") & (sst.k == 5) & (sst.method == "minimax")]
        a, b = (float(x[x.bound == bd][f"regret_wc2021_{rad}m"].iloc[0]) for bd in ("lo", "hi"))
        r0 = base("decision", "SET", "27-block eligible universe", "phase5_stress_supplement", "phase5-3dc2c3d", "B_wc2021",
                  "k5_minimax_regret_wc2021", "fraction", {"file": "data/processed/phase5/per_scenario_stress_wc2021.csv",
                                                           "report": "reports/phase5_results.md section 4"},
                  scenario=f"wc2021_{rad}m", value=None, value_lo=min(a, b), value_hi=max(a, b),
                  missing_reason="interval", quality_flag="as_published",
                  label="published as 'bounds' = min/max of the all-low and all-high completions (does not bracket)")
        dec.append(r0)
        pub[rad] = r0
    write("decisions.jsonl", dec)
    # ---- corrections (Phase 6): exact conservative box bounds; supersede the published records
    ids = fz["main"]["eligible_ids"]
    corr = []
    for rad in (60, 120):
        L = [int(st.loc[b, f"wc2021_{rad}m_lo_px"]) for b in ids]
        U = [int(st.loc[b, f"wc2021_{rad}m_hi_px"]) for b in ids]
        e = RB.box_extremes([ids.index(b) for b in sorted(sel)], L, U, 5)
        corr.append(base("decision", "SET", "27-block eligible universe", "phase6_regret_correction", "phase6", "B_wc2021",
                         "k5_minimax_regret_wc2021", "fraction", {"script": "scripts/phase6_audit.py", "method":
                                                                  "exact box extremes over per-block integer intervals"},
                         scenario=f"wc2021_{rad}m", value=None, value_lo=float(e["min"]), value_hi=float(e["max"]),
                         missing_reason="interval", quality_flag="corrected",
                         supersedes=evidence_id(pub[rad]),
                         label=(f"post-hoc conservative bounds over the per-block box (not a confidence interval); "
                                f"all-low scenario {float(e['all_low']):.6f}, all-high scenario {float(e['all_high']):.6f}")))
    write("corrections.jsonl", corr)


def build_retrospective() -> None:
    m = pd.read_csv(verified("monitoring_context_k5.csv"))
    fp = pd.read_csv(P5 / "footprints.csv").set_index("block_id")
    recs = []
    for r in m.itertuples():
        fu = str(r.follow_up_end)[:10]
        stage = "S00_archive" if fu < "2020-01-01" else f"M{fu[:7]}"
        g = grid_ref(fp.loc[r.block_id, "x0_utm43n"], fp.loc[r.block_id, "y1_utm43n"])
        pv = {"file": "data/processed/phase5/monitoring_context_k5.csv", "source_table": "outcomes_v2_primary.parquet (Phase 2B)",
              "method": "M0 threshold, jensen_offset, thinned 32x32", "computed": "2026 (retrospective)"}
        common = dict(obs_start=str(r.onset)[:10], obs_end=fu, support=float(r.n_cohort),
                      support_unit="tall-tree cohort pixels (thinned)", label=f"RETROSPECTIVE {r.episode_id} ({r.episode_class})")
        recs.append(base("retrospective_label", r.block_id, g, "phase2b_m0_joint_flags", "77d3ed93", stage,
                         "n_impacted_both", "pixels", pv, value=float(r.n_impacted_both), scenario=r.episode_id, **common))
        for v in ("share_both_recovered", "share_unresolved"):
            val = getattr(r, v)
            recs.append(base("retrospective_label", r.block_id, g, "phase2b_m0_joint_flags", "77d3ed93", stage, v, "fraction",
                             pv, scenario=r.episode_id, value=None if pd.isna(val) else float(val),
                             missing_reason=None if not pd.isna(val) else r.status, **common))
    write("retrospective.jsonl", recs)


def build_monitoring() -> None:
    mc = CFG["monitoring"]
    fp = pd.read_csv(P5 / "footprints.csv").set_index("block_id")
    recs, late, rows = [], [], []
    for bid in fp.index:
        z = np.load(CACHE / f"block_{bid}.npz")
        sc = pd.read_csv(CACHE / f"scenes_{bid}.csv").set_index("item_id")
        ids = z["item_ids"]
        dates = pd.DatetimeIndex(pd.to_datetime(sc.loc[ids, "datetime"], utc=True).dt.tz_localize(None))
        keep = (dates < pd.Timestamp("2023-01-01")) & (dates >= pd.Timestamp(mc["history_start"]))
        ep = list(z["glcluc_epochs"])
        cohort = np.isin(z["glcluc"][ep.index(2015)], np.arange(27, 49)).ravel()
        d = z["data"][keep][:, :2].astype("float32").reshape(int(keep.sum()), 2, -1)[:, :, cohort]
        s = MON.block_month_series(dates[keep], d[:, 0], d[:, 1], min_n=mc["min_n"])
        s.insert(0, "block_id", bid)
        rows.append(s)
        g = grid_ref(fp.loc[bid, "x0_utm43n"], fp.loc[bid, "y1_utm43n"])
        for r in s.itertuples():
            stg = f"M{r.month}"
            mstart = f"{r.month}-01"
            mend = str((pd.Timestamp(mstart) + pd.offsets.MonthEnd(0)).date())
            pv = {"cache": f"data/intermediate/benchmark/block_{bid}.npz", "harmonisation": "Jensen et al. 2026 published",
                  "cohort": "GLCLUC 2015 trees >= 5 m", "reference": "2012-01..2019-12 past-only"}
            com = dict(obs_start=mstart, obs_end=mend, support=float(r.n_cohort), support_unit="cohort pixels")
            miss = None if r.status == "reported" else r.status
            out = [base("monitoring", bid, g, "Landsat C2 L2 (cached)", "jensen_p3 harmonised", stg, "n_valid", "pixels", pv,
                        value=float(r.n_valid), **com),
                   base("monitoring", bid, g, "Landsat C2 L2 (cached)", "jensen_p3 harmonised", stg, "n_scenes", "scenes", pv,
                        value=float(r.n_scenes), **com),
                   base("monitoring", bid, g, "Landsat C2 L2 (cached)", "jensen_p3 harmonised", stg,
                        "months_since_last_reportable", "months", pv,
                        value=None if pd.isna(r.months_since_last_reportable) else float(r.months_since_last_reportable),
                        missing_reason=None if not pd.isna(r.months_since_last_reportable) else "no earlier reportable month",
                        **com)]
            for nm in ("ndvi", "ndmi"):
                med = getattr(r, f"{nm}_median", np.nan) if hasattr(r, f"{nm}_median") else np.nan
                out.append(base("monitoring", bid, g, "Landsat C2 L2 (cached)", "jensen_p3 harmonised", stg, f"{nm}_median",
                                "index", pv, value=None if pd.isna(med) else float(med),
                                value_lo=None if pd.isna(med) else float(getattr(r, f"{nm}_p25")),
                                value_hi=None if pd.isna(med) else float(getattr(r, f"{nm}_p75")),
                                missing_reason=miss if pd.isna(med) else None, quality_flag=r.status,
                                label="value = median over valid cohort pixels; lo/hi = 25th/75th percentiles", **com))
                zz = getattr(r, f"z_{nm}_median", np.nan) if hasattr(r, f"z_{nm}_median") else np.nan
                out.append(base("monitoring", bid, g, "Landsat C2 L2 (cached)", "jensen_p3 harmonised", stg,
                                f"z_{nm}_median", "standardised anomaly", pv, value=None if pd.isna(zz) else float(zz),
                                missing_reason=(miss or "fewer than min_n pixels with a past-only reference") if pd.isna(zz) else None,
                                quality_flag=r.status, **com))
            (late if (bid, r.month) == LATE else recs).extend(out)
    write("monitoring.jsonl", recs)
    write("late.jsonl", late)
    allr = pd.concat(rows, ignore_index=True)
    allr.to_csv(ROOT / "data/processed/phase6/monitoring_series_2020_2022.csv", index=False)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("maps", "all"):
        build_maps()
        build_retrospective()
    if what in ("monitoring", "all"):
        build_monitoring()
