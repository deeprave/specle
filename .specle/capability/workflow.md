# Capability: Spec lifecycle and planning

## Purpose

Manage focused work through durable spec records and an explicit lifecycle.

## Requirement: Prepare a normal change

A normal change follows the defined planning and implementation workflow.

### Scenario: Start work

- **WHEN** a normal change is activated
- **THEN** Specle selects it and prepares its estimate, design when required, and tasks before build

### Scenario: Confirm implementation

- **WHEN** a planned normal change enters build
- **THEN** the agent presents the implementation plan and obtains confirmation before implementing it

### Scenario: Preserve independence

- **WHEN** work is defined or planned
- **THEN** dependencies are recorded only when explicitly established, not inferred from incidental ordering

## Requirement: Investigate a spike

Spikes separate investigation inputs, findings and experimental work from normal implementation delivery.

### Scenario: Conduct an investigation

- **WHEN** a defined spike is activated
- **THEN** Specle conducts an investigation and records its findings and outcome rather than invoking build

### Scenario: Pause investigation

- **WHEN** a spike is paused for hand-off
- **THEN** progress records and retained experimental work use separate delivery paths, and the spike remains resumable

Sources: `add-decision-gated-progression`, `restructure-spec-state`, `enhance-define-skill`, `prevent-assumed-dependencies`, `rename-changes-to-specs`, and `allow-define-spike` in `.specle/archive/`.
