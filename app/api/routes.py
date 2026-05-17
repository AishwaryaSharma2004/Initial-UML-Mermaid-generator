from __future__ import annotations

import json
from contextlib import closing

from fastapi import FastAPI, HTTPException

from app.api.schemas import GenerateRequest
from app.application.orchestrator import generate_from_prompt, make_request_fingerprint
from app.persistence.db import get_connection, init_db, utc_now
from app.persistence.repositories import (
    build_stored_response,
    get_latest_version,
    get_or_create_project,
    get_or_create_user,
)


app = FastAPI(title="UML Mermaid Generator API", version="2.0.0")


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/generate")
def generate(request: GenerateRequest) -> dict:
    with closing(get_connection()) as connection:
        user_ref, is_new_user = get_or_create_user(connection, request.user_id)
        project_ref, is_new_project = get_or_create_project(connection, user_ref, request.project_name)

        latest_version = get_latest_version(connection, project_ref)
        request_fingerprint = make_request_fingerprint(request.prompt, request.diagram_types)

        if latest_version and latest_version["request_fingerprint"] == request_fingerprint:
            return build_stored_response(
                connection=connection,
                user_id=request.user_id,
                project_name=request.project_name,
                project_id=project_ref,
                version_row=latest_version,
                is_new_user=is_new_user,
                is_new_project=is_new_project,
                returned_existing=True,
            )

        fresh_result = generate_from_prompt(
            prompt=request.prompt,
            diagram_types=request.diagram_types,
            model=request.model,
        )

        next_version = 1 if latest_version is None else int(latest_version["version_number"]) + 1
        now = utc_now()
        cursor = connection.execute(
            """
            INSERT INTO prompt_versions (
                project_ref,
                version_number,
                prompt_text,
                request_fingerprint,
                diagram_types_json,
                canonical_json,
                model_used,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_ref,
                next_version,
                request.prompt,
                fresh_result["fingerprint"],
                json.dumps(request.diagram_types),
                json.dumps(fresh_result["canonical_json"]),
                fresh_result["model"],
                now,
            ),
        )
        prompt_version_ref = int(cursor.lastrowid)
        for diagram_type, payload in fresh_result["diagrams"].items():
            connection.execute(
                """
                INSERT INTO diagram_artifacts (
                    prompt_version_ref,
                    diagram_type,
                    mmd_code,
                    render_style,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    prompt_version_ref,
                    diagram_type,
                    payload["mmd_code"],
                    payload["render_style"],
                    now,
                ),
            )
        connection.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now, project_ref))
        connection.commit()

        stored_row = connection.execute("SELECT * FROM prompt_versions WHERE id = ?", (prompt_version_ref,)).fetchone()
        if not stored_row:
            raise HTTPException(status_code=500, detail="Failed to load stored version.")

        return build_stored_response(
            connection=connection,
            user_id=request.user_id,
            project_name=request.project_name,
            project_id=project_ref,
            version_row=stored_row,
            is_new_user=is_new_user,
            is_new_project=is_new_project,
            returned_existing=False,
        )


@app.get("/users/{user_id}/projects")
def list_projects(user_id: str) -> dict:
    with closing(get_connection()) as connection:
        user_row = connection.execute("SELECT id FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if not user_row:
            raise HTTPException(status_code=404, detail="User not found.")
        rows = connection.execute(
            """
            SELECT id, project_name, created_at, updated_at
            FROM projects
            WHERE user_ref = ?
            ORDER BY updated_at DESC
            """,
            (int(user_row["id"]),),
        ).fetchall()
        return {
            "user_id": user_id,
            "projects": [
                {
                    "project_id": int(row["id"]),
                    "project_name": str(row["project_name"]),
                    "created_at": str(row["created_at"]),
                    "updated_at": str(row["updated_at"]),
                }
                for row in rows
            ],
        }


@app.get("/users/{user_id}/projects/{project_name}/versions")
def list_versions(user_id: str, project_name: str) -> dict:
    with closing(get_connection()) as connection:
        row = connection.execute(
            """
            SELECT p.id AS project_id
            FROM projects p
            JOIN users u ON u.id = p.user_ref
            WHERE u.user_id = ? AND p.project_name = ?
            """,
            (user_id, project_name),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Project not found.")
        version_rows = connection.execute(
            """
            SELECT id, version_number, created_at, model_used, diagram_types_json
            FROM prompt_versions
            WHERE project_ref = ?
            ORDER BY version_number DESC
            """,
            (int(row["project_id"]),),
        ).fetchall()
        return {
            "user_id": user_id,
            "project_name": project_name,
            "project_id": int(row["project_id"]),
            "versions": [
                {
                    "prompt_version_id": int(version_row["id"]),
                    "version": int(version_row["version_number"]),
                    "model": str(version_row["model_used"]),
                    "diagram_types": json.loads(str(version_row["diagram_types_json"])),
                    "created_at": str(version_row["created_at"]),
                }
                for version_row in version_rows
            ],
        }


@app.get("/versions/{prompt_version_id}")
def get_version(prompt_version_id: int) -> dict:
    with closing(get_connection()) as connection:
        version_row = connection.execute(
            """
            SELECT pv.*, p.project_name, p.id AS project_id, u.user_id
            FROM prompt_versions pv
            JOIN projects p ON p.id = pv.project_ref
            JOIN users u ON u.id = p.user_ref
            WHERE pv.id = ?
            """,
            (prompt_version_id,),
        ).fetchone()
        if not version_row:
            raise HTTPException(status_code=404, detail="Version not found.")
        response = build_stored_response(
            connection=connection,
            user_id=str(version_row["user_id"]),
            project_name=str(version_row["project_name"]),
            project_id=int(version_row["project_id"]),
            version_row=version_row,
            is_new_user=False,
            is_new_project=False,
            returned_existing=False,
        )
        response["prompt_version_id"] = prompt_version_id
        return response
