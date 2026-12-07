"""Append-only audit log (PRD FR-06, NFR-08).

SQLite is used for the prototype; the schema mirrors the intended PostgreSQL
warehouse table. Triggers make UPDATE and DELETE fail, enforcing append-only
behaviour. Every LLM call, agent action and fallback is recorded.
"""
from __future__ import annotations

import json
import os
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from typing import Any

from config import settings

FIELDS = [
    "event_id", "ticket_id", "agent_id", "event_type", "action", "confidence",
    "source_title", "source_section", "source_page", "source_updated", "model",
    "prompt_tokens", "completion_tokens", "latency_ms", "pii_entities", "pii_engine",
    "rejection_reason", "edit_diff", "final_response", "response_hours", "category",
    "csat", "payload", "timestamp",
]


def _connect() -> sqlite3.Connection:
    parent = os.path.dirname(os.path.abspath(settings.db_path))
    os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(settings.db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    _init(conn)
    return conn


def _init(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT UNIQUE NOT NULL,
            ticket_id TEXT NOT NULL,
            agent_id TEXT,
            event_type TEXT NOT NULL,
            action TEXT,
            confidence REAL,
            source_title TEXT,
            source_section TEXT,
            source_page TEXT,
            source_updated TEXT,
            model TEXT,
            prompt_tokens INTEGER,
            completion_tokens INTEGER,
            latency_ms REAL,
            pii_entities INTEGER,
            pii_engine TEXT,
            rejection_reason TEXT,
            edit_diff TEXT,
            final_response TEXT,
            response_hours REAL,
            category TEXT,
            csat REAL,
            payload TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TRIGGER IF NOT EXISTS audit_no_update
        BEFORE UPDATE ON audit_events
        BEGIN
            SELECT RAISE(ABORT, 'audit log is append-only; UPDATE forbidden');
        END
    """)
    conn.execute("""
        CREATE TRIGGER IF NOT EXISTS audit_no_delete
        BEFORE DELETE ON audit_events
        BEGIN
            SELECT RAISE(ABORT, 'audit log is append-only; two-party authorisation required');
        END
    """)
    conn.commit()


def log_event(**kwargs: Any) -> dict[str, Any]:
    """Append one structured event. Unknown keys are folded into the JSON payload."""
    record: dict[str, Any] = {key: None for key in FIELDS}
    record["event_id"] = uuid.uuid4().hex
    record["timestamp"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    extras: dict[str, Any] = {}
    for key, value in kwargs.items():
        if key in FIELDS:
            record[key] = value
        else:
            extras[key] = value
    record["payload"] = json.dumps(extras, ensure_ascii=False, sort_keys=True)
    columns = ", ".join(FIELDS)
    placeholders = ", ".join("?" for _ in FIELDS)
    with closing(_connect()) as conn:
        conn.execute(f"INSERT INTO audit_events ({columns}) VALUES ({placeholders})",
                     [record[key] for key in FIELDS])
        conn.commit()
    return record


def events(limit: int = 500, ticket_id: str | None = None,
           event_type: str | None = None) -> list[dict[str, Any]]:
    sql = "SELECT * FROM audit_events WHERE 1=1"
    params: list[Any] = []
    if ticket_id:
        sql += " AND ticket_id = ?"
        params.append(ticket_id)
    if event_type:
        sql += " AND event_type = ?"
        params.append(event_type)
    sql += " ORDER BY id ASC LIMIT ?"
    params.append(limit)
    with closing(_connect()) as conn:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def latest_suggestion(ticket_id: str) -> dict[str, Any] | None:
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT * FROM audit_events WHERE ticket_id = ? "
            "AND event_type = 'suggestion_generated' ORDER BY id DESC LIMIT 1",
            (ticket_id,),
        ).fetchone()
    return dict(row) if row else None


def total_events() -> int:
    with closing(_connect()) as conn:
        return int(conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0])


def reset_demo_data() -> None:
    """Explicitly remove append-only protection, clear events, restore triggers.

    Only for resetting a local demo database; production deletion requires
    two-party authorisation and a separate deletion event (PRD §14.1).
    """
    with closing(_connect()) as conn:
        conn.execute("DROP TRIGGER IF EXISTS audit_no_update")
        conn.execute("DROP TRIGGER IF EXISTS audit_no_delete")
        conn.execute("DELETE FROM audit_events")
        conn.commit()
        _init(conn)
