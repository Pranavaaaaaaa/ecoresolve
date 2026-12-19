"""Command-line interface for the Phase-6 landscape-state engine (historical replay; local only).

  python -m ecoresolve.state.cli init     --db DB [--sandbox]
  python -m ecoresolve.state.cli import   --db DB FILE.jsonl [FILE.jsonl ...]
  python -m ecoresolve.state.cli replay   --db DB [--stages S1,S2,...]
  python -m ecoresolve.state.cli inspect  --db DB --block B03 --stage B_wc2021 [--upto-seq N]
  python -m ecoresolve.state.cli compare  --db DB --a A_design_maps --b B_wc2021   (STAGE or STAGE@SEQ)
  python -m ecoresolve.state.cli simulate --db DB --stage B_wc2021 [--unavailable X05,...]
  python -m ecoresolve.state.cli export   --db DB --stage B_wc2021 --out DIR
"""
from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

from ecoresolve.planning import replan as RP
from ecoresolve.state import store as ST
from ecoresolve.state import views as VW

ROOT = Path(__file__).resolve().parents[3]
CFG_PATH = ROOT / "configs" / "phase6_config.json"
KEY_STAGES = ["S00_archive", "M2020-12", "M2021-12", "M2022-12", "A_design_maps", "B_wc2021"]


def cfg() -> dict:
    return json.loads(CFG_PATH.read_text(encoding="utf-8"))


def open_db(path, sandbox=False):
    c = cfg()
    con = ST.connect(path, sandbox=sandbox, scope=c["scope"])
    ST.add_stages(con, c["stages"])
    return con


def parse_ref(s: str):
    st, _, seq = s.partition("@")
    return st, (int(seq) if seq else None)


def frac(x):
    return None if x is None else float(x)


def simulate(con, stage: str, unavailable=()) -> list[dict]:
    state = ST.derive(ST.visible(con, stage))
    pi = VW.planning_inputs(state)
    if set(RP.LATER) - set(pi["later_lo"]):
        raise SystemExit(f"stage {stage}: WorldCover 2021 evidence not visible; six-loss replanning undefined")
    blocked = sorted(set(unavailable) | set(pi["unavailable"]))
    planned = pi["planned_k5"]
    rows = RP.evaluate(RP.candidates(planned, pi["universe"], blocked), pi["universe"], pi["design"], pi["later_lo"],
                       pi["later_hi"], 5)
    return [{"rank": r["rank"], "blocks": r["blocks"], "swaps": r["swaps"], "out": r["out"], "in": r["in"],
             "max_loss": str(r["max_loss"]), "max_loss_f": frac(r["max_loss"]), "mean_loss_f": frac(r["mean_loss"]),
             "losses": {k: (str(v) if isinstance(v, Fraction) else v) for k, v in r["losses"].items()},
             "unavailable_applied": blocked} for r in rows]


def export(con, stage: str, out: Path) -> dict:
    import pandas as pd
    from pyproj import Transformer
    state = ST.derive(ST.visible(con, stage))
    fp = pd.read_csv(ROOT / "data/processed/phase5/footprints.csv").set_index("block_id")
    to_ll = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)
    feats, blocks = [], []
    for b in fp.index:
        x0, y1 = float(fp.loc[b, "x0_utm43n"]), float(fp.loc[b, "y1_utm43n"])
        xs, ys = [x0, x0 + 1920, x0 + 1920, x0, x0], [y1, y1, y1 - 1920, y1 - 1920, y1]
        lo, la = to_ll.transform(xs, ys)
        bv = VW.block_view(state, b)
        mp = {f["scenario"]: {"value": f["value"], "lo": f["value_lo"], "hi": f["value_hi"], "missing": f["missing_reason"]}
              for f in state["facts"] if f["block_id"] == b and f["variable"] == "crop_tree_proximity_px"}
        el = [f for f in state["facts"] if f["block_id"] == b and f["variable"] == "eligible"]
        pl = [f for f in state["facts"] if f["block_id"] == b and f["variable"] == "planned_visit_k5"]
        mon = sorted([f for f in state["facts"] if f["block_id"] == b and f["stream"] == "monitoring"
                      and f["variable"] == "n_valid"], key=lambda f: f["obs_end"])
        props = {"block_id": b, "district": fp.loc[b, "district"], "utm43n_origin": [x0, y1], "size_m": 1920,
                 "eligible": (el[0]["value"] == 1.0) if el else None, "exclusion": (el[0]["label"] if el else None),
                 "crop_tree_proximity_px_by_scenario": mp, "planned_visit_k5_phase5": (pl[0]["value"] == 1.0) if pl else None,
                 "field_verification": bv["field_verification"],
                 "monitoring_months_visible": len(mon), "monitoring_last_month": mon[-1]["obs_end"][:7] if mon else None}
        blocks.append(props)
        feats.append({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [[[round(a, 6), round(c, 6)]
                                                                                         for a, c in zip(lo, la)]]},
                      "properties": props})
    head = {"export": "ecoresolve_state", "version": "1.0.0", "schema": "configs/phase6_evidence_schema.json",
            "stage": stage, "state_sha256": ST.state_hash(state),
            "conventions": {"crs_geometry": "EPSG:4326 (lon, lat)", "crs_grid": "EPSG:32643", "pixel_ha": 0.09,
                            "time": "stages are ordered replay steps; availability is a replay convention unless stated",
                            "missing": "null + missing reason; zero is a measured value",
                            "quality": "per-record quality_flag in the store", "field_verification": "unknown unless a field record exists"},
            "nature": "historical replay; planning prototype; not an operational digital twin; aggregate 1.92 km block footprints only"}
    out.mkdir(parents=True, exist_ok=True)
    (out / f"state_{stage}.json").write_text(json.dumps({**head, "blocks": blocks}, indent=1, sort_keys=True, default=str),
                                             encoding="utf-8")
    (out / f"blocks_{stage}.geojson").write_text(json.dumps({"type": "FeatureCollection", **{"metadata": head},
                                                             "features": feats}, indent=1, sort_keys=True, default=str),
                                                 encoding="utf-8")
    return head


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ecoresolve-state")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("init", "import", "replay", "inspect", "compare", "simulate", "export"):
        p = sub.add_parser(name)
        p.add_argument("--db", required=True)
        if name == "init":
            p.add_argument("--sandbox", action="store_true")
        if name == "import":
            p.add_argument("files", nargs="+")
        if name == "replay":
            p.add_argument("--stages", default=",".join(KEY_STAGES))
        if name == "inspect":
            p.add_argument("--block", required=True)
            p.add_argument("--stage", required=True)
            p.add_argument("--upto-seq", type=int)
        if name == "compare":
            p.add_argument("--a", required=True)
            p.add_argument("--b", required=True)
        if name == "simulate":
            p.add_argument("--stage", default="B_wc2021")
            p.add_argument("--unavailable", default="")
            p.add_argument("--top", type=int, default=5)
        if name == "export":
            p.add_argument("--stage", required=True)
            p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "init":
        con = open_db(a.db, sandbox=a.sandbox)
        print(json.dumps({"db": a.db, "schema_version": ST.SCHEMA_VERSION, "scope": ST.scope(con)}, indent=1))
        return 0
    con = ST.connect(a.db)
    if a.cmd == "import":
        for f in a.files:
            recs = [json.loads(l) for l in Path(f).read_text(encoding="utf-8").splitlines() if l.strip()]
            print(f, ST.ingest(con, recs))
    elif a.cmd == "replay":
        for s in a.stages.split(","):
            sn = ST.snapshot(con, s)
            print(s, sn["snapshot_id"], sn["state"]["n_evidence_visible"], "facts", len(sn["state"]["facts"]))
    elif a.cmd == "inspect":
        print(json.dumps(VW.block_view(ST.derive(ST.visible(con, a.stage, a.upto_seq)), a.block), indent=1, default=str))
    elif a.cmd == "compare":
        sa, sb = (ST.derive(ST.visible(con, *parse_ref(x))) for x in (a.a, a.b))
        d = ST.compare(sa, sb)
        print(json.dumps({"added": len(d["added"]), "removed": len(d["removed"]), "changed": len(d["changed"]),
                          "changed_examples": d["changed"][:3], "added_variables": sorted({(f["stream"], f["variable"])
                                                                                           for f in d["added"]})},
                         indent=1, default=str))
    elif a.cmd == "simulate":
        rows = simulate(con, a.stage, [x for x in a.unavailable.split(",") if x])
        print(json.dumps({"n_candidates": len(rows), "top": rows[:a.top]}, indent=1))
    elif a.cmd == "export":
        print(json.dumps(export(con, a.stage, Path(a.out)), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
