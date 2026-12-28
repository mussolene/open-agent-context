# Agent Workflow UX / Агентский workflow UX

## EN

OACS remains a small memory/context contract. The commands below are reference
CLI conveniences for long agent development sessions; they do not make OACS an
orchestrator or scheduler.

Project-local setup:

```bash
acs init --project --json
acs status --json
```

`acs status` reports the discovered database, key state, and high-level record
counts. Use `--db @project` for the project bound to this chat. Without a
binding it discovers storage inside the current repository. Explicit paths
and `OACS_DB` can select other databases. Outside Codex, set a distinct
`OACS_SESSION_ID` for each chat before using checkpoint commands.

Checkpoint temporary task state:

```bash
acs checkpoint add --task "release 0.3.2a1" \
  --summary "CLI UX implemented" \
  --next "run verification" \
  --evidence ev_... \
  --json

acs checkpoint latest --task "release 0.3.2a1" --json
```

Checkpoints are task traces, not reusable verified memory. Use memory only for
durable facts, procedures, rules, and reusable patterns.

After compaction, use the conversation first. A passive notice only indicates
that an active checkpoint exists. For missing details, use
`acs checkpoint latest --db @project --json`. To inspect wider project history,
run the following command.

```bash
acs resume --scope project --json
```

`acs resume` aggregates the latest checkpoint, recent tool-result evidence,
recent memory metadata, recent Context Capsules, and recent audit events.

Context build:

```bash
acs context build --intent repo_development \
  --query "<actual task>" \
  --scope project \
  --render-prompt \
  --json
```

`acs context build` is the direct context entry point for substantial repository
work. Intent classifies the task; retrieval uses the actual task query. The
rendered prompt, rather than capsule identifiers alone, is the model-facing
result.

Codex users can install the user-scoped adapter:

```bash
acs integrations codex install
acs integrations codex doctor
acs integrations codex context --query "<actual task>" --json
```

The adapter retrieves history only on request. For explicit per-chat routing
and read-only related projects see [agent integrations](CONSUMER_PACKS.md).

Governed command evidence:

```bash
acs run --label "pytest" -- pytest -q
```

`acs run` executes only the command supplied by the caller and records stdout,
stderr, exit code, and provenance as a `tool_result` `EvidenceRef`. It does not
choose, schedule, or plan commands.

Project-local deny patterns:

```bash
acs policy add-deny-pattern "passphrase|license|/Users/" --json
```

Deny-pattern rules are checked by `memory propose`, `tool ingest-result`,
`acs run`, and checkpoint capture. Use them to block or warn on project-specific
leak risks.

Per-iteration closeout:

```bash
acs run --label "verification" -- pytest -q
acs run --label "secret scan" -- <project-secret-scanner-command>

acs checkpoint add --task "next OACS slice" \
  --summary "Verified current iteration and secret scan passed" \
  --next "Continue with the next roadmap slice" \
  --evidence ev_... \
  --json
```

Each development iteration should leave OACS evidence for verification,
leak/secret review, and the checkpoint/commit state. This is repository
workflow policy for developing the reference implementation; it is not a core
runtime requirement of the OACS standard.

## RU

OACS остаётся небольшим memory/context contract. Команды ниже являются
reference CLI conveniences для длинных agent development sessions; они не
делают OACS orchestrator или scheduler.

Project-local setup:

```bash
acs init --project --json
acs status --json
```

`acs status` показывает выбранную базу, состояние ключа и число записей.
Укажите `--db @project`, чтобы выбрать привязанный проект. Без привязки
поиск идёт внутри репозитория. Явный путь и `OACS_DB` могут выбрать другую
базу. Вне Codex задайте отдельный `OACS_SESSION_ID` для каждого чата.

Временное состояние задачи:

```bash
acs checkpoint add --task "release 0.3.2a1" \
  --summary "CLI UX implemented" \
  --next "run verification" \
  --evidence ev_... \
  --json

acs checkpoint latest --task "release 0.3.2a1" --json
```

Checkpoint - это task trace, а не reusable verified memory. Memory используйте
только для durable facts, procedures, rules и reusable patterns.

После сжатия сначала проверьте переписку. Уведомление говорит только о
наличии активной точки. Если не хватает деталей, используйте
`acs checkpoint latest --db @project --json`. Для просмотра истории проекта
выполните следующую команду.

```bash
acs resume --scope project --json
```

`acs resume` собирает latest checkpoint, recent tool-result evidence, metadata
последних memories, Context Capsules и audit events.

Построение context:

```bash
acs context build --intent repo_development \
  --query "<текущая задача>" \
  --scope project \
  --render-prompt \
  --json
```

`acs context build` является прямой точкой входа для substantial repository
work. Intent классифицирует задачу, а retrieval использует предметный запрос.
Модель должна получать rendered prompt, а не только identifiers capsule.

Пользователям Codex доступен пользовательский адаптер:

```bash
acs integrations codex install
acs integrations codex doctor
acs integrations codex context --query "<текущая задача>" --json
```

Адаптер читает историю по запросу. Выбор проекта для чата и чтение из
связанных проектов описаны в [руководстве по интеграциям](CONSUMER_PACKS.md).

Governed command evidence:

```bash
acs run --label "pytest" -- pytest -q
```

`acs run` выполняет только команду, которую передал caller, и записывает stdout,
stderr, exit code и provenance как `tool_result` `EvidenceRef`. Он не выбирает,
не планирует и не schedules команды.

Project-local deny patterns:

```bash
acs policy add-deny-pattern "passphrase|license|/Users/" --json
```

Deny-pattern rules проверяются в `memory propose`, `tool ingest-result`,
`acs run` и checkpoint capture. Используйте их для блокировки или предупреждений
по project-specific leak risks.

Per-iteration closeout:

```bash
acs run --label "verification" -- pytest -q
acs run --label "secret scan" -- <project-secret-scanner-command>

acs checkpoint add --task "next OACS slice" \
  --summary "Verified current iteration and secret scan passed" \
  --next "Continue with the next roadmap slice" \
  --evidence ev_... \
  --json
```

Каждая development iteration должна оставлять в OACS evidence для verification,
leak/secret review и checkpoint/commit state. Это workflow policy репозитория
для разработки reference implementation, а не core runtime requirement стандарта
OACS.
