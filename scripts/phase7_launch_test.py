"""Phase 7: launch tests of the runnable distribution on Windows (no admin rights, loopback only).

Copies dist/ECORESOLVE-7.0.0 to a temporary folder whose path contains spaces, then through the double-click
launcher ("Start ECORESOLVE.cmd", run via cmd.exe):
  1. a cold start, checked through /api/health and one data file;
  2. a second instance while the first holds the port, which must fall back to the next free port;
  3. a clean shutdown of both through POST /api/shutdown with the per-launch token; the processes must exit;
  4. a restart on the original port after shutdown;
  5. a corrupted data file, which must produce the actionable error page (HTTP 503) and no partial data.
Writes reports/phase7/launch_test.json. Usage: python scripts/phase7_launch_test.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist/ECORESOLVE-7.0.0"
PORT = 18901


def get(url, timeout=3):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()


def start(folder: Path, port: int):
    # the same quoting Explorer uses for a double-clicked .cmd in a folder with spaces
    cmdline = f'cmd.exe /s /c ""{folder / "Start ECORESOLVE.cmd"}" --no-browser --port {port}"'
    p = subprocess.Popen(cmdline, cwd=tempfile.gettempdir(),
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True,
                         creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    lines = []
    t0 = time.time()
    while time.time() - t0 < 20:
        line = p.stdout.readline()
        if not line:
            break
        lines.append(line.rstrip())
        if "Stop:" in line:
            break
    url = next((l.split("Open ")[1].split()[0] for l in lines if "Open http" in l), None)
    return p, url, lines


def stop(url: str):
    tok = json.loads(get(url + "api/session")[1])["shutdown_token"]
    req = urllib.request.Request(url + "api/shutdown", method="POST", headers={"X-ECORESOLVE-Token": tok})
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.status


def main() -> None:
    res = {"checks": []}

    def check(name, ok, detail=""):
        res["checks"].append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
        print(("PASS " if ok else "FAIL ") + name + (f"  - {detail}" if detail else ""))

    tmp = Path(tempfile.mkdtemp(prefix="ecoresolve launch "))
    folder = tmp / "My Documents copy" / "ECORESOLVE 7.0.0"
    shutil.copytree(DIST, folder)
    res["folder_has_spaces"] = " " in str(folder)
    try:
        p1, url1, out1 = start(folder, PORT)
        ok = url1 == f"http://127.0.0.1:{PORT}/"
        h = json.loads(get(url1 + "api/health")[1]) if ok else {}
        check("cold start from a path with spaces via the double-click launcher", ok and h.get("status") == "ok", out1)
        s, body = get(url1 + "data/stages/B_wc2021.json")
        check("serves the data bundle", s == 200 and b"259/2074" in body)
        p2, url2, out2 = start(folder, PORT)
        check("occupied port: second instance falls back to the next free port", url2 == f"http://127.0.0.1:{PORT + 1}/" and any("was busy" in l for l in out2), out2)
        check("clean shutdown of instance 2 via the API", stop(url2) == 200 and p2.wait(timeout=15) is not None)
        check("clean shutdown of instance 1 via the API", stop(url1) == 200 and p1.wait(timeout=15) is not None)
        time.sleep(0.5)
        p3, url3, out3 = start(folder, PORT)
        check("restart on the original port after shutdown", url3 == f"http://127.0.0.1:{PORT}/" and json.loads(get(url3 + "api/health")[1])["status"] == "ok", out3)
        stop(url3)
        p3.wait(timeout=15)
        f = folder / "data/stages/A_design_maps.json"
        f.write_bytes(f.read_bytes().replace(b"65/1463", b"65/1464"))
        p4, url4, out4 = start(folder, PORT)
        try:
            get(url4)
            code = 200
        except urllib.error.HTTPError as e:
            code, body = e.code, e.read()
        check("altered data file -> actionable error page (503), no partial data", code == 503 and b"integrity check" in body, out4)
        stop(url4)
        p4.wait(timeout=15)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    res["passed"] = sum(c["ok"] for c in res["checks"])
    res["total"] = len(res["checks"])
    res["python"] = subprocess.run(["py", "-3", "--version"], capture_output=True, text=True).stdout.strip()
    (ROOT / "reports/phase7").mkdir(parents=True, exist_ok=True)
    (ROOT / "reports/phase7/launch_test.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"{res['passed']}/{res['total']} passed")


if __name__ == "__main__":
    main()
