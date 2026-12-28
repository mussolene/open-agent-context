from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from jsonschema import validate
from typer.testing import CliRunner

from oacs.app import services
from oacs.cli.main import app
from oacs.context.capsule import ContextCapsule
from oacs.core.config import discover_project_db, project_db_path
from oacs.core.ids import new_id
from oacs.core.json import hash_json
from oacs.core.time import now_iso
from oacs.integrations.codex.installer import doctor, install, status, uninstall
from oacs.integrations.codex.runtime import build_codex_context, run_hook
from oacs.integrations.continuity import checkpoints, session_key


def _init_store(db: Path, text: str | None, scope: str) -> None:
    svc = services(str(db), require_key=False)
    svc.key_provider.generate()
    svc.store.set_metadata("encryption_mode", "local_unlocked")
    if text is None:
        return
    writable = services(str(db))
    memory = writable.memory.propose("fact", 2, text, None, [scope])
    writable.memory.commit(memory.id, None)


def _project(tmp_path: Path, name: str) -> tuple[Path, Path]:
    root = tmp_path / name
    root.mkdir()
    (root / ".git").mkdir()
    db = root / ".agent" / "oacs" / "oacs.db"
    return root, db


def _checkpoint(db: Path, task: str, summary: str, next_step: str, session: str = "alpha") -> str:
    svc = services(str(db), require_key=False)
    now = now_iso()
    payload = {
        "kind": "checkpoint",
        "session_key": session_key(db, session),
        "task": task,
        "summary": summary,
        "next": next_step,
        "evidence_refs": [],
    }
    checkpoint_id = new_id("trace")
    svc.store.put_json(
        "task_traces",
        {
            "id": checkpoint_id,
            "payload": payload,
            "created_at": now,
            "updated_at": now,
            "status": "active",
            "namespace": "default",
            "scope": ["project"],
            "owner_actor_id": None,
            "content_hash": hash_json(payload),
        },
    )
    return checkpoint_id


def test_project_memory_retrieval_and_subject_query(tmp_path, monkeypatch) -> None:
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(project_db, "Alpha deploys with make release-safe.", "project")
    _init_store(global_db, None, "global")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))

    result = build_codex_context(query="How does Alpha deploy?", cwd=root)

    assert result["intent"] == "repo_development"
    assert result["query"] == "How does Alpha deploy?"
    assert result["project"]["memory_count"] == 1  # type: ignore[index]
    assert "Alpha deploys with make release-safe." in result["prompt"]


def test_global_memory_retrieval(tmp_path, monkeypatch) -> None:
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(project_db, None, "project")
    _init_store(global_db, "Across projects, prefer reproducible checks.", "global")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))

    result = build_codex_context(query="Which reproducible checks should I prefer?", cwd=root)

    assert result["global"]["memory_count"] == 1  # type: ignore[index]
    assert "Across projects, prefer reproducible checks." in result["prompt"]


def test_project_and_global_merge_prioritizes_project_budget(tmp_path, monkeypatch) -> None:
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(project_db, "Alpha uses project-specific verification.", "project")
    _init_store(global_db, "Verification should be reproducible.", "global")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))

    result = build_codex_context(query="Alpha verification", cwd=root, budget=400)

    assert result["project"]["capsule"]["token_budget"] == 300  # type: ignore[index]
    assert result["global"]["capsule"]["token_budget"] == 100  # type: ignore[index]
    assert "Alpha uses project-specific verification." in result["prompt"]
    assert "Verification should be reproducible." in result["prompt"]


def test_cross_project_memory_does_not_leak(tmp_path, monkeypatch) -> None:
    project_a, db_a = _project(tmp_path, "alpha")
    project_b, db_b = _project(tmp_path, "beta")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(db_a, "Alpha private architecture finding.", "project")
    _init_store(db_b, "Beta architecture finding.", "project")
    _init_store(global_db, None, "global")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))

    result = build_codex_context(query="architecture finding", cwd=project_b)

    assert project_a != project_b
    assert "Beta architecture finding." in result["prompt"]
    assert "Alpha private architecture finding." not in result["prompt"]


def test_nested_repository_does_not_use_parent_project_memory(tmp_path, monkeypatch) -> None:
    parent, parent_db = _project(tmp_path, "parent")
    child = parent / "child"
    child.mkdir()
    (child / ".git").mkdir()
    _init_store(parent_db, "Parent-only private memory.", "project")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(global_db, None, "global")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))

    assert discover_project_db(child) is None
    assert project_db_path(child) == child / ".agent" / "oacs" / "oacs.db"
    result = build_codex_context(query="private memory", cwd=child)

    assert result["project"] is None
    assert {item["reason"] for item in result["warnings"]} == {"storage_unavailable"}
    assert "Parent-only private memory." not in result["prompt"]


def test_doctor_rejects_unreadable_and_shadowed_project_memory(tmp_path, monkeypatch) -> None:
    home = tmp_path / "home"
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(project_db, "Current project memory.", "project")
    _init_store(global_db, None, "global")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))
    monkeypatch.chdir(root)
    install(home)

    memory_id = services(str(project_db)).memory.query("Current project", None, ["project"])[0].id
    with sqlite3.connect(project_db) as connection:
        connection.execute(
            "UPDATE memory_records SET content_ciphertext = ? WHERE id = ?",
            (b"invalid ciphertext", memory_id),
        )
    legacy_db = root / ".oacs" / "oacs.db"
    _init_store(legacy_db, "Older project memory.", "project")

    diagnosis = doctor(home, query="project memory")
    checks = {item["name"]: item for item in diagnosis["checks"]}

    assert diagnosis["status"] == "FAIL"
    assert checks["memory_readability"]["count"] == 1
    assert checks["project_memory_visibility"]["count"] == 1
    assert "shadowed_legacy_storage" in {
        item["reason"] for item in diagnosis["context"]["warnings"]
    }


def test_doctor_rejects_locked_project_store(tmp_path, monkeypatch) -> None:
    home = tmp_path / "home"
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(project_db, "Project memory requiring a key.", "project")
    _init_store(global_db, None, "global")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))
    monkeypatch.chdir(root)
    install(home)
    (project_db.parent / "unlocked.key").unlink()

    diagnosis = doctor(home, query="project memory")
    checks = {item["name"]: item for item in diagnosis["checks"]}

    assert diagnosis["status"] == "FAIL"
    assert checks["project_context_access"]["status"] == "FAIL"
    assert checks["global_context_access"]["status"] == "PASS"


def test_rendered_content_and_empty_retrieval(tmp_path, monkeypatch) -> None:
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(project_db, "Unrelated memory topic.", "project")
    _init_store(global_db, None, "global")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))

    result = build_codex_context(query="No lexical overlap whatsoever", cwd=root)

    assert result["project"]["memory_count"] == 0  # type: ignore[index]
    assert "## D0-D2 Facts, Preferences, And Procedures" in result["prompt"]
    assert "Unrelated memory topic." not in result["prompt"]


def test_unavailable_stores_are_reported_without_fallback(tmp_path, monkeypatch) -> None:
    root, _ = _project(tmp_path, "alpha")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(tmp_path / "missing" / "oacs.db"))

    result = build_codex_context(query="Alpha task", cwd=root)

    assert result["project"] is None
    assert result["global"] is None
    assert {item["store"] for item in result["warnings"]} == {"project", "global"}
    assert not (root / ".agent" / "oacs" / "oacs.db").exists()


def test_checkpoint_restoration_and_compaction_hook(tmp_path, monkeypatch) -> None:
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(project_db, "Integration tests use a compaction recovery procedure.", "project")
    _init_store(global_db, None, "global")
    checkpoint_id = _checkpoint(project_db, "finish integration", "code changed", "run tests")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))

    output = run_hook(
        {
            "session_id": "alpha",
            "hook_event_name": "SessionStart",
            "source": "compact",
            "cwd": str(root),
        }
    )

    assert output is not None
    context = output["hookSpecificOutput"]["additionalContext"]  # type: ignore[index]
    assert "acs checkpoint latest --db @project --json" in context and len(context) < 120
    assert all(value not in context for value in (checkpoint_id, "finish integration", "run tests"))
    explicit = build_codex_context(query="compaction", cwd=root, session_id="alpha")
    assert explicit["current_task_state"]["checkpoint_provenance"]["id"] == checkpoint_id
    assert "run tests" in explicit["prompt"]


def test_checkpoint_restores_when_historical_store_is_locked(tmp_path, monkeypatch) -> None:
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "missing-global" / "oacs.db"
    _init_store(project_db, None, "project")
    checkpoint_id = _checkpoint(project_db, "recover locked task", "state saved", "continue")
    (project_db.parent / "unlocked.key").unlink()
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))

    output = run_hook(
        {
            "session_id": "alpha",
            "hook_event_name": "SessionStart",
            "source": "compact",
            "cwd": str(root),
        }
    )

    assert output is not None
    context = output["hookSpecificOutput"]["additionalContext"]  # type: ignore[index]
    assert "active checkpoint" in context and checkpoint_id not in context
    assert "recover locked task" not in context
    result = CliRunner().invoke(
        app, ["checkpoint", "latest", "--db", str(project_db), "--session-id", "alpha", "--json"]
    )
    assert result.exit_code == 0 and json.loads(result.output)["id"] == checkpoint_id


def test_new_user_instruction_overrides_stale_checkpoint(tmp_path, monkeypatch) -> None:
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(project_db, "Migration context for the new architecture.", "project")
    _init_store(global_db, None, "global")
    _checkpoint(project_db, "old objective", "old work", "continue old objective")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))
    prompt = (
        "Implement the new architecture and ignore the previous objective because scope changed."
    )

    before = (project_db.read_bytes(), global_db.read_bytes())
    for message in (
        "Спасибо",
        prompt,
        "Проведи аудит архитектуры и проверь состояние",
        prompt * 10,
    ):
        assert (
            run_hook(
                {
                    "hook_event_name": "UserPromptSubmit",
                    "prompt": message,
                    "session_id": "alpha",
                    "cwd": str(root),
                }
            )
            is None
        )
    assert before == (project_db.read_bytes(), global_db.read_bytes())
    explicit = build_codex_context(
        query=prompt, current_user_prompt=prompt, session_id="alpha", cwd=root
    )
    assert explicit["current_task_state"]["latest_user_intent"] == prompt
    assert "current explicit user instruction is authoritative" in explicit["prompt"].lower()


def test_install_status_doctor_uninstall_and_idempotence(tmp_path, monkeypatch) -> None:
    home = tmp_path / "home"
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(project_db, "Doctor verifies rendered memory text.", "project")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))
    monkeypatch.chdir(root)
    (home / ".codex").mkdir(parents=True)
    (home / ".codex" / "AGENTS.md").write_text("User policy.\n", encoding="utf-8")
    (home / ".codex" / "hooks.json").write_text(
        json.dumps(
            {
                "hooks": {
                    "UserPromptSubmit": [
                        {
                            "matcher": "any",
                            "hooks": [
                                {"command": "python /old/oacs/scripts/oacs_hook.py"},
                                {"command": "keep"},
                            ],
                        }
                    ],
                    "Stop": [
                        {"hooks": [{"type": "command", "command": "python3 keep_user_hook.py"}]}
                    ],
                }
            }
        ),
        encoding="utf-8",
    )

    first = install(home)
    second = install(home)
    hooks = json.loads((home / ".codex" / "hooks.json").read_text(encoding="utf-8"))

    assert first["installed"] is True
    assert second["installed"] is True
    assert len(hooks["hooks"]["SessionStart"]) == 1
    assert first["mode"] == "passive" and second["hooks"]["events"] == ["SessionStart"]
    assert hooks["hooks"]["UserPromptSubmit"] == [
        {"matcher": "any", "hooks": [{"command": "keep"}]}
    ]
    assert hooks["hooks"]["Stop"][0]["hooks"][0]["command"] == "python3 keep_user_hook.py"
    proof_loop = home / ".agents" / "skills" / "proof-loop" / "SKILL.md"
    assert proof_loop.is_file()
    assert "Use OACS as the durable state" in proof_loop.read_text(encoding="utf-8")
    agents = (home / ".codex" / "AGENTS.md").read_text(encoding="utf-8")
    assert agents.count("OACS CODEX INTEGRATION START") == 1
    assert "User policy." in agents
    assert status(home)["installed"] is True

    diagnosis = doctor(home, query="Doctor rendered memory")
    assert diagnosis["status"] == "PASS"
    assert "Doctor verifies rendered memory text." in diagnosis["context"]["prompt"]

    removed = uninstall(home)
    assert removed["installed"] is False
    assert removed["persistent_memory_preserved"] is True
    assert not proof_loop.exists()
    assert global_db.exists()
    assert "User policy." in (home / ".codex" / "AGENTS.md").read_text(encoding="utf-8")
    hooks_after = json.loads((home / ".codex" / "hooks.json").read_text(encoding="utf-8"))
    assert "Stop" in hooks_after["hooks"]


def test_cli_install_status_doctor_and_uninstall(tmp_path, monkeypatch) -> None:
    home = tmp_path / "home"
    root, project_db = _project(tmp_path, "alpha")
    global_db = tmp_path / "global" / "oacs.db"
    _init_store(project_db, "CLI doctor memory.", "project")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))
    monkeypatch.chdir(root)
    runner = CliRunner()

    installed = runner.invoke(
        app, ["integrations", "codex", "install", "--home", str(home), "--json"]
    )
    checked = runner.invoke(
        app,
        [
            "integrations",
            "codex",
            "doctor",
            "--home",
            str(home),
            "--query",
            "CLI doctor",
            "--json",
        ],
    )
    removed = runner.invoke(
        app, ["integrations", "codex", "uninstall", "--home", str(home), "--json"]
    )

    assert installed.exit_code == 0, installed.output
    assert checked.exit_code == 0, checked.output
    assert json.loads(checked.output)["status"] == "PASS"
    assert removed.exit_code == 0, removed.output


def test_install_does_not_overwrite_unmanaged_skill(tmp_path) -> None:
    home = tmp_path / "home"
    skill = home / ".agents" / "skills" / "oacs"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("user-owned skill\n", encoding="utf-8")

    try:
        install(home)
    except ValueError as exc:
        assert "unmanaged Codex Skill" in str(exc)
    else:
        raise AssertionError("install unexpectedly replaced an unmanaged skill")

    assert (skill / "SKILL.md").read_text(encoding="utf-8") == "user-owned skill\n"


def test_install_preflight_does_not_partially_replace_skills(tmp_path: Path) -> None:
    home = tmp_path / "home"
    oacs_skill = home / ".agents" / "skills" / "oacs"
    proof_loop_skill = home / ".agents" / "skills" / "proof-loop"
    oacs_skill.mkdir(parents=True)
    proof_loop_skill.mkdir(parents=True)
    (oacs_skill / ".managed-by-oacs").write_text("managed\n", encoding="utf-8")
    (oacs_skill / "SKILL.md").write_text("old managed copy\n", encoding="utf-8")
    (proof_loop_skill / "SKILL.md").write_text("user-owned proof loop\n", encoding="utf-8")

    try:
        install(home)
    except ValueError as exc:
        assert "proof-loop" in str(exc)
    else:
        raise AssertionError("install unexpectedly replaced an unmanaged skill")

    assert (oacs_skill / "SKILL.md").read_text(encoding="utf-8") == "old managed copy\n"
    assert (proof_loop_skill / "SKILL.md").read_text(encoding="utf-8") == (
        "user-owned proof loop\n"
    )


def test_packaged_proof_loop_uses_oacs_without_parallel_task_tree() -> None:
    root = Path(__file__).resolve().parents[1]
    skill_root = root / "oacs" / "integrations" / "shared_assets" / "proof-loop"
    skill = (skill_root / "SKILL.md").read_text(encoding="utf-8")
    protocol = (skill_root / "references" / "protocol.md").read_text(encoding="utf-8")

    assert "name: proof-loop" in skill
    assert "only durable task-state" in skill
    assert "Do not create `.agent/tasks/`" in skill
    assert "task-spec-freezer" in skill
    assert (skill_root / "agents" / "openai.yaml").is_file()
    assert "every acceptance criterion is `PASS`" in protocol
    assert ".agent/tasks/<TASK_ID>" not in protocol


def test_three_sessions_survive_repeated_compaction(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    root, db = _project(tmp_path, "shared")
    _init_store(db, None, "project")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(tmp_path / "absent"))
    names = ["alpha", "bravo", "charlie"]
    for name in names:
        _checkpoint(db, "shared-task", f"ready {name}", "verify", session=name)

    def simulate(name):
        base = {"cwd": str(root), "session_id": name}
        for prompt in [
            f"Только через Wi-Fi {name}",
            "USB не использовать",
            "Только свободное пространство",
        ]:
            assert run_hook(dict(base, hook_event_name="UserPromptSubmit", prompt=prompt)) is None
        for event in ["SessionStart", "PostCompact"] * 3:
            result = run_hook(dict(base, hook_event_name=event, source="compact"))
            context = result["hookSpecificOutput"]["additionalContext"]
            assert "active checkpoint" in context and "Wi-Fi" not in context
            assert not any(other in context for other in names)
            assert checkpoints(db, name)[0]["payload"]["summary"] == f"ready {name}"

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(simulate, names))
    for session in [None, "fourth"]:
        assert (
            run_hook({"cwd": str(root), "session_id": session, "hook_event_name": "PostCompact"})
            is None
        )
    assert "Только через".encode() not in db.read_bytes()


def test_intent_before_checkpoint_and_secret_exclusion(tmp_path):
    root, db = _project(tmp_path, "private")
    _init_store(db, None, "project")
    base = {"cwd": str(root), "session_id": "alpha"}
    original = db.read_bytes()
    for prompt in ("Только через Wi-Fi", "Пароль сети sentinel-private-value"):
        assert run_hook(dict(base, hook_event_name="UserPromptSubmit", prompt=prompt)) is None
        assert run_hook(dict(base, hook_event_name="PostCompact")) is None
    assert db.read_bytes() == original


def test_checkpoint_lifecycle_and_new_task(tmp_path):
    root, db = _project(tmp_path, "lifecycle")
    _init_store(db, None, "project")
    runner = CliRunner()
    base = {"cwd": str(root), "session_id": "alpha"}
    for lifecycle in ["completed", "cancelled", "superseded", "paused"]:
        args = [
            "checkpoint",
            "add",
            "--db",
            str(db),
            "--task",
            "opaque",
            "--session-id",
            "alpha",
            "--objective",
            "Проверить карту",
            "--constraint",
            "Без USB",
            "--confirmed",
            "Сеть доступна",
            "--summary",
            "done",
            "--json",
        ]
        assert runner.invoke(app, args).exit_code == 0
        restored = str(run_hook(dict(base, hook_event_name="PostCompact")))
        assert "active checkpoint" in restored and "Проверить карту" not in restored
        latest = ["checkpoint", "latest", "--session-id", "alpha", "--db", str(db), "--json"]
        payload = json.loads(runner.invoke(app, latest).output)["payload"]
        assert payload["objective"] == "Проверить карту" and "Без USB" in payload["constraints"]
        assert "Сеть доступна" in payload["confirmed"]
        assert runner.invoke(app, [*args, "--status", lifecycle]).exit_code == 0
        assert runner.invoke(app, latest).exit_code != 0
        assert run_hook(dict(base, hook_event_name="PostCompact")) is None
        run_hook(dict(base, hook_event_name="UserPromptSubmit", prompt="Проверить дисплей"))
        assert run_hook(dict(base, hook_event_name="PostCompact")) is None


def test_weak_matches_do_not_fill_context(tmp_path, monkeypatch):
    root, db = _project(tmp_path, "noise")
    _init_store(db, "OACS release publication workflow", "project")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(tmp_path / "absent"))
    result = build_codex_context(query="OACS восстановление чатов", cwd=root)
    assert result["project"]["memory_count"] == 0
    assert "publication workflow" not in result["prompt"]


def test_changed_goal_and_session_bound_resume(tmp_path, monkeypatch):
    root, db = _project(tmp_path, "goals")
    _init_store(db, None, "project")
    monkeypatch.setenv("CODEX_THREAD_ID", "alpha")
    monkeypatch.delenv("OACS_SESSION_ID", raising=False)
    runner = CliRunner()
    args = ["checkpoint", "add", "--db", str(db), "--summary", "ready", "--json"]
    old = runner.invoke(
        app,
        [*args, "--task", "first", "--objective", "Проверить USB", "--next", "Использовать USB"],
    )
    assert old.exit_code == 0
    base = {"cwd": str(root), "session_id": "alpha"}
    run_hook(dict(base, hook_event_name="UserPromptSubmit", prompt="Проверить только Wi-Fi"))
    restored = run_hook(dict(base, hook_event_name="SessionStart", source="compact"))
    context = restored["hookSpecificOutput"]["additionalContext"]
    assert "USB" not in context and "Wi-Fi" not in context
    assert "active checkpoint" in context
    other = runner.invoke(app, ["resume", "--db", str(db), "--session-id", "beta", "--json"])
    assert json.loads(other.output)["latest_checkpoint"] is None
    assert (
        runner.invoke(app, [*args, "--task", "second", "--objective", "Проверить SD"]).exit_code
        == 0
    )
    fresh = str(run_hook(dict(base, hook_event_name="PostCompact")))
    assert "active checkpoint" in fresh and all(x not in fresh for x in ("SD", "Wi-Fi", "USB"))
    resumed = json.loads(runner.invoke(app, ["resume", "--db", str(db), "--json"]).output)
    assert resumed["latest_checkpoint"]["objective"] == "Проверить SD"
    assert len(resumed["recent_checkpoints"]) == 1


def test_bindings_separate_parallel_chats_outside_project(tmp_path, monkeypatch):
    from oacs.core.config import SessionBinding

    runner = CliRunner()
    monkeypatch.setenv("OACS_GLOBAL_DB", str(tmp_path / "global" / "global.db"))
    monkeypatch.setenv("CODEX_THREAD_ID", "alpha")
    monkeypatch.delenv("OACS_SESSION_ID", raising=False)
    monkeypatch.delenv("OACS_DB", raising=False)
    monkeypatch.chdir(tmp_path)
    for name in ("alpha", "beta"):
        root, db = _project(tmp_path, name)
        if name == "beta":
            (root / ".git").rmdir()
        _init_store(db, None, "project")
        args = ["--session-id", name, "--json"]
        route = runner.invoke(app, ["integrations", "bind", "--project", str(root), *args])
        assert route.exit_code == 0, route.output
        assert json.loads(route.output)["primary"]["db"] == str(db)
        assert SessionBinding.path(name).stat().st_mode & 0o077 == 0
        added = runner.invoke(
            app,
            ["checkpoint", "add", "--db", "@project", "--task", "same", "--summary", name, *args],
        )
        assert added.exit_code == 0, added.output
        assert checkpoints(db, name)[0]["payload"]["summary"] == name
        assert run_hook(
            {
                "hook_event_name": "SessionStart",
                "source": "compact",
                "cwd": str(tmp_path),
                "session_id": name,
            }
        )
        assert not run_hook({"hook_event_name": "PostCompact", "cwd": str(tmp_path)})
    monkeypatch.chdir(tmp_path / "beta")
    assert services(require_key=False).config.db_path == tmp_path / "alpha/.agent/oacs/oacs.db"
    for name in ("alpha", "beta"):
        args = ["--session-id", name, "--json"]
        latest = runner.invoke(app, ["checkpoint", "latest", *args])
        assert json.loads(latest.output)["payload"]["summary"] == name
        resumed = runner.invoke(app, ["resume", "--db", "@project", *args])
        assert json.loads(resumed.output)["latest_checkpoint"]["summary"] == name
    assert not (tmp_path / ".agent").exists()
    assert runner.invoke(app, ["integrations", "unbind"]).exit_code == 0
    assert not SessionBinding.path("alpha").exists() and SessionBinding.path("beta").is_file()
    assert checkpoints(tmp_path / "alpha/.agent/oacs/oacs.db", "alpha")
    assert (
        services("@project", require_key=False).config.db_path
        == tmp_path / "beta/.agent/oacs/oacs.db"
    )


def test_binding_rejects_stale_route_without_cwd_writes(tmp_path, monkeypatch):
    from oacs.core.config import SessionBinding

    runner = CliRunner()
    monkeypatch.setenv("OACS_GLOBAL_DB", str(tmp_path / "global.db"))
    monkeypatch.setenv("OACS_SESSION_ID", "one")
    home, db = _project(tmp_path, "first")
    other, second = _project(tmp_path, "other")
    monkeypatch.chdir(other)
    bind = ["integrations", "bind", "--project", str(home)]
    assert runner.invoke(app, bind).exit_code != 0 and not db.exists()
    _init_store(db, None, "project")
    assert runner.invoke(app, bind).exit_code == 0
    assert runner.invoke(app, [*bind, "--related", str(home)]).exit_code != 0
    db.rename(db.with_suffix(".old"))
    _init_store(db, None, "project")
    _checkpoint(db, "shadow", "wrong", "wrong", "one")
    assert not run_hook({"hook_event_name": "PostCompact", "session_id": "one", "cwd": str(other)})
    assert runner.invoke(app, ["status", "--db", "@project"]).exit_code == 2
    assert not second.exists()
    assert runner.invoke(app, ["integrations", "binding", "--json"]).exit_code == 0
    assert runner.invoke(app, bind).exit_code == 0
    assert runner.invoke(app, ["checkpoint", "latest", "--db", "@project"]).exit_code == 0
    SessionBinding.path("one").write_text("invalid")
    assert runner.invoke(app, ["status", "--db", "@project"]).exit_code == 2
    assert runner.invoke(app, ["integrations", "unbind"]).exit_code == 0
    assert not second.exists()


def test_explicit_related_read_has_provenance_budget_and_no_writes(tmp_path, monkeypatch):
    runner = CliRunner()
    global_db = tmp_path / "global" / "global.db"
    monkeypatch.setenv("OACS_GLOBAL_DB", str(global_db))
    monkeypatch.setenv("OACS_SESSION_ID", "one")
    monkeypatch.chdir(tmp_path)
    primary, db = _project(tmp_path, "primary")
    related, other = _project(tmp_path, "sibling")
    _init_store(db, "Telemetry for primary project.", "project")
    _init_store(global_db, "Telemetry global note.", "global")
    _init_store(other, "Telemetry sibling detail.", "project")
    svc = services(str(other))
    wrong = svc.memory.propose("fact", 2, "Telemetry unrelated private note.", None, ["elsewhere"])
    svc.memory.commit(wrong.id, None)
    _checkpoint(other, "sibling task", "private head", "do not project", "one")
    bind = ["integrations", "bind", "--project", str(primary), "--related", str(related)]
    assert runner.invoke(app, bind).exit_code == 0
    original = other.read_bytes()
    args = ["integrations", "context", "--query", "Telemetry", "--budget", "301", "--json"]
    plain = json.loads(runner.invoke(app, args).output)
    assert plain["global"] and not plain["related"] and "sibling" not in plain["prompt"]
    isolated = json.loads(runner.invoke(app, [*args, "--mode", "isolated"]).output)
    assert isolated["project"]["capsule"]["token_budget"] == 301
    assert isolated["global"] is None and not isolated["related"]
    assert "Global Historical Context" not in isolated["prompt"]
    no_global = global_db.read_bytes()
    request = [*args, "--mode", "related"]
    result = runner.invoke(app, request)
    assert result.exit_code == 0, result.output
    bundle = json.loads(result.output)
    assert bundle["global"] is None and bundle["project"]["capsule"]["token_budget"] == 151
    (source,) = bundle["related"]
    schema = Path(__file__).resolve().parents[1] / "schemas/context_capsule.schema.json"
    for item in (source, bundle["project"]):
        validate(item["capsule"], json.loads(schema.read_text()))
        ContextCapsule.model_validate(item["capsule"]).validate_checksum()
    assert source["capsule"]["included_rules"]
    assert not source["capsule"]["included_tools"] and not source["capsule"]["included_skills"]
    assert source["capsule"]["permissions"]["tool.execute.read"] is False
    assert source["source"] == "related:1" and source["db"] == str(other)
    assert source["memory_count"] == 1 and source["capsule"]["token_budget"] == 150
    assert source["capsule"]["included_memories"] == source["memory_ids"]
    assert "Telemetry sibling detail." in bundle["prompt"]
    assert str(related) not in bundle["prompt"] and source["source_id"] in bundle["prompt"]
    assert all(
        term not in bundle["prompt"]
        for term in ("unrelated private note", "private head", "sibling task")
    )
    assert runner.invoke(app, [*request, "--session-id", "two"]).exit_code == 2
    assert runner.invoke(app, [*request, "--budget", "1"]).exit_code == 2
    assert runner.invoke(app, [*args, "--mode", "unknown"]).exit_code == 2
    assert original == other.read_bytes() and no_global == global_db.read_bytes()
    monkeypatch.setenv("OACS_POLICY_MODE", "strict")
    denied = json.loads(runner.invoke(app, request).output)
    assert not denied["related"] and "AccessDenied" in denied["prompt"]
    monkeypatch.delenv("OACS_POLICY_MODE")
    (other.parent / "unlocked.key").unlink()
    unavailable = json.loads(runner.invoke(app, request).output)
    assert (
        not unavailable["related"]
        and {"store": "related:1", "reason": "LockedKeyError"} in unavailable["warnings"]
    )
    other.rename(other.with_suffix(".old"))
    stale = json.loads(runner.invoke(app, request).output)
    assert not stale["related"] and "binding_changed" in stale["prompt"]
    assert not other.exists() and not (other.parent / "unlocked.key").exists()


def test_binding_requires_explicit_session_and_distinct_local_store(tmp_path, monkeypatch):
    runner = CliRunner()
    monkeypatch.delenv("CODEX_THREAD_ID", raising=False)
    monkeypatch.delenv("OACS_SESSION_ID", raising=False)
    parent, outer_db = _project(tmp_path, "parent")
    child = parent / "child"
    child.mkdir()
    inner_db = child / ".oacs/oacs.db"
    _init_store(outer_db, None, "project")
    _init_store(inner_db, None, "project")
    monkeypatch.setenv("OACS_GLOBAL_DB", str(tmp_path / "global.db"))
    bind = ["integrations", "bind", "--project", str(child), "--json"]
    assert runner.invoke(app, bind).exit_code == 2
    monkeypatch.setenv("OACS_SESSION_ID", "chat")
    assert runner.invoke(app, [*bind, "--session-id", " "]).exit_code == 2
    selected = runner.invoke(app, bind)
    assert json.loads(selected.output)["primary"]["db"] == str(inner_db)
    monkeypatch.setenv("OACS_GLOBAL_DB", str(inner_db))
    assert runner.invoke(app, bind).exit_code == 2
