"""Phase 8: snapshot SHA-256 hashes of protected research inputs, the Phase-7 release, app runtime and reports.

Usage: python scripts/phase8_hashes.py <label>   (writes data/processed/phase8/hashes_<label>.json)
Compare: python scripts/phase8_hashes.py --compare initial final
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/processed/phase8"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def groups() -> dict[str, list[Path]]:
    audit = json.loads((ROOT / "data/processed/phase7/input_audit.json").read_text(encoding="utf-8"))
    g = {
        "protected_research_inputs": [ROOT / p for p in sorted(audit["protected_inputs"])],
        "phase7_release": [ROOT / "dist/ECORESOLVE-7.0.0.zip"],
        "phase7_reports": sorted((ROOT / "reports").glob("phase7_*.md")) + [ROOT / "data/processed/phase7/input_audit.json"],
        "phase6_reports": sorted((ROOT / "reports").glob("phase6_*.md")),
        "handover": [ROOT / "RESEARCH_HANDOVER.md"] + sorted(ROOT.glob("RESEARCH_HANDOVER_phase*.md")),
        "manuscripts": sorted((ROOT / "manuscripts").glob("*.md")),
        "briefs": sorted(ROOT.glob("ECORESOLVE_Phase_*.md")) + sorted(ROOT.glob("ECORESOLVE_Phase_*.csv")),
        "app_data_bundle": sorted(p for p in (ROOT / "app/data").rglob("*") if p.is_file()),
        "app_runtime_code": [ROOT / "app/server.py"] + sorted(p for p in (ROOT / "app/web").rglob("*") if p.is_file()),
        "unrelated_untracked": [ROOT / p for p in ("reports/phase3/karnataka_debug_summary.zip", "app.zip",
                                                    "reports/phase7/exports.zip", "reports/phase7/screenshots.zip")],
    }
    return g


def snapshot(label: str) -> None:
    rec = {}
    for name, files in groups().items():
        rec[name] = {p.relative_to(ROOT).as_posix(): (sha(p) if p.exists() else None) for p in files}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"hashes_{label}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(label, {k: len(v) for k, v in rec.items()})


def compare(a: str, b: str) -> None:
    A = json.loads((OUT / f"hashes_{a}.json").read_text(encoding="utf-8"))
    B = json.loads((OUT / f"hashes_{b}.json").read_text(encoding="utf-8"))
    res = {}
    for g in A:
        changed = sorted(k for k in A[g] if A[g][k] != B.get(g, {}).get(k))
        added = sorted(k for k in B.get(g, {}) if k not in A[g])
        res[g] = {"n_before": len(A[g]), "n_after": len(B.get(g, {})), "changed": changed, "added": added}
    (OUT / f"hash_compare_{a}_vs_{b}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for g, r in res.items():
        print(f"{g}: {r['n_before']}->{r['n_after']} changed={len(r['changed'])} added={len(r['added'])}")


if __name__ == "__main__":
    if sys.argv[1] == "--compare":
        compare(sys.argv[2], sys.argv[3])
    else:
        snapshot(sys.argv[1])
