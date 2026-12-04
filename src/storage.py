"""Small SQLite persistence layer for calls, leads, and meetings."""

import json
import sqlite3
from pathlib import Path
from typing import Any

from config.settings import ROOT_DIR, get_settings


def _connection(path: Path | None = None) -> sqlite3.Connection:
    database = path or (get_settings().data_dir / "voicebot.db")
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(path: Path | None = None) -> None:
    with _connection(path) as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS calls (
                conversation_id TEXT PRIMARY KEY, started_at TEXT, ended_at TEXT,
                summary TEXT, metadata_json TEXT NOT NULL DEFAULT '{}'
            );
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL,
                data_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS meetings (
                id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL,
                preferred_day TEXT NOT NULL, preferred_time TEXT NOT NULL,
                contact_name TEXT NOT NULL, contact TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def save_call(conversation_id: str, metadata: dict[str, Any], summary: str = "", path: Path | None = None) -> None:
    init_db(path)
    with _connection(path) as db:
        db.execute(
            "INSERT OR REPLACE INTO calls(conversation_id, started_at, ended_at, summary, metadata_json) VALUES (?, COALESCE((SELECT started_at FROM calls WHERE conversation_id=?), CURRENT_TIMESTAMP), CURRENT_TIMESTAMP, ?, ?)",
            (conversation_id, conversation_id, summary, json.dumps(metadata, default=str)),
        )


def save_lead(conversation_id: str, data: dict[str, Any], path: Path | None = None) -> None:
    init_db(path)
    with _connection(path) as db:
        db.execute("INSERT INTO leads(conversation_id, data_json) VALUES (?, ?)", (conversation_id, json.dumps(data)))


def save_meeting(conversation_id: str, meeting: dict[str, str], path: Path | None = None) -> None:
    init_db(path)
    with _connection(path) as db:
        db.execute(
            "INSERT INTO meetings(conversation_id, preferred_day, preferred_time, contact_name, contact) VALUES (?, ?, ?, ?, ?)",
            (conversation_id, meeting["preferred_day"], meeting["preferred_time"], meeting["contact_name"], meeting["contact"]),
        )

