from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

DB_PATH = os.environ.get("RYZEN_DB_PATH", "/data/app.db")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                config_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS app_state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def list_profiles() -> List[Dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM profiles ORDER BY name ASC").fetchall()
    return [dict(row) for row in rows]


def get_profile(profile_id: int) -> Optional[Dict[str, Any]]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
    return dict(row) if row else None


def create_profile(name: str, config: Dict[str, Any]) -> Dict[str, Any]:
    now = _now()
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO profiles (name, config_json, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (name, json.dumps(config), now, now),
        )
        profile_id = cur.lastrowid
    return get_profile(profile_id)


def update_profile(profile_id: int, name: Optional[str], config: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    existing = get_profile(profile_id)
    if not existing:
        return None
    new_name = name if name is not None else existing["name"]
    new_config = config if config is not None else json.loads(existing["config_json"])
    now = _now()
    with _connect() as conn:
        conn.execute(
            "UPDATE profiles SET name = ?, config_json = ?, updated_at = ? WHERE id = ?",
            (new_name, json.dumps(new_config), now, profile_id),
        )
    return get_profile(profile_id)


def delete_profile(profile_id: int) -> bool:
    with _connect() as conn:
        cur = conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
    return cur.rowcount > 0


def deserialize_profile(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "config": json.loads(row["config_json"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def get_state(key: str) -> Optional[str]:
    with _connect() as conn:
        row = conn.execute("SELECT value FROM app_state WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


def set_state(key: str, value: str) -> None:
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO app_state (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, value),
        )
