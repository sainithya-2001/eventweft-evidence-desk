# EVENTWEFT Evidence Desk

A [Kiro Crew](https://kiro.dev/docs/crew/apps/) app that keeps the [EVENTWEFT](https://github.com/sainithya-2001/eventweft) investigation current. A read-only scout agent checks a list of source URLs each day and drafts proposed claims in EVENTWEFT's claim format. A person reviews each proposal. Approved claims export as a YAML block and a patch file, which you apply to the EVENTWEFT repository yourself.

![Review queue](docs/screenshots/review-queue.png)
<!-- Screenshot placeholder: take one of the Review queue page in Crew and save it as docs/screenshots/review-queue.png -->

## What it does

- **Watch list.** Seeded with every source URL in EVENTWEFT's `data/seed/evidence.yaml` (7 URLs). Add more in the UI.
- **Scout** (`agents/evidence-scout.json`). Runs daily at 06:00 local time and on demand ("Run scout now"). For each URL it fetches the page and drafts claims: statement, verbatim quote, locator, source (publisher, title, URL, date, primary or secondary), a valid time if the page states one, and classification `reported`. Never `confirmed`. A page that has not changed since the last finished run is skipped (see Guardrails).
- **Checks.** Before submitting, the scout calls EVENTWEFT's MCP tools: `list_claims` and `get_claim` for duplicates, `get_ground_stop_candidates` and `find_conflicts` for proposals with a time. Each proposal stores the results.
- **Review queue.** Shows the quote, source link, locator, classification, duplicate flags, and the scout's ground-stop verdict (agree, contradict, add or none). The verdict is labelled as the agent's judgment and sits next to the raw EVENTWEFT output it was based on. You can Approve, Reject (a reason is required), or Edit then approve.
- **Export.** Approved claims become a YAML block in `evidence.yaml`'s schema plus a `git apply`-able patch.

## Guardrails

Enforced in code by the backend, not by the prompt. Also in `.kiro/steering/evidence-desk-guardrails.md` and the scout's skill (`skills/evidence-scout/SKILL.md`).

1. A quote must appear verbatim in the fetched page text (NFC normalized, whitespace collapsed, case kept). Otherwise the proposal is rejected and logged.
2. No proposal without a locator.
3. No causal language ("caused", "because", "due to", "led to", ...) in the statement or notes.
4. Classification is `reported` only.
5. Near duplicates of existing claims are flagged and queued, never silently dropped. A quote that matches an existing claim (same statement, same quote, or one quote containing the other) is flagged with the claim id and the rule. A shared locator alone is not a duplicate.
6. The agent only reads: it has no file-write or shell tool and no tool to approve, reject, edit or export.
7. The app never writes to the EVENTWEFT repository, its frozen record or its results. It reads `data/seed/evidence.yaml` and writes only to its own storage.

### Refusals

The backend refuses three kinds of proposal before they reach the queue. Each refusal is logged on the run with its reason, and counted (see Audit trail).

| Reason | Refused when |
|---|---|
| `page_unchanged:<hash>` | The page's SHA-256 equals what the last finished run that tried that URL read. `<hash>` is the first 12 characters. |
| `already_proposed:<id> (<status>)` | An earlier proposal for the same URL has the same quote, or one quote contains the other (both at least 25 characters after normalization). Proposals in every status count: pending, approved, rejected and exported. Example: `already_proposed:P-0001 (rejected)`. |
| `already_in_evidence:<claim id>` | An EVENTWEFT claim that cites the same URL has the same statement or the same quote. |

The checks run in that order: `page_unchanged` first, then the guardrails above, then `already_proposed`, then `already_in_evidence`, then the duplicate flag. A near match that is not an exact restatement is flagged and queued, not refused.

### Unchanged pages and "Re-read all pages"

The Desk records each URL's last fetched SHA-256, in the run log and on the watch-list entry. When a run fetches a page whose hash equals what the last finished run that tried it read, `fetch_page` returns `unchanged: true` and no page text, and the Desk refuses any proposal for that URL in that run. A page that the last finished run failed to fetch, or that no finished run has read, counts as changed.

**Re-read all pages**, a checkbox next to **Run scout now**, turns this check off for one run. It is off by default and resets after each request. The run records that it was used (`reread_all`), its summary says so, and its row shows a "re-read all pages" chip. Scheduled runs always check.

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

### Run counters

The Desk counts each run from its own records when the scout calls `finish_run`, never from the agent. The run row shows:

- pages read (unchanged pages included, since they were fetched)
- pages unchanged
- pages failed, with the HTTP status or error code for each failed URL
- proposals queued
- refusals as already proposed, as already in evidence, and as page unchanged
- guardrail rejections

A page fetched in several chunks counts once, and a page that fails and then fetches in the same run counts as read.

The run summary starts with these counts as one sentence, written by the Desk. Any note from the scout follows, marked `Scout's note:`. The scout is told to quote the counts `finish_run` returns. Run 9's summary begins:

```
Pages read 5; pages unchanged 5; pages failed 2 (HTTP 403 x2); queued 0; refused as already proposed 0; refused as already in evidence 0; refused as page unchanged 0; rejected by guardrails 0.
```

### Run log

Every step of a run has a line in its log:

- each fetch, with the page's hash, marked `unchanged` when it is
- each failed fetch, with its status code
- each guardrail rejection
- each refusal, with its reason
- each accepted proposal, as `queued P-00xx` (with the claim ids it is flagged against, if any)

A manual run that could not be started records the gateway's full error in its summary (`could not start the scout: <error>`) and its log.

## Proposal chips

The chips on a proposal card show classification, confidence, primary or secondary, the source, the duplicate flags and the scout's verdict. Run rows use a chip for "re-read all pages". Each kind has its own text and background colours. They are fixed, not taken from the Crew theme, so the contrast is the same in the light and dark themes. Every pair passes WCAG AA (4.5:1); the lowest is 8.15:1.

The verdict chip always has a label:

- `verdict: agrees with a reading`
- `verdict: contradicts a reading`
- `verdict: adds a reading`
- `verdict: none (not about the ground stop)`
- `verdict: not recorded`, when no verdict was stored

## In use

The Desk has supplied four of the claims in EVENTWEFT's `data/seed/evidence.yaml`, which now holds 16. C01 to C12 are the original seed.

| Claim | From proposal | Source | Says |
|---|---|---|---|
| C13 | P-0004 | FAA statement, 6:30 p.m. EST, 2023-01-11 | Preliminary work traced the outage to a damaged database file; no evidence of a cyber attack |
| C14 | P-0007 | Nolen testimony, 2023-02-15 | A new protocol requires more than one person to oversee work on the database |
| C15 | P-0009 | AOPA | The FAA posted notice at 9:07 a.m. that the ground stop had been lifted |
| C16 | P-0019 | Nolen testimony, 2023-02-15 | In the early morning hours of 2023-01-11 the system appeared restored, but formatting issues persisted |

Each one carries a `# from proposal P-00xx` comment in `evidence.yaml`. They appear on EVENTWEFT's live Evidence page, <https://eventweft.vercel.app/evidence>. EVENTWEFT's README describes the Desk in [Keeping the evidence current (Evidence Desk)](https://github.com/sainithya-2001/eventweft#keeping-the-evidence-current-evidence-desk).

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
ui/                            React page; built bundle in ui/dist; chip colours and labels in ui/src/chips.ts
ui/test/                       UI chip tests (node --test)
tests/                         pytest; tests/fixtures/ holds a pinned 12-claim copy of evidence.yaml
```

## Tests

The backend has 140 pytest tests. Run them with EVENTWEFT's interpreter, so the real schema code is importable:

```
C:\Projects\eventweft\backend\.venv\Scripts\python.exe -m pytest tests
```

They cover:

- quote verification and each guardrail
- the YAML export against `eventweft.evidence.seed.read_seed` (and `git apply --check`), and that an export leaves the EVENTWEFT tree unchanged
- the duplicate flag, and the three refusals: overlapping cuts of a quote already proposed in any status, claims already in evidence, and unchanged pages
- the "Re-read all pages" option
- the run counters, the summary and the run log
- the fetcher's address and size limits, the HTTP signature check, a gateway error recorded on a run that could not start, and the MCP server over stdio

The tests read a pinned 12-claim copy of EVENTWEFT's evidence file (`tests/fixtures/evidence_12_claims.yaml`), so they do not depend on the EVENTWEFT repository's current state. One test reads the real file to check claim numbering, and it is skipped when EVENTWEFT is not present. No test uses the network.

The UI has 8 chip tests:

```
cd ui
npm test
```

They render the chip components and check that every colour pair passes WCAG AA, that each chip sets its own colours, and that every chip renders its text, a verdict of "none" and missing fields included.

## Limits

- Pages that block automated requests or need JavaScript are recorded as failed. On the current seed, two of seven sources return HTTP 403.
- The duplicate check is exact after normalization (plus quote overlap of 25 or more characters). A paraphrase with a different quote is caught only by the scout's own comparison.
- The ground-stop flag is the agent's reading of EVENTWEFT's output. The reviewer decides.
- The scout is an LLM. Its proposals are drafts; the guardrails limit what can reach the queue, and the reviewer is the control for everything else.
