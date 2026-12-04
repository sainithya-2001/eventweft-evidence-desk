# EVENTWEFT Evidence Desk: tasks

Each task names the requirements it satisfies. Check a box when the task's tests pass.

- [x] 1. Skeleton and settings (R8, R13)
  - [x] 1.1 `app.json`, folders, `.gitignore`, `backend/desk/settings.py` with the single `eventweft_path` default
- [x] 2. Guardrails (R3, R4, R9.1, R9.4)
  - [x] 2.1 `textnorm.py`, `guardrails.py`
  - [x] 2.2 `tests/test_quote_verification.py`, `tests/test_guardrails.py`
- [x] 3. Evidence reference and duplicates (R5.5-5.6, R9.3)
  - [x] 3.1 `evidence_ref.py`, `duplicates.py`
  - [x] 3.2 `tests/test_duplicates.py`
- [x] 4. Fetcher (R12)
  - [x] 4.1 `fetcher.py` with SSRF checks, caps, text extraction
  - [x] 4.2 `tests/test_fetcher.py`
- [x] 5. Storage and proposals (R1, R6, R14)
  - [x] 5.1 `store.py`, `proposals.py`, `runs.py`
  - [x] 5.2 audit events, edit re-validation
- [x] 6. Export (R7, R9.2, R9.5)
  - [x] 6.1 `exporter.py`
  - [x] 6.2 `tests/test_export_schema.py`, `tests/test_no_repo_writes.py`
- [x] 7. EVENTWEFT connection (R5, R13)
  - [x] 7.1 `eventweft_mcp_launcher.py`, `eventweft_client.py`
- [x] 8. Scout MCP server (R2, R5)
  - [x] 8.1 `mcp_server.py` tools: `start_run`, `list_watchlist`, `fetch_page`, `submit_proposal`, `finish_run`
  - [x] 8.2 end-to-end test over stdio
- [x] 9. HTTP backend (R1, R2, R6, R7, R8.4)
  - [x] 9.1 `server.py` routes and proxy HMAC check, `gateway.py` run-now
  - [x] 9.2 `tests/test_server_and_settings.py`
- [x] 10. Agent, skill, steering (R4.8, R5, R13.3)
  - [x] 10.1 `agents/evidence-scout.json`, `skills/evidence-scout/SKILL.md`, steering file
- [x] 11. UI (R1, R6, R7, R14)
  - [x] 11.1 React page, Vite build to `ui/dist/index.mjs`
- [x] 12. Docs (R10, R13.4)
  - [x] 12.1 `README.md`, `KIRO_NOTES.md`
- [ ] 13. Install and first run (R8.6, R11)
  - [x] 13.0 Install from local path (done: installed, not enabled)
  - [ ] 13.1 Enable (needs the user to trust the app in the App Store dialog), sign in to Kiro, run Scout once, report
