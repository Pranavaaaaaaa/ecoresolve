"""Phase 5 boundary: compact diagnostics ZIP with hashes and enough tables to reproduce the selection.

Reproduce the k = 5 minimax selection from the ZIP alone:
    import pandas as pd; from survey import minimax_select
    t = pd.read_csv("tables/per_block_design.csv"); e = t[t.eligible].sort_values("block_id")
    V = e[[f"v_{s}_px" for s in ["glcluc_60m","glcluc_120m","wc2020_60m","wc2020_120m"]]].to_numpy("int64")
    minimax_select(e.block_id.tolist(), V, 5)
Excluded by rule: raw imagery and grids (npz/tif), caches, credentials, PDFs/full texts, and the unrelated untracked
reports/phase3/karnataka_debug_summary.zip.

Usage: python scripts/phase5_package.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

from ecoresolve.provenance import write_manifest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "phase5" / "phase5_diagnostics.zip"
P = "data/processed/phase5/"
FILES = {
    "reports": ["reports/phase5_verdict.md", "reports/phase5_results.md", "reports/phase5_lock_audit.md",
                "reports/phase5/field_cards.md", "reports/phase5/field_review_form_blank.md",
                "reports/phase5/fig_k5_regret_comparison.png", "reports/phase4_access_audit.md"],
    "maps": [f"reports/phase5/maps/{b}_map.png" for b in ("B03", "X05", "X06", "X07", "X17")],
    "tables": [P + f for f in ("per_block_design.csv", "per_scenario_design.csv", "random_benchmark.json",
                               "selection_summary.json", "per_block_stress_wc2021.csv", "per_scenario_stress_wc2021.csv",
                               "stress_summary.json", "monitoring_context_k5.csv", "planning_record_v1.json",
                               "footprints.csv", "preflight.json", "acquisition_summary.json", "acquisition_log.jsonl")],
    "frozen": [P + "frozen_shortlists.json", P + "frozen_shortlists.sha256", P + "input_fingerprints.json",
               P + "phase5_design_manifest.json", P + "phase5_stress_manifest.json", P + "phase5_cards_manifest.json",
               "configs/phase5_config.json", "research/phase5_protocol.md"],
    "code": ["src/ecoresolve/planning/survey.py", "src/ecoresolve/planning/monitoring.py", "scripts/phase5_run.py",
             "scripts/phase5_acquire.py", "scripts/phase5_preflight.py", "scripts/phase5_cards.py",
             "tests/test_phase5_planning.py"],
    "design_docs": ["research/phase5_validation_design.md", "research/phase5_positioning.md"],
}
FORBIDDEN_SUFFIX = {".npz", ".npy", ".tif", ".tiff", ".nc", ".pdf", ".parquet", ".zip", ".env"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    rows = []
    for group, fs in FILES.items():
        for f in fs:
            p = ROOT / f
            assert p.suffix.lower() not in FORBIDDEN_SUFFIX, f
            assert p.exists(), f"missing {f}"
            rows.append({"group": group, "path": f, "bytes": p.stat().st_size, "sha256": sha(p)})
    for r in rows:
        if r["path"].endswith(".png"):
            continue
        txt = (ROOT / r["path"]).read_text(encoding="utf-8", errors="ignore")
        for bad in ("BEGIN PRIVATE KEY", "aws_secret", "client_secret", "refresh_token", "api_key=", "@gmail.com"):
            assert bad not in txt, (r["path"], bad)
    frozen = json.loads((ROOT / P / "frozen_shortlists.json").read_text())
    from ecoresolve.planning.survey import shortlist_hash
    assert shortlist_hash(frozen) == (ROOT / P / "frozen_shortlists.sha256").read_text().strip()
    readme = (
        "ECORESOLVE Phase 5 diagnostics (2026-12-19). EXPLORATORY planning prototype on 31 Karnataka DEVELOPMENT blocks.\n\n"
        "Target: mapped crop-tree proximity (cropland within 60/120 m of a mapped tree in the same map), NOT agroforestry\n"
        "area, suitability, damage, benefit or a planting recommendation. Sites are 1.92 km sampling blocks, never farms.\n\n"
        "k = 5 exact minimax-regret shortlist over GLCLUC 2020 and WorldCover 2020 at 60/120 m: B03 X05 X06 X07 X17\n"
        "(worst-case regret 0.044). Frozen list SHA-256 in frozen/frozen_shortlists.sha256 (verified when packaged).\n"
        "WorldCover 2021 stress test INCOMPLETE (tie cells): lower/upper bounds only. No p-values. No field visits.\n\n"
        "Reproduce the selection: run the one-liner in MANIFEST.json key reproduce, next to tables/per_block_design.csv and code/survey.py.\n"
        "MANIFEST.json lists the SHA-256 of every file. No raw imagery, grids, caches, credentials or full texts.\n")
    reproduce = ("import pandas as pd, numpy as np; import survey as SV; t=pd.read_csv('per_block_design.csv'); "
                 "e=t[t.eligible].sort_values('block_id'); "
                 "V=e[['v_glcluc_60m_px','v_glcluc_120m_px','v_wc2020_60m_px','v_wc2020_120m_px']].to_numpy('int64'); "
                 "print(SV.minimax_select(e.block_id.tolist(), V, 5))")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for r in rows:
            z.write(ROOT / r["path"], arcname=f"{r['group']}/{Path(r['path']).name}")
        z.writestr("README.txt", readme)
        z.writestr("MANIFEST.json", json.dumps({"files": rows, "reproduce": reproduce}, indent=1))
    names = zipfile.ZipFile(OUT).namelist()
    assert len(names) == len(set(names)), "duplicate archive names"
    write_manifest(OUT.with_name("phase5_diagnostics_manifest.json"), artefact="Phase-5 diagnostics ZIP",
                   sources=[{"name": r["path"], "identifier": r["sha256"], "native_resolution": "n/a (derived)",
                             "licence": "project-internal; derived from CC BY 4.0 maps", "access_date": "2026-12-19"}
                            for r in rows],
                   parameters={"files": len(rows), "groups": list(FILES)}, outputs=[OUT],
                   notes="development blocks only; no imagery, grids, caches or full texts")
    print(OUT.relative_to(ROOT), round(OUT.stat().st_size / 1e6, 2), "MB,", len(rows), "files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
