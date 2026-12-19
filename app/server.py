"""ECORESOLVE local application server (Python standard library only; loopback only; read-only).

    python server.py [--port 8765] [--no-browser]

* Binds to 127.0.0.1 only; rejects requests whose Host header is not this loopback address (DNS-rebinding guard).
* Serves an allowlist: the web/ directory and the built data/ directory next to this file. No directory listings,
  no uploads, no shell, no arbitrary paths. GET/HEAD only, except POST /api/shutdown with the per-launch token.
* Verifies data/manifest.json (SHA-256 of every data file and the expected data version) at start-up. If anything is
  missing or corrupt, the app shows an actionable error page instead of partial data.
* No outbound network requests; no telemetry. Content-Security-Policy restricts the page to this origin.
"""
from __future__ import annotations

import argparse
import hashlib
import http.server
import json
import mimetypes
import os
import secrets
import socket
import sys
import threading
import webbrowser
from pathlib import Path
from urllib.parse import unquote, urlparse

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
DATA = HERE / "data"
EXPECTED_DATA_VERSION = "7.0.0"
APP_VERSION = "7.0.1"
CSP = ("default-src 'self'; img-src 'self' data: blob:; style-src 'self'; script-src 'self'; connect-src 'self'; "
       "font-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml", ".ico": "image/x-icon",
         ".txt": "text/plain; charset=utf-8"}


def check_data() -> list[str]:
    """Return a list of human-readable problems (empty if the data bundle is intact)."""
    problems = []
    man = DATA / "manifest.json"
    if not WEB.joinpath("index.html").exists():
        problems.append(f"Missing application files: {WEB / 'index.html'} was not found.")
    if not man.exists():
        problems.append("Missing data bundle: data/manifest.json was not found. In the repository run "
                        "'.venv\\Scripts\\python.exe scripts\\phase7_build_app_data.py'; in the distribution, re-extract the ZIP.")
        return problems
    try:
        m = json.loads(man.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"Corrupt data/manifest.json ({e}). Rebuild the data or re-extract the distribution."]
    if m.get("app_data_version") != EXPECTED_DATA_VERSION:
        problems.append(f"Data version {m.get('app_data_version')} does not match the application ({EXPECTED_DATA_VERSION}). "
                        "Rebuild the data with the matching build script.")
    bad = []
    for rel, h in m.get("files", {}).items():
        p = DATA / rel
        if not p.exists():
            bad.append(f"missing {rel}")
        elif hashlib.sha256(p.read_bytes()).hexdigest() != h:
            bad.append(f"changed {rel}")
    if bad:
        problems.append(f"{len(bad)} data file(s) failed the integrity check (first: {bad[0]}). "
                        "Rebuild the data or re-extract the distribution; do not edit data files by hand.")
    return problems


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "ECORESOLVE"
    sys_version = ""
    problems: list[str] = []
    token: str = ""
    allowed_hosts: set[str] = set()

    def log_message(self, fmt, *args):  # quiet console: errors only
        if args and str(args[1] if len(args) > 1 else "").startswith(("4", "5")):
            sys.stderr.write("  %s %s\n" % (self.command, fmt % args))

    def _headers(self, code: int, ctype: str, length: int, extra: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(length))
        if not (extra and "Content-Security-Policy" in extra):
            self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()

    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None):
        self._headers(code, ctype, len(body), extra)
        if self.command != "HEAD":
            self.wfile.write(body)

    def _host_ok(self) -> bool:
        return self.headers.get("Host", "") in self.allowed_hosts

    def _json(self, code: int, obj):
        self._send(code, json.dumps(obj).encode(), TYPES[".json"])

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self._host_ok():
            return self._send(421, b"Misdirected request", TYPES[".txt"])
        path = unquote(urlparse(self.path).path)
        if path == "/api/health":
            return self._json(200, {"status": "ok" if not self.problems else "data_error", "app_version": APP_VERSION,
                                    "data_version": EXPECTED_DATA_VERSION, "problems": self.problems})
        if path == "/api/session":
            return self._json(200, {"shutdown_token": self.token})
        if self.problems and path in ("/", "/index.html"):
            # static server-written page: no scripts at all; only its own inline styles are allowed
            return self._send(503, error_page(self.problems).encode(), TYPES[".html"],
                              {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"})
        if path == "/":
            path = "/index.html"
        if path.startswith("/data/"):
            root, rel = DATA, path[len("/data/"):]
        else:
            root, rel = WEB, path.lstrip("/")
        if not rel or ".." in rel.split("/") or "\\" in rel or rel.startswith("."):
            return self._send(404, b"Not found", TYPES[".txt"])
        target = (root / rel).resolve()
        try:
            target.relative_to(root.resolve())
        except ValueError:
            return self._send(404, b"Not found", TYPES[".txt"])
        ext = target.suffix.lower()
        if not target.is_file() or ext not in TYPES:
            return self._send(404, b"Not found", TYPES[".txt"])
        self._send(200, target.read_bytes(), TYPES[ext])

    def do_POST(self):
        if not self._host_ok():
            return self._send(421, b"Misdirected request", TYPES[".txt"])
        if urlparse(self.path).path == "/api/shutdown" and self.headers.get("X-ECORESOLVE-Token") == self.token:
            self._json(200, {"status": "stopping"})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        self._send(403, b"Forbidden", TYPES[".txt"])

    def do_PUT(self):
        self._send(405, b"Method not allowed", TYPES[".txt"])

    do_DELETE = do_PATCH = do_PUT


def error_page(problems: list[str]) -> str:
    items = "".join(f"<li>{p.replace('<', '&lt;')}</li>" for p in problems)
    return ("<!doctype html><html lang='en'><meta charset='utf-8'><title>ECORESOLVE: data problem</title>"
            "<body style='font-family:Segoe UI,Arial,sans-serif;background:#f7f4ec;color:#1d1d1b;max-width:46rem;margin:3rem auto;padding:0 1rem'>"
            "<h1>ECORESOLVE cannot open its data</h1><p>The application found these problems and did not load any partial data:</p>"
            f"<ul>{items}</ul><p>Nothing was changed. Close this window, fix the problem, and start the launcher again.</p></body></html>")


def free_port(preferred: int, tries: int = 25) -> int:
    for p in range(preferred, preferred + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    raise SystemExit(f"ECORESOLVE: no free port between {preferred} and {preferred + tries - 1}. "
                     "Close another ECORESOLVE window or pass --port <number>.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ECORESOLVE local application (loopback only)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args(argv)
    if sys.version_info < (3, 9):
        print("ECORESOLVE needs Python 3.9 or newer.", file=sys.stderr)
        return 2
    for ext, t in TYPES.items():
        mimetypes.add_type(t.split(";")[0], ext)
    problems = check_data()
    port = free_port(a.port)
    Handler.problems = problems
    Handler.token = secrets.token_urlsafe(24)
    Handler.allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print("ECORESOLVE: survey planning in Karnataka (historical research prototype)")
    print(f"  Open {url}  (local only; no internet needed)")
    if port != a.port:
        print(f"  Port {a.port} was busy, so {port} is used instead.")
    if problems:
        print("  DATA PROBLEM: " + " | ".join(problems), file=sys.stderr)
    print("  Stop: press Ctrl+C in this window, or use 'Stop the local server' in the app's Sources panel.")
    sys.stdout.flush()
    if not a.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        print("ECORESOLVE: server stopped.")
    return 1 if problems else 0


if __name__ == "__main__":
    os.chdir(HERE)
    sys.exit(main())
