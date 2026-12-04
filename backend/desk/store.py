"""SQLite storage in Desk storage. Both the HTTP backend and the Scout's MCP server open the same file."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from . import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS watchlist(
  url TEXT PRIMARY KEY, source_id TEXT, title TEXT, publisher TEXT, source_type TEXT,
  origin TEXT NOT NULL, added_at TEXT NOT NULL, last_checked_at TEXT, last_status TEXT, last_error TEXT,
  last_snapshot_id INTEGER);
CREATE TABLE IF NOT EXISTS snapshots(
  id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT NOT NULL, fetched_at TEXT NOT NULL, final_url TEXT,
  http_status INTEGER, content_type TEXT, content_hash TEXT NOT NULL, text TEXT NOT NULL, truncated INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS runs(
  id INTEGER PRIMARY KEY AUTOINCREMENT, trigger TEXT NOT NULL, status TEXT NOT NULL,
  requested_at TEXT, started_at TEXT, finished_at TEXT, summary TEXT,
  urls_checked INTEGER NOT NULL DEFAULT 0, urls_failed INTEGER NOT NULL DEFAULT 0,
  queued INTEGER NOT NULL DEFAULT 0, rejected INTEGER NOT NULL DEFAULT 0, skipped INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS run_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER, at TEXT NOT NULL, url TEXT, event TEXT NOT NULL, code TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS proposals(
  num INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER, snapshot_id INTEGER NOT NULL, status TEXT NOT NULL,
  text TEXT NOT NULL, excerpt TEXT NOT NULL, locator TEXT NOT NULL, classification TEXT NOT NULL, confidence TEXT NOT NULL,
  valid_time TEXT, uncertainty_note TEXT, rationale TEXT, entity_ids TEXT NOT NULL, source TEXT NOT NULL,
  checks TEXT NOT NULL, duplicate_flags TEXT NOT NULL, created_at TEXT NOT NULL,
  decided_at TEXT, decision TEXT, decision_reason TEXT, exported_in INTEGER, exported_claim_id TEXT);
CREATE TABLE IF NOT EXISTS proposal_events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, proposal_id TEXT NOT NULL, at TEXT NOT NULL, kind TEXT NOT NULL, detail TEXT);
CREATE TABLE IF NOT EXISTS exports(
  id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, folder TEXT NOT NULL, files TEXT NOT NULL,
  claim_map TEXT NOT NULL, validation TEXT NOT NULL);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.data_dir() / "desk.db", timeout=15, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=15000")
    conn.executescript(SCHEMA)
    _add_missing_columns(conn)
    return conn


# Columns added after the first release. CREATE TABLE IF NOT EXISTS leaves an existing table alone, so they are added
# here. NULL in an older row means "not recorded" (runs before the Desk kept these counters), not zero.
ADDED_COLUMNS = {
    "runs": [("pages_read", "INTEGER"), ("pages_failed", "INTEGER"), ("pages_failed_detail", "TEXT"),
             ("refused_already_proposed", "INTEGER"), ("refused_already_in_evidence", "INTEGER"),
             ("pages_unchanged", "INTEGER"), ("refused_page_unchanged", "INTEGER"),
             ("reread_all", "INTEGER NOT NULL DEFAULT 0")],  # 1 when "Re-read all pages" was ticked for this run
    "run_log": [("http_status", "INTEGER"), ("content_hash", "TEXT")],  # content_hash: full SHA-256, on 'fetched' rows
    "watchlist": [("last_content_hash", "TEXT")],
}


def _add_missing_columns(conn: sqlite3.Connection) -> None:
    for table, cols in ADDED_COLUMNS.items():
        have = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        for name, kind in cols:
            if name not in have:
                try:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
                except sqlite3.OperationalError as exc:  # another connection added it first
                    if "duplicate column" not in str(exc).lower():
                        raise


def dumps(v) -> str:
    return json.dumps(v, ensure_ascii=False, sort_keys=True)


def loads(s):
    return json.loads(s) if s else None


def pid(num: int) -> str:
    return f"P-{num:04d}"


def parse_pid(value: str) -> int:
    if not isinstance(value, str) or not value.startswith("P-") or not value[2:].isdigit():
        raise KeyError(f"unknown proposal {value!r}")
    return int(value[2:])
