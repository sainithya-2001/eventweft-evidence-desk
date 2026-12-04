"""'Run scout now': ask the Crew gateway to run this app's own cron job immediately.

The backend exchanges the app secret Crew gave it (KIROCREW_PROXY_SECRET) for a short-lived app token, finds the job
declared in app.json, and runs it. A manual run is therefore the same job, agent and message as the scheduled one.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

from . import settings

CRON_NAME = "evidence-scout-daily"


class GatewayError(RuntimeError):
    pass


def _request(method: str, url: str, headers: dict, body: bytes | None = None) -> object:
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        raise GatewayError(f"{method} {url.split('?')[0]} answered HTTP {exc.code}: {exc.read()[:200].decode('utf-8', 'replace')}") from None
    except OSError as exc:
        raise GatewayError(f"{method} {url.split('?')[0]} failed: {exc}") from None
    return json.loads(raw) if raw else {}


def run_scout_now(origin: str | None = None, secret: str | None = None) -> dict:
    origin = (origin or os.environ.get("KIROCREW_GATEWAY_ORIGIN") or "").rstrip("/")
    secret = secret or os.environ.get("KIROCREW_PROXY_SECRET") or ""
    if not origin or not secret:
        raise GatewayError("the gateway origin or app secret is not available to this backend; start the run from Crew's Cron page")
    tok = _request("POST", f"{origin}/api/apps/{settings.APP_NAME}/token", {"X-App-Secret": secret}, b"")
    token = tok.get("token") if isinstance(tok, dict) else None
    if not token:
        raise GatewayError("the gateway did not return an app token")
    # The gateway reads an app token from ?token= (or its session cookie) on /api/ routes. An Authorization header
    # is honoured only on /v1/ routes, so a Bearer header here is answered 403 "cookie auth failed: no token".
    q = "?token=" + urllib.parse.quote(token, safe="")
    auth = {"Content-Type": "application/json"}
    jobs = _request("GET", f"{origin}/api/crons{q}", auth)
    items = jobs.get("jobs", jobs.get("crons", [])) if isinstance(jobs, dict) else jobs
    job = next((j for j in items if isinstance(j, dict) and CRON_NAME in str(j.get("name", ""))), None)
    if not job:
        raise GatewayError(f"cron job {CRON_NAME!r} is not registered; is the app enabled?")
    job_id = job.get("id") or job.get("job_id") or job.get("name")
    jid = urllib.parse.quote(str(job_id), safe="")
    result = _request("POST", f"{origin}/api/crons/{jid}/run{q}", auth, b"{}")
    return {"job": job_id, "gateway": result}
