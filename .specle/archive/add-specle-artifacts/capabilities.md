# Proposed capability changes

## Updated: inventory

### Scenario: Display a spec artifact

- **WHEN** a user runs `specle spec` with a spec artifact option and an explicit or selected spec
- **THEN** Specle displays the requested artifact, rendering status as YAML, without modifying the record

### Scenario: Display a capability record

- **WHEN** a user runs `specle spec <name>` without an artifact option
- **THEN** Specle displays the named current capability document

Preserve the existing inventory capability requirements and scenarios.

Source: this spec's `requirements.md` and `design.md`.
