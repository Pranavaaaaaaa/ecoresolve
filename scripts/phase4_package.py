"""Phase-4 section 5: compact ZIP of row-level predictions and diagnostics for strategic review.

Held-out cells were kept sealed (strategist Option 1), so there are NO held-out predictions. The ZIP contains:
- development row-level predictions (Phase-3 primary run; the Phase-4 rainfall sensitivity is incomplete, no rows);
- development score, uncertainty and sensitivity tables;
- the Phase-4 audits;
- the eligibility record (screening frame counts only, no outcome) and the freeze files.

Excluded by rule: raw imagery (npz/tif), caches, credentials, copyrighted full texts (pdf), and the unrelated
untracked file reports/phase3/karnataka_debug_summary.zip.

Usage: python scripts/phase4_package.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

from ecoresolve.provenance import write_manifest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "phase4" / "phase4_diagnostics.zip"

FILES = {
    "development_predictions": [
        "reports/phase3/predictions_primary.csv",
    ],
    "development_scores_uncertainty_sensitivity": [
        "reports/phase3/period_scores_primary.csv", "reports/phase3/sensitivity_table.csv",
        "reports/phase3/cluster_deletion.csv", "reports/phase3/cell_deletion.csv", "reports/phase3/calibration_M4.csv",
        "reports/phase3/cutoff_invariance.csv", "reports/phase3/hindcast_summary.json", "reports/phase3/label_status_by_biome.csv",
        "reports/phase3/attrition_table.csv", "reports/phase3/descriptive_shrub_open.csv",
        "reports/phase4/rain_sensitivity_download_log.json", "reports/phase4/chirps_availability_check.json",
    ],
    "phase4_audits": [
        "reports/phase4/dev_audit.json", "reports/phase4/dev_audit_coverage_scored_vs_test.csv",
        "reports/phase4/dev_audit_period_issue_map.csv", "reports/phase4/dryrun_dev_pseudo_holdout.json",
        "reports/phase4_errata_phase3.md", "reports/phase4_access_audit.md", "reports/phase4_verdict.md",
        "reports/phase4_rain_sensitivity.md",
    ],
    "eligibility_and_locks": [
        "reports/phase4/coverage_disposition_prelabel.json", "reports/phase4/eligibility_cci_vs_glcluc.csv",
        "data/processed/phase4/frame_feasibility_phase4.csv", "data/processed/phase4/sealed_holdouts.json",
        "data/processed/phase4/extraction_log_phase4.jsonl", "research/phase4_eligibility_discrepancy.md",
    ],
    "freeze": [
        "research/phase4_protocol.md", "configs/phase4_manifest.json", "configs/phase4_freeze_hashes.json",
    ],
}
FORBIDDEN_SUFFIX = {".npz", ".npy", ".tif", ".tiff", ".nc", ".pdf", ".parquet", ".zip", ".env"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    rows, missing = [], []
    for group, fs in FILES.items():
        for f in fs:
            p = ROOT / f
            assert p.suffix.lower() not in FORBIDDEN_SUFFIX, f
            if not p.exists():
                missing.append(f)
                continue
            rows.append({"group": group, "path": f, "bytes": p.stat().st_size, "sha256": sha(p)})
    assert not missing, f"missing files: {missing}"
    for r in rows:   # no credential-like content
        txt = (ROOT / r["path"]).read_text(encoding="utf-8", errors="ignore")
        for bad in ("BEGIN PRIVATE KEY", "aws_secret", "client_secret", "refresh_token", "api_key="):
            assert bad not in txt, (r["path"], bad)
    readme = (
        "ECORESOLVE Phase 4 diagnostics (2026-12-19)\n\n"
        "Verdict: INCONCLUSIVE (pre-specified coverage failure). Both Mediterranean held-out cells had no eligible\n"
        "tall-tree block under the frozen GLCLUC frame. The strategist chose Option 1: the other 10 held-out cells stay\n"
        "SEALED. There are therefore NO held-out predictions or scores in this archive.\n\n"
        "Contents: development row-level predictions (Phase-3 primary run) with their labels. The Phase-4 development\n"
        "rainfall sensitivity is INCOMPLETE (download stopped at 78.5%; no result; see its download log). Also: development score/uncertainty/sensitivity tables, Phase-4 audits, the eligibility record\n"
        "(screening-frame counts only) and the freeze files. MANIFEST.json lists the SHA-256 of every file.\n\n"
        "Not included: raw imagery, caches, credentials, copyrighted full texts. All rows are SPECTRAL stress flags\n"
        "(joint NDVI+NDMI), not ecological or physiological states.\n")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for r in rows:
            z.write(ROOT / r["path"], arcname=f"{r['group']}/{Path(r['path']).name}")
        z.writestr("README.txt", readme)
        z.writestr("MANIFEST.json", json.dumps(rows, indent=1))
    names = zipfile.ZipFile(OUT).namelist()
    assert len(names) == len(set(names)), "duplicate archive names"
    write_manifest(OUT.with_name("phase4_diagnostics_manifest.json"), artefact="Phase-4 diagnostics ZIP",
                   sources=[{"name": r["path"], "identifier": r["sha256"], "native_resolution": "n/a (derived table)",
                             "licence": "project-internal; no raw third-party data", "access_date": "2026-12-19"} for r in rows],
                   parameters={"files": len(rows), "groups": list(FILES)}, outputs=[OUT],
                   notes="development only; held-out cells sealed (strategist Option 1); no imagery, caches or full texts")
    print(OUT.relative_to(ROOT), round(OUT.stat().st_size / 1e6, 2), "MB,", len(rows), "files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
