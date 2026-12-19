0# Specle CLI reference

The `specle` command installs and manages Specle guidance and inspects a project's work. Run `specle --help` or `specle <command> --help` for a concise synopsis. `-h` and `--help` display help without running a command; `-v` and `--version` report the installed version. Inspection commands use the current project; run them from its worktree.

## Inspect work

### `status`

Show the selected spec, its lifecycle and next action, active sidecars and a compact Git worktree summary. Context is optional; the command is read-only and does not list individual changed files.

```console
specle status
specle status --markdown
specle status --milestones --todos
specle status --all
specle status --todos --verbose
```

`--markdown` renders Markdown source instead of the default console presentation.

Select any top-level context section by its key, such as `--milestones`, `--todos`, `--ideas` or `--notes`. Keys are discovered from the local context; `--all` displays every section. Entries are concise by default; `--verbose` includes details and additional fields, including structured values. Built-in options are reserved.

### `specs`

List active specs and their recorded state, dependencies and next actions. Use `--archive` for archived records instead.

Unarchived completed and cancelled changes and sidecars remain in the list with `syncspecs` as their next action. Known concurrent sidecars appear as dependency context for their change; this does not change stored dependencies. A valid pause record takes precedence.

```console
specle specs
specle specs --archive --markdown
specle specs --json --pretty
specle specs --csv
```

`--json`, `--csv` and `--markdown` select mutually exclusive output formats. `--pretty` indents JSON and requires `--json`. Without a format option the command uses its normal console presentation.

### `spec`

Display an explicitly named or selected spec and registered local sidecars as a read-only tree. When no spec is selected, display `-`. Select at most one artifact option to display a spec artifact: `--spec`, `--requirements`, `--design`, `--capabilities` (the spec's capability proposal), `--tasks`, or `--status` (rendered as YAML). `--list` displays the readable standard artifacts available for a selected or explicitly named spec. With an artifact option or `--list`, omit the name to use the selected spec, or supply a name for an active or archived spec.

```console
specle spec --requirements
specle spec --tasks add-online-install
specle spec --status add-online-install
specle spec add-online-install --list
specle spec
```

The command reports missing or unreadable artifacts rather than changing them. `--list` reports only readable present standard artifacts in this order: `spec.md`, `requirements.md`, `estimate.md`, `design.md`, `capabilities.md`, `tasks.md`, and `status.json`. Use `specle capability` for capability records.

### `capability`

List current capability records, or display one validated record by name. The command is read-only.

```console
specle capability
specle capability workflow
```

## Coordinate spec updates

### `paths`

`specle paths` outputs the resolved control directory, shared record paths and worktree-local selector paths as JSON. A worktree can specify its control directory with an ignored `.specle/specle.dir` containing an absolute path or a path relative to that worktree. The main worktree defaults to its own `.specle` directory. A conventional linked worktree without a binding inherits the main worktree's binding or default. For a separate Git directory, configure the linked worktree's `.specle/specle.dir` manually.

### `lock` and `unlock`

```sh
specle lock my-change
specle lock --timeout 60s my-change my-bugfix
specle lock --specs --archive --capability
specle lock --context
specle unlock 12345
```

`lock` acquires requested collection and context locks in a fixed order, then named spec locks in lexical order, and prints the holder PID after acquisition. The `--specs`, `--archive`, and `--capability` options request exclusive collection locks; individual spec locks also hold the specs collection shared. `--context` locks the shared context document. The timeout bounds acquisition and, once acquired, the holder's lifetime; it defaults to 30 seconds. Choose a duration long enough for the operation and call `unlock` promptly when finished. Successful unlock means the holder was signalled; its process exit releases the locks.

Re-read the spec records after acquisition. If an operation needs an existing active spec that no longer exists or has been archived, release the locks and report the changed state. To include an additional spec, release all locks, acquire the expanded set, and re-read. Do not hold locks while awaiting a user decision. Locks coordinate participating operations and do not make multiple writes atomic.

## Troubleshooting and integrations

### `validate`

Check an installed Specle target for inventory, lifecycle and managed-resource problems, or validate the packaged blueprints before distribution. Validation is read-only.

Managed workflows are installed and updated alongside skills and policies. Validation checks workflow metadata and declared skill references against the workflows in the same guidance installation. The `workflows.md` policy explains how agents resolve and read those documents; workflows are not skill index entries. Project-owned workflow documents are preserved by the existing installation and update safeguards.

```console
specle validate /path/to/project
specle validate /path/to/project --verbose
specle validate --blueprint --verbose
```

Supply exactly one of `target_directory` or `--blueprint`. `--verbose` reports completed validation areas and counts; `--blueprint` checks the packaged inventory instead of an installed target.

### `index`

Regenerate the installed skill index when its inventory needs refreshing. The target must be an existing deployment directory.

```console
specle index /path/to/project
```

`--force` permits regeneration despite lifecycle diagnostics. Inspect those diagnostics before using it. The command writes the generated `skills/specle/index.json` under the target's `.agents` directory.

### `reconcile`

Discover and diagnose duplicate spec identities and invalid names as can happen during some git operations such as rebase, or branch merge. Start with the read-only list and diagnosis; they show the recommended action and unique files at risk.

```console
specle reconcile list
specle reconcile diagnose my-change
specle reconcile diagnose my-change --rename-active new-name
```

`diagnose` accepts an optional name only when exactly one issue exists. Its mutually exclusive action options make changes:

- `--keep-archive` keeps the archive and removes the active copy (most likely outcome).
- `--keep-active` keeps the active copy and removes the archive. Both keep actions report unique files removed and may repair the survivor's name should it contain invalid characters.
- `--rename-active NAME` renames the active spec and identifiable references.
- `--repair [NAME]` repairs applicable status or invalid-name problems; supply a replacement name when automatic lowercase repair is unsuitable.

These actions can remove records and unique files. Review the diagnosis and preserve anything needed before selecting one.

### `schemas export`

Export versioned JSON Schema contracts and their registry for external integrations or offline validation.

```console
specle schemas export /path/to/schemas
```

The destination is created and must not already exist unless `--force` is supplied. With `--force`, Specle stages the complete export before replacing the existing destination. See [JSON contracts](docs/LAYOUT.md#json-contracts) for the schema identifiers.

### `session`

Manage local session associations used by host integrations. For the higher-level workflow that creates or cleans up worktrees, use the `session` skill.

```console
specle session list
specle session register --spec my-change --branch feature/my-change --worktree /path/to/worktree --client codex --state ready
specle session remove --worktree /path/to/worktree --revision REVISION
```

`list` outputs recorded associations as JSON. `register` requires `--spec`, `--branch`, `--worktree`, `--client` and `--state` (`pending` or `ready`); optional `--session-id` and `--host-id` identify the associated session and host. `remove` requires the worktree and its current `--revision` from the registry, preventing removal of a changed association. It removes the association, not the worktree.

Associations are stored in ignored `sessions/<spec>.json` files under the control directory. Each spec and worktree can have one registered association.

Commands that traverse the registry hold its `sessions/.lock` for the duration of the traversal.

## Install and update guidance

### `init`

Initialise an existing target directory with managed skills and policies, a generated index, and shared instruction entrypoints. Existing instructions are preserved; a target indicating Claude use also receives the applicable Claude entrypoint and missing links.

```console
specle init /path/to/project
```

`--force` replaces distribution-managed destinations when they already exist. Without it, managed collisions stop initialization before changes are made.

### `update`

Update a deployment from the packaged blueprints. Managed documents with missing or older versions are updated, matching versions are retained, and retired managed entries are removed. Newer installed versions block the update unless forced; unmanaged collisions require confirmation.

```console
specle update /path/to/project --dry-run
specle update /path/to/project
```

`--dry-run` reports the plan without writing. `--yes` approves all confirmation-required actions in that plan. `--force` replaces managed content, including locally modified resources, and allows replacement of newer managed versions. Review the preview before using either option. Project-owned steering and guidance are not managed by this update.
