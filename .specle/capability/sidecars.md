# Capability: Sidecar work

## Purpose

Allow a bounded bugfix or refactor to proceed alongside a normal change without replacing its selection.

## Requirement: Coordinate active sidecars

### Scenario: Activate a sidecar

- **WHEN** a named bugfix or refactor is activated
- **THEN** it is prepared and registered locally without replacing the selected normal spec

### Scenario: Work concurrently

- **WHEN** an active sidecar first enters Build while a normal change is active
- **THEN** reciprocal relationship records link them as historical concurrent-delivery metadata; the local registry remains authoritative for activity

## Requirement: Report locally active sidecars

The current-context CLI renderer SHALL preserve valid sidecar registry order and report invalid, duplicate, stale, terminal, non-sidecar, missing, or unreadable entries without changing the registry. Existing lifecycle registration and sorted-reader behaviour remain unchanged.

### Scenario: Display registered sidecars

- **WHEN** a user runs `specle spec` and the local sidecar registry contains valid and invalid entries
- **THEN** it renders valid sidecars in recorded order and reports the registry diagnostics without repair.

## Requirement: Complete only delivered work

### Scenario: Complete together

- **WHEN** a parent and linked sidecar are committed on the same delivery
- **THEN** completion includes the sidecar and retains their relationship history

### Scenario: Complete separately

- **WHEN** only one linked item completes
- **THEN** it is unlinked from surviving active siblings and only completed sidecars are removed from the local registry

## Requirement: Suspend materially started sidecars together

Change markers list `sidecars`; associated sidecar markers name their singular `change` and contain their own saved status and starting spec. Without an active change, at most one sidecar may be registered. Activating a change remains possible without establishing an association by activation alone.

- **WHEN** a sidecar registered in `current-sidecars` has `first_build_at` when its parent pauses
- **THEN** the parent records it in its sidecar list and it resumes with the parent; the registry is the sole local activity and membership authority

- **WHEN** a registered sidecar lacks its own `first_build_at`
- **THEN** pause removes it from local activity, leaving it outside the paused parent-and-sidecar set for later explicit activation

- **WHEN** a sidecar enters Build for the first time
- **THEN** Specle records `first_build_at` and creates any applicable change-sidecar relationship as historical delivery-linking metadata, which does not control activity or pause/resume membership

Sources: `link-sidecar-completion` and `allow-sidecar-activation` in `.specle/archive/`.
