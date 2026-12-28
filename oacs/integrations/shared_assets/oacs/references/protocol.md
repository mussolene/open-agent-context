# OACS Agent Protocol

## Project selection and retrieval

Work from the conversation and current files. Save evidence at verification points and write a checkpoint at meaningful milestones, scope changes, and closure. Do not issue retrieval calls on a schedule or on every prompt.

Use `@project` for the current project. Within a repository, an unbound chat discovers its own store. To work from a different directory, bind this chat to the initialized project chosen by the user. If the intended project is unclear, resolve that ambiguity before writing.

```bash
acs integrations binding --json
acs integrations bind --project /path/to/primary --json
acs integrations bind --project /path/to/primary --related /path/to/approved --json
acs integrations unbind --json
```

Each bind replaces this chat's full route. Unbind only to end that route. No project data moves. If a bound store changes identity, inspect the route and confirm the intended source before rebinding. A binding selects a store and cannot expand the user's grant. Avoid hard-coded database paths or shared session IDs.

For a missing fact use `acs integrations context --mode isolated --query "<specific question>" --json`. Use `--mode project` for both project and relevant global knowledge. Use `--mode related` only when explicitly asked to search the approved related projects. Each source has its own scope, budget, capsule, memory IDs and evidence. Keep provenance separate. Read warnings before relying on the result.

Write project facts with logical project selection:

```bash
acs memory propose --db @project --scope project --type fact --depth 2 --text "..." --json
```

Write only genuinely cross-project preferences, workflows, conventions, or verified tool knowledge to global memory:

```bash
acs memory propose --db @global --scope global --type preference --depth 2 --text "..." --json
```

Commit and sharpen memory through the ordinary OACS lifecycle. Never copy a Project A finding into global memory merely to make it visible in Project B.

## Current State And Historical Memory

Only the latest active checkpoint of this chat in the selected store supplies task state. Compare it to the latest user request and current files. A newer instruction overrides stale plans. Global storage uses the platform user-data directory or `OACS_GLOBAL_DB`.

## Evidence And Checkpoints

Run tools normally. Ingest canonical results that matter for proof:

```bash
acs tool ingest-result --db @project \
  --tool-id local_verification \
  --tool-name local_verification \
  --tool-type external \
  --scope project \
  --input '{"commands":["pytest -q"]}' \
  --output '{"status":"PASS","summary":"..."}' \
  --json
```

Inspect important refs with `acs evidence inspect <ev_...> --db @project --json`. Standalone evidence does not enter a ContextCapsule automatically. Attach it to reviewed durable memory with `acs memory sharpen` only when the result should guide future retrieval.

At each milestone, record a checkpoint with objective, outcome, next step, and current evidence refs:

```bash
acs checkpoint add --db @project \
  --task "<stable task id>" \
  --objective "<human-readable objective>" \
  --status active \
  --summary "<completed and verification state>" \
  --next "<pending step or Complete>" \
  --evidence ev_... \
  --scope project \
  --json
```

Use a distinct task ID when changing tasks. Supply repeatable `--constraint` and `--confirmed` options for reviewed restrictions and verified observations. Each supplied list replaces its previous version. Never include credentials in checkpoint fields. Set `--status completed` at completion, or `paused`, `cancelled`, or `superseded` when appropriate. Recovery requires the newest checkpoint to be active. To restart, write a fresh active checkpoint with the needed facts. Checkpoints are current task continuity records. They are not reusable historical knowledge and must not override later user instructions.

## Resume And Compaction

Codex uses `SessionStart`, Claude Code uses `SessionStart` and `PostCompact`, and Cursor uses local `sessionStart`. Hooks only signal that an active checkpoint exists. They never capture user prompts, retrieve history, or inject task details. Cursor has no post-compaction notice.

The CLI uses `--session-id`, `OACS_SESSION_ID`, then `CODEX_THREAD_ID`. Match the client session ID (Cursor conversation ID). Without a matching session there is no automatic checkpoint lookup. If information is missing after compaction, run `acs checkpoint latest --db @project --json`. For a wider review, `acs resume --db @project --scope project --json` includes additional project metadata. `acs checkpoint list` shows project history across sessions. Never substitute another chat's head for the current one.

Report unavailable sources that affect the answer. Never silently create another database for retrieval.

## Completion

Before claiming completion, verify the requested acceptance criteria against current files and command results, perform the repository's required leak or secret review, ingest important results as evidence, and write the final project checkpoint. Remove no persistent memory during integration uninstall.
