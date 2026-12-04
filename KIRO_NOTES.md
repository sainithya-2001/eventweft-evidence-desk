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
- Writing the code, the 98 tests, and the UI, then running the tests with EVENTWEFT's interpreter. Early runs found three mistakes in the tests, not the code: a copied repo without an interpreter, `core.autocrlf` rewriting line endings in a temp repo, and a second run started before the first finished.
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

## What is not verified

At the time of writing: the app was installed from its local path but not enabled, because Crew requires the user to trust a third-party app's backend in the App Store dialog, and Crew was not signed in to Kiro, which the scout agent needs. So the Crew-side behavior is untested: the cron registration, the "Run scout now" call through the gateway (`POST /api/crons/{id}/run` with an app token, written from the Crew source, not exercised), whether `python` resolves for the agent's MCP servers, and how the page renders in the dashboard. Everything under `backend/` and `tests/` ran outside Crew.
