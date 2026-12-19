"""Phase 7: assemble the runnable ECORESOLVE distribution (dist/ECORESOLVE-7.0.0/ and its ZIP).

The distribution holds only the local server (Python standard library), the static web app and the versioned,
allowlisted data bundle. It holds no research code, raw caches, credentials, absolute paths or internal notes, and is
kept separate from the diagnostics ZIP. Usage: python scripts/phase7_package_app.py
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
NAME = "ECORESOLVE-7.0.0"
DIST = ROOT / "dist"
OUT = DIST / NAME
ALLOWED_EXT = {".py", ".html", ".css", ".js", ".json", ".png", ".svg", ".txt", ".md", ".cmd"}

LAUNCHER = r"""@echo off
rem ECORESOLVE 7.0.0 - survey planning in Karnataka (historical research prototype).
rem Double-click to start. Runs a local server on 127.0.0.1 only; no internet; no admin rights.
setlocal
cd /d "%~dp0"
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul && set "PY=py -3"
if not defined PY (python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul && set "PY=python")
if not defined PY (
  echo ECORESOLVE needs Python 3.9 or newer, which was not found.
  echo Install it from python.org ^(choose "Install for me only"; no admin rights needed^) and start this file again.
  pause
  exit /b 1
)
%PY% "server.py" %*
if errorlevel 1 (
  echo.
  echo ECORESOLVE stopped with a problem ^(see the message above^). Nothing was changed.
  pause
)
endlocal
"""

README = """ECORESOLVE 7.0.0 - Survey planning in Karnataka
==============================================

Historical research prototype: a replay of archived 2020-2022 evidence and land-cover maps, for decision support.
Field status of every block is unknown. Not current conditions; no forecast; no claim of agroforestry, plantation
suitability, drought attribution, causal benefit or predictive accuracy.

Start
-----
1. Double-click "Start ECORESOLVE.cmd" (or run:  py -3 server.py ).
2. Your browser opens http://127.0.0.1:8765/ . If that port is busy, the next free port is used and printed.
3. Stop: press Ctrl+C in the window, or use "Stop the local server" under "Replay & sources".

Requirements: Windows 10/11 and Python 3.9 or newer (standard library only). No installation, no admin rights,
no internet. Works from any folder, including paths with spaces. Options: --port 8800, --no-browser.

What it does not do: no accounts, no uploads, no telemetry, no external requests (map tiles, fonts, scripts and data
are all local). The server answers only on 127.0.0.1 and refuses other host names. It only reads files listed in
data/manifest.json and checks their SHA-256 at start-up; a missing or altered file stops the app with a clear message.

Data and licences: see NOTICE.txt.
"""

NOTICE = """Data sources and licences (derived, generalised data only; no raw imagery)
- ESA WorldCover 2020 v100 and 2021 v200 (c) ESA WorldCover project, CC BY 4.0. Contains modified Copernicus
  Sentinel data. Derived 30 m block categories and crop-tree proximity masks.
- GLAD GLCLUC 2000-2020 v2 (University of Maryland GLAD). Derived 30 m block categories and masks; see the GLAD
  dataset page for terms.
- Landsat Collection 2 Level 2 (USGS), public domain. Derived monthly cohort summaries only.
- District outlines: geoBoundaries IND ADM2 (2021), simplified and clipped, ODbL 1.0, (c) geoBoundaries contributors.
  Generalised context only; not an official boundary.
- Phase 5 field-card maps (five PNGs) were produced in this project from the design maps above.
Software: Python standard library; no third-party runtime code. The browser test harness (not included) uses
puppeteer-core (Apache-2.0).
"""


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copy2(APP / "server.py", OUT / "server.py")
    shutil.copytree(APP / "web", OUT / "web")
    shutil.copytree(APP / "data", OUT / "data")
    (OUT / "Start ECORESOLVE.cmd").write_bytes(LAUNCHER.replace("\n", "\r\n").encode("ascii"))
    (OUT / "README.txt").write_text(README, encoding="utf-8", newline="\r\n")
    (OUT / "NOTICE.txt").write_text(NOTICE, encoding="utf-8", newline="\r\n")
    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    bad = [p for p in files if p.suffix.lower() not in ALLOWED_EXT]
    assert not bad, bad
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
    rec = {"distribution": NAME, "files": len(files) + 1, "bytes_unpacked": sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()),
           "zip": str(zpath.relative_to(ROOT)).replace("\\", "/"), "zip_bytes": zpath.stat().st_size,
           "zip_sha256": hashlib.sha256(zpath.read_bytes()).hexdigest(), "runtime_dependencies": "Python >= 3.9 standard library only"}
    (ROOT / "reports/phase7").mkdir(parents=True, exist_ok=True)
    (ROOT / "reports/phase7/distribution.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
