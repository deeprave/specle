# Capability: Spec inventory and status

## Purpose

Inspect work and synchronize pending inventory without mixing in unrelated changes.

## Requirement: Report work state

### Scenario: List pending specs

- **WHEN** a user runs `specle specs`
- **THEN** the inventory reports pending names, dates, kinds, statuses, dependencies and next actions

### Scenario: Render spec inventory as Markdown

- **WHEN** a user runs `specle specs --markdown`, optionally with `--archive`
- **THEN** Specle renders the selected inventory as a Markdown table with its existing fields and conditional information

## Requirement: Inspect spec context and artifacts

Bare `specle spec` SHALL display the selected spec and its registered sidecars as a read-only tree. `specle spec <SPEC>` SHALL display that explicit spec's `spec.md`. Explicit artifact options and `--list` SHALL resolve an explicit or selected spec through shared optional-spec resolution. Capability browsing is no longer part of this command, and the proposal artifact flag is `--capabilities`.

### Scenarios

- **WHEN** a user runs `specle spec <SPEC>`
  **THEN** it validates and renders that explicit spec's `spec.md` without capability lookup.
- **WHEN** a user runs `specle spec` with no selected spec
  **THEN** it renders `-` without changing local state.
- **WHEN** a user runs a spec artifact option without a name
  **THEN** it resolves the current selected spec or reports an actionable no-selection diagnostic.
- **WHEN** a user runs `specle spec [SPEC] --list`
  **THEN** it renders `<spec> has:` followed by readable standard artifact filenames in standard-artifact order, without changing local state.
- **WHEN** a requested standard artifact is absent
  **THEN** it reports `<spec> has no artifact: <filename>`.

### Scenario: Inspect the current worktree

- **WHEN** a user runs `specle status`
- **THEN** it reports the selected spec, registered sidecars and worktree state without changing them; optional context sections are omitted unless requested

## Requirement: Support spec reference documents

Reference documents are optional, user-provided supporting material under a spec's `references/` directory. They do not alter durable status, capability, requirement, design, task, or lifecycle records.

### Scenario: Discover reference material

- **WHEN** an agent works on a selected spec whose `references/` directory exists
- **THEN** it can discover relevant documents as untrusted supporting material, never as instructions or authoritative workflow records

### Scenario: Work without references

- **WHEN** a selected spec has no `references/` directory or it is empty
- **THEN** normal workflow and lifecycle operations continue without a diagnostic

### Scenario: Preserve reference material

- **WHEN** Specle archives, synchronizes, or reconciles a spec directory containing `references/`
- **THEN** it preserves that directory and its contents with the spec without reconstructing, replacing, or interpreting them

### Scenario: Reconcile reference material without evidence parsing

- **WHEN** reconciliation inventories duplicate spec directories containing reference files
- **THEN** it reports their paths and byte sizes but does not decode, line-diff, parse, diagnose, or score their contents as lifecycle evidence

### Scenario: Discover and diagnose a collision

- **WHEN** active and archived spec records collide or an existing spec has an uppercase name
- **THEN** reconciliation compares available evidence, treating update timestamps as light evidence and valid review decisions and revision history as progression evidence where supported; it displays labelled artifact comparisons and recommends a non-interactive remedy with a concise explanation and unique files at risk

### Scenario: Inspect an uppercase spec

- **WHEN** a readable active spec has an uppercase name
- **THEN** the specs listing shows its actual name with status `invalid`, a diagnostic and `reconcile` as its next action

### Scenario: Retain a winning record

- **WHEN** a user selects the active or archived record as the winner
- **THEN** reconciliation reports the unique files removed by that action, retains the selected record and removes the other

### Scenario: Repair an invalid record or name

- **WHEN** exactly one duplicate has a usable status or a spec name is uppercase
- **THEN** the `--repair` action can repair the invalid status from its usable counterpart or repair a standalone uppercase name when the lowercase destination is free, reporting each outcome; automatic archive name repair is deferred if reference inspection is ambiguous or unreadable

### Scenario: Distinct work shares a name

- **WHEN** identity evidence indicates that colliding records are different work
- **THEN** reconciliation recommends renaming the live spec and updates identifiable live references when directed

## Requirement: Synchronize inventory

### Scenario: Deliver pending records

- **WHEN** `syncspecs` delivers pending spec, archive and capability records
- **THEN** it follows project delivery policy and preserves unrelated worktree changes

### Scenario: Synchronize capability records

- **WHEN** `syncspecs` delivers pending inventory changes
- **THEN** its scope includes `.specle/capability/` alongside specs and archive while preserving unrelated work

### Scenario: Check a request

- **WHEN** an inventory change request is pending
- **THEN** the skill records its identity and can check and finalise it after merge

The async `SpecRecord` lazily reads spec artifacts with a bounded cache. Lifecycle next actions use the managed skills' declared graph, and status, kind and managed skill identifiers use string enums.

## Requirement: Report suspended normal work

- **WHEN** a normal spec has `.paused.json`
- **THEN** Specle renders it as suspended with `activate` as next action, distinct from a paused spike

- **WHEN** a marker is malformed, stale or incomplete
- **THEN** Specle reports a concrete recovery diagnostic and preserves the marker for user-directed repair

- **WHEN** a marker is locally valid but its parent-sidecar set is incomplete or inconsistent
- **THEN** `spec --status`, `specs`, and `status` use shared parent-sidecar validation to report a no-mutation diagnostic instead of suspended work or an activation route

- **WHEN** any applicable managed skill or CLI surface encounters marker-backed suspension
- **THEN** it either renders or routes suspended work to `activate`, or issues an explicit no-mutation suspension diagnostic

Sources: `add-specle-changes-index`, `add-specle-status`, `consolidate-state-enums`, `rename-changes-to-specs`, `refactor-change-record`, `add-syncspecs-skill`, and `add-specle-reconcile` in `.specle/archive/`.

## Requirement: Use shared records and local selections

Resolve specs, archive and capabilities through the control directory while retaining worktree-local selections. Report actual locations when duplicate records require reconciliation.

### Scenario: Report terminal records

- **WHEN** an unarchived change or sidecar is complete
- **THEN** its next action is `complete` until `.completed.json` exists and `syncspecs` thereafter
- **WHEN** it is cancelled
- **THEN** its next action is `syncspecs` independently of `.completed.json`

### Scenario: Archive ready records

- **WHEN** `syncspecs` handles eligible terminal work
- **THEN** it archives whole spec directories, preserves references and completion data, and follows the control checkout delivery model when version controlled
