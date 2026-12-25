# Capability: Capability records

## Purpose

Maintain a current account of implemented capabilities.

## Requirement: Maintain current capability records

The project maintains one Markdown document per capability under `.specle/capability/`, containing requirements and observable scenarios.

### Scenario: Derive a proposal

- **WHEN** an active change reaches planned after its applicable planning stages
- **THEN** `distil` derives a per-change `capabilities.md` proposal before build, omits it when there is no capability impact, and records the distilled lifecycle status

### Scenario: Refresh a proposal

- **WHEN** a change's source planning documents are revised
- **THEN** `distil` refreshes its capability proposal before implementation continues

### Scenario: Complete a change

- **WHEN** a change with a capability proposal is completed
- **THEN** completion compares the proposal with current capability records and applies agreed changes before archival

### Scenario: Cancel a change

- **WHEN** a change with a capability proposal is cancelled
- **THEN** its proposal is archived without applying it to the current capability records

Source: `add-capabilities-record` in `.specle/archive/`.

### Scenario: Apply shared capability records

- **WHEN** completion applies a proposal in a shared control directory
- **THEN** it uses the shared capability lock and preserves unrelated capability content

## Pending changes

### add-completeless-support

Implemented workflow guidance stages each change’s additions, updates, removals and conflicts under a pending addendum, leaving confirmed capability text intact. Existing documents without an addendum remain confirmed. The workflow reconciles delivered effects with confirmed and other pending content, retains effects not yet delivered, and preserves unrelated sections.
