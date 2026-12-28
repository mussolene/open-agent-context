from __future__ import annotations

from pathlib import Path

import pytest

from oacs.app import services


@pytest.fixture(autouse=True)
def isolate_chat_routing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep local chat bindings and project databases out of test discovery."""
    for name in ("OACS_DB", "OACS_SESSION_ID", "CODEX_THREAD_ID"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OACS_GLOBAL_DB", str(tmp_path / "test-global" / "oacs.db"))


@pytest.fixture()
def db(tmp_path: Path) -> Path:
    path = tmp_path / "oacs.db"
    svc = services(str(path), require_key=False)
    svc.key_provider.generate("unit-example-phrase")
    return path


@pytest.fixture()
def svc(db: Path):
    return services(str(db))
