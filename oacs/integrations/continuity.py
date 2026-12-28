"""Session-local recovery data in the existing project trace store."""

from __future__ import annotations

import os
import re
from contextlib import closing
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidTag

from oacs.app import services
from oacs.core.errors import LockedKeyError
from oacs.core.json import hash_json
from oacs.core.time import now_iso
from oacs.storage.sqlite import SQLiteStore, normalize_row


def cli_session(explicit: str | None = None) -> str | None:
    for value in (explicit, os.getenv("OACS_SESSION_ID"), os.getenv("CODEX_THREAD_ID")):
        if value and value.strip():
            return value.strip()
    return None


def session_key(path: Path, session: str) -> str:
    return hash_json([str(path.resolve()), session])


def checkpoints(path: Path, session: str | None, limit: int = 1) -> list[dict[str, Any]]:
    if not session:
        return []
    with closing(SQLiteStore(path).connect()) as conn:
        rows = conn.execute(
            """SELECT * FROM task_traces
               WHERE json_extract(payload,'$.session_key') = ?
               AND json_extract(payload,'$.kind') = 'checkpoint'
               ORDER BY rowid DESC LIMIT ?""",
            (session_key(path, session), limit),
        )
        return [normalize_row(row) for row in rows]


_SENSITIVE = re.compile(
    r"парол|секрет|токен|\bключ\b|код доступа|passw|passphrase|secret|token|"
    r"\b(?:key|pass|psk|otp|access code|код подтверждения)\b|"
    r"credential|authorization|bearer|cookie|private[ _-]?key|api[ _-]?key|pwd\b|pin\b|://|[=@]|"
    r"\b(?:sk|ghp|github_pat)[_-]|\S{32,}|\d{6,}",
    re.I,
)


def safe_instruction(prompt: str) -> str | None:
    # Reject the entire message on a credential marker, including its other lines.
    if not prompt or _SENSITIVE.search(prompt):
        return None
    if not re.search(r"\s", prompt) and prompt.lower().strip(".!") not in {
        "stop",
        "стоп",
        "остановись",
        "продолжай",
        "continue",
    }:
        return None
    # Keep one bounded instruction, excluding pasted blocks and quoted history.
    lines = [
        line.strip()
        for line in prompt.splitlines()
        if line.strip() and not line.lstrip().startswith(("#", ">", "`", "{", "["))
    ]
    if not lines:
        return None
    return lines[0][:512]


def session_state(
    store: SQLiteStore, session: str, prompt: str = ""
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    rows = checkpoints(store.path, session)
    head = rows[0] if rows else None
    checkpoint = head if head and head["status"] == "active" else None
    epoch = (
        checkpoint["payload"].get("epoch", "initial")
        if checkpoint
        else (head["id"] if head else "initial")
    )
    key = "trace_" + hash_json([session_key(store.path, session), epoch])
    record = store.get("task_traces", key)
    data: dict[str, Any] = {}
    if not record and not prompt:
        return checkpoint, data
    try:
        codec = services(str(store.path)).memory.codec
        if record:
            payload = record["payload"]
            data = codec.decode(
                bytes.fromhex(payload["nonce"]), bytes.fromhex(payload["ciphertext"]), key.encode()
            )
    except (LockedKeyError, InvalidTag, ValueError, KeyError):
        return checkpoint, {"intent_unavailable": True}
    if prompt:
        instruction = safe_instruction(prompt)
        now = now_iso()
        if instruction:
            recent = data.get("recent_instructions", [])
            data["recent_instructions"] = [s for s in recent if s != instruction][-5:] + [
                instruction
            ]
            data.setdefault("initial_objective", instruction)
        data.update(
            latest_user_intent=instruction, intent_at=now, intent_withheld=instruction is None
        )
        encoded = codec.encode(data, key.encode())
        body = {
            "kind": "session_intent",
            "nonce": encoded.nonce.hex(),
            "ciphertext": encoded.ciphertext.hex(),
        }
        store.put_json(
            "task_traces",
            {
                "id": key,
                "payload": body,
                "created_at": record["created_at"] if record else now,
                "updated_at": now,
                "status": "active",
                "namespace": "integration",
                "scope": ["project"],
                "owner_actor_id": None,
                "content_hash": hash_json(body),
            },
        )
    return checkpoint, data
