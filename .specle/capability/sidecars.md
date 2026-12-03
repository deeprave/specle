# Capability: Sidecar work

## Purpose

Allow a bounded bugfix or refactor to proceed alongside a normal change without replacing its selection.

## Requirement: Coordinate active sidecars

### Scenario: Activate a sidecar

- **WHEN** a named bugfix or refactor is activated
- **THEN** it is prepared and registered locally without replacing the selected normal spec

### Scenario: Work concurrently

- **WHEN** a sidecar and normal change are active together
- **THEN** reciprocal relationship records link them for concurrent delivery

## Requirement: Complete only delivered work

### Scenario: Complete together

- **WHEN** a parent and linked sidecar are committed on the same delivery
- **THEN** completion includes the sidecar and retains their relationship history

### Scenario: Complete separately

- **WHEN** only one linked item completes
- **THEN** it is unlinked from surviving active siblings and only completed sidecars are removed from the local registry

Sources: `link-sidecar-completion` and `allow-sidecar-activation` in `.specle/archive/`.
