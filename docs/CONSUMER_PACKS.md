# Supported Agent Integrations / Поддерживаемые интеграции агентов

## EN

Client integrations are not part of the OACS v1.0 standard surface. The
portable records, lifecycle, capabilities, evidence, context capsules, and
conformance fixtures remain the standard. The packaged adapters teach clients
how to use those primitives consistently.

Install one or more integrations:

```bash
acs integrations codex install
acs integrations claude install
acs integrations cursor install
```

After upgrading the package, repeat the install command for each client.
Check `acs integrations codex status --json` for `installed: true` and
`mode: passive`. Start a new client session if configuration is cached.
Review changed hooks in the client. Upgrade removes only managed prompt
handlers. It leaves historical records intact.

### Passive recovery and chat binding

Use the current conversation first. The only automatic text is a short
notice when the latest checkpoint of this chat in this project is active.
No message capture, historical search or task details are sent by hooks.
Record a checkpoint with the latest objective and constraints at important
milestones. Set `--status completed` to stop notices. If continuity is unclear,
run `acs checkpoint latest --db @project --json` for the current chat.
`acs checkpoint list` shows project history across chats.

An unbound repository chat discovers storage as usual. From any directory,
choose an initialized project explicitly. Each bind replaces this chat's
route. Use `--session-id`, `OACS_SESSION_ID`, or `CODEX_THREAD_ID` in that
order. Use the same ID as the client hook. Give parallel chats separate IDs.

```bash
acs integrations bind --project /work/alpha --related /work/beta --json
acs integrations binding --json
acs integrations context --mode isolated --query "deployment checks" --json
acs integrations context --mode related --query "shared interface" --budget 600 --json
acs integrations unbind --json
```

Pass a short description of the actual task as `--query` without secrets.
Each selected source returns rendered model-facing content, its own capsule,
memory IDs and evidence references. `--intent` describes the task category.

| Mode | Sources and memory selection budget |
| --- | --- |
| `isolated` | Only the selected primary project. |
| `project` (default) | Primary project with about 75% and global store with the rest. |
| `related` | Primary and explicitly bound related projects only. Equal shares, remainder to primary. |

The budget covers estimated memory lines. It excludes headings, task state and
the model's other input. Related sources open in SQLite read-only mode. Their
capsules are transient, with no tool or Skill grants. Audit entries go to the
primary project. A locked or changed related source yields a warning. A stale
primary binding stops routing. Inspect and rebind after moving or replacing
a database. No project data is copied into the global store.

The local directory `<global database filename>.bindings` beside the global
database holds per-session paths and filesystem identifiers under hashed
filenames. Keep it private. `unbind` deletes only the selected route. Explicit
database paths, `OACS_DB` and `@global` remain independent selectors. Use
`--db @project` to target the bound primary. Routing confers no permissions.
Do not place a persistent binding in a shared client configuration.

All client doctors use the same context health contract. They fail when a
selected project or global store cannot be opened, contains unreadable selected
memory, or when `.agent/oacs/oacs.db` shadows an existing legacy
`.oacs/oacs.db`. A shadowed database is reported for explicit migration and is
never removed automatically.

All clients install the same source Skills from
`oacs/integrations/shared_assets`:

- `oacs` owns retrieval, evidence, checkpoint, and recovery guidance;
- `proof-loop` owns acceptance criteria, smallest-safe-change discipline,
  current evidence, fresh verification, and bounded correction.

Persistent databases never live inside a Skill directory. Project storage is
discovered at `.agent/oacs/oacs.db` or `.oacs/oacs.db`. Global storage follows
the operating system user-data convention and can be overridden with
`OACS_GLOBAL_DB`.

### Codex

Codex installs Skills in `$HOME/.agents/skills`, merges a small policy block
into `$HOME/.codex/AGENTS.md`, and merges OACS hooks into
`$HOME/.codex/hooks.json`. `SessionStart` can signal availability on startup, resume
and compact continuation.

### Claude Code

Claude Code installs Skills in `$HOME/.claude/skills`, merges the same minimal
policy into `$HOME/.claude/CLAUDE.md`, and merges hooks into
`$HOME/.claude/settings.json`. `SessionStart` and `PostCompact` can signal the
availability of an active checkpoint.

### Cursor

Cursor installs Skills in `$HOME/.cursor/skills` so they use Cursor's native
personal Skill location and can participate in Cursor Skill sync when the user
enables it. A user hook in `$HOME/.cursor/hooks.json` signals checkpoint availability
at local `sessionStart`.

Cursor's documented `beforeSubmitPrompt` output can allow or block submission
but cannot inject additional context. Its `preCompact` hook is observational
and cannot inject post-compaction context. Therefore task-specific retrieval
and post-compaction recovery remain Skill-driven in Cursor. User-level hooks
also do not run in Cursor Cloud Agents. The installer and doctor report these
limits rather than claiming parity that the client contract cannot provide.

Uninstall removes only managed Skills, policy blocks, and hook entries. It does
not remove project or global databases. Existing user instructions and hooks
are preserved. Repeated install is safe.

The old `examples/consumer_packs/oacs_repo_development` pack is deprecated. It
contains only repository-local opt-in shims for migrations. New repositories
should use the packaged global integration and keep only project-specific rules
in repository instruction files.

## RU

Клиентские интеграции не входят в переносимую поверхность стандарта OACS v1.0.
Стандартом остаются записи, жизненный цикл, полномочия, доказательства, context
capsules и conformance fixtures. Пакетные адаптеры учат клиентов единообразно
использовать эти примитивы.

Установка:

```bash
acs integrations codex install
acs integrations claude install
acs integrations cursor install
```

После обновления пакета повторите установку для каждого клиента. Проверьте
`acs integrations codex status --json`. Ожидаются `installed: true` и
`mode: passive`. Если клиент хранит старые настройки, начните новый сеанс.
Проверьте изменённые обработчики в клиенте. Обновление сохраняет прежние записи.

### Пассивное восстановление и привязка чата

Сначала используйте текущую переписку и файлы проекта. Когда последняя
контрольная точка чата активна, обработчик может сообщить о её наличии.
Он не сохраняет сообщения, не ищет записи и не передаёт содержание задачи.
На важных этапах фиксируйте актуальную цель и ограничения. По завершении
укажите `--status completed`. Если после сжатия не хватает данных, выполните
`acs checkpoint latest --db @project --json`. Команда `acs checkpoint list`
показывает историю всех чатов проекта.

Чат без привязки определяет проект по рабочей папке. Для работы из другой
папки выберите уже созданный проект. Каждая привязка заменяет предыдущий
выбор для этого чата. Идентификатор берётся из `--session-id`, затем
`OACS_SESSION_ID`, затем `CODEX_THREAD_ID`. Он должен совпадать с идентификатором
чата в клиенте. Для параллельных чатов нужны разные идентификаторы.

```bash
acs integrations bind --project /work/alpha --related /work/beta --json
acs integrations binding --json
acs integrations context --mode isolated --query "проверки выпуска" --json
acs integrations context --mode related --query "общий интерфейс" --budget 600 --json
acs integrations unbind --json
```

Передавайте в `--query` короткий вопрос без секретов. У каждого источника
свои капсула, идентификаторы записей и ссылки на подтверждения.

| Режим | Источники и распределение бюджета |
| --- | --- |
| `isolated` | Только основной проект. |
| `project` по умолчанию | Около 75% основному проекту, остальное глобальной памяти. |
| `related` | Основной и явно связанные проекты поровну, остаток основному проекту. |

Бюджет ограничивает оценочный объём строк памяти. Заголовки, состояние
задачи и остальной ввод модели учитываются отдельно. Связанные базы SQLite
открываются только для чтения. Их капсулы не сохраняются и не передают
права на инструменты или Skills. Аудит ведётся в основном проекте. Если
связанная база недоступна, появится предупреждение. При замене или переносе
основной базы работа с ней остановится до явного обновления привязки.

Локальный каталог `<имя файла глобальной базы>.bindings` рядом с глобальной
базой содержит пути и признаки файлов. Имена записей получены из хеша
идентификатора чата. Храните каталог приватно. Команда `unbind` удаляет
только привязку. Для доступа к основному проекту используйте `--db @project`.
Явные пути к файлам, `OACS_DB` и `@global` действуют самостоятельно. Привязка
не даёт прав и не копирует сведения о проекте в глобальную память.

### Клиенты

Codex использует `SessionStart` при запуске, возобновлении и после сжатия.
Claude Code использует `SessionStart` и `PostCompact`. У Cursor доступен
только локальный `sessionStart`. После сжатия запросите нужные сведения
вручную. В Cursor Cloud Agents пользовательские обработчики не запускаются.

Команда `doctor` явно проверяет доступность основной и глобальной памяти.
Она сообщит об ошибке, если чтение невозможно или `.agent/oacs/oacs.db`
скрывает прежнюю базу `.oacs/oacs.db`. Команда `uninstall` удаляет только
управляемые Skills, записи обработчиков и блоки политики. Данные и привязки
сохраняются.
