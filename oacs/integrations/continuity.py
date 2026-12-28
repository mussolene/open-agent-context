"""Session-local checkpoint selection in the existing project trace store."""

from __future__ import annotations

from contextlib import closing
from pathlib import Path
from typing import Any

from oacs.core.json import hash_json
from oacs.storage.sqlite import SQLiteStore, normalize_row


def session_key(path: Path, session: str) -> str:
    return hash_json([str(path.resolve()), session])


_HEAD = """
    FROM task_traces
    WHERE json_extract(payload,'$.session_key') = ?
      AND json_extract(payload,'$.kind') = 'checkpoint'
    ORDER BY rowid DESC LIMIT ?
"""


def checkpoints(path: Path, session: str | None, limit: int = 1) -> list[dict[str, Any]]:
    if not session:
        return []
    with closing(SQLiteStore(path, read_only=True).connect()) as conn:
        rows = conn.execute("SELECT * " + _HEAD, (session_key(path, session), limit))
        return [normalize_row(row) for row in rows]


def has_active_checkpoint(path: Path, session: str) -> bool:
    # Decide from the head, including terminal states. Never project payloads into hooks.
    with closing(SQLiteStore(path, read_only=True).connect()) as conn:
        row = conn.execute("SELECT status " + _HEAD, (session_key(path, session), 1)).fetchone()
        return row is not None and row["status"] == "active"
