"""
Append-only audit log backed by SQLite.

By design, this module exposes NO update or delete functions — only INSERT and SELECT.
This enforces immutability for the demo's audit trail.
"""

import json
import os
import sqlite3
from typing import List
from uuid import uuid4
from datetime import datetime, timezone

from backend.config import AUDIT_DB_PATH

# ---------------------------------------------------------------------------
# Database initialization
# ---------------------------------------------------------------------------


def _get_connection() -> sqlite3.Connection:
    """Create a connection and ensure the table exists."""
    os.makedirs(os.path.dirname(AUDIT_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(AUDIT_DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            record_id TEXT PRIMARY KEY,
            timestamp TEXT NOT NULL,
            applicant_input_json TEXT NOT NULL,
            decision TEXT NOT NULL,
            probability_of_default REAL NOT NULL,
            top_features_json TEXT NOT NULL,
            explanation_en TEXT NOT NULL,
            explanation_translated TEXT NOT NULL,
            language TEXT NOT NULL,
            model_version TEXT NOT NULL
        );
    """)
    conn.commit()
    try:
        conn.execute("ALTER TABLE audit_log ADD COLUMN username TEXT DEFAULT 'admin';")
        conn.commit()
    except sqlite3.OperationalError:
        pass # Column already exists
    return conn


# ---------------------------------------------------------------------------
# Public API — INSERT and SELECT only
# ---------------------------------------------------------------------------


def write_record(record: dict, username: str = "admin") -> str:
    """
    Write a single audit record to the database (INSERT only).

    Args:
        record: dict with keys matching the audit_log table columns.
            - applicant_input: dict of applicant features
            - decision: "approved" or "denied"
            - probability_of_default: float
            - top_features: list of FeatureContribution dicts
            - explanation_en: str
            - explanation_translated: str
            - language: str
            - model_version: str
        username: The username of the applicant.

    Returns:
        The generated record_id (UUID4).
    """
    record_id = str(uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()

    conn = _get_connection()
    try:
        conn.execute(
            """
            INSERT INTO audit_log (
                record_id, timestamp, applicant_input_json, decision,
                probability_of_default, top_features_json,
                explanation_en, explanation_translated, language, model_version, username
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id,
                timestamp,
                json.dumps(record.get("applicant_input", {})),
                record["decision"],
                record["probability_of_default"],
                json.dumps(record.get("top_features", [])),
                record["explanation_en"],
                record["explanation_translated"],
                record["language"],
                record["model_version"],
                username
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return record_id, timestamp


def read_all_records() -> List[dict]:
    """
    Read all audit records, ordered by timestamp descending (newest first).

    Returns:
        List of dicts, each representing one audit record.
    """
    conn = _get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM audit_log ORDER BY timestamp DESC"
        )
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
    finally:
        conn.close()

    records = []
    for row in rows:
        record = dict(zip(columns, row))
        # Parse JSON fields back to Python objects
        record["applicant_input"] = json.loads(record.pop("applicant_input_json"))
        record["top_features"] = json.loads(record.pop("top_features_json"))
        records.append(record)

    return records


def read_user_records(username: str) -> List[dict]:
    """
    Read audit records for a specific user, ordered by timestamp descending.
    """
    conn = _get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM audit_log WHERE username = ? ORDER BY timestamp DESC",
            (username,)
        )
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
    finally:
        conn.close()

    records = []
    for row in rows:
        record = dict(zip(columns, row))
        record["applicant_input"] = json.loads(record.pop("applicant_input_json"))
        record["top_features"] = json.loads(record.pop("top_features_json"))
        records.append(record)

    return records
