from __future__ import annotations

import json
import sqlite3

from app.persistence.db import utc_now


def get_or_create_user(connection: sqlite3.Connection, user_id: str) -> tuple[int, bool]:
    row = connection.execute("SELECT id FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if row:
        return int(row["id"]), False
    now = utc_now()
    cursor = connection.execute(
        "INSERT INTO users (user_id, created_at) VALUES (?, ?)",
        (user_id, now),
    )
    connection.commit()
    return int(cursor.lastrowid), True


def get_or_create_project(
    connection: sqlite3.Connection, user_ref: int, project_name: str
) -> tuple[int, bool]:
    row = connection.execute(
        "SELECT id FROM projects WHERE user_ref = ? AND project_name = ?",
        (user_ref, project_name),
    ).fetchone()
    if row:
        return int(row["id"]), False
    now = utc_now()
    cursor = connection.execute(
        """
        INSERT INTO projects (user_ref, project_name, created_at, updated_at)
        VALUES (?, ?, ?, ?)
        """,
        (user_ref, project_name, now, now),
    )
    connection.commit()
    return int(cursor.lastrowid), True


def get_latest_version(connection: sqlite3.Connection, project_ref: int) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT *
        FROM prompt_versions
        WHERE project_ref = ?
        ORDER BY version_number DESC
        LIMIT 1
        """,
        (project_ref,),
    ).fetchone()


def load_diagrams(connection: sqlite3.Connection, prompt_version_ref: int) -> list[dict[str, str]]:
    rows = connection.execute(
        """
        SELECT diagram_type, mmd_code, render_style
        FROM diagram_artifacts
        WHERE prompt_version_ref = ?
        ORDER BY diagram_type
        """,
        (prompt_version_ref,),
    ).fetchall()
    return [
        {
            "diagram_type": str(row["diagram_type"]),
            "mmd_code": str(row["mmd_code"]),
            "render_style": str(row["render_style"]),
        }
        for row in rows
    ]


def build_stored_response(
    connection: sqlite3.Connection,
    user_id: str,
    project_name: str,
    project_id: int,
    version_row: sqlite3.Row,
    is_new_user: bool,
    is_new_project: bool,
    returned_existing: bool,
) -> dict:
    diagrams = load_diagrams(connection, int(version_row["id"]))
    return {
        "user_id": user_id,
        "project_id": project_id,
        "project_name": project_name,
        "version": int(version_row["version_number"]),
        "is_new_user": is_new_user,
        "is_new_project": is_new_project,
        "is_updated_prompt": (not is_new_project) and (not returned_existing),
        "returned_existing": returned_existing,
        "model": str(version_row["model_used"]),
        "canonical_json": json.loads(str(version_row["canonical_json"])),
        "diagram_types": json.loads(str(version_row["diagram_types_json"])),
        "diagrams": diagrams,
        "created_at": str(version_row["created_at"]),
    }

