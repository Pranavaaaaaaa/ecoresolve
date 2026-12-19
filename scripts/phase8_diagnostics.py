"""Phase 8: build reports/phase8/phase8_diagnostics.zip (compact), then extract it to a temporary folder and verify it.

Contents: Phase-8 reports and the manuscript review copy, test logs and results, parity checks, example exports (the
CSV files actually downloaded by the browser tests), matched before/after screenshots and brief PDFs, demo screenshots,
and MANIFEST.json (SHA-256 of every member). INDEX.md links every member by relative path.
Verification after extraction: every member's SHA-256 equals the manifest; every relative link in INDEX.md and in the
included Markdown reports that points inside the archive resolves.
Writes reports/phase8/phase8_diagnostics_manifest.json (with the archive's own SHA-256, which cannot be inside it).
Usage: python scripts/phase8_diagnostics.py
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIP = ROOT / "reports/phase8/phase8_diagnostics.zip"
R8 = "reports/phase8"

DOCS = ["reports/phase8_verdict.md", "reports/phase8_test_report.md", "reports/phase8_ui_parity.md",
        "reports/phase8_engineering_report.md", "reports/phase8/architecture.svg", "reports/phase8_demo_script.md",
        "reports/phase8_commands.md", "reports/phase8_pi_checklist.md", "reports/phase8_contribution_log.md",
        "reports/phase8_final_project_summary.md", "reports/phase8_acceptance_plan.md",
        "manuscripts/landsat_recovery_limits_draft3.md", "manuscripts/draft3_changelog.md",
        "manuscripts/draft3_evidence_table.md"]
LOGS = [f"{R8}/launch_test.json", f"{R8}/distribution.json", f"{R8}/pytest_full.txt", f"{R8}/values_verification.json",
        f"{R8}/after_run.log", f"{R8}/after_p7suite_run.log", f"{R8}/before/before_run.log",
        f"{R8}/after/phase8_regressions_after.json", f"{R8}/before/phase8_regressions_before.json",
        f"{R8}/after_p7suite/e2e_results.json", f"{R8}/demo/demo_walkthrough.json",
        "data/processed/phase8/hash_compare_initial_vs_final.json", "data/processed/phase8/hashes_initial.json",
        "data/processed/phase8/hashes_final.json"]
MATCHED = ["map_desktop.png", "map_phone.png", "desktop_fit_context_on.png", "desktop_fit_context_off.png",
           "phone_fit_context_on.png", "desktop_zoom_X05.png", "desktop_zoom_X13.png", "phone_zoom_X05.png",
           "phone_zoom_X13.png", "print_map_area.png", "screen_map_area.png", "phone_decision.png",
           "compare_2021only.png", "compare_hectares_rank7.png", "simulation.png",
           "brief_S00_archive.pdf", "brief_M2021-06.pdf", "brief_A_design_maps.pdf", "brief_B_wc2021.pdf"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def members() -> list[str]:
    m = list(DOCS) + list(LOGS)
    for f in MATCHED:
        m += [f"{R8}/before/screenshots/before_{f}", f"{R8}/after/screenshots/after_{f}"]
    m += sorted(str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / R8 / "after/csv").glob("*.csv"))
    m += sorted(str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / R8 / "after_p7suite/exports").glob("*"))
    m += sorted(str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / R8 / "demo").glob("*.png"))
    missing = [x for x in m if not (ROOT / x).is_file()]
    assert not missing, missing
    return m


def index(mem: list[str]) -> str:
    groups = [("Verdict and reports", [x for x in mem if x in DOCS[:11]]),
              ("Manuscript review copy", [x for x in mem if x.startswith("manuscripts/")]),
              ("Test logs and results", [x for x in mem if x in LOGS]),
              ("Example exports (CSV files downloaded by the browser tests; brief PDFs from the Phase-7 suite)",
               [x for x in mem if "/csv/" in x or "/exports/" in x]),
              ("Before (7.0.0) and after (7.0.1) screenshots and brief PDFs, matched by name",
               [x for x in mem if "/screenshots/" in x]),
              ("Corrected demo, step by step on the packaged release", [x for x in mem if "/demo/" in x and x.endswith(".png")])]
    out = ["# ECORESOLVE Phase 8 diagnostics", "",
           "Application release 7.0.1 (data 7.0.0). Historical research prototype; field verification unknown.",
           "Every link below is relative to this file. `MANIFEST.json` lists the SHA-256 of every member.", ""]
    for title, xs in groups:
        out += [f"## {title}", ""] + [f"- [{x}]({x})" for x in xs] + [""]
    return "\n".join(out)


LINK = re.compile(r"\]\(([^)\s]+)\)")


def main() -> None:
    mem = members()
    idx = index(mem)
    files = {x: {"sha256": sha(ROOT / x), "bytes": (ROOT / x).stat().st_size} for x in mem}
    manifest = {"archive": "reports/phase8/phase8_diagnostics.zip", "date": "2026-12-19", "app_version": "7.0.1",
                "data_version": "7.0.0", "members": len(mem) + 2, "files": files,
                "release_zip": json.loads((ROOT / R8 / "distribution.json").read_text(encoding="utf-8"))}
    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for x in mem:
            z.write(ROOT / x, x)
        z.writestr("INDEX.md", idx)
        z.writestr("MANIFEST.json", json.dumps(manifest, indent=1))
    # ---------------------------------------------------------------- verify after extraction
    tmp = Path(tempfile.mkdtemp(prefix="p8diag "))
    try:
        with zipfile.ZipFile(ZIP) as z:
            names = z.namelist()
            assert all(not n.startswith("/") and ".." not in n for n in names)
            z.extractall(tmp)
        man = json.loads((tmp / "MANIFEST.json").read_text(encoding="utf-8"))
        bad = [k for k, v in man["files"].items() if sha(tmp / k) != v["sha256"]]
        broken = []
        for md in [tmp / "INDEX.md"] + [tmp / x for x in mem if x.endswith(".md")]:
            for target in LINK.findall(md.read_text(encoding="utf-8")):
                if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                    continue
                t = target.split("#")[0]
                if md.name == "INDEX.md":
                    ok = (tmp / t).exists()
                else:
                    ok = (md.parent / t).exists() or not (ROOT / md.relative_to(tmp).parent / t).exists()
                    # a link that resolves in the repository but not in the archive is reported as broken
                if not ok:
                    broken.append(f"{md.relative_to(tmp).as_posix()} -> {target}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    rec = {"zip": manifest["archive"], "members": len(names), "bytes": ZIP.stat().st_size, "sha256": sha(ZIP),
           "checksum_failures": len(bad), "broken_links": broken, "verified_after_extraction": True,
           "files": files}
    (ROOT / R8 / "phase8_diagnostics_manifest.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rec.items() if k != "files"}, indent=1))


if __name__ == "__main__":
    main()
