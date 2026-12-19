"""Read planning inputs and block views out of a derived state (Phase 6). Pure functions of the derived facts."""
from __future__ import annotations

DESIGN = ("glcluc_60m", "glcluc_120m", "wc2020_60m", "wc2020_120m")
LATER = ("wc2021_60m", "wc2021_120m")


def _facts(state, **match):
    return [f for f in state["facts"] if all(f.get(k) == v for k, v in match.items())]


def planning_inputs(state: dict) -> dict:
    """Eligible universe (sorted ids), design pixel counts, and 2021 intervals if visible. Conflicts raise."""
    for f in state["facts"]:
        if f["status"] == "conflict" and f["stream"] in ("map", "decision"):
            raise ValueError(f"unresolved conflict in {f['block_id']} {f['variable']} {f['scenario']}")
    elig = sorted(f["block_id"] for f in _facts(state, stream="map", variable="eligible") if f["value"] == 1.0)
    px = {}
    for f in _facts(state, stream="map", variable="crop_tree_proximity_px"):
        px[(f["block_id"], f["scenario"])] = f
    design = {s: [int(px[(b, s)]["value"]) for b in elig] for s in DESIGN if all((b, s) in px for b in elig)}
    later_lo = {s: [int(px[(b, s)]["value_lo"]) for b in elig] for s in LATER if all((b, s) in px for b in elig)}
    later_hi = {s: [int(px[(b, s)]["value_hi"]) for b in elig] for s in LATER if all((b, s) in px for b in elig)}
    unavailable = sorted(f["block_id"] for f in _facts(state, stream="decision", variable="available_for_visit")
                         if f["value"] == 0.0)
    planned = sorted(f["block_id"] for f in _facts(state, stream="decision", variable="planned_visit_k5") if f["value"] == 1.0)
    return {"universe": elig, "design": design, "later_lo": later_lo, "later_hi": later_hi,
            "unavailable": unavailable, "planned_k5": planned,
            "variables_visible": sorted({(f["stream"], f["variable"], f.get("scenario") or "") for f in state["facts"]})}


def field_status(state: dict, block: str) -> str:
    f = _facts(state, stream="field", block_id=block, variable="field_verification")
    if not f:
        return "unknown"
    x = f[0]
    tag = "SYNTHETIC " if x.get("synthetic") else ""
    return tag + ("verified" if x.get("value") == 1.0 else "not_verified" if x.get("value") == 0.0 else "unknown")


def block_view(state: dict, block: str) -> dict:
    fs = [f for f in state["facts"] if f["block_id"] == block]
    out = {"block_id": block, "field_verification": field_status(state, block), "streams": {}}
    for f in fs:
        out["streams"].setdefault(f["stream"], []).append(
            {k: f.get(k) for k in ("variable", "scenario", "source", "source_version", "obs_start", "obs_end", "status",
                                   "value", "value_lo", "value_hi", "unit", "support", "missing_reason", "label")})
    return out
