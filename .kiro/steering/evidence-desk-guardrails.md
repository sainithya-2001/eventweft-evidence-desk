---
inclusion: always
---
# Evidence Desk guardrails

The same rules are the Scout's skill (`skills/evidence-scout/SKILL.md`). Change them in both places, and in `backend/desk/guardrails.py`, which enforces them.

- **Verbatim quotes.** A proposed quote must appear character for character in the fetched page text (NFC normalized, whitespace runs collapsed, case and punctuation kept). The backend checks it and rejects the proposal if it fails. The excerpt is at most 300 characters, EVENTWEFT's limit.
- **No proposal without a locator.** A blank locator is rejected.
- **No causal language** in `text`, `uncertainty_note` or `rationale`. Say what the source said, reported or did. A quote may contain such words.
- **Classification is `reported`, never `confirmed`.** Anything else is rejected.
- **Duplicates are flagged, not silently dropped.** They are queued with the matching claim ids and the matching rule.
- **The agent only reads.** The Scout has no file-write or shell tools, and no tool to approve, reject, edit or export. A person decides in the UI.
- **The app never writes to the EVENTWEFT repository, its frozen record (`data/frozen/`) or its results (`results/`).** It reads `data/seed/evidence.yaml` and writes only to its own storage under the Crew home. Exports are a YAML block and a patch the user applies.
- **Fetching is limited**: watch-list URLs only, http/https, public addresses only, 2 MiB, 20 seconds. Blocked and JavaScript-only pages are recorded as failures and are not worked around.
- **The ground-stop flag is the agent's judgment.** Show it labelled as such next to the raw EVENTWEFT output. The human decides.
- **One EVENTWEFT location.** The path is the `eventweft_path` setting (`backend/desk/settings.py`). Do not write it anywhere else in code or config.
- **Audit trail.** Every proposal keeps its fetch time, page hash, checks, and the reviewer's decision and reason. Exported claims name their proposal id.
