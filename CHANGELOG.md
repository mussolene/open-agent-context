# Changelog

## Unreleased

## 1.1.0 - 2026-12-28

### Changed

- Codex, Claude Code and Cursor now use passive lifecycle notices. Only the
  presence of an active checkpoint for the same chat is signalled. Automatic
  prompt capture and historical retrieval have stopped. Existing records stay
  in place. Use `acs checkpoint latest --db @project --json` when needed.
- Reinstall each client integration after upgrading. The installer removes
  obsolete OACS prompt handlers and preserves other handlers in the same group.

### Added

- `acs integrations bind`, `binding` and `unbind` select an initialized primary
  project per chat, including outside a repository. A moved or replaced store
  requires explicit rebinding.
- `acs integrations context --mode isolated|project|related` supports targeted
  retrieval. Related projects are opt-in and read-only with separate provenance
  and a shared selection budget. Portable OACS v1.0 schemas remain unchanged.

## 1.0.27 - 2026-12-28

### Fixed

- Isolate checkpoint recovery by project store, chat and task. Closed tasks and
  unbound history no longer appear as current work. Set `OACS_SESSION_ID` or
  `--session-id` outside Codex to bind checkpoint commands to the client session.
- Preserve bounded, encrypted instruction history across compaction, including
  short corrections. Flag newer instructions and separate stale plans.
- Filter weak lexical matches in integration context and speed up audit tail lookup.

### Added

- Checkpoint options for objective, constraints, confirmed facts and lifecycle
  status. See the bundled OACS protocol for retention and recovery limits.

## 1.0.26 - 2026-09-28

### Fixed

- Prevented nested Git repositories from discovering project memory belonging
  to a parent repository.
- Made Codex, Claude Code, and Cursor diagnostics fail consistently when a
  project or global store is locked, unreadable, or shadowed by a newer project
  storage location.
- Updated the installed OACS Skill guidance to reuse current hook-delivered
  context instead of repeating semantic retrieval unnecessarily.

### Changed

- Consolidated model-facing context health checks in the shared integration
  layer so all supported clients use the same diagnostic contract.
- Clarified that the bundled proof-loop task roles remain disabled until their
  `.agent/tasks/` dependency is migrated to OACS state and evidence.

## 1.0.25 - 2026-09-27

### Added

- Added supported `install`, `status`, `doctor`, and `uninstall` commands for
  Claude Code and Cursor.
- Added Claude Code lifecycle recovery through `SessionStart`,
  `UserPromptSubmit`, and `PostCompact`.
- Added native Cursor personal Skill installation and local `sessionStart`
  checkpoint recovery.

### Changed

- Moved the OACS and proof-loop Skill assets and context runtime into shared
  client-neutral integration modules.
- Added `acs integrations context` as the common rendered project plus global
  retrieval command while preserving the Codex command for compatibility.
- Reduced the repository-local Claude and Cursor compatibility pack to a
  migration shim. The packaged global Skills are now the protocol source of
  truth.
- Documented Cursor hook limitations instead of claiming unsupported prompt or
  post-compaction context injection.

## 1.0.24 - 2026-09-27

### Added

- Added the packaged global `proof-loop` Skill for explicit acceptance criteria,
  current evidence, fresh verification, and bounded correction across repository
  domains.
- Added installation, status, doctor, uninstall, idempotence, collision-safety,
  packaging, and protocol-boundary coverage for the second managed Skill.

### Changed

- Refactored the proven task freezer, builder, verifier, and fixer roles from
  the 1C workflow into a domain-neutral protocol layered on OACS.
- Made OACS the only durable task-state, evidence, and checkpoint surface for
  the generic proof loop. The integration does not create `.agent/tasks/` or a
  parallel memory architecture.
- Updated the global policy and public integration documentation to distinguish
  OACS persistence from proof-loop delivery verification.

## 1.0.23 - 2026-09-27

### Added

- Added the supported `acs integrations codex install`, `status`, `doctor`,
  `context`, and `uninstall` commands.
- Added one packaged global Codex Skill, a merge-safe global `AGENTS.md` policy
  block, and lifecycle hooks for compact task-state restoration and selective
  semantic retrieval.
- Added isolated coverage for project and global retrieval, cross-project
  isolation, rendered memory content, unavailable stores, checkpoint recovery,
  user-instruction priority, and integration lifecycle idempotence.

### Changed

- Made `oacs/integrations/codex` the source of truth for the supported Codex
  integration. It is a Python reference adapter and does not expand the OACS
  v1.0 portable standard or conformance contract.
- Separated categorical intent from the actual retrieval query in consumer
  guidance and required rendered model-facing context.
- Documented platform user-data storage for global memory and repository-local
  project storage without placing persistent databases inside the Skill.
- Reduced repository Codex instructions to project-specific policy while
  keeping Claude and Cursor consumer surfaces as optional compatibility packs.

### Removed

- Removed the obsolete `examples/skills/codex_oacs_runtime` copy after its
  supported behavior moved into the packaged Codex integration.

## 1.0.22 - 2026-09-08

### Removed

- Removed the experimental `ExecutionState` runtime, CLI commands, benchmark,
  and activation instructions after the trial did not meet its retention gates.
  Existing experimental database records are left untouched for audit purposes.

### Fixed

- Kept stricter checkpoint evidence validation and clearer invalid-JSON CLI
  errors introduced during the experimental cycle.

### Changed

- Returned the reference package to the stable 1.0 release line without
  changing the portable OACS v1 schema or conformance contract.
- Kept dependency-lock and editable-install packaging corrections from the
  prerelease builds.

## 1.1.0a2 - 2026-09-01

### Fixed

- Made the invalid-JSON CLI regression test independent of terminal styling so
  it passes with current Typer releases on both supported Python versions.

## 1.1.0a1 - 2026-09-01

### Added

- Added an experimental bounded `ExecutionState` runtime with schema-validated
  merge patches, optimistic revisions, and prompt-growth benchmarks.
- Added SQLite-backed `acs state init`, `show`, `list`, `patch`, `metrics`, and
  `remove` commands using the existing `task_traces` storage boundary.
- Added per-task telemetry and explicit KEEP, REJECT, and INSUFFICIENT_DATA
  decisions for the one-week repository trial.

### Changed

- Added atomic compare-and-swap writes for SQLite JSON records used by the
  experimental state runtime.
- Strengthened checkpoint evidence reference validation and JSON CLI error
  handling.
- Updated dependency locks and editable-install packaging behavior without
  changing the portable OACS v1 schema or conformance contract.

- Reorganized the bilingual README and contributor guide around installation,
  standard boundaries, repository structure, and verification.
- Added a documentation index, corrected build and release guidance, and
  refreshed package discovery metadata without changing the runtime contract.
- Extended publication checks to cover contributor guidance and local links.

## 1.0.21 - 2026-07-23

### Fixed

- Separated categorical capsule purpose from retrieval text across the Python
  context builder, memory loop, CLI, and API.
- Removed the default lexical provider's zero-score fallback for non-empty
  queries while preserving explicit empty-query listing behavior.
- Applied `token_budget` to candidate reference memory lines with a
  deterministic estimate and warning metadata when records are skipped. This
  remains Python reference selection behavior and does not change the portable
  OACS v1.0 standard.

### Changed

- Updated the PyPI quickstart, context prompting, API, README, and roadmap
  documentation for the separate `intent` / `query` behavior and reference
  budget boundary.

## 1.0.20 - 2026-06-22

### Added

- Added a reference context prompt renderer that keeps D0-D2 facts, D3-D5
  hypotheses, evidence refs, tool observations, rules, permissions, and
  forbidden assumptions in separate prompt sections.
- Added `acs context build --render-prompt` with `--prompt-mode answer` and
  `--prompt-mode falsification_ledger` so fresh context builds can return a
  role-preserving prompt surface beside the portable capsule output.
- Added `acs context render-prompt --file` for already exported or saved
  capsules.

### Changed

- Documented context prompt rendering as reference adapter behavior, not a new
  OACS core conformance requirement.

## 1.0.19 - 2026-06-01

### Fixed

- Added `acs audit repair` for local audit stores that were already forked by
  historical non-atomic append behavior. The command defaults to dry-run, writes
  only with `--write`, creates a SQLite backup, linearizes `previous_hash`
  pointers, recomputes dependent hashes, and appends an `audit.repair` event.
- Added regression coverage for forked audit-chain repair so long-lived stores
  can be restored without ad hoc SQLite edits.

## 1.0.18 - 2026-06-01

### Fixed

- Fixed the audit append regression introduced in 1.0.17: `AuditService.record`
  no longer rebuilds the full audit chain for each new event.
- Added SQLite atomic audit append using `BEGIN IMMEDIATE`, persisted tail
  metadata, and audit indexes so local stores do not fork under serialized
  writers or degrade quadratically as audit history grows.
- Preserved valid audit ordering when multiple audit writes receive the same
  clock timestamp by making appended event timestamps monotonic relative to the
  current audit tail.

## 1.0.17 - 2026-06-01

### Fixed

- Made audit event ordering follow the `previous_hash` chain when timestamps tie,
  preventing fast sequential audit writes from choosing an older event as the
  chain tail.

## 1.0.16 - 2026-05-26

### Changed

- Removed the context decision step from the repo development consumer pack;
  substantial repository work now calls `acs context build` directly.

### Removed

- Removed the CLI context decision command.

## 1.0.15 - 2026-05-22

### Fixed

- Prevented editable installs from adding the OACS repository root to
  `sys.path`, so top-level development folders such as `tests/` no longer leak
  into neighboring Python projects while `oacs`, bundled schemas, and
  conformance fixtures remain available.

## 1.0.14 - 2026-05-21

### Changed

- Restored stricter OACS repo development consumer-pack defaults so
  substantial, ambiguous, domain-heavy, release/CI/security/tooling work uses
  OACS context plus evidence, verification, leak/secret review, and checkpoint
  requirements.
- Added regression coverage so consumer surfaces keep the OACS context and
  proof loop for substantial repository work.

## 1.0.13 - 2026-05-19

### Changed

- Documented the current `v1.0.13` roadmap position and clarified that
  consumer-pack behavior remains outside the portable standard surface.
- Aligned root repository workflow and agent workflow docs around explicit
  context build before substantial repository work.

## 1.0.12 - 2026-05-19

### Added

- Added a reference consumer-pack context decision step before context build.

### Changed

- Updated the OACS repo development consumer pack to keep local workflow
  guidance outside the portable standard surface.

## 1.0.11 - 2026-05-19

### Changed

- Updated the OACS repo development consumer pack to document direct context
  use for repository work.
- Strengthened consumer-pack guidance around local OACS key material:
  `.agent/oacs/key.json`, `.agent/oacs/unlocked.key`, local databases, and
  passphrases must not be read, printed, or committed.
- Clarified that `local_unlocked` is the default local development path while
  passphrase-wrapped stores remain supported for repositories that already use
  `OACS_PASSPHRASE`.

## 1.0.10 - 2026-05-19

### Added

- Added `local_unlocked` local development key material so agents in one
  workspace can share an encrypted OACS store without rediscovering a
  passphrase between sessions.
- Added `acs key drop-passphrase` for converting a passphrase-wrapped local
  store to `local_unlocked` without rewriting encrypted memory rows.
- Added consumer-pack documentation, examples, and tests for portable OACS
  adoption outside the reference implementation.

### Changed

- `acs key init` now defaults to `local_unlocked`; passing `--passphrase`
  keeps the passphrase-wrapped local provider.
- CLI help for key management now explains optional passphrases,
  `local_unlocked`, and `drop-passphrase`.
- Local status output reports the active encryption mode.
- Documentation now distinguishes reference local key providers from the
  portable standard surface and keeps `.agent/oacs` / `.oacs` data out of
  consumer packs.

## 1.0.9 - 2026-05-08

### Added

- Added portable attribution semantics for memory content, embedded evidence,
  tool-call results, and tool-result `EvidenceRef` public payloads so consumers
  can distinguish user instructions, agent decisions, tool observations, project
  policies, human approvals, derived memory, and system policy.
- Added JSON Schema and conformance fixture coverage for attribution roles,
  including negative fixtures that reject unknown roles.

### Changed

- Updated the `codex_oacs_runtime` dogfood skill to preserve attribution when
  it distills repository episodes and structured evidence.

## 1.0.8 - 2026-05-04

### Fixed

- Aligned the removable `codex_oacs_runtime` dogfood skill with the current
  evidence capability name by replacing stale `tool.ingest_result` metadata
  with `evidence.ingest`.
- Clarified that dogfood checkpoints and audit events are reference workflow
  records in this implementation, not separate v1 portable capability
  operations.
- Added a docs publication regression test for the dogfood skill permission
  declaration.

## 1.0.7 - 2026-05-03

### Fixed

- Report an uninitialized local passphrase key provider as `run acs key init`
  during `acs context build` instead of misclassifying it as a locked key that
  only needs `acs key unlock`.
- Return structured JSON and exit code 2 for this key-provider setup failure
  before context service construction escapes CLI error handling.

## 1.0.6 - 2026-05-03

### Changed

- Split reference context capabilities so `context.read`, `context.explain`,
  `context.export`, `context.import`, `context.reduce`, `context.expand`,
  `context.lock`, `context.mount`, and `context.unmount` are checked separately
  instead of routing read/import/status operations through `context.export`.
- Added `OACS_POLICY_MODE=strict` so bootstrap actors (`None`, empty actor, and
  `system`) are denied unless they hold explicit grants; dev mode keeps the
  bootstrap path but records `policy.bootstrap_bypass` audit events.
- Allowed D3-D5 commits to use reviewed embedded structured evidence when
  `evidence_refs` are absent, with depth-specific confidence thresholds.
- Added `integrity.mac` to context capsule export envelopes while keeping
  `integrity.signature` as a deprecated compatibility alias.

### Added

- Added conformance coverage for low-confidence D4 embedded evidence rejection.

## 1.0.5 - 2026-05-03

### Fixed

- Removed the remaining terminal-rendering dependency from the
  `acs tool ingest-result` denial-message test by asserting the grant hint
  through a deterministic helper instead of Rich output.

## 1.0.4 - 2026-05-03

### Fixed

- Stabilized the `acs tool ingest-result` denial-message test across GitHub
  Actions terminal width and ANSI rendering differences.

## 1.0.3 - 2026-05-03

### Added

- Added `acs capability grant-evidence` for tool-scoped `evidence.ingest`
  grants used by `acs tool ingest-result`.

### Changed

- `acs tool ingest-result` now reports a clear capability error with the
  matching `grant-evidence` command instead of exposing a raw traceback.
- Documented that `grant-tool` authorizes `tool.call`, while ingesting results
  produced by another orchestrator requires tool-scoped `evidence.ingest`.

## 1.0.2 - 2026-05-03

### Changed

- Kept unreadable-memory context-build diagnostics outside the portable
  `ContextCapsule` standard schema; Python CLI/API now return those warnings as
  reference-side metadata beside the capsule.
- Removed defensive status fallback that could mask an unlocked-key memory
  decrypt health failure.

## 1.0.1 - 2026-05-03

### Added

- Added DB decrypt health diagnostics in `acs status`, `acs doctor`, and
  `acs memory doctor`.
- Added memory repair workflows: `acs memory quarantine`,
  `acs memory export-readable`, and `acs memory purge-unreadable`.

### Changed

- Made `acs memory query` and `acs context build` skip unreadable encrypted
  memory records by default, emit structured warnings, and support `--strict`
  fail-fast behavior.
- Replaced raw AES-GCM decrypt tracebacks with `MemoryDecryptError` domain
  errors that expose safe record metadata without encrypted content.
- Documented which commands require decrypting existing memories and which
  append-only commands can operate while memory health is degraded.
- Removed CI/release workflow dependency on `actions/upload-artifact` and
  `actions/download-artifact` while those actions still declare a deprecated
  Node.js runtime; trusted-publishing jobs now build and check distributions
  directly before publishing.
- Added GitHub Release creation to the stable tag publishing path.
- Updated roadmap and glossary language for the post-1.0 state while preserving
  Python as one reference implementation rather than the standard itself.

## 1.0.0 - 2026-05-03

### Added

- v1.0 stable standard release checklist in `docs/V1_RELEASE_CHECKLIST.md`.
- Freeze-prep manifest closure with no remaining open freeze-prep work.
- Semantic negative conformance fixtures for adapter-boundary checks that are
  not fully expressible as JSON Schema constraints.

### Changed

- Promoted the public package metadata to stable `1.0.0`.
- Froze the v1.0 stable-candidate schema surface with strict top-level shape,
  portable field descriptions, positive fixtures, and required negative
  coverage.
- Kept `actor` and `context_capsule_export` as draft support for v1.0: stable
  records reference actor IDs, raw `ContextCapsule` JSON remains the portable
  context record, and export envelopes remain reference packaging.

### Notes

- The Python package remains one reference implementation of the OACS standard,
  not the only conforming runtime or transport.
- SQLite, FastAPI, CLI UX, MCP stdio execution, hosted APIs, LM Studio,
  benchmarks, and repo dogfood remain reference or adapter behavior unless a
  stable schema or spec section explicitly requires them.

## 0.3.5a1 - 2026-05-03

### Added

- External vault boundary schema for `ProtectedRef`.
- Negative conformance fixtures that reject plaintext protected values in
  Context Capsules, ToolCallResult output, EvidenceRef public payloads, and
  AuditEvent metadata.
- Negative conformance fixtures that reject masked protected value fragments and
  suffix hints in context, tool, audit, and evidence surfaces.
- `docs/VAULT.md` for the external-vault pipeline.

### Changed

- Extended conformance validation to include protected value fixtures and
  plaintext and masked leak rejection examples.
- Tightened `ProtectedRef` so secret references require an external provider
  and URI, and portable projections persist only `ref_only` or `redacted`.
- Kept vault storage, rotation, revocation, and provider-specific secret
  handling outside the `acs` reference implementation.
- Kept `acs vault` outside the reference CLI surface; vault access belongs to
  external adapters.

### Notes

- This is still an alpha draft/reference-implementation release, not a v1.0
  schema freeze.
- OACS intentionally has no built-in vault. The standard records external
  `ProtectedRef` values; vault storage and plaintext release stay in external
  adapters.

## 0.3.4a1 - 2026-05-03

### Added

- Conformance fixtures for `RuleManifest`, `SkillManifest`, `ToolBinding`,
  `McpBinding`, and `AuditEvent`.
- Negative conformance fixtures for audit hash mismatch, capability depth
  overflow, implicit wildcard scope/namespace grants, and HTTP tool bindings
  without explicit network opt-in.

### Changed

- Tightened manifest, binding, and audit event schemas with explicit status/risk
  enums, additional-property rejection, and reference-runtime extension fields.
- Extended `acs conformance validate` to check audit hashes, explicit wildcard
  semantics, and HTTP adapter opt-in semantics.

## 0.3.3a1 - 2026-05-03

### Added

- Language-neutral conformance fixtures under `conformance/fixtures/`.
- Negative adapter-boundary fixtures under `conformance/negative/`.
- Retrieval and storage selector conformance schemas and fixtures.
- `acs conformance validate` reference checker for bundled conformance fixtures.
- Schema-only conformance tests that validate fixtures without importing OACS
  Python models.
- `docs/INTEROPERABILITY.md` checklist for non-Python runtimes and adapters.

### Changed

- Marked Python, SQLite, CLI/API, benchmark, LM Studio, and repo dogfood
  behavior as reference-only unless promoted by the spec or JSON schemas.
- Included conformance artifacts in wheel and sdist builds.

## 0.3.2a2 - 2026-05-03

### Added

- `acs --version` / `acs -V` for CLI and release smoke checks.

## 0.3.2a1 - 2026-05-03

### Added

- Agent Workflow UX commands: `acs status`, `acs resume`, `acs checkpoint`,
  and `acs run`.
- Project-local database discovery for `.agent/oacs/oacs.db` and
  `.oacs/oacs.db`.
- `acs init --project` for repo-local `.agent/oacs/oacs.db` setup.
- `acs policy add-deny-pattern` with blocking/warn-only checks for memory
  proposals, evidence ingest, governed command evidence, and checkpoints.
- `docs/AGENT_WORKFLOW.md` for long agent development sessions.

### Notes

- Workflow UX remains reference CLI/adapters and does not expand the OACS v0.1
  draft core conformance surface or make OACS an orchestrator.

## 0.3.1a2 - 2026-05-02

### Added

- `acs evidence list` and `acs evidence inspect` for proof-loop/debugging.
- Canonical retrieval pattern documentation for external retrieval tools:
  `tool ingest-result` -> `EvidenceRef` -> `memory sharpen` -> `context build`.

### Changed

- Clarified that standalone tool-result evidence is not projected into
  `ContextCapsule.evidence_refs` until attached to an included memory.
- Updated PyPI quickstart and roadmap references for `0.3.1a2`.

## 0.3.1a1 - 2026-05-02

### Added

- Generic `ToolRunner` execution boundary for `ToolBinding`.
- `ToolCallResult` envelope and schema.
- Tool result evidence capture through `tool_result` `EvidenceRef` records.
- JSON schema validation for declared tool inputs and outputs.
- External tool result ingest for already-executed tools, with governed
  `EvidenceRef` capture, audit, CLI/API entry points, and Context Capsule
  projection through linked memory.

## 0.3.0a1 - 2026-05-02

Initial public prerelease candidate for the OACS v0.1 draft reference
implementation.

### Added

- OACS v0.1 draft documentation and JSON schemas.
- Python reference implementation with `acs` CLI and FastAPI API.
- Encrypted SQLite memory storage with local passphrase key provider.
- Context Capsule build/export/import/validation.
- Capability-scoped memory, context, tool, skill, and MCP adapter operations.
- Deterministic `memory_calls` and memory-loop execution.
- Script-backed skill execution through `acs skill scan` / `acs skill run`.
- Benchmark validation adapters and LM Studio-compatible benchmark execution.
- CI build, package build, wheel smoke tests, and release workflow.

### Notes

- This is an alpha prerelease of a draft standard reference implementation.
- Public benchmark adapters are validation artifacts, not OACS conformance.
- Repo dogfood lives in `examples/skills/codex_oacs_runtime` and is not
  part of the installed core package surface.
