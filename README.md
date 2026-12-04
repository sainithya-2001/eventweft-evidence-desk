# EVENTWEFT Evidence Desk

A [Kiro Crew](https://kiro.dev/docs/crew/apps/) app that keeps the [EVENTWEFT](https://github.com/sainithya-2001/eventweft) investigation current. A read-only scout agent checks a list of source URLs each day and drafts proposed claims in EVENTWEFT's claim format. A person reviews each proposal. Approved claims export as a YAML block and a patch file, which you apply to the EVENTWEFT repository yourself.

![Review queue](docs/screenshots/review-queue.png)
<!-- Screenshot placeholder: take one of the Review queue page in Crew and save it as docs/screenshots/review-queue.png -->

## What it does

- **Watch list.** Seeded with every source URL in EVENTWEFT's `data/seed/evidence.yaml` (7 URLs). Add more in the UI.
- **Scout** (`agents/evidence-scout.json`). Runs daily at 06:00 local time and on demand ("Run scout now"). For each URL it fetches the page and drafts claims: statement, verbatim quote, locator, source (publisher, title, URL, date, primary or secondary), a valid time if the page states one, and classification `reported`. Never `confirmed`.
- **Checks.** Before submitting, the scout calls EVENTWEFT's MCP tools: `list_claims` and `get_claim` for duplicates, `get_ground_stop_candidates` and `find_conflicts` for proposals with a time. Each proposal stores the results.
- **Review queue.** Shows the quote, source link, locator, classification, duplicate flags, and the scout's agree / contradict / add flag. That flag is labelled as the agent's judgment and sits next to the raw EVENTWEFT output it was based on. You can Approve, Reject (a reason is required), or Edit then approve.
- **Export.** Approved claims become a YAML block in `evidence.yaml`'s schema plus a `git apply`-able patch.

## Guardrails

Enforced in code by the backend, not by the prompt. Also in `.kiro/steering/evidence-desk-guardrails.md` and the scout's skill (`skills/evidence-scout/SKILL.md`).

1. A quote must appear verbatim in the fetched page text (NFC normalized, whitespace collapsed, case kept). Otherwise the proposal is rejected and logged.
2. No proposal without a locator.
3. No causal language ("caused", "because", "due to", "led to", ...) in the statement or notes.
4. Classification is `reported` only.
5. Duplicates are flagged and queued, never silently dropped.
6. The agent only reads: it has no file-write or shell tool and no tool to approve, reject, edit or export.
7. The app never writes to the EVENTWEFT repository, its frozen record or its results. It reads `data/seed/evidence.yaml` and writes only to its own storage.

`fetch_page` fetches only watch-list URLs, only `http` and `https`, only public addresses (private, loopback, link-local and reserved ranges are refused, checked again on every redirect), at most 2 MiB, within 20 seconds. Pages that return 401, 403, 429 or 451, or that have no readable text without JavaScript, are recorded as failed with the reason. They are not worked around.

## How it connects to EVENTWEFT

| Need | How |
|---|---|
| Existing claims and sources | Reads `<eventweft_path>/data/seed/evidence.yaml`, read-only |
| Duplicate and ground-stop checks | Starts EVENTWEFT's own MCP server (`<eventweft_path>\backend\.venv\Scripts\python.exe -m eventweft.mcp`) through `backend/eventweft_mcp_launcher.py`, for the scout and for the Desk's own raw-output capture |
| Schema | The export is checked by loading the merged file through `eventweft.evidence.seed.read_seed`; the tests do the same |

### The `eventweft_path` setting

The location of the EVENTWEFT repository is one setting, `eventweft_path`, default `C:\Projects\eventweft`. Change it on the **Watch list and runs** tab ("Setting"). It is stored in the Desk's storage (`settings.json`), and the `EVENTWEFT_PATH` environment variable overrides it. Everything else derives from it: the evidence file, the interpreter, the MCP server's working directory. The default is written once, in `backend/desk/settings.py`.

The path must have EVENTWEFT's virtual environment with the `mcp` extra installed (`backend\.venv`).

## Install

Requires Kiro Crew 0.13 or later, Python on `PATH` (the scout's MCP servers start with `python`), and EVENTWEFT checked out with its venv.

1. Open the **Crew desktop app**.
2. Go to **App Store** and choose **Install from local path**. Select this folder.
3. Review the trust dialog. The app runs its own backend and declares network access (to fetch the watched pages) and a daily cron job. Grant trust to this app only.
4. **Enable** the app. **Evidence Desk** appears in the sidebar and the cron job `evidence-scout-daily` is registered.
5. Make sure Crew is signed in to Kiro, because the scout is an agent.
6. Open the page and press **Run scout now**, or wait for 06:00.

CLI equivalent: `kirocrew app install <this folder>` then `kirocrew app enable evidence-desk`. Crew blocks enabling a third-party app from the CLI until you trust it from the App Store dialog.

The UI is built into `ui/dist/index.mjs` and committed, so install needs no build. To rebuild: `cd ui && npm install && npm run build`.

## Applying an export

The Export tab writes, under the app's storage (`<Crew home>/apps/evidence-desk/data/exports/<timestamp>/`):

- `evidence-block.yaml`: the new `sources:` and `claims:` entries, each claim preceded by `# from proposal P-000N`
- `evidence.patch`: a unified diff for `data/seed/evidence.yaml`
- `merged-evidence.yaml`: the file with the patch applied, which the Desk loads through `read_seed` to validate
- `manifest.json`: claim id to proposal id, hashes, and the validation result

Then, yourself:

```
cd C:\Projects\eventweft
git apply --check <export folder>\evidence.patch
git apply <export folder>\evidence.patch
```

Exported claims have no timeline events. Add those in EVENTWEFT if you want them on the timeline. EVENTWEFT's own tests and its frozen-config check are yours to run afterwards.

## Audit trail

Each proposal keeps its fetch time, the SHA-256 of the page text it was checked against, the stored page text, the checks run (tool names, the scout's assessment, the raw EVENTWEFT output), every edit, and the reviewer's decision, time and reason. Exported claims name their proposal id.

## Layout

```
app.json                       Crew manifest
agents/evidence-scout.json     the scout (read-only)
skills/evidence-scout/SKILL.md guardrails and procedure
.kiro/specs/evidence-desk/     requirements (EARS), design, tasks
.kiro/steering/                guardrails as steering
backend/server.py              HTTP backend for the UI (behind the Crew proxy, HMAC-verified)
backend/mcp_server.py          the scout's tools: start_run, list_watchlist, fetch_page, submit_proposal, finish_run
backend/eventweft_mcp_launcher.py   starts EVENTWEFT's MCP server from the eventweft_path setting
backend/desk/                  guardrails, fetcher, duplicates, export, storage (standard library only)
ui/                            React page; built bundle in ui/dist
tests/                         pytest
```

## Tests

Run with EVENTWEFT's interpreter, so the real schema code is importable:

```
C:\Projects\eventweft\backend\.venv\Scripts\python.exe -m pytest tests
```

They cover quote verification, the YAML export against `eventweft.evidence.seed.read_seed` (and `git apply --check`), the duplicate flag, each guardrail, the fetcher's address and size limits, the HTTP signature check, the MCP server over stdio, and that an export leaves the EVENTWEFT tree unchanged. No test uses the network.

## Limits

- Pages that block automated requests or need JavaScript are recorded as failed. On the current seed, two of seven sources return HTTP 403.
- The duplicate check is exact after normalization (plus quote overlap of 25 or more characters). A paraphrase with a different quote is caught only by the scout's own comparison.
- The ground-stop flag is the agent's reading of EVENTWEFT's output. The reviewer decides.
- The scout is an LLM. Its proposals are drafts; the guardrails limit what can reach the queue, and the reviewer is the control for everything else.
