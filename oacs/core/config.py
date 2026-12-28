from __future__ import annotations

import hashlib
import os
import sqlite3
import sys
import tempfile
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel


@dataclass(frozen=True)
class OacsConfig:
    db_path: Path
    base_dir: Path
    passphrase: str | None = None
    encryption: str | None = None

    @classmethod
    def from_values(cls, db: str | None = None, passphrase: str | None = None) -> OacsConfig:
        db_value = resolve_db_selector(db)
        db_path = Path(db_value).expanduser()
        return cls(
            db_path=db_path,
            base_dir=db_path.parent,
            passphrase=passphrase or os.getenv("OACS_PASSPHRASE"),
            encryption=os.getenv("OACS_ENCRYPTION"),
        )

    @property
    def key_file(self) -> Path:
        return self.base_dir / "key.json"

    @property
    def unlocked_file(self) -> Path:
        return self.base_dir / "unlocked.key"


def discover_project_db(start: Path | None = None) -> str | None:
    current = (start or Path.cwd()).resolve()
    project_root = discover_project_root(current)
    for folder in (current, *current.parents):
        for candidate in (
            folder / ".agent" / "oacs" / "oacs.db",
            folder / ".oacs" / "oacs.db",
        ):
            if candidate.exists():
                return str(candidate)
        if folder == project_root:
            break
    return None


def project_db_path(start: Path | None = None) -> Path:
    discovered = discover_project_db(start)
    if discovered:
        return Path(discovered)
    root = discover_project_root(start) or (start or Path.cwd()).resolve()
    return root / ".agent" / "oacs" / "oacs.db"


def discover_project_root(start: Path | None = None) -> Path | None:
    current = (start or Path.cwd()).resolve()
    for folder in (current, *current.parents):
        if (folder / ".git").exists():
            return folder
    return None


def global_db_path() -> Path:
    explicit = os.getenv("OACS_GLOBAL_DB")
    if explicit:
        return Path(explicit).expanduser()
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif os.name == "nt":
        base = Path(os.getenv("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.getenv("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / "oacs" / "global" / "oacs.db"


def cli_session(explicit: str | None = None) -> str | None:
    if explicit is not None and not explicit.strip():
        raise BindingError("A chat session ID cannot be blank")
    for value in (explicit, os.getenv("OACS_SESSION_ID"), os.getenv("CODEX_THREAD_ID")):
        if value and value.strip():
            return value.strip()
    return None


class BindingError(ValueError):
    """The selected chat has no safe route to the requested store."""


class MemorySource(BaseModel):
    root: Path
    db: Path
    device: int
    inode: int

    @classmethod
    def locate(cls, path: Path) -> MemorySource:
        folder = path.expanduser().resolve(strict=True)
        if not folder.is_dir():
            raise BindingError("Choose a project directory")
        db = project_db_path(folder)
        root = db.parents[2] if db.parent.name == "oacs" else db.parents[1]
        if root not in (folder, discover_project_root(folder)):
            raise BindingError("Select the directory that owns the project store")
        global_path = global_db_path()
        if (
            not db.is_file()
            or db.resolve() != db
            or (global_path.is_file() and db.samefile(global_path))
        ):
            raise BindingError("Choose an initialized local project with its own OACS store")
        stat = db.stat()
        return cls(root=root, db=db, device=stat.st_dev, inode=stat.st_ino)

    def verify(self) -> None:
        try:
            if self == self.locate(self.root):
                return
        except (ValueError, OSError):
            pass
        raise BindingError("Bound project moved or changed. Inspect or replace the binding.")


class SessionBinding(BaseModel):
    primary: MemorySource
    related: list[MemorySource]

    @staticmethod
    def path(session: str) -> Path:
        if not session.strip():
            raise BindingError("A chat session ID is required")
        key = hashlib.sha256(session.strip().encode()).hexdigest()
        global_db = global_db_path()
        return global_db.parent / f"{global_db.name}.bindings" / f"{key}.json"

    @classmethod
    def load(cls, session: str | None) -> SessionBinding | None:
        if not session:
            return None
        path = cls.path(session)
        try:
            return cls.model_validate_json(path.read_bytes())
        except FileNotFoundError:
            return None
        except (OSError, ValueError) as exc:
            raise BindingError("Unreadable chat binding. Rebind or unbind the session.") from exc

    @classmethod
    def bind(cls, session: str, project: Path, related: list[Path]) -> SessionBinding:
        sources = [MemorySource.locate(p) for p in (project, *related)]
        if len({(s.device, s.inode) for s in sources}) != len(sources):
            raise BindingError("Duplicate project store")
        for source in sources:
            with closing(sqlite3.connect(source.db.as_uri() + "?mode=ro", uri=True)) as conn:
                conn.execute("SELECT id FROM task_traces LIMIT 0")
                conn.execute("SELECT id FROM memory_records LIMIT 0")
        binding = cls(primary=sources[0], related=sources[1:])
        path = cls.path(session)
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        tmp: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
                tmp = Path(handle.name)
                handle.write(binding.model_dump_json().encode())
            tmp.replace(path)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
        return binding


def resolve_db_selector(value: str | None, session_id: str | None = None) -> str:
    value = value or os.getenv("OACS_DB")
    if value == "@global":
        return str(global_db_path())
    if value and value != "@project":
        return value
    binding = SessionBinding.load(cli_session(session_id))
    if binding:
        binding.primary.verify()
        return str(binding.primary.db)
    if value == "@project":
        return str(project_db_path())
    return discover_project_db() or "./.oacs/oacs.db"
