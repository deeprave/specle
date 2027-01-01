# Specle CLI reference

The `specle` command installs and manages Specle guidance and inspects a project's work. Run `specle --help` or `specle <command> --help` for a concise synopsis. `-h` and `--help` display help without running a command; `-v` and `--version` report the installed version. Inspection commands use the current project; run them from its worktree.

## Inspect work

### `status`

Show the selected change, its lifecycle and next action, active sidecars and a compact Git worktree summary. Context is optional; the command is read-only and does not list individual changed files.

```console
specle status
specle status --markdown
specle status --milestones --todos
specle status --all
specle status --todos --verbose
```

`--markdown` renders Markdown source instead of the default console presentation.

Select any top-level context section by its key, such as `--milestones`, `--todos`, `--ideas` or `--notes`. Keys are discovered from the local context; `--all` displays every section. Entries are concise by default; `--verbose` includes details and additional fields, including structured values. Built-in options are reserved.

### `list`

List active changes and their recorded state, dependencies and next actions. Use `--archive` for archived records instead.

Unarchived completed and cancelled changes and sidecars remain in the list with `sync` as their next action. Known concurrent sidecars appear as dependency context for their change; this does not change stored dependencies. A valid pause record takes precedence.

```console
specle list
specle list --archive --markdown
specle list --json --pretty
specle list --csv
specle list project-a project-b --json
specle list --all --markdown
```

`--json`, `--csv` and `--markdown` select mutually exclusive output formats. `--pretty` indents JSON and requires `--json`. Without a format option the command uses its normal console presentation.

Listings default to the current project. Name one or more registered projects or use `--all` to list every registered project. The latter cannot be combined with named projects. Multi-project results identify each change's owner. The same filters apply with `--archive`.

### `change`

Display an explicitly named or selected change and registered local sidecars as a read-only tree. When no change is selected, display `-`. Select at most one artifact option: `--story`, `--requirements`, `--acceptance`, `--design`, `--capabilities` (the change's capability proposal), `--tasks`, or `--status` (rendered as YAML). `--list` displays the readable standard artifacts available for a selected or explicitly named change. With an artifact option or `--list`, omit the name to use the selected change, or supply a name for an active or archived change.

```console
specle change --requirements
specle change --tasks add-online-install
specle change --status add-online-install
specle change add-online-install --list
specle change
```

The command reports missing or unreadable artifacts rather than changing them. `--list` reports only readable present standard artifacts in this order: `story.md`, `requirements.md`, `acceptance.md`, `estimate.md`, `design.md`, `capabilities.md`, `tasks.md`, and `status.json`. Use `specle capability` for capability records.

### `capability`

List current capability records, or display one validated record by name. The command is read-only.

```console
specle capability
specle capability workflow
```

## Coordinate change updates

### `paths`

`specle paths` outputs the resolved control directory, shared record paths and worktree-local selector paths as JSON. A worktree can specify its control directory with an ignored `.specle/specle.dir` containing an absolute path or a path relative to that worktree. The main worktree defaults to its own `.specle` directory. A conventional linked worktree without a binding inherits the main worktree's binding or default. For a separate Git directory, configure the linked worktree's `.specle/specle.dir` manually.

### `lock` and `unlock`

```sh
specle lock my-change
specle lock --timeout 60s my-change my-bugfix
specle lock --changes --archive --capability
specle lock --context
specle unlock 12345
```

`lock` acquires requested collection and context locks in a fixed order, then named change locks in lexical order, and prints the holder PID after acquisition. The `--changes`, `--archive`, and `--capability` options request exclusive collection locks; individual change locks also hold the changes collection shared. `--context` locks the shared context document. The timeout bounds acquisition and, once acquired, the holder's lifetime; it defaults to 30 seconds. Choose a duration long enough for the operation and call `unlock` promptly when finished. Unlock waits for the holder to exit even when signalling fails, and reports an error if exit cannot be confirmed by the holder's expiry plus a 10-second grace period. If the holder record is unavailable, the wait is bounded at 40 seconds. A holder's expiry does not stop or roll back work that outlasts its lock.

The global `--log-level trace` option includes lock acquisition and hold timing in normal logging output. Use `--log-file <file>` with it to keep logging output in a file; the detached holder can then record natural expiry after the command returns. These options precede the command, for example `specle --log-level trace --log-file specle.log lock my-change`. Without a log file, trace output goes to standard error, and detached-holder events are available only when a later command observes them. Normal lock output remains the holder PID on standard output.

Re-read the change records after acquisition. If an operation needs an existing active change that no longer exists or has been archived, release the locks and report the changed state. To include an additional change, release all locks, acquire the expanded set, and re-read. Do not hold locks while awaiting a user decision. Locks coordinate participating operations and do not make multiple writes atomic.

## Troubleshooting and integrations

### `validate`

Check an installed Specle target for inventory, lifecycle and managed-resource problems, or validate the packaged blueprints before distribution. After successful version 1 migration, validation also retires the temporary migration guidance.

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

`--force` permits regeneration despite lifecycle diagnostics. Inspect those diagnostics before using it. The command writes the generated `skills/specle/index.json` under the resolved managed `.agents` directory, either in the project or in its shared control directory.

### `reconcile`

Discover and diagnose duplicate change identities and invalid names as can happen during some git operations such as rebase, or branch merge. Start with the read-only list and diagnosis; they show the recommended action and unique files at risk.

```console
specle reconcile list
specle reconcile diagnose my-change
specle reconcile diagnose my-change --rename-active new-name
```

`diagnose` accepts an optional name only when exactly one issue exists. Its mutually exclusive action options make changes:

- `--keep-archive` keeps the archive and removes the active copy (most likely outcome).
- `--keep-active` keeps the active copy and removes the archive. Both keep actions report unique files removed and may repair the survivor's name should it contain invalid characters.
- `--rename-active NAME` renames the active change and identifiable references.
- `--repair [NAME]` repairs applicable status or invalid-name problems; supply a replacement name when automatic lowercase repair is unsuitable.

These actions can remove records and unique files. Review the diagnosis and preserve anything needed before selecting one.

### `rename`

Rename an active or archived change in the current control directory.

```console
specle rename old-name new-name
specle rename --active old-name new-name
specle rename --archive old-name new-name
```

When the name identifies both an active and an archived record, select one with `--active` or `--archive`. Rename refuses a paused target. In shared control it checks the Git worktrees of registered participating projects and refuses a target selected as a current change or sidecar. If a participating project or worktree is unavailable, it reports that safety cannot be established. Rename does not modify files outside the shared control directory. Other paused changes do not block rename; resolve any stale references in their saved work when resuming them. Active renames update identifiable live references and session associations; archive renames preserve historical contents and leave other references unchanged.

## Project registrations

```console
specle project list
specle project current
specle project relocate project-name /old/path /new/path
specle project check change-name
```

Projects are registered independently of sessions when they connect to shared control. A project name is its durable key; checkout locations are separate discovery information. Use `relocate` to update a known checkout location. `check` reports whether a change belongs to the current project.

For existing pause records created by earlier versions with pending renames, resumption uses `specle recover-renames --apply <change-name>` to check old names and apply the protected ref under coordination. If application is interrupted or fails, inspect and resolve the worktree and any Git conflict before confirming it was applied with `specle recover-renames --applied <change-name>`. If old paths or saved deletions are ambiguous, inspect them and add `--confirm-path-ownership` only when each belongs to the same change as its rename destination, with existing paths containing solely work restored by that ref. If rename recovery reports a later conflict, resolve it and retry with `--applied`; do not apply the ref a second time.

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
specle session register --change my-change --branch feature/my-change --worktree /path/to/worktree
specle session remove --worktree /path/to/worktree --revision REVISION
specle session remove --worktree /path/to/worktree --revision REVISION --close-worktree
```

`list` outputs recorded associations as JSON. `register` requires `--change`, `--branch` and `--worktree`; optional `--project`, `--session-id` and `--host-id` identify the project, Specle session and host. An omitted session ID preserves an existing ID, while a conflicting supplied ID is rejected. `remove` requires a worktree in the current Git repository and its current `--revision` from the registry, preventing removal of a changed association. By default it removes only the association. With `--close-worktree`, it first removes the worktree using Git without force, then removes the association only if that succeeds.

Shared session registration requires existing project membership and checks the associated change's project under the relevant shared locks. Release any change operation locks before invoking it. A failed registration is reported for retry.

Associations are stored in ignored `sessions/<change>.json` files under the control directory. Each change and worktree can have one registered association.

Commands that traverse the registry hold its `sessions/.lock` for the duration of the traversal.

## Install and update guidance

### `init`

Initialise an existing target directory with managed skills and policies, a generated index, and shared instruction entrypoints. Existing instructions are preserved; a target indicating Claude use also receives the applicable Claude entrypoint and missing links.

```console
specle init /path/to/project
specle init --shared /path/to/shared-control
specle init --shared /path/to/shared-control --links
```

`--force` replaces distribution-managed destinations when they already exist. Without it, managed collisions stop initialization before changes are made.

`--shared` connects the current project to one shared control directory and one managed guidance installation. Before migration, clear any current change and registered sidecars, and resume or otherwise resolve all paused changes. Preflight reports paused changes and detectable conflicts in records, context, capabilities, sessions and requested links before moving records. No other task may use the local Specle directory until migration is complete; Specle does not lock the local directory or lock shared change collections for the transfer. Shared records may be visible before migration finishes. Local active and archived changes move directly when the filesystem supports it; otherwise they are copied and verified. Each receives its project ownership, and interrupted moves can be resumed. Preflight reports all unresolved name collisions and stops; use `specle rename` locally and rerun the command. A clearly identified duplicate keeps the shared record, with verified missing content copied from the local record; differing content is reported for resolution. Independent records are attempted after an unexpected error, and incomplete migration must be resolved before local work resumes. Specle connects the project only after the required records are verified. A failed connection or cleanup reports its recovery state and can be retried.

Migration preserves permissions and access-control entries where the operating system and destination support them. If permissions cannot be preserved or differ between duplicate records, it reports the issue and retains recoverable data. For example, copied Windows records can inherit different access rules at the destination, and macOS cannot necessarily copy access-control entries attached to a symbolic link. Minimal Linux installations may need `getfacl` to inspect access-control entries safely.

After all record changes, migration restores the original directory modification times where supported. For duplicates, it retains the existing shared directory times. It leaves an already-correct `status.json` unchanged and preserves its modification time where possible. An unavailable or unrestorable modification time is logged at info level and does not prevent migration.

### `migrate`

Explicitly convert an existing project to shared control using the same preflight, migration and recovery as `init --shared`. Either command can resume an interrupted conversion started by the other.

```console
specle migrate --shared /path/to/shared-control
specle migrate --shared /path/to/shared-control --links
```

With `--links`, Specle creates individual managed skill links for native discovery while preserving project-owned paths. On Windows, ordinary `--links` tries symbolic links; `--links --admin` requests UAC for symbolic links and `--links --user` creates junctions without elevation. The two Windows modes are mutually exclusive. Existing junctions remain junctions during refresh. If unprivileged symbolic links are unavailable, Specle reports both retry options and leaves shared guidance accessible.

### `update`

Update a deployment from the packaged blueprints. Managed documents with missing or older versions are updated, matching versions are retained, and retired managed entries are removed. Newer installed versions block the update unless forced; unmanaged collisions require confirmation.

```console
specle update /path/to/project --dry-run
specle update /path/to/project
specle update /path/to/project --links
```

`--dry-run` reports the plan without writing. `--yes` approves all confirmation-required actions in that plan. `--force` replaces managed content, including locally modified resources, and allows replacement of newer managed versions. Files added by a project alongside managed skill resources are preserved. Review the preview before using either option. Project-owned steering and guidance are not managed by this update.

For a project connected to shared guidance, `--links` enables or explicitly refreshes that project's managed skill links without removing shared targets or replacing project-owned paths. Once links are enabled, later updates refresh them using the recorded mode. The Windows `--admin` and `--user` modes are also available with `--links`.

Every update refuses to proceed while the target worktree has a selected change or registered sidecar. When version 1 change records need conversion, update installs temporary migration guidance. Run the `migrate-from-v1` skill and validate the result; successful validation retires that guidance.
