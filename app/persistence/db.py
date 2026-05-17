from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone

from app.core.config import DB_PATH


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with closing(get_connection()) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_ref INTEGER NOT NULL,
                project_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(user_ref, project_name),
                FOREIGN KEY(user_ref) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS prompt_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_ref INTEGER NOT NULL,
                version_number INTEGER NOT NULL,
                prompt_text TEXT NOT NULL,
                request_fingerprint TEXT NOT NULL,
                diagram_types_json TEXT NOT NULL,
                canonical_json TEXT NOT NULL,
                model_used TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(project_ref, version_number),
                FOREIGN KEY(project_ref) REFERENCES projects(id)
            );

            CREATE TABLE IF NOT EXISTS diagram_artifacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt_version_ref INTEGER NOT NULL,
                diagram_type TEXT NOT NULL,
                mmd_code TEXT NOT NULL,
                render_style TEXT NOT NULL DEFAULT 'native',
                created_at TEXT NOT NULL,
                UNIQUE(prompt_version_ref, diagram_type),
                FOREIGN KEY(prompt_version_ref) REFERENCES prompt_versions(id)
            );
            """
        )
        connection.commit()

        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(diagram_artifacts)").fetchall()
        }
        if "render_style" not in columns:
            connection.execute(
                "ALTER TABLE diagram_artifacts ADD COLUMN render_style TEXT NOT NULL DEFAULT 'native'"
            )
            connection.commit()

