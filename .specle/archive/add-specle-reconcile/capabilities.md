# Proposed capability changes

## Updated: inventory

Add these scenarios to the existing inventory capability, preserving its other requirements and scenarios.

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

Source: this spec’s requirements and design.
