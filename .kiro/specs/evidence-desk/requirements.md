# EVENTWEFT Evidence Desk: requirements

Evidence Desk is a Kiro Crew app that keeps the EVENTWEFT investigation (`C:\Projects\eventweft`, public at
github.com/sainithya-2001/eventweft) current. A scout agent reads a watch list of source URLs and drafts proposed
claims. A human approves each one. The app exports approved claims as a YAML block and a patch file. The user applies
the patch to EVENTWEFT; the app never does.

## Glossary

- **Desk**: the Evidence Desk app as a whole (backend, MCP server, UI, agent).
- **Scout**: the agent defined in `agents/evidence-scout.json`.
- **Proposal**: a drafted claim awaiting review. It is not yet an EVENTWEFT claim.
- **Snapshot**: the page text the Desk fetched for a URL on one scout run, stored with a SHA-256 of the text.
- **Evidence file**: `C:\Projects\eventweft\data\seed\evidence.yaml`, read-only to the Desk.
- **Desk storage**: the app's own data directory, `<Crew home>/apps/evidence-desk/data/`.
- **EVENTWEFT MCP server**: `C:\Projects\eventweft\backend\.venv\Scripts\python.exe -m eventweft.mcp`.
- **Causal language**: wording that asserts a cause, for example "caused", "because of", "due to", "resulted in",
  "led to", "triggered", "responsible for", "attributable to". The backend holds the full list.

## Requirement 1: Watch list

**User story:** As an investigator, I want a list of source URLs the Desk checks, so that I know what is being watched.

1. WHEN the Desk storage has no watch list, THE Desk SHALL create one containing every distinct `url` under `sources:`
   in the Evidence file, each with its source id, title, publisher and source type.
2. WHEN the user submits a URL in the UI, THE Desk SHALL add it to the watch list.
3. IF the submitted URL is not an absolute `http` or `https` URL, THEN THE Desk SHALL reject it and show the reason.
4. IF the submitted URL is already on the watch list, THEN THE Desk SHALL keep one entry and tell the user it exists.
5. WHEN the user removes a URL, THE Desk SHALL remove it from the watch list and keep the proposals already drafted from it.
6. THE Desk SHALL show, for each watch list entry, the time of its last check and the result (fetched, failed with reason).

## Requirement 2: Scout runs

**User story:** As an investigator, I want the scout to run daily and on request, so that the queue stays current
without my starting it.

1. THE Desk SHALL register a daily cron job that runs the Scout over the whole watch list.
2. WHEN the user presses "Run scout now" in the UI, THE Desk SHALL start one Scout run over the whole watch list.
3. WHILE a Scout run is in progress, THE Desk SHALL show the run as in progress and SHALL refuse to start a second one.
4. WHEN the Scout runs, THE Scout SHALL fetch every watched URL through the Desk's fetch tool, so that each page is
   stored as a Snapshot.
5. IF a URL cannot be fetched, THEN THE Desk SHALL record the failure on that watch list entry and the Scout SHALL
   continue with the next URL.
6. WHEN a run finishes, THE Desk SHALL record its start time, end time, URLs checked, proposals queued and proposals
   rejected by the guardrails.

## Requirement 3: Proposal content

**User story:** As a reviewer, I want every proposal in EVENTWEFT's claim format, so that approval needs no rewriting.

1. THE Scout SHALL draft each proposal with these fields: `text` (the statement), `excerpt` (the verbatim quote),
   `locator`, a source (`publisher`, `title`, `url`, `published_on`, `source_type` of `primary` or `secondary`),
   `classification`, and `confidence` of `high`, `medium` or `low`.
2. WHERE the page states a time for the claimed event or statement, THE Scout SHALL include `valid_time` as an ISO 8601
   instant with offset, or a date, and an `uncertainty_note` that says how the time was read.
3. THE Desk SHALL accept only the classification `reported`.
4. IF a proposal carries any other classification, including `confirmed`, THEN THE Desk SHALL reject it.
5. THE Desk SHALL accept an `excerpt` of at most 300 characters, the limit EVENTWEFT enforces.
6. WHEN a proposal's URL matches an existing source in the Evidence file, THE Desk SHALL reuse that source id.
7. WHEN a proposal's URL matches no existing source, THE Desk SHALL mark it as needing a new source entry on export.

## Requirement 4: Guardrails

**User story:** As the owner of a frozen investigation, I want the rules enforced in code, so that the agent cannot
break them by mistake or by invention.

1. WHEN a proposal is submitted, THE Desk backend SHALL check that its `excerpt` appears in the Snapshot text for the
   proposal's URL. The comparison is case-sensitive, applies Unicode NFC normalization, and treats any run of
   whitespace as one space. It ignores nothing else.
2. IF the `excerpt` does not appear in the Snapshot text, THEN THE Desk SHALL reject the proposal, store the rejection
   and its reason in the run log, and SHALL NOT place it in the review queue.
3. IF a proposal has no `locator`, or a blank one, THEN THE Desk SHALL reject it.
4. IF a proposal's `text`, `uncertainty_note` or `rationale` contains Causal language, THEN THE Desk SHALL reject it
   and name the matched phrase. The `excerpt` is exempt, because it is a quote.
5. IF a proposal duplicates an existing claim, THEN THE Desk SHALL queue it with a duplicate flag and SHALL NOT drop it.
6. THE Scout SHALL be given read-only tools. THE Scout SHALL NOT write any file outside Desk storage.
7. THE Desk SHALL NOT write to the EVENTWEFT repository, its frozen record (`data/frozen/`) or its results
   (`results/`). It SHALL open the Evidence file read-only.
8. THE Desk SHALL ship these guardrails as a steering file (`.kiro/steering/evidence-desk-guardrails.md`) and as the
   Scout's skill (`skills/evidence-scout/SKILL.md`), with the same content.

## Requirement 5: Checks through the EVENTWEFT MCP server

**User story:** As a reviewer, I want each proposal checked against what EVENTWEFT already holds, so that I see
duplicates and ground-stop effects before I decide.

1. THE Scout agent configuration SHALL start the EVENTWEFT MCP server. The launcher it names SHALL run, for the configured
   EVENTWEFT path (Requirement 13), `<eventweft_path>\backend\.venv\Scripts\python.exe -m eventweft.mcp`, which is the command
   `C:\Projects\eventweft\backend\.venv\Scripts\python.exe` with args `-m eventweft.mcp` under the default.
2. BEFORE submitting a proposal, THE Scout SHALL call `list_claims` and `get_claim` to find existing claims that state
   the same thing.
3. BEFORE submitting a proposal that has a `valid_time`, THE Scout SHALL call `get_ground_stop_candidates` and
   `find_conflicts`, and SHALL report whether the time would `agree` with a ground-stop reading, `contradict` it, or
   `add` a new reading, naming the boundary (`start` or `end`) and the candidate it was compared with.
4. THE Desk SHALL store the Scout's check results with the proposal, together with the names of the tools called.
   The Scout's ground-stop flag is the agent's assessment. WHEN a proposal is submitted, THE Desk SHALL itself call
   get_ground_stop_candidates and ind_conflicts on the EVENTWEFT MCP server and store their raw output with the
   proposal, so the raw output shown to the reviewer is not retyped by the agent.
5. THE Desk SHALL also run its own duplicate check against the Evidence file, independent of the Scout, and flag a
   proposal as a duplicate WHEN any of these holds: its normalized `excerpt` equals an existing claim's excerpt; its
   normalized `text` equals an existing claim's text; or it has the same source URL and the same normalized locator as
   an existing claim; or one normalized excerpt contains the other (the shorter being at least 25 characters).
6. A duplicate flag SHALL list the ids of the matching claims and the rule that matched.
7. IF the EVENTWEFT MCP server is unreachable, THEN THE Scout SHALL still submit the proposal with its checks marked
   `unavailable`, and THE Desk SHALL still run the duplicate check from the Evidence file.

## Requirement 6: Review queue

**User story:** As a reviewer, I want one page where I read, edit, approve or reject each proposal, so that nothing
reaches EVENTWEFT without a human decision.

1. THE Desk UI SHALL provide a review queue page listing proposals with status `pending`.
2. THE Desk UI SHALL show for each proposal: the quote, the source as a link, the locator, the proposed classification,
   the statement, the valid time, and the duplicate flags.
   The Scout's agree/contradict/add flag SHALL be labelled "Scout's assessment (agent judgment)" and SHALL be shown next
   to the raw get_ground_stop_candidates and ind_conflicts output (expandable) that it was based on. The reviewer
   decides; the flag decides nothing.
3. WHEN the user chooses Approve, THE Desk SHALL set the proposal's status to `approved` and record the time.
4. WHEN the user chooses Reject, THE Desk SHALL require a reason, set the status to `rejected`, and store the reason.
5. IF the user submits Reject with no reason, THEN THE Desk SHALL refuse and keep the proposal pending.
6. WHEN the user chooses Edit, THE Desk SHALL let the user change the statement, quote, locator, valid time,
   uncertainty note and confidence, and SHALL re-run the guardrails of Requirement 4 on the edited proposal before it
   can be approved.
7. IF an edited quote is not in the Snapshot text, THEN THE Desk SHALL refuse the edit and keep the previous values.
8. THE Desk SHALL NOT approve a proposal without an explicit user action. No cron job, agent or tool SHALL change a
   proposal's status to `approved`.
9. THE Desk SHALL keep every proposal and decision, including rejections and their reasons, in Desk storage.

## Requirement 7: Export

**User story:** As the EVENTWEFT maintainer, I want approved claims as a ready-to-paste YAML block and a patch, so that
I update the repository myself.

1. WHEN the user chooses Export approved, THE Desk SHALL write, into Desk storage, a YAML file with a `sources:`
   list for any new sources and a `claims:` list for the approved proposals, in the schema of `data/seed/evidence.yaml`:
   claim keys `id`, `text`, `classification`, `confidence`, `valid_time`, `entity_ids`, `uncertainty_note`, `sources`
   (each with `source_id`, `locator`, `excerpt`); source keys `id`, `title`, `publisher`, `url`, `source_type`,
   `published_on`, `retrieved_on`.
2. THE Desk SHALL assign claim ids that continue the existing sequence after the highest `C<number>` id in the
   Evidence file, and SHALL NOT reuse an id.
3. THE Desk SHALL write a patch file, in unified diff format with `a/` and `b/` paths for `data/seed/evidence.yaml`,
   that the user can apply from the EVENTWEFT repository root with `git apply`.
4. WHEN the exported YAML is merged into the Evidence file, THE merged file SHALL load without error through
   EVENTWEFT's `eventweft.evidence.seed.read_seed`.
5. THE Desk SHALL set `entity_ids` to the incident id (`incident:<incident_id>` as in the Evidence file) unless the
   user edited it.
6. THE Desk SHALL export only proposals with status `approved`, and SHALL mark them `exported` with the export file
   names.
7. THE Desk SHALL precede each exported claim with a comment naming the proposal it came from
   (# from proposal P-0007), because the schema rejects extra keys. The export manifest SHALL map claim ids to proposal ids.
8. THE Desk SHALL NOT write the export, the patch or any other file into the EVENTWEFT repository. The Desk SHALL
   show the user the `git apply` command to run.
9. THE Desk SHALL NOT generate timeline events. A claim needs none to load.

## Requirement 8: App packaging

**User story:** As a Crew user, I want to install the app from a local path, so that I can try it without a registry.

1. THE Desk repository SHALL follow the Crew app structure: `app.json`, `agents/`, `skills/`, `ui/`, and a backend.
2. THE Desk SHALL include a backend, because quote verification, storage and export must run outside the model.
3. THE manifest SHALL declare the agent, the skill, the daily cron, the UI page, the backend and its permissions
   (`storage`, `cron`, `network`, and only the API paths the UI uses).
4. THE Desk backend SHALL verify the gateway's `X-KiroCrew-Proxy` signature on every request except `/health`.
5. THE Desk SHALL depend only on the Python standard library at runtime.
6. WHEN installed from a local path in the Crew desktop app (App Store, then install from local path) and enabled,
   THE Desk SHALL appear in the sidebar and its cron job SHALL be registered.

## Requirement 9: Tests

1. THE Desk SHALL have automated tests for the quote-verification check: an exact quote passes; a changed word fails;
   a whitespace difference passes; a case difference fails; a quote from another page fails.
2. THE Desk SHALL have automated tests that validate the YAML export against EVENTWEFT's schema code
   (`eventweft.evidence.seed`), by merging the export into a copy of the Evidence file and loading it.
3. THE Desk SHALL have automated tests for the duplicate flag: each rule of 5.5 flags, a non-duplicate does not, and a
   flagged proposal is still queued.
4. THE Desk SHALL have tests for the locator, classification, excerpt-length and causal-language rejections.
5. THE Desk SHALL have a test that the export step writes nothing under the EVENTWEFT repository.

## Requirement 10: Documentation

1. THE Desk SHALL include `README.md` covering what it is, how it connects to EVENTWEFT, the install steps (Crew
   desktop app, App Store, install from local path), and a screenshot placeholder.
2. THE Desk SHALL include `KIRO_NOTES.md` covering how it was built with Kiro (spec, steering, skill, MCP reuse) and how
   Crew differs from the IDE.

## Requirement 11: First live run

1. WHEN the app is installed and enabled, THE Desk SHALL be run once through the Scout against the seeded watch list.
2. THE result SHALL be reported to the user: pages fetched, proposals queued, proposals rejected by the guardrails, and
   which proposals were flagged as duplicates. The expected result is that every proposal that restates an existing
   claim is flagged as a duplicate.

## Requirement 12: Fetch limits

1. THE etch_page tool SHALL fetch only a URL that is on the watch list. A URL the user adds through the UI is on the list.
2. THE etch_page tool SHALL accept only the http and https schemes.
3. THE etch_page tool SHALL resolve the host and refuse it if any resolved address is private, loopback, link-local,
   multicast, reserved or unspecified. It SHALL connect to the address it checked, and SHALL repeat the check on every redirect.
4. THE etch_page tool SHALL follow at most 5 redirects, read at most 2 MiB, and give up after 20 seconds.
5. IF a fetch fails (refused URL, timeout, size cap, HTTP error, blocked, unsupported content type), THEN THE Desk SHALL
   record the failure and its reason on the watch list entry and the run.
6. IF a page returns HTTP 401, 403, 429 or 451, or has under 200 characters of readable text after extraction, THEN THE
   Desk SHALL record it as blocked or as needing JavaScript, and SHALL NOT try another way to get the page.

## Requirement 13: EVENTWEFT location setting

1. THE Desk SHALL have one setting, eventweft_path, defaulting to C:\Projects\eventweft, held in Desk storage and
   editable in the UI.
2. THE Desk SHALL derive from it the Evidence file (data/seed/evidence.yaml) and the interpreter for the EVENTWEFT MCP
   server (ackend/.venv/Scripts/python.exe). No other file SHALL contain the path, except the default in one source module
   and the README.
3. THE Scout's EVENTWEFT MCP entry SHALL start the server through a launcher that reads this setting, so changing the
   setting changes where the server starts.
4. THE README SHALL document the setting.

## Requirement 14: Audit trail

1. THE Desk SHALL keep for each proposal: its id, the run that made it, the fetch time and content hash of the Snapshot
   it was checked against, the checks run (tool names, results, raw output), and, once decided, the reviewer's decision,
   the decision time and the reason.
2. THE Desk SHALL keep the Snapshot text for each stored hash, so a quote can be re-verified later.
3. THE Desk SHALL record every edit to a proposal (previous values, new values, time).
4. THE Desk SHALL show the audit trail of a proposal in the UI.

## Assumptions to confirm

- The backend and the agent's tools use only the Python standard library. The Desk MCP server (`fetch_page`,
  `list_watchlist`, `submit_proposal`) is hand-written stdio JSON-RPC, not the `mcp` package.
- The Scout fetches pages only through the Desk's `fetch_page` tool. Its own web tools are not enabled, so the text the
  quote is checked against is the text the Scout read.
- Ground-stop `agree`/`contradict`/`add` is judged by the Scout from the `find_conflicts` and
  `get_ground_stop_candidates` output and stored as given. The duplicate flag is the one the Desk computes itself.
- Pages that need JavaScript, or that block automated fetches, are recorded as failed. The Desk does not work around them.
- Proposals already approved or rejected are not re-proposed: a quote already seen for a URL is skipped on later runs.
- Dedupe rule in 5.5 is exact after normalization. A paraphrase of an existing claim with a different quote is not
  caught by the Desk and relies on the Scout's `list_claims` comparison.
- The daily cron is `0 6 * * *` (local time of the Crew host).
