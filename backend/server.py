"""HTTP backend for the Desk UI. Reached through the Crew gateway at /apps/evidence-desk/api/*.

The gateway signs each forwarded request (X-KiroCrew-Proxy). Every route except /health verifies that signature, so
another local process cannot call this port directly. Standard library only.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))

from desk import exporter, gateway, proposals, settings  # noqa: E402
from desk.proposals import DeskError  # noqa: E402
from desk.store import connect  # noqa: E402

MAX_BODY = 256 * 1024
MAX_SKEW = 60
PROXY_HEADER = "X-KiroCrew-Proxy"


def verify_proxy(header: str, method: str, target: str, body: bytes, secret: str, now: float | None = None) -> bool:
    """HMAC-SHA256(secret, '<ts>:<method>:<target>:<sha256(body)>'), fresh within 60 s. Fails closed."""
    if not secret or not header or ":" not in header:
        return False
    ts, _, sig = header.partition(":")
    if not (ts.isascii() and ts.isdigit()) or len(ts) > 12 or not sig:
        return False
    if abs((time.time() if now is None else now) - int(ts)) > MAX_SKEW:
        return False
    expected = hmac.new(secret.encode(), f"{ts}:{method}:{target}:{hashlib.sha256(body or b'').hexdigest()}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), sig.encode("utf-8", "surrogatepass"))


def make_handler(secret: str, run_scout=gateway.run_scout_now):
    class Handler(BaseHTTPRequestHandler):
        server_version = "EvidenceDesk/0.1"

        def log_message(self, fmt, *args):  # quiet; Crew captures stderr
            sys.stderr.write("evidence-desk: " + (fmt % args) + "\n")

        def _send(self, status: int, payload) -> None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _handle(self, method: str) -> None:
            parts = urlsplit(self.path)
            path = parts.path.rstrip("/") or "/"
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                return self._send(413, {"error": "too_large", "message": "request body too large"})
            body = self.rfile.read(length) if length else b""
            if path == "/health":
                return self._send(200, {"ok": True, "app": settings.APP_NAME})
            if not verify_proxy(self.headers.get(PROXY_HEADER, ""), method, self.path, body, secret):
                return self._send(401, {"error": "unauthorized", "message": "missing or invalid gateway signature"})
            try:
                data = json.loads(body) if body else {}
                if not isinstance(data, dict):
                    raise ValueError
            except ValueError:
                return self._send(400, {"error": "bad_json", "message": "body must be a JSON object"})
            query = {k: v[0] for k, v in parse_qs(parts.query).items()}
            conn = connect()
            try:
                status, payload = route(conn, method, path, query, data, run_scout)
            except DeskError as exc:
                status = 404 if exc.code.startswith("unknown") else 409 if exc.code in ("run_in_progress", "not_pending", "already_watched") else 422
                payload = {"error": exc.code, "message": exc.message, "violations": exc.details}
            except gateway.GatewayError as exc:
                status, payload = 502, {"error": "gateway", "message": str(exc)}
            except Exception as exc:  # noqa: BLE001
                sys.stderr.write(f"evidence-desk: {type(exc).__name__}: {exc}\n")
                status, payload = 500, {"error": "internal", "message": f"{type(exc).__name__}: {exc}"}
            finally:
                conn.close()
            self._send(status, payload)

        def do_GET(self): self._handle("GET")
        def do_POST(self): self._handle("POST")
        def do_PUT(self): self._handle("PUT")
        def do_DELETE(self): self._handle("DELETE")

    return Handler


def route(conn, method: str, path: str, query: dict, data: dict, run_scout) -> tuple[int, object]:
    if method == "GET" and path == "/api/state":
        proposals.seed_watchlist(conn)
        return 200, proposals.state(conn)
    if path == "/api/watchlist":
        if method == "POST":
            return 200, proposals.add_url(conn, str(data.get("url", "")))
        if method == "DELETE":
            proposals.remove_url(conn, str(data.get("url", "")))
            return 200, {"removed": data.get("url")}
    if method == "GET" and path == "/api/proposals":
        return 200, {"proposals": proposals.list_proposals(conn, query.get("status"))}
    m = re.fullmatch(r"/api/proposals/(P-\d+)(?:/(approve|reject|edit))?", path)
    if m:
        pid, action = m.groups()
        if method == "GET" and not action:
            return 200, proposals.get_proposal(conn, pid)
        if method == "POST" and action == "approve":
            return 200, proposals.approve(conn, pid)
        if method == "POST" and action == "reject":
            return 200, proposals.reject(conn, pid, str(data.get("reason", "")))
        if method == "POST" and action == "edit":
            return 200, proposals.edit(conn, pid, data)
    if method == "POST" and path == "/api/run":
        reread = data.get("reread_all", False)
        if not isinstance(reread, bool):
            raise DeskError("bad_request", "reread_all must be true or false")
        run_id = proposals.request_run(conn, reread_all=reread)
        try:
            started = run_scout()
        except gateway.GatewayError as exc:
            proposals.cancel_requested_run(conn, run_id, str(exc))
            raise
        return 200, {"run_id": run_id, **started}
    m = re.fullmatch(r"/api/runs/(\d+)/log", path)
    if method == "GET" and m:
        return 200, {"log": proposals.run_log(conn, int(m.group(1)))}
    if method == "POST" and path == "/api/export":
        return 200, exporter.export_approved(conn)
    if path == "/api/settings":
        if method == "GET":
            return 200, settings.load_settings()
        if method == "PUT":
            try:
                return 200, settings.save_settings(str(data.get("eventweft_path", "")))
            except ValueError as exc:
                raise DeskError("bad_setting", str(exc)) from None
    return 404, {"error": "not_found", "message": f"{method} {path}"}


def main() -> None:
    port = int(os.environ.get("PORT") or (sys.argv[sys.argv.index("--port") + 1] if "--port" in sys.argv else 0))
    if not port:
        sys.exit("evidence-desk: no PORT given")
    secret = os.environ.get("KIROCREW_PROXY_SECRET", "")
    if not secret:
        sys.stderr.write("evidence-desk: KIROCREW_PROXY_SECRET is not set; every route except /health will refuse requests\n")
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(secret))
    server.serve_forever()


if __name__ == "__main__":
    main()
