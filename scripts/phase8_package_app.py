"""Phase 8: assemble the ECORESOLVE 7.0.1 release (dist/ECORESOLVE-7.0.1/ and dist/ECORESOLVE-7.0.1.zip).

Same rules as the Phase-7 packager (scripts/phase7_package_app.py, which built 7.0.0 and is left unchanged): only the
standard-library server, the static web app and the allowlisted data bundle; no research code, caches, raw imagery,
secrets, absolute paths, development dependencies or test fixtures. The 7.0.0 release is never touched. The app release
version (7.0.1) is distinct from the unchanged evidence/data version (7.0.0).
Usage: python scripts/phase8_package_app.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
VERSION = "7.0.1"
DATA_VERSION = "7.0.0"
NAME = f"ECORESOLVE-{VERSION}"
DIST = ROOT / "dist"
OUT = DIST / NAME
ALLOWED_EXT = {".py", ".html", ".css", ".js", ".json", ".png", ".svg", ".txt", ".md", ".cmd"}

spec = importlib.util.spec_from_file_location("p7pkg", ROOT / "scripts/phase7_package_app.py")
p7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p7)

README = p7.README.replace("ECORESOLVE 7.0.0 - Survey planning in Karnataka", f"ECORESOLVE {VERSION} - Survey planning in Karnataka") + f"""
Versions
--------
Application release {VERSION} (Phase 8 maintenance release). Evidence/data bundle version {DATA_VERSION}, unchanged
from release 7.0.0: no scientific input, score, plan or date was changed.

Changes in {VERSION}: district outlines and graticule drawn in place on the interactive map (vertical transform
corrected); map tools moved above the map with a block picker, readable overlay name, legend, loading and failure
messages; Zoom to Block fills about 60 % of the free map area; one resolved view state for the plan, comparator,
preference, simulation, units, filters, stage, CSV and printable brief; CSV columns name their units; stage changes
commit atomically (late or failed responses can no longer mix stages); printing pauses playback.
"""


def main() -> None:
    assert VERSION != "7.0.0", "never rebuild the 7.0.0 release"
    srv = (APP / "server.py").read_text(encoding="utf-8")
    assert f'APP_VERSION = "{VERSION}"' in srv and f'EXPECTED_DATA_VERSION = "{DATA_VERSION}"' in srv, "server.py version mismatch"
    assert json.loads((APP / "data/manifest.json").read_text(encoding="utf-8"))["app_data_version"] == DATA_VERSION
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copy2(APP / "server.py", OUT / "server.py")
    shutil.copytree(APP / "web", OUT / "web")
    shutil.copytree(APP / "data", OUT / "data")
    (OUT / "Start ECORESOLVE.cmd").write_bytes(p7.LAUNCHER.replace("ECORESOLVE 7.0.0", f"ECORESOLVE {VERSION}").replace("\n", "\r\n").encode("ascii"))
    (OUT / "README.txt").write_text(README, encoding="utf-8", newline="\r\n")
    (OUT / "NOTICE.txt").write_text(p7.NOTICE, encoding="utf-8", newline="\r\n")
    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    bad = [p for p in files if p.suffix.lower() not in ALLOWED_EXT]
    assert not bad, bad
    assert not any(part in {"e2e", "node_modules", "fixtures", "__pycache__", ".venv"} for p in files for part in p.relative_to(OUT).parts), "test or development files in the release"
    leak = re.compile(r"C:\\\\Users|C:/Users|prana|gcloud|api[_-]?key|token\s*[:=]\s*['\"][A-Za-z0-9]", re.I)
    for p in files:
        if p.suffix.lower() in {".png"}:
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        m = leak.search(t)
        assert not m or (p.name == "server.py" and "token" in m.group(0).lower()), (p, m and m.group(0))
    sums = {str(p.relative_to(OUT)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    (OUT / "SHA256SUMS.txt").write_text("".join(f"{h}  {k}\n" for k, h in sums.items()), encoding="utf-8")
    zpath = DIST / f"{NAME}.zip"
    if zpath.exists():
        zpath.unlink()
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(OUT.rglob("*")):
            if p.is_file():
                info = zipfile.ZipInfo(f"{NAME}/{p.relative_to(OUT).as_posix()}", date_time=(2026, 12, 19, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, p.read_bytes())
    rec = {"distribution": NAME, "app_version": VERSION, "data_version": DATA_VERSION, "files": len(files) + 1,
           "bytes_unpacked": sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()),
           "zip": str(zpath.relative_to(ROOT)).replace("\\", "/"), "zip_bytes": zpath.stat().st_size,
           "zip_sha256": hashlib.sha256(zpath.read_bytes()).hexdigest(), "runtime_dependencies": "Python >= 3.9 standard library only",
           "release_7_0_0_zip_sha256": hashlib.sha256((DIST / "ECORESOLVE-7.0.0.zip").read_bytes()).hexdigest()}
    (ROOT / "reports/phase8").mkdir(parents=True, exist_ok=True)
    (ROOT / "reports/phase8/distribution.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
