"""SQLite persistence layer for projects, logo concepts, and refinement history."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .config import DB_PATH


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_conn(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Create tables if they do not already exist."""
    with get_conn(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                brand_name TEXT NOT NULL,
                tagline TEXT NOT NULL DEFAULT '',
                business_type TEXT NOT NULL,
                target_audience TEXT NOT NULL,
                visual_style TEXT NOT NULL,
                color_palette_json TEXT NOT NULL,
                optional_symbols TEXT NOT NULL DEFAULT '',
                provider_used TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS concepts (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                parent_concept_id TEXT,
                version INTEGER NOT NULL DEFAULT 1,
                title TEXT NOT NULL,
                direction_type TEXT NOT NULL,
                rationale TEXT NOT NULL,
                archetype TEXT NOT NULL,
                primary_color TEXT NOT NULL,
                secondary_color TEXT NOT NULL,
                accent_color TEXT NOT NULL,
                image_prompt TEXT NOT NULL,
                negative_prompt TEXT NOT NULL,
                typography_style TEXT NOT NULL,
                refinement_instruction TEXT,
                icon_path TEXT NOT NULL,
                light_preview_path TEXT NOT NULL,
                dark_preview_path TEXT NOT NULL,
                svg_markup TEXT,
                model_info_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_concepts_project_id ON concepts(project_id);
            """
        )


def save_project(project: dict, db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO projects (
                id, brand_name, tagline, business_type, target_audience,
                visual_style, color_palette_json, optional_symbols,
                provider_used, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project["id"],
                project["brand_name"],
                project.get("tagline", ""),
                project["business_type"],
                project["target_audience"],
                project["visual_style"],
                json.dumps(project["color_palette"]),
                project.get("optional_symbols", ""),
                project["provider_used"],
                project.get("created_at") or _utc_now(),
            ),
        )


def save_concept(concept: dict, db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO concepts (
                id, project_id, parent_concept_id, version, title,
                direction_type, rationale, archetype, primary_color,
                secondary_color, accent_color, image_prompt, negative_prompt,
                typography_style, refinement_instruction, icon_path,
                light_preview_path, dark_preview_path, svg_markup,
                model_info_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                concept["id"],
                concept["project_id"],
                concept.get("parent_concept_id"),
                concept.get("version", 1),
                concept["title"],
                concept["direction_type"],
                concept["rationale"],
                concept["archetype"],
                concept["primary_color"],
                concept["secondary_color"],
                concept["accent_color"],
                concept["image_prompt"],
                concept["negative_prompt"],
                concept["typography_style"],
                concept.get("refinement_instruction"),
                concept["icon_path"],
                concept["light_preview_path"],
                concept["dark_preview_path"],
                concept.get("svg_markup"),
                json.dumps(concept.get("model_info", {})),
                concept.get("created_at") or _utc_now(),
            ),
        )


def _row_to_concept(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "project_id": row["project_id"],
        "parent_concept_id": row["parent_concept_id"],
        "version": row["version"],
        "title": row["title"],
        "direction_type": row["direction_type"],
        "rationale": row["rationale"],
        "archetype": row["archetype"],
        "primary_color": row["primary_color"],
        "secondary_color": row["secondary_color"],
        "accent_color": row["accent_color"],
        "image_prompt": row["image_prompt"],
        "negative_prompt": row["negative_prompt"],
        "typography_style": row["typography_style"],
        "refinement_instruction": row["refinement_instruction"],
        "icon_path": row["icon_path"],
        "light_preview_path": row["light_preview_path"],
        "dark_preview_path": row["dark_preview_path"],
        "svg_markup": row["svg_markup"],
        "model_info": json.loads(row["model_info_json"] or "{}"),
        "created_at": row["created_at"],
    }


def _row_to_project(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "brand_name": row["brand_name"],
        "tagline": row["tagline"],
        "business_type": row["business_type"],
        "target_audience": row["target_audience"],
        "visual_style": row["visual_style"],
        "color_palette": json.loads(row["color_palette_json"]),
        "optional_symbols": row["optional_symbols"],
        "provider_used": row["provider_used"],
        "created_at": row["created_at"],
    }


def list_projects(limit: int = 30, db_path: Path = DB_PATH) -> list[dict]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM projects ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        projects = [_row_to_project(r) for r in rows]
        for proj in projects:
            c_rows = conn.execute(
                "SELECT * FROM concepts WHERE project_id = ? ORDER BY created_at ASC",
                (proj["id"],),
            ).fetchall()
            proj["concepts"] = [_row_to_concept(c) for c in c_rows]
        return projects


def get_project(project_id: str, db_path: Path = DB_PATH) -> dict | None:
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if not row:
            return None
        proj = _row_to_project(row)
        c_rows = conn.execute(
            "SELECT * FROM concepts WHERE project_id = ? ORDER BY created_at ASC",
            (project_id,),
        ).fetchall()
        proj["concepts"] = [_row_to_concept(c) for c in c_rows]
        return proj


def get_concept(concept_id: str, db_path: Path = DB_PATH) -> dict | None:
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM concepts WHERE id = ?", (concept_id,)
        ).fetchone()
        return _row_to_concept(row) if row else None


def delete_project(project_id: str, db_path: Path = DB_PATH) -> bool:
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        return cur.rowcount > 0
