"""Phase 6: compact checksummed diagnostics ZIP with relative links verified after extraction.

Excludes raw imagery, SQLite stores, credentials, restricted inputs and any personal data. Includes the evidence JSONL
files so the replay can be rebuilt with the CLI from the ZIP plus the repository code.
Usage: python scripts/phase6_package.py
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/phase6/phase6_diagnostics.zip"
P6 = ROOT / "data/processed/phase6"

GROUPS = {
    "reports": ["reports/phase6_verdict.md", "reports/phase6_results.md", "reports/phase6_errata.md",
                "reports/phase6_access_audit.md", "reports/phase6_commands.md", "reports/phase6_test_report.md"],
    "research": ["research/phase6_protocol.md", "research/phase6_validation_design_v2.md"],
    "config": ["configs/phase6_config.json", "configs/phase6_evidence_schema.json"],
    "figures": ["reports/phase6/fig_before_after_maps.png", "reports/phase6/fig_111_alternatives.png",
                "reports/phase6/fig_monitoring_shortlist.png"],
    "partA": [str(p.relative_to(ROOT)) for p in sorted(P6.glob("partA_*"))] + ["data/processed/phase6/planning_record_v2.json"],
    "replay": ["data/processed/phase6/replay_results.json", "data/processed/phase6/replay_manifest.json",
               "data/processed/phase6/replay_timeline_B03.csv", "data/processed/phase6/partC_111_alternatives.csv",
               "data/processed/phase6/monitoring_series_2020_2022.csv", "data/processed/phase6/input_fingerprints.json"],
    "evidence": [str(p.relative_to(ROOT)) for p in sorted((P6 / "evidence").glob("*.jsonl"))],
    "export": [str(p.relative_to(ROOT)) for p in sorted((P6 / "export").glob("*"))],
    "code": ["scripts/phase6_build_evidence.py", "scripts/phase6_audit.py", "scripts/phase6_replay.py",
             "scripts/phase6_package.py", "src/ecoresolve/state/__init__.py", "src/ecoresolve/state/store.py",
             "src/ecoresolve/state/views.py", "src/ecoresolve/state/monitor.py", "src/ecoresolve/state/cli.py",
             "src/ecoresolve/planning/regret_bounds.py", "src/ecoresolve/planning/replan.py",
             "tests/test_phase6_regret_bounds.py", "tests/test_phase6_state.py"],
    "manuscript": ["manuscripts/landsat_recovery_limits_draft2_2.md", "manuscripts/draft2_changelog.md"],
    "brief": ["ECORESOLVE_Phase_6.md", "ECORESOLVE_Phase_5_regret_audit.csv"],
}
# Phase-5 site cards with a working layout: cards/field_cards.md + cards/maps/*.png
CARDS = [("cards/field_cards.md", "reports/phase5/field_cards.md"),
         ("cards/field_review_form_blank.md", "reports/phase5/field_review_form_blank.md")] + \
        [(f"cards/maps/{b}_map.png", f"reports/phase5/maps/{b}_map.png") for b in ("B03", "X05", "X06", "X07", "X17")]
LINK = re.compile(r"\]\(([^)#\s]+)\)")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> None:
    entries = []
    for g, files in GROUPS.items():
        for f in files:
            entries.append((f"{g}/{Path(f).name}", f))
    entries += CARDS
    names = [a for a, _ in entries]
    assert len(names) == len(set(names)), "duplicate archive names"
    for a, f in entries:
        assert not any(x in f.lower() for x in (".env", "credential", "token", ".db", "secret")), f
    man = {"artefact": "phase6_diagnostics", "date": "2026-12-19",
           "nature": "retrospective exploratory replay; SYNTHETIC material only in tests (no sandbox data included)",
           "reproduce": "python scripts/phase6_audit.py && python scripts/phase6_replay.py (needs the repository and its "
                        "cached development grids); or replay only: python -m ecoresolve.state.cli init --db s.db && "
                        "python -m ecoresolve.state.cli import --db s.db evidence/*.jsonl",
           "files": []}
    readme = ("ECORESOLVE Phase 6 diagnostics (local; not for publication without PI approval).\n"
              "Start with reports/phase6_verdict.md. Evidence JSONL files can be imported with the CLI in code/.\n"
              "Phase-5 site cards are under cards/ with working relative map links.\n"
              "MANIFEST.json lists the SHA-256 of every file.\n")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, src in entries:
            b = (ROOT / src).read_bytes()
            z.writestr(arc, b)
            man["files"].append({"archive_path": arc, "source": src, "bytes": len(b), "sha256": sha(b)})
        z.writestr("README.txt", readme)
        z.writestr("MANIFEST.json", json.dumps(man, indent=1))
    # ---- verify after extraction: checksums and every relative markdown link
    with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(OUT) as z:
        z.extractall(td)
        T = Path(td)
        m = json.loads((T / "MANIFEST.json").read_text())
        bad = [f["archive_path"] for f in m["files"] if sha((T / f["archive_path"]).read_bytes()) != f["sha256"]]
        broken, checked = [], 0
        for md in T.rglob("*.md"):
            for link in LINK.findall(md.read_text(encoding="utf-8")):
                if "://" in link or link.startswith("mailto:"):
                    continue
                if not link.lower().endswith((".png", ".md", ".csv", ".json", ".jsonl", ".geojson")):
                    continue
                checked += 1
                target = (md.parent / link).resolve()
                if not target.exists():
                    broken.append(f"{md.relative_to(T)} -> {link}")
    card_links = [l for l in LINK.findall((ROOT / "reports/phase5/field_cards.md").read_text(encoding="utf-8"))]
    result = {"zip": str(OUT.relative_to(ROOT)), "bytes": OUT.stat().st_size, "zip_sha256": sha(OUT.read_bytes()),
              "files": len(m["files"]), "checksum_failures": bad, "relative_links_checked": checked,
              "broken_links": broken, "card_links": card_links}
    (OUT.parent / "phase6_diagnostics_manifest.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))
    assert not bad
    # links that point outside the archive (repository paths quoted in reports) are reported, cards must resolve
    assert not [b for b in broken if b.startswith("cards")], broken


if __name__ == "__main__":
    main()
