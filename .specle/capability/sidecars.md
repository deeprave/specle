# Capability: Sidecar work

## Purpose

Allow a bounded bugfix, refactor or documentation sidecar to proceed alongside selected primary work without replacing its selection.

## Requirement: Coordinate active sidecars

### Scenario: Activate a sidecar

- **WHEN** a named bugfix, refactor or docs sidecar is activated
- **THEN** it is prepared and registered locally without replacing the selected normal change

### Scenario: Work concurrently

- **WHEN** an active sidecar first enters Build while a primary change or release is active
- **THEN** reciprocal relationship records link them as historical concurrent-delivery metadata; the local registry remains authoritative for activity

## Requirement: Report locally active sidecars

The current-context CLI renderer SHALL preserve valid sidecar registry order and report invalid, duplicate, stale, terminal, non-sidecar, missing, or unreadable entries without changing the registry. Existing lifecycle registration and sorted-reader behaviour remain unchanged.

### Scenario: Display registered sidecars

- **WHEN** a user runs `specle change` and the local sidecar registry contains valid and invalid entries
- **THEN** it renders valid sidecars in recorded order and reports the registry diagnostics without repair.

## Requirement: Complete only delivered work

### Scenario: Complete together

- **WHEN** a parent and linked sidecar are committed on the same delivery
- **THEN** completion includes the sidecar and retains their relationship history

### Scenario: Complete separately

- **WHEN** only one linked item completes
- **THEN** it is unlinked from surviving active siblings and only completed sidecars are removed from the local registry

## Requirement: Suspend materially started sidecars together

Change markers list `sidecars`; associated sidecar markers name their singular `change` and contain their own saved status and starting story. Without an active change, at most one sidecar may be registered. Activating a change remains possible without establishing an association by activation alone.

- **WHEN** a sidecar registered in `current-sidecars` has `first_build_at` when its parent pauses
- **THEN** the parent records it in its sidecar list and it resumes with the parent; the registry is the sole local activity and membership authority

- **WHEN** a registered sidecar lacks its own `first_build_at`
- **THEN** pause removes it from local activity, leaving it outside the paused parent-and-sidecar set for later explicit activation

- **WHEN** a sidecar enters Build for the first time
- **THEN** Specle records `first_build_at` and creates any applicable change-sidecar relationship as historical delivery-linking metadata, which does not control activity or pause/resume membership

Sources: `link-sidecar-completion` and `allow-sidecar-activation` in `.specle/archive/`.

## Requirement: Define sidecar work

- **WHEN** a bugfix or refactor is defined using `define <type> <slug>`
- **THEN** Specle records the kind-specific definition and initial task plan without selecting, activating, registering or linking it.

- **WHEN** a named sidecar is activated
- **THEN** shared preparation preserves the kind-specific safeguards and normal selection before the named lifecycle continues.

## Requirement: Support documentation sidecars

- **WHEN** a docs sidecar is defined and activated
- **THEN** its requirements guide documentation work without requiring a detailed task plan; the local sidecar registry and first-Build relationship rules apply

- **WHEN** docs Build finishes
- **THEN** its completion evidence supports a resumable hand-off to verification; renewed work or failed verification returns it to Build

- **WHEN** a spike is selected in a worktree
- **THEN** sidecars cannot be activated or built there, and a spike cannot be activated while an active sidecar is registered

### Scenario: Preserve documentation scope on restart

- **WHEN** an associated docs sidecar is restarted from a paused change
- **THEN** its requirements and any acceptance scenarios are preserved for its fresh restart
