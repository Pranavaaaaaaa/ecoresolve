"""Phase 7: compact diagnostics ZIP (reports/phase7/phase7_diagnostics.zip), separate from the runnable distribution.

Holds the audit, errata, test reports, browser results, launch tests, UI parity values, screenshots and example
exports, with a SHA-256 manifest and an index whose links are relative to the ZIP root. No app data bundle, research
caches, credentials or absolute paths. Usage: python scripts/phase7_package_diagnostics.py
"""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/phase7/phase7_diagnostics.zip"
MEMBERS = [
    "reports/phase7_input_audit.md", "reports/phase7_errata_addendum.md", "reports/phase7_test_report.md",
    "reports/phase7_ui_parity.md", "reports/phase7_demo_script.md", "reports/phase7_verdict.md", "app/README.md",
    "data/processed/phase7/input_audit.json", "reports/phase7/e2e_results.json", "reports/phase7/launch_test.json",
    "reports/phase7/distribution.json", "reports/phase7/pytest_phase7.txt",
]


def main() -> None:
    files = [ROOT / m for m in MEMBERS]
    files += sorted((ROOT / "reports/phase7/screenshots").glob("*.png")) + sorted((ROOT / "reports/phase7/exports").glob("*"))
    missing = [str(f) for f in files if not f.exists()]
    assert not missing, missing
    manifest = {}
    index = ["# ECORESOLVE Phase 7 diagnostics (2026-12-19)", "",
             "All links are relative to this folder. The runnable app is distributed separately (dist/ECORESOLVE-7.0.0.zip).", ""]
    if OUT.exists():
        OUT.unlink()
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in files:
            rel = f.relative_to(ROOT).as_posix()
            b = f.read_bytes()
            assert b"C:\\Users" not in b and b"C:/Users" not in b and b"prana" not in b.lower() or f.suffix in {".png", ".pdf"}, rel
            manifest[rel] = {"sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)}
            info = zipfile.ZipInfo(rel, date_time=(2026, 12, 19, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, b)
            index.append(f"- [{rel}]({rel})")
        for name, data in (("MANIFEST.json", json.dumps(manifest, indent=1)), ("INDEX.md", "\n".join(index) + "\n")):
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 19, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    # verify: re-open, check every checksum and every index link
    with zipfile.ZipFile(OUT) as z:
        names = set(z.namelist())
        bad = [k for k, v in manifest.items() if hashlib.sha256(z.read(k)).hexdigest() != v["sha256"]]
        links = [l.split("](")[1].rstrip(")") for l in z.read("INDEX.md").decode().splitlines() if "](" in l]
    rec = {"zip": "reports/phase7/phase7_diagnostics.zip", "members": len(manifest) + 2, "bytes": OUT.stat().st_size,
           "sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(), "checksum_failures": len(bad),
           "broken_links": [l for l in links if l not in names]}
    (ROOT / "reports/phase7/phase7_diagnostics_manifest.json").write_text(json.dumps({**rec, "files": manifest}, indent=1), encoding="utf-8")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
