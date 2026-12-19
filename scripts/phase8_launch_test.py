"""Phase 8: launch tests of the packaged 7.0.1 release, starting from the ZIP itself (not the dist folder).

1. Extracts dist/ECORESOLVE-7.0.1.zip into <extract root>/<a folder with spaces> outside the repository and verifies
   every file against SHA256SUMS.txt (the pristine copy, later used for the browser suites).
2. On a separate copy, through the double-click launcher ("Start ECORESOLVE.cmd" run via cmd.exe): cold start and
   version check, data served, occupied-port fallback, token shutdown of both, restart on the same port, and the
   altered-data-file error page (the Phase-7 launch checks, unchanged in substance).
Writes reports/phase8/launch_test.json. Usage: python scripts/phase8_launch_test.py "<extract root>"
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIP = ROOT / "dist/ECORESOLVE-7.0.1.zip"
PORT = 18911

spec = importlib.util.spec_from_file_location("p7launch", ROOT / "scripts/phase7_launch_test.py")
L7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L7)
get, start, stop = L7.get, L7.start, L7.stop


def main(extract_root: Path) -> None:
    res = {"zip": str(ZIP.relative_to(ROOT)).replace("\\", "/"), "zip_sha256": hashlib.sha256(ZIP.read_bytes()).hexdigest(), "checks": []}

    def check(name, ok, detail=""):
        res["checks"].append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
        print(("PASS " if ok else "FAIL ") + name + (f"  - {detail}" if detail else ""))

    assert ROOT not in extract_root.resolve().parents, "extract outside the repository"
    clean = extract_root / "Clean Copy With Spaces"
    if clean.exists():
        shutil.rmtree(clean)
    clean.mkdir(parents=True)
    with zipfile.ZipFile(ZIP) as z:
        names = z.namelist()
        check("archive members stay inside one top folder (no absolute or parent paths)",
              all(n.startswith("ECORESOLVE-7.0.1/") and ".." not in n and not n.startswith("/") for n in names), len(names))
        z.extractall(clean)
    rel = clean / "ECORESOLVE-7.0.1"
    sums = [l.split("  ", 1) for l in (rel / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    bad = [n for h, n in sums if hashlib.sha256((rel / n).read_bytes()).hexdigest() != h]
    check("every extracted file matches SHA256SUMS.txt", not bad and len(sums) == len(names) - 1, f"{len(sums)} files; mismatches {bad[:5]}")
    res["pristine_copy"] = str(rel).replace(str(Path.home()), "~")  # no user-profile path in the record
    res["folder_has_spaces"] = " " in str(rel)
    work = extract_root / "Launch Test Copy" / "ECORESOLVE 7.0.1"
    if work.parent.exists():
        shutil.rmtree(work.parent)
    shutil.copytree(rel, work)
    try:
        p1, url1, out1 = start(work, PORT)
        ok = url1 == f"http://127.0.0.1:{PORT}/"
        h = json.loads(get(url1 + "api/health")[1]) if ok else {}
        check("cold start from a path with spaces via the double-click launcher", ok and h.get("status") == "ok", out1)
        check("versions: app 7.0.1, evidence/data 7.0.0", (h.get("app_version"), h.get("data_version")) == ("7.0.1", "7.0.0"), h)
        s, body = get(url1 + "data/stages/B_wc2021.json")
        check("serves the data bundle", s == 200 and b"259/2074" in body)
        s, body = get(url1 + "js/app.js")
        check("serves the 7.0.1 client", s == 200 and b'APP_VERSION = "7.0.1"' in body)
        p2, url2, out2 = start(work, PORT)
        check("occupied port: second instance falls back to the next free port", url2 == f"http://127.0.0.1:{PORT + 1}/" and any("was busy" in l for l in out2), out2)
        check("clean shutdown of instance 2 via the API", stop(url2) == 200 and p2.wait(timeout=15) is not None)
        check("clean shutdown of instance 1 via the API", stop(url1) == 200 and p1.wait(timeout=15) is not None)
        time.sleep(0.5)
        p3, url3, out3 = start(work, PORT)
        check("restart on the original port after shutdown", url3 == f"http://127.0.0.1:{PORT}/" and json.loads(get(url3 + "api/health")[1])["status"] == "ok", out3)
        stop(url3)
        p3.wait(timeout=15)
        f = work / "data/stages/A_design_maps.json"
        f.write_bytes(f.read_bytes().replace(b"65/1463", b"65/1464"))
        p4, url4, out4 = start(work, PORT)
        body = b""
        try:
            get(url4)
            code = 200
        except urllib.error.HTTPError as e:
            code, body = e.code, e.read()
        check("altered data file -> actionable error page (503), no partial data", code == 503 and b"integrity check" in body, out4)
        stop(url4)
        p4.wait(timeout=15)
    finally:
        shutil.rmtree(work.parent, ignore_errors=True)
    res["passed"] = sum(c["ok"] for c in res["checks"])
    res["total"] = len(res["checks"])
    res["python"] = subprocess.run(["py", "-3", "--version"], capture_output=True, text=True).stdout.strip()
    (ROOT / "reports/phase8").mkdir(parents=True, exist_ok=True)
    (ROOT / "reports/phase8/launch_test.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"{res['passed']}/{res['total']} passed")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
