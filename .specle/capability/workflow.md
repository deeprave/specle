# Capability: Spec lifecycle and planning

## Purpose

Manage focused work through durable spec records and an explicit lifecycle.

## Requirement: Prepare a normal change

A normal change follows the defined planning and implementation workflow. After selection, Specle explains the change and obtains confirmation before automatic preparation; Build retains its separate implementation confirmation.

### Scenario: Confirm planning before preparation

- **WHEN** a normal change is activated
- **THEN** Specle invokes `explain` and waits for confirmation before estimate, design, task planning or distillation

### Scenario: Revise any pre-build planning artifact

- **WHEN** a selected normal change's definition, requirements, estimate, design, task plan or capability proposal is corrected before implementation
- **THEN** `revise` resets it to `defined`, preserves unaffected artifacts and resumes at estimate without repeating activation or explanation, refreshing downstream preparation before Build

### Scenario: Start work

- **WHEN** a normal change is activated
- **THEN** Specle selects it and prepares its estimate, design when required, and tasks, then distils its capability proposal before build

### Scenario: Confirm implementation

- **WHEN** a distilled normal change enters build
- **THEN** the agent presents the implementation plan and obtains confirmation before implementing it

### Scenario: Preserve independence

- **WHEN** work is defined or planned
- **THEN** dependencies are recorded only when explicitly established, not inferred from incidental ordering

### Scenario: Prepare capability impact

- **WHEN** normal or sidecar work reaches planned after applicable preparation
- **THEN** `distil` prepares the capability proposal before build, omits it when no capability is affected, and marks the spec distilled

### Scenario: Revise planning

- **WHEN** source planning documents are revised
- **THEN** the capability proposal is refreshed without recording capability details in status

### Scenario: Reuse preparation

- **WHEN** a spec's preparation is complete and its spec and design have not changed
- **THEN** the workflow reuses that preparation, including when activating an already distilled sidecar

### Scenario: Distil a sidecar without capability impact

- **WHEN** distillation prepares a sidecar and finds no capability changes
- **THEN** preparation returns to distil without starting build and the sidecar advances to distilled

## Requirement: Investigate a spike

Spikes separate investigation inputs, findings and experimental work from normal implementation delivery.

### Scenario: Conduct an investigation

- **WHEN** a defined spike is activated
- **THEN** Specle conducts an investigation and records its findings and outcome rather than invoking build

### Scenario: Pause investigation

- **WHEN** a spike is paused for hand-off
- **THEN** progress records and retained experimental work use separate delivery paths, and the spike remains resumable

Sources: `add-decision-gated-progression`, `restructure-spec-state`, `enhance-define-skill`, `prevent-assumed-dependencies`, `rename-changes-to-specs`, and `allow-define-spike` in `.specle/archive/`.
