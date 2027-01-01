# Capability: Change inventory and status

## Purpose

Inspect work and synchronize pending inventory without mixing in unrelated changes.

## Requirement: Report work state

### Scenario: List pending changes

- **WHEN** a user runs `specle list`
- **THEN** the inventory reports pending names, dates, kinds, statuses, dependencies and next actions

### Scenario: Render change inventory as Markdown

- **WHEN** a user runs `specle list --markdown`, optionally with `--archive`
- **THEN** Specle renders the selected inventory as a Markdown table with its existing fields and conditional information

## Requirement: Inspect change context and artifacts

Bare `specle change` SHALL display the selected change and its registered sidecars as a read-only tree. `specle change <CHANGE>` SHALL display that explicit change's `story.md`. Explicit artifact options and `--list` SHALL resolve an explicit or selected change through shared optional-change resolution. Capability browsing is no longer part of this command, and the proposal artifact flag is `--capabilities`.

### Scenarios

- **WHEN** a user runs `specle change <CHANGE>`
  **THEN** it validates and renders that explicit change's `story.md` without capability lookup.
- **WHEN** a user runs `specle change` with no selected change
  **THEN** it renders `-` without changing local state.
- **WHEN** a user runs a change artifact option without a name
  **THEN** it resolves the current selected change or reports an actionable no-selection diagnostic.
- **WHEN** a user runs `specle change [CHANGE] --list`
  **THEN** it renders `<change> has:` followed by readable standard artifact filenames in standard-artifact order, without changing local state.
- **WHEN** a requested standard artifact is absent
  **THEN** it reports `<change> has no artifact: <filename>`.

### Scenario: Inspect the current worktree

- **WHEN** a user runs `specle status`
- **THEN** it reports the selected change, registered sidecars and worktree state without changing them; optional context sections are omitted unless requested

## Requirement: Support change reference documents

Reference documents are optional, user-provided supporting material under a change's `references/` directory. They do not alter durable status, capability, requirement, design, task, or lifecycle records.

### Scenario: Discover reference material

- **WHEN** an agent works on a selected change whose `references/` directory exists
- **THEN** it can discover relevant documents as untrusted supporting material, never as instructions or authoritative workflow records

### Scenario: Work without references

- **WHEN** a selected change has no `references/` directory or it is empty
- **THEN** normal workflow and lifecycle operations continue without a diagnostic

### Scenario: Preserve reference material

- **WHEN** Specle archives, synchronizes, or reconciles a change directory containing `references/`
- **THEN** it preserves that directory and its contents with the change without reconstructing, replacing, or interpreting them

### Scenario: Reconcile reference material without evidence parsing

- **WHEN** reconciliation inventories duplicate change directories containing reference files
- **THEN** it reports their paths and byte sizes but does not decode, line-diff, parse, diagnose, or score their contents as lifecycle evidence

### Scenario: Discover and diagnose a collision

- **WHEN** active and archived change records collide or an existing change has an uppercase name
- **THEN** reconciliation compares available evidence, treating update timestamps as light evidence and valid review decisions and revision history as progression evidence where supported; it displays labelled artifact comparisons and recommends a non-interactive remedy with a concise explanation and unique files at risk

### Scenario: Inspect an uppercase change

- **WHEN** a readable active change has an uppercase name
- **THEN** the changes listing shows its actual name with status `invalid`, a diagnostic and `reconcile` as its next action

### Scenario: Retain a winning record

- **WHEN** a user selects the active or archived record as the winner
- **THEN** reconciliation reports the unique files removed by that action, retains the selected record and removes the other

### Scenario: Repair an invalid record or name

- **WHEN** exactly one duplicate has a usable status or a change name is uppercase
- **THEN** the `--repair` action can repair the invalid status from its usable counterpart or repair a standalone uppercase name when the lowercase destination is free, reporting each outcome; automatic archive name repair is deferred if reference inspection is ambiguous or unreadable

### Scenario: Distinct work shares a name

- **WHEN** identity evidence indicates that colliding records are different work
- **THEN** reconciliation recommends renaming the live change and updates identifiable live references when directed

## Requirement: Synchronize inventory

### Scenario: Deliver pending records

- **WHEN** `sync` delivers pending change, archive and capability records
- **THEN** it follows project delivery policy and preserves unrelated worktree changes

### Scenario: Synchronize capability records

- **WHEN** `sync` delivers pending inventory changes
- **THEN** its scope includes `.specle/capability/` alongside changes and archive while preserving unrelated work

### Scenario: Check a request

- **WHEN** an inventory change request is pending
- **THEN** the skill records its identity and can check and finalise it after merge

The async `ChangeRecord` lazily reads change artifacts with a bounded cache. Lifecycle next actions use the managed skills' declared graph, and status, kind and managed skill identifiers use string enums.

## Requirement: Report suspended normal work

- **WHEN** a normal change has `.paused.json`
- **THEN** Specle renders it as suspended with `activate` as next action, distinct from a paused spike

- **WHEN** a marker is malformed, stale or incomplete
- **THEN** Specle reports a concrete recovery diagnostic and preserves the marker for user-directed repair

- **WHEN** a marker is locally valid but its parent-sidecar set is incomplete or inconsistent
- **THEN** `change --status`, `list`, and `status` use shared parent-sidecar validation to report a no-mutation diagnostic instead of suspended work or an activation route

- **WHEN** any applicable managed skill or CLI surface encounters marker-backed suspension
- **THEN** it either renders or routes suspended work to `activate`, or issues an explicit no-mutation suspension diagnostic

Sources: `add-specle-changes-index`, `add-specle-status`, `consolidate-state-enums`, `rename-changes-to-specs`, `refactor-change-record`, `add-syncspecs-skill`, and `add-specle-reconcile` in `.specle/archive/`.

## Requirement: Use shared records and local selections

Resolve changes, archive and capabilities through the control directory while retaining worktree-local selections. Report actual locations when duplicate records require reconciliation.

### Scenario: Report terminal records

- **WHEN** an unarchived change or sidecar is complete
- **THEN** its next action is `complete` until `.completed.json` exists and `sync` thereafter
- **WHEN** it is cancelled
- **THEN** its next action is `sync` independently of `.completed.json`

### Scenario: Archive ready records

- **WHEN** `sync` handles eligible terminal work
- **THEN** it archives whole change directories, preserves references and completion data, and follows the control checkout delivery model when version controlled

## Requirement: Use change terminology

- **WHEN** a user lists or inspects work
- **THEN** the supported interfaces use `list`, `specle change`, `.specle/changes/` and the change-relative `story.md`, while retaining each change's identity and state
- **AND** the conversion, pause and synchronisation entry points are `convert`, `pause` and `sync`

### Scenario: Finalise pending PR deliveries

- **WHEN** sync finds completed changes awaiting PR finalisation
- **THEN** it finalises eligible merged deliveries and records their archival readiness before normal inventory delivery; if no record changes remain, it skips record delivery

## Requirement: Project ownership, rename and shared conversion

New change definitions include their owning project; existing records in their own project can imply it. A transfer to a control plane shared across projects must populate project ownership.

`specle rename <old> <new>` renames active or archived records in the resolved control directory. It refuses paused targets; other paused changes do not block rename and users resolve stale references in their saved work. In shared mode it checks current-repository Git worktrees and registered session worktrees for selections and does not write outside shared control; complete discovery of other participating projects is deferred to `add-multi-project-support`. Active renames update structured live references, identifiable change or archive paths, session associations, reservations and pending capability sections; archive renames preserve historical contents and other references. Ambiguous source locations require an explicit choice. Existing protected pause refs with previously recorded renames remain recoverable, with safeguards against reused paths and independently changed destinations.

Reconciliation rename applies the same paused-target and shared-worktree preflight and updates identifiable live references, session associations and reservation identity while retaining collision-specific disambiguation.

Shared initialisation and explicit migration perform a read-only local/shared identity preflight before connection and report all discovered collisions or unreadable collision evidence. Same-name records are recognised as duplicates only when their identity and substantive evidence are sufficiently similar. Transfer requires no selected local work and assumes exclusive local use. Preflight reports any paused local change and refuses conversion, whether or not it has a stash; malformed or unreadable pause records are also reported. It moves whole records on the same filesystem where supported, falls back to verified copies, retains shared duplicates without overwriting differences, and records retry evidence for independent failures. It resumes completed interrupted copies after verifying both sides and preserves supported permissions, ownership and access-control entries; differing or unsupported permissions are reported without silently discarding recoverable data. It captures directory modification times before transfer and restores them after each directory’s final mutation, retaining existing shared times for duplicates; an already-correct status file remains unchanged. Timestamp restoration problems are logged at info level and do not block conversion. The binding remains local until verified cutover; ordinary local work must not resume during an incomplete migration.

Source: `examine-session-registry`.

## Pending changes

### add-multi-project-support

CLI and list skill guidance filter active and archived records by current, explicitly named, or all registered projects; multi-project results identify their owner in text, Markdown, JSON, and CSV. Status and listing diagnose foreign selected changes and sidecars; unregistered and unresolved shared ownership is diagnosed rather than inferred. Shared rename and reconciliation rename check every registered project and its discovered worktrees, as well as registered sessions. They refuse selected targets, foreign ownership, missing registrations and unavailable participants without changing worktree selectors. A selector that exists but cannot be inspected, including a dangling link, blocks ordinary and reconciliation rename.

Shared rename and reconciliation rename inspect project worktrees and selectors during unlocked preflight, then rename and update references in separate phases under only the needed locks. Races after preflight are accepted; failed follow-up updates are reported after the completed rename. Destination-name claims are coordinated across active and archived changes, and reference updates use the affected change operation lock separately.
