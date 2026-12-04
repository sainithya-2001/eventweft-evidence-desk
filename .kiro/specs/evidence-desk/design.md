# EVENTWEFT Evidence Desk: design

## 1. Shape

```
app.json                      manifest: agent, skill, cron, backend, ui page, permissions
agents/evidence-scout.json    read-only agent; two MCP servers (eventweft via launcher, evidence-desk)
skills/evidence-scout/SKILL.md  guardrails + procedure (same rules as the steering file)
.kiro/steering/evidence-desk-guardrails.md
backend/
  server.py                   HTTP backend for the UI (stdlib ThreadingHTTPServer, PORT env, proxy HMAC)
  mcp_server.py               stdio MCP server for the Scout (hand-written JSON-RPC)
  eventweft_mcp_launcher.py   reads the eventweft_path setting, runs EVENTWEFT's `python -m eventweft.mcp`
  desk/                       shared core, no third-party imports
    settings.py  store.py  textnorm.py  guardrails.py  fetcher.py  evidence_ref.py
    duplicates.py  eventweft_client.py  proposals.py (watch list, runs, proposals, audit)  exporter.py  gateway.py
ui/                           React page built with Vite to ui/dist/index.mjs (committed so install needs no build)
tests/                        pytest, run with EVENTWEFT's venv interpreter
```

A backend is needed. Guardrails, storage and export must run in code the model cannot edit. The Scout never sees an
HTTP port: it talks to `mcp_server.py`. The UI talks to `server.py` through the gateway proxy. Both processes use the same
`desk/` package and the same SQLite file in Desk storage (`<Crew home>/apps/evidence-desk/data/`, `{APP_DATA}` in agent
templates). SQLite in WAL mode handles the two writers.

## 2. Data flow

1. Cron (06:00) or "Run scout now" starts the Scout with a fixed message.
   "Run now" in the UI: backend exchanges its app secret (`KIROCREW_PROXY_SECRET`) for a token at
   `POST /api/apps/evidence-desk/token`, finds its own cron job and calls `POST /api/crons/{id}/run`. The on-demand run
   is the same job as the scheduled run.
2. Scout calls `start_run`, then `list_watchlist`.
3. For each URL: `fetch_page(url)`. The Desk fetches (section 5), stores a Snapshot (text, SHA-256, time) and returns
   the text to the Scout with a `snapshot_id`.
4. Scout drafts proposals from the text. For each one it calls EVENTWEFT `list_claims` / `get_claim` for duplicates and,
   if there is a valid time, `get_ground_stop_candidates` / `find_conflicts` to judge agree/contradict/add.
5. Scout calls `submit_proposal(snapshot_id, proposal, checks)`. The Desk runs the guardrails (section 4). A violation
   returns an error naming the rule and is logged to the run. A pass computes the local duplicate flags (section 6),
   fetches the raw ground-stop output (section 7), and stores a `pending` proposal.
6. Scout calls `finish_run` with a short summary. The Desk records counts itself.
7. The reviewer works in the UI: approve, reject with reason, or edit then approve.
8. Export writes files under Desk storage; the user applies the patch.

## 3. Storage (SQLite `desk.db`, plus `settings.json`)

- `watchlist(url PK, source_id, title, publisher, source_type, origin 'seed'|'user', added_at, last_checked_at, last_status, last_error, last_snapshot_id)`
- `snapshots(id, url, fetched_at, final_url, http_status, content_type, content_hash, text, truncated)`
- `runs(id, trigger 'cron'|'manual'|'unknown', started_at, finished_at, summary, urls_checked, queued, rejected, skipped)`
- `run_log(id, run_id, at, url, event, code, detail)`: fetch failures, guardrail rejections, skips
- `proposals(id 'P-0001', run_id, snapshot_id, status, statement fields, source fields, checks JSON,
  duplicate_flags JSON, created_at, decided_at, decision_reason, exported_in)`
- `proposal_events(id, proposal_id, at, kind 'created'|'edited'|'approved'|'rejected'|'exported', detail JSON)`: append-only audit
- `exports(id, created_at, files JSON, claim_map JSON)`

Statuses: `pending`, `approved`, `rejected`, `exported`. Only `server.py` handlers, on a user request, set `approved` or
`rejected`; the MCP server has no such tool. Settings (`eventweft_path`) live in `settings.json`; the default is a constant in
`settings.py` and nowhere else in code.

## 4. Guardrails (`textnorm.py`, `guardrails.py`)

`normalize(s)`: Unicode NFC, then every run of whitespace (including U+00A0) becomes one space, then strip. Case and punctuation are kept.
`quote_in_text(excerpt, text)` is `normalize(excerpt) in normalize(text)` and the excerpt must be non-empty.

`check_proposal(p, snapshot_text, snapshot_url)` returns a list of `Violation(code, message)`. Codes:
`missing_field`, `bad_classification`, `excerpt_too_long`, `quote_not_in_page`, `missing_locator`, `causal_language`,
`bad_valid_time`, `bad_source`, `url_mismatch`. The same function runs on submit and on edit. Causal language is matched
case-insensitively on word boundaries against a list (caused, causes, causing, cause of, root cause, because, due to, owing to,
resulted in, as a result, result of, led to, leads to, triggered, responsible for, attributable to, stemmed from, blamed for)
over `text`, `uncertainty_note` and `rationale`, not `excerpt`.

A proposal whose (URL, normalized excerpt) already exists is skipped with code `already_proposed`, not counted as a rejection.

## 5. Fetching (`fetcher.py`)

Gate: URL is on the watch list, scheme is http/https. Resolve with `getaddrinfo`; refuse the host unless every address is
`ipaddress.ip_address(a).is_global`. Connect to the checked IP with `http.client` (a connection subclass that dials the IP
and sets TLS `server_hostname` to the host), so a second DNS answer cannot redirect the request. Redirects: manual, max 5, each
hop re-checked. Read cap 2 MiB, 20 s deadline for the whole fetch. Accept `text/html`, `application/xhtml+xml`, `text/plain`.
HTML to text with `html.parser`: skip `script`, `style`, `noscript`, `template`; newline at block tags; entities decoded.
HTTP 401/403/429/451, or under 200 characters of text, is recorded as `blocked` or `needs_javascript`, with no retry by other
means. The resolver and opener are injectable for tests.

## 6. Duplicates (`evidence_ref.py`, `duplicates.py`)

`evidence_ref.load(eventweft_path)` reads `data/seed/evidence.yaml` read-only. The Desk avoids a PyYAML dependency: it imports
`yaml` if present, otherwise runs EVENTWEFT's own interpreter on a one-line script that prints the file as JSON. The result is
cached by file mtime. It yields claims (`id`, `text`, links with `source_id`, `locator`, `excerpt`), sources, the incident id and the
highest `C<n>`.

`find_duplicates(proposal, evidence)` returns `[{claim_id, rule}]` for rules `excerpt_equal`, `text_equal`, `source_locator_equal`,
`excerpt_overlap`. A proposal with any flag is still stored and shown.

## 7. EVENTWEFT connection (`eventweft_client.py`, launcher)

`eventweft_mcp_launcher.py` reads `eventweft_path`, then runs `<path>/backend/.venv/Scripts/python.exe -m eventweft.mcp` with
inherited stdio and the same working directory. The Scout's agent JSON names the launcher with `{APP_ROOT}`, so no EVENTWEFT
path is in the agent file. The Desk's `eventweft_client.py` is a small MCP stdio client that starts the same server and calls
`get_ground_stop_candidates` and `find_conflicts` once per submit batch (cached 5 minutes). Its raw JSON is stored in
`proposals.checks.ground_stop.raw`. If it fails, `raw` is `{"unavailable": reason}` and the proposal is still queued.

`checks` JSON on a proposal:
```
{ "scout": { "tools_called": [...], "eventweft_status": "ok"|"unavailable",
             "duplicate_candidates": ["C04"],
             "ground_stop": {"assessment": "agree"|"contradict"|"add"|"none", "boundary": "start"|"end"|null,
                             "candidate": "...", "reason": "..."} },
  "desk":  { "duplicates": [{"claim_id","rule"}], "raw": {"get_ground_stop_candidates": {...}, "find_conflicts": {...}},
             "raw_fetched_at": "..." } }
```
The UI labels `scout.*` "Scout's assessment (agent judgment)" and `desk.raw` "Raw EVENTWEFT output".

## 8. Export (`exporter.py`)

Input: proposals with status `approved`. New claim ids continue after the highest `C<n>` in the Evidence file. Source reuse: the
proposal's URL matching an existing source id; otherwise a new source with id
`<publisher-slug>-<yyyy-mm-dd of published_on or fetch>`, made unique. `retrieved_on` is the fetch date.
YAML is written by a small emitter: scalars as `json.dumps(..., ensure_ascii=False)` (valid YAML double-quoted),
dates bare, flow lists for `entity_ids`, key order as in the seed. A `# from proposal P-000N` comment precedes each claim.
`entity_ids` default to `["incident:<incident_id>"]`. `status` is omitted (the seed default is `accepted`).

Outputs in `<data>/exports/<timestamp>/`: `evidence-block.yaml`, `evidence.patch`, `manifest.json` (claim id to proposal id, hashes).
The patch is `difflib.unified_diff` of the Evidence file against a copy with new sources inserted before the top-level `claims:` line
and new claims before the top-level `timeline:` line (end of file if absent), with the file's own line endings, `a/data/seed/evidence.yaml`
and `b/data/seed/evidence.yaml` headers. Validation: the merged text is written to Desk storage and loaded with EVENTWEFT's
`read_seed` through EVENTWEFT's interpreter; the result (ok or error) is shown and stored. Nothing is written under `eventweft_path`.

## 9. HTTP API (`server.py`, behind `/apps/evidence-desk/api/*`)

All routes except `/health` verify `X-KiroCrew-Proxy` (HMAC over `ts:method:target:sha256(body)`, ±60 s, constant-time compare).
`GET /api/state` (watchlist, runs, counts, settings, in-progress flag); `POST /api/watchlist {url}`; `DELETE /api/watchlist {url}`;
`GET /api/proposals?status=`; `GET /api/proposals/{id}` (with events and snapshot hash); `POST /api/proposals/{id}/approve`,
`/reject {reason}`, `/edit {fields}`; `POST /api/run`; `GET /api/runs/{id}/log`; `POST /api/export`; `GET /api/exports`;
`GET|PUT /api/settings`. Request bodies capped at 256 KiB. The server binds 127.0.0.1.

## 10. UI

One page, three tabs: Review queue (default), Watch list and runs, Export. Review cards show quote, source link, locator, class chip,
duplicate chips, scout assessment panel beside raw output (collapsible), audit trail, and Approve / Reject (reason box) / Edit.
Built from `@kirocrew/app-sdk` (`useAppApi`, `useNotify`) and `@kirocrew/app-sdk/ui` components.

## 11. Agent, skill, steering

`evidence-scout.json`: tools `@evidence-desk`, `@eventweft`, no shell, no file write; `allowedTools` lists only the read-only MCP tools.
The skill and the steering file carry the same guardrail text. The agent prompt references the skill procedure.

## 12. Testing

pytest run with `C:\Projects\eventweft\backend\.venv\Scripts\python.exe` (it has PyYAML and EVENTWEFT's schema code). Tests:
`test_quote_verification`, `test_export_schema` (merge into a copy of the real evidence file, `read_seed`, plus `git apply --check` in a temp repo),
`test_duplicates`, `test_guardrails`, `test_fetcher` (SSRF refusals with an injected resolver), `test_no_repo_writes`, `test_proxy_auth`.
