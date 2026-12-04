# How EVENTWEFT Evidence Desk was built with Kiro

A factual log. Each point names a file you can open.

## Spec first

The app was built from `.kiro/specs/evidence-desk/` before any code existed.

- `requirements.md`: 14 requirements in EARS form ("WHEN ..., THE Desk SHALL ..."), a glossary, and an assumptions list. It was shown for approval before design or code. The review changed it: fetch limits (Requirement 12), a single EVENTWEFT path setting (13), an audit trail (14), and the rule that the ground-stop flag is the agent's labelled judgment shown beside raw tool output (5.4, 6.2).
- `design.md`: layout, data flow, storage tables, the guardrail codes, the fetch rules, the export format, the HTTP API.
- `tasks.md`: 13 task groups, each tied to requirement numbers.

Two design decisions came from the requirements. The ground-stop raw output is fetched by the Desk itself from EVENTWEFT's MCP server, not retyped by the agent, because Requirement 6.2 asks the reviewer to see the output the flag was based on. The EVENTWEFT path is read by a launcher script, so the agent file contains no path, because Requirement 13 asks for one setting.

## Steering

`.kiro/steering/evidence-desk-guardrails.md` (always included) holds the rules: verbatim quotes, locator required, no causal language, `reported` only, duplicates flagged, read-only agent, no writes to the EVENTWEFT repo, one EVENTWEFT location. The same text is the scout's skill, `skills/evidence-scout/SKILL.md`, so the rules reach the agent at run time as well as the developer at build time. The backend (`backend/desk/guardrails.py`) enforces rules 1 to 4 whatever the model does; a test (`tests/test_guardrails.py`) checks that the scout's tool list has no approve, reject or export tool.

EVENTWEFT's own steering (`evidence-integrity.md`: short excerpts with locators, no causal language, classification only through the service) was the source for these rules.

## MCP reuse

The scout does not get its own copy of EVENTWEFT's logic. Its agent file starts EVENTWEFT's existing MCP server (`python -m eventweft.mcp`, the one EVENTWEFT already exposes to Kiro) and allows only four of its read-only tools: `list_claims`, `get_claim`, `get_ground_stop_candidates`, `find_conflicts`. The Desk adds a second, small MCP server (`backend/mcp_server.py`) with five tools. The Desk also acts as an MCP client of EVENTWEFT's server (`backend/desk/eventweft_client.py`), which I checked against the real server: it returns the ground-stop candidates and the conflicts in about 4 seconds.

The export is validated by EVENTWEFT's own schema code. `eventweft.evidence.seed.read_seed` forbids extra keys, which is why exported claims name their proposal in a YAML comment and not a field.

## What Kiro was used for in practice

- Reading the Crew docs, then reading the installed Crew source where the docs were silent. That showed how a backend is launched (`PORT`, `KIROCREW_PROXY_SECRET`), the proxy signature header (`X-KiroCrew-Proxy`), how an app gets a token to run its own cron job on demand, that agent files can use `{APP_ROOT}` and `{APP_DATA}`, and that the manifest validates with Crew's own `AppManifest` (it returned no errors).
- Writing the code, the tests (140 pytest tests, and 8 UI chip tests run with `npm test` in `ui/`), and the UI, then running the pytest tests with EVENTWEFT's interpreter. The tests handle three conditions:

  - **A copied repo without an interpreter.** The export tests use a temporary copy of the EVENTWEFT layout that holds only `evidence.yaml`. They expect the export to report that it could not validate (`ok` is `None`), not success. The one test that needs EVENTWEFT's interpreter is skipped when the interpreter is absent.
  - **`core.autocrlf` in a temporary repo.** The patch test runs git with `-c core.autocrlf=false`, so git does not rewrite line endings before `git apply --check`. `tests/fixtures/.gitattributes` marks the pinned YAML file `-text` for the same reason.
  - **Runs started concurrently.** The Desk refuses a second run while one is requested or running (`run_in_progress`). Two tests check that refusal, over HTTP and over the MCP server, and tests that need a second run finish the first one before starting it.

- Checking the guardrails against the live pages: of the seven sources, five fetch; two (Investing.com and the Inquirer) return HTTP 403, are recorded as blocked, and are not retried another way.

## How Crew differs from the IDE

| | Kiro IDE | Kiro Crew |
|---|---|---|
| Unit of work | A session where you and the agent edit a project | An installed app that contributes agents, skills, MCP servers, cron jobs, UI pages and a backend |
| Who is present | You, at each step | Often nobody: the daily cron runs the scout unattended |
| What persists | Files in the workspace; specs, steering and hooks in `.kiro/` | App storage under the Crew home, a job ledger, a dashboard page |
| Trust | You approve tool calls in the session | Install and enable go through a trust dialog. Enabling an app that runs its own backend was refused from the CLI until the user trusts it in the App Store |
| Agent limits | Whatever the session allows | The agent file lists its tools; the scout is given no file-write or shell tool, so "read-only" is a property of its config |
| Where rules live | Steering and hooks guide the agent while you build | Skills guide the agent while it runs, and backend code enforces what must not depend on the agent |

The second row matters for this app. Because nobody watches the 06:00 run, the quote check, locator check and approval gate are code in the backend, and the only way a claim reaches EVENTWEFT is a person applying a patch.

## Verified in use

From the Desk's own records (`desk.db`, opened read-only), Crew's records for the app and its cron job, and EVENTWEFT's git history, on 2026-12-04. Times are UTC.

- The app is installed from its local path and enabled in Crew (`installed.json`: `origin: local`, `enabled: true`). It is updated with the Sync button on its page in Crew; the last Sync was at 17:44.
- Crew registered the cron job `evidence-desk/evidence-scout-daily` (`0 6 * * *`).
- "Run scout now" works through the gateway. Runs 6 to 9 were requested from the Desk page, and Crew's history for the job records a run at each request time.
- Runs 1 to 3 and 5 were requested before the app-token fix and could not start. Each is recorded as abandoned.
- Both of the scout's MCP servers start. Every finished run used the Desk's tools, and the stored proposals list the EVENTWEFT tools the scout called (`list_claims`, `get_ground_stop_candidates`, `find_conflicts`).
- Proposals were reviewed on the Desk page in the Crew dashboard: 4 exported and 18 rejected.

Runs 4 and 6 to 9 finished:

| Run | Started | How | Pages read | Unchanged | Failed | Queued | Refused | Guardrail rejections |
|---|---|---|---|---|---|---|---|---|
| 4 | 07:22 | cron job, run from Crew | 5 | not recorded | 2 (HTTP 403) | 10 | 0 | 2 |
| 6 | 08:14 | Run scout now | 5 | not recorded | 2 (HTTP 403) | 5 | 7 already proposed | 0 |
| 7 | 16:14 | Run scout now | 5 | not recorded | 2 (HTTP 403) | 1 | 6 already proposed | 1 |
| 8 | 16:29 | Run scout now | 5 | not recorded | 2 (HTTP 403) | 6 | 0 | 0 |
| 9 | 16:47 | Run scout now | 5 | 5 | 2 (HTTP 403) | 0 | 0 | 0 |

Runs 4 and 6 predate the per-run counters. Their pages read are URLs checked (7) minus failed (2), and their refusals are the older `skipped` count. The two failed pages in every run are Investing.com and the Inquirer.

Two exports were applied to EVENTWEFT, and both merged files loaded through `read_seed`:

- Export 1 (07:44) added C13, C14 and C15, from P-0004, P-0007 and P-0009. `read_seed` loaded 15 claims and 7 sources. EVENTWEFT commit `7fbce28`.
- Export 2 (16:48) added C16, from P-0019. `read_seed` loaded 16 claims and 7 sources. EVENTWEFT commit `78f6ac8`.

Run 9 marked all 5 readable pages unchanged since run 8 and queued 0 proposals.

### Not yet verified

- The daily schedule has not fired on its own. Crew's history for the job lists 5 runs, all manual triggers. The job sets no timezone, so whether 06:00 means local time or UTC is not confirmed.
- "Re-read all pages" has not been used in a run.
- No run has refused a proposal as `already_in_evidence` or `page_unchanged`. The tests cover both.
