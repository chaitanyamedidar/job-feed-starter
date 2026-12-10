"""HTTP API for the job feed. Standard library only, nothing to install.

    python -m jobfeed.api            # http://127.0.0.1:8000
    GET /jobs?city=Pune&q=analyst    # JSON array, newest first

Optional: fresher_only=false to include experienced roles.
Errors are JSON too: {"error": "..."} with status 400, 404 or 500.
"""
import json, os, sys, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from jobfeed.feed import load, search

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"
BOOLEANS = {"1": True, "true": True, "yes": True, "on": True,
            "0": False, "false": False, "no": False, "off": False}

def make_handler(jobs):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                url = urlsplit(self.path)
                if url.path.rstrip("/") != "/jobs":
                    return self._send(404, {"error": "not found, try /jobs"})
                params = parse_qs(url.query)
                first = lambda name: (params.get(name) or [None])[0]
                flag = (first("fresher_only") or "true").strip().lower()
                if flag not in BOOLEANS:
                    return self._send(400, {"error": "fresher_only must be true or false"})
                self._send(200, search(jobs, city=first("city"), role_contains=first("q"),
                                       fresher_only=BOOLEANS[flag]))
            except Exception:
                traceback.print_exc()
                self._send(500, {"error": "internal server error"})

        def _send(self, status, payload):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt, *args):
            sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    return Handler

def make_server(host="127.0.0.1", port=8000, jobs=None):
    return ThreadingHTTPServer((host, port), make_handler(load(DATA_PATH) if jobs is None else jobs))

if __name__ == "__main__":
    server = make_server(os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8000")))
    print("Serving on http://%s:%s/jobs" % server.server_address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
