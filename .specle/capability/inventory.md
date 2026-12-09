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

### Scenario: Display a spec artifact

- **WHEN** a user runs `specle spec` with a spec artifact option and an explicit or selected spec
- **THEN** Specle displays the requested artifact, rendering status as YAML, without modifying the record

### Scenario: Display a capability record

- **WHEN** a user runs `specle spec <name>` without an artifact option
- **THEN** Specle displays the named current capability document

### Scenario: Inspect the current worktree

- **WHEN** a user runs `specle status`
- **THEN** it reports the selected spec, registered sidecars and worktree state without changing them; optional context sections are omitted unless requested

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

Sources: `add-specle-changes-index`, `add-specle-status`, `consolidate-state-enums`, `rename-changes-to-specs`, `refactor-change-record`, `add-syncspecs-skill`, and `add-specle-reconcile` in `.specle/archive/`.
