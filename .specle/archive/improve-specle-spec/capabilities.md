# Proposed capability changes

## Updated: inventory

### Requirement: Inspect spec context and artifacts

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

Source: Requirements 1–4; Design overview, architecture, and error handling.

## Updated: sidecars

### Requirement: Report locally active sidecars

The current-context CLI renderer SHALL preserve valid sidecar registry order and report invalid, duplicate, stale, terminal, non-sidecar, missing, or unreadable entries without changing the registry. Existing lifecycle registration and sorted-reader behaviour remain unchanged.

### Scenario

- **WHEN** a user runs `specle spec` and the local sidecar registry contains valid and invalid entries
  **THEN** it renders valid sidecars in recorded order and reports the registry diagnostics without repair.

Source: Requirement 1; Design architecture and error handling.

## Updated: workflow-help

### Requirement: Browse capability records

`specle capability` SHALL list capability records in deterministic order with no argument and display one validated named capability record when supplied.

### Scenarios

- **WHEN** a user runs `specle capability`
  **THEN** it lists all capability record names deterministically.
- **WHEN** a user runs `specle capability <name>`
  **THEN** it validates and displays that capability record, or reports an actionable read diagnostic.

### Requirement: Explain proposed capability deltas

Repository guidance SHALL distinguish a spec's proposed `capabilities.md` delta from the current `.specle/capability/` ledger, and SHALL explain that Complete applies the proposal after delivery.

### Scenario

- **WHEN** a pull request includes `.specle/specs/<name>/capabilities.md`
  **THEN** its review guidance identifies the file as a proposal and does not require a premature current-ledger edit.

### Requirement: Plan supported behaviour tests

The Design workflow SHALL direct test strategies to supported observable behaviour and specified error contracts, and SHALL prohibit tests whose purpose is to prove that a removed or renamed interface no longer exists or is rejected.

### Scenario

- **WHEN** a design changes, renames, or removes an interface
  **THEN** its test strategy covers the supported replacement behaviour without asserting the old interface's absence.

Source: Requirements 3, 5, and 6; Design API, output rendering, reviewer-guidance architecture, and test strategy.
