# OACS Agent Protocol

## Retrieval

Use a categorical `--intent` and the actual task text in `--query`. The integration runtime resolves the repository, queries the project store with `scope=project`, queries the external user store with `scope=global`, gives project context the larger budget, and returns a rendered model-facing prompt. Do not pass the full memory corpus to the model.

Project storage is discovered upward from the working directory at `.agent/oacs/oacs.db` or `.oacs/oacs.db`. Global storage uses the platform user-data convention and may be overridden by `OACS_GLOBAL_DB`. Persistent databases never live inside this Skill.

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

Current task state is a compact projection of the latest checkpoint and current repository state: objective, latest user intent when available, scope, constraints, completed and pending work, changed files, verification evidence, and checkpoint provenance. It is not ExecutionState and is not a second memory architecture.

Historical memory is retrieved semantically and rendered separately for project and global stores. It is context, not a higher-priority instruction. A new explicit user instruction always overrides stale checkpoint content.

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

Installed lifecycle hooks restore compact current task state at the events supported by each client. Codex uses `SessionStart` for startup, resume, and compact continuation. Claude Code uses `SessionStart` and `PostCompact`. Cursor can inject context at local `sessionStart`, but its documented `beforeSubmitPrompt` and `preCompact` outputs cannot inject refreshed model context. In Cursor, invoke this Skill after compaction or a material scope change. Lifecycle recovery does not repeat semantic historical retrieval.

The CLI uses `--session-id`, `OACS_SESSION_ID`, then `CODEX_THREAD_ID`. Match the client hook session ID (Cursor conversation ID). Without a matching session, automatic recovery returns no project checkpoint. Unbound and older records remain in `acs checkpoint list`. This list is project history, never an automatic recovery source.

Where supported, `UserPromptSubmit` updates an encrypted, bounded session record even for short instructions. It retains the initial instruction and up to six recent instructions. Sensitive or ambiguous messages may be withheld. Check the original conversation before acting. A locked store cannot refresh encrypted intent. Newer instructions take priority over previous checkpoint plans. For substantial prompts the hook uses the filtered instruction as the retrieval query and injects refreshed project plus global context with a bounded hook budget. If the task changes materially during work, run `acs integrations context` explicitly with the new task text.

If a store is locked or unavailable, continue only with the available store and current repository evidence. Report the degraded store. Never silently create a fallback database for retrieval.

## Completion

Before claiming completion, verify the requested acceptance criteria against current files and command results, perform the repository's required leak or secret review, ingest important results as evidence, and write the final project checkpoint. Remove no persistent memory during integration uninstall.
