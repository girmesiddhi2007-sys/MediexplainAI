"""
Database module (SQLite).

Stores only what is needed to demo "history": a report id, timestamp,
selected language, and the resulting test rows as JSON. No name, contact
detail, or other unnecessary personal information is collected, per the
spec's privacy requirements. A delete function is provided.
"""
import json
import os
import sqlite3
from datetime import datetime
from typing import List, Optional

from config.settings import DB_PATH


def _connect():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                language TEXT NOT NULL,
                source_filename TEXT,
                results_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_report(language: str, source_filename: str, results: list) -> int:
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO reports (created_at, language, source_filename, results_json) "
            "VALUES (?, ?, ?, ?)",
            (
                datetime.now().isoformat(timespec="seconds"),
                language,
                source_filename,
                json.dumps(results, ensure_ascii=False),
            ),
        )
        conn.commit()
        return cur.lastrowid


def list_reports() -> List[sqlite3.Row]:
    with _connect() as conn:
        return conn.execute(
            "SELECT id, created_at, language, source_filename FROM reports ORDER BY id DESC"
        ).fetchall()


def get_report(report_id: int) -> Optional[dict]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["results"] = json.loads(data.pop("results_json"))
        return data


def delete_report(report_id: int) -> bool:
    with _connect() as conn:
        cur = conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))
        conn.commit()
        return cur.rowcount > 0


def delete_all_reports():
    with _connect() as conn:
        conn.execute("DELETE FROM reports")
        conn.commit()
