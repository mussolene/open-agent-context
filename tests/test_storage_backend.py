from __future__ import annotations

from contextlib import closing
from typing import Any

from oacs.audit import AuditService
from oacs.core.errors import NotFound
from oacs.storage.backend import StorageBackend
from oacs.storage.migrations import initialize_backend
from oacs.storage.repositories import Repository
from oacs.storage.sqlite import SQLiteStore


class InMemoryBackend:
    def __init__(self) -> None:
        self.tables: dict[str, dict[str, dict[str, Any]]] = {}
        self.initialized = False

    def init(self) -> None:
        self.initialized = True

    def put_json(self, table: str, record: dict[str, Any]) -> None:
        self.tables.setdefault(table, {})[str(record["id"])] = dict(record)

    def get(self, table: str, record_id: str) -> dict[str, Any] | None:
        record = self.tables.setdefault(table, {}).get(record_id)
        return dict(record) if record is not None else None

    def list(
        self,
        table: str,
        filters: dict[str, Any] | None = None,
        order_by: list[tuple[str, str]] | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        rows = [dict(record) for record in self.tables.setdefault(table, {}).values()]
        for key, value in (filters or {}).items():
            rows = [row for row in rows if row.get(key) == value]
        for key, direction in reversed(order_by or []):
            rows.sort(key=lambda row: row.get(key), reverse=direction == "desc")
        return rows[:limit] if limit is not None else rows

    def delete(self, table: str, record_id: str) -> None:
        self.tables.setdefault(table, {}).pop(record_id, None)


def test_repository_uses_storage_backend_protocol() -> None:
    backend = InMemoryBackend()
    typed_backend: StorageBackend = backend
    initialize_backend(typed_backend)
    repo = Repository(backend, "records")

    saved = repo.save({"id": "rec_1", "value": {"nested": ["ok"]}})

    assert backend.initialized is True
    assert saved["id"] == "rec_1"
    assert repo.get("rec_1")["value"] == {"nested": ["ok"]}
    assert repo.list() == [{"id": "rec_1", "value": {"nested": ["ok"]}}]

    repo.delete("rec_1")

    try:
        repo.get("rec_1")
    except NotFound:
        pass
    else:
        raise AssertionError("deleted record should not be readable")


def test_sqlite_store_implements_storage_backend_protocol(tmp_path) -> None:
    backend: StorageBackend = SQLiteStore(tmp_path / "oacs.db")
    initialize_backend(backend)
    backend.put_json(
        "task_traces",
        {
            "id": "trace_1",
            "payload": {"nested": ["ok"]},
            "created_at": "2026-05-01T00:00:00Z",
            "updated_at": "2026-05-01T00:00:00Z",
            "status": "active",
            "namespace": "default",
            "scope": ["project"],
            "owner_actor_id": None,
            "content_hash": "hash",
        },
    )

    repo = Repository(backend, "task_traces")

    assert repo.get("trace_1")["payload"] == {"nested": ["ok"]}
    assert repo.list(filters={"status": "active"})[0]["id"] == "trace_1"

    repo.delete("trace_1")
    assert backend.get("task_traces", "trace_1") is None


def test_sqlite_init_indexes_existing_audit_tail_without_changing_events(tmp_path) -> None:
    backend = SQLiteStore(tmp_path / "oacs.db")
    backend.init()
    audit = AuditService(Repository(backend, "audit_events"))
    audit.record("test.first", "actor")
    tail = audit.record("test.second", "actor")
    events_before = audit.list()
    with closing(backend.connect()) as conn:
        conn.execute("DROP INDEX IF EXISTS idx_audit_events_content_hash")
        conn.commit()

    backend.init()
    backend.init()

    with closing(backend.connect()) as conn:
        plan = conn.execute(
            """
            EXPLAIN QUERY PLAN
            SELECT a.content_hash, a.created_at
            FROM audit_events a
            LEFT JOIN audit_events child ON child.previous_hash = a.content_hash
            WHERE a.content_hash=? AND child.id IS NULL
            LIMIT 1
            """,
            (tail["content_hash"],),
        ).fetchall()
        assert any("USING INDEX idx_audit_events_content_hash" in row[3] for row in plan)
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert audit.list() == events_before
    assert backend.get_metadata("audit_tail_hash") == tail["content_hash"]
    assert audit.verify_chain() == {"valid": True, "events": 2, "errors": []}
    appended = audit.record("test.after_migration", "actor")
    assert appended["previous_hash"] == tail["content_hash"]
    assert audit.verify_chain()["valid"] is True
