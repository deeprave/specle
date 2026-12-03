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
- **THEN** it reports the selected spec, registered sidecars, worktree state and available context without changing them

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

Sources: `add-specle-changes-index`, `add-specle-status`, `consolidate-state-enums`, `rename-changes-to-specs`, `refactor-change-record`, and `add-syncspecs-skill` in `.specle/archive/`.
