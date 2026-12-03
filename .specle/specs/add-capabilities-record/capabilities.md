# Proposed capability changes

These are proposed outcomes for this spec. They do not describe the current roster until completion applies them.

## Added: capability-records

### Requirement: Maintain current capability records

The project maintains one Markdown document per capability under `.specle/capability/`, containing requirements and observable scenarios.

#### Scenario: Derive a proposal

- **WHEN** an active spec reaches planned after its applicable planning stages
- **THEN** `distil` derives a per-spec `capabilities.md` proposal before build, omits it when there is no capability impact, and records the distilled lifecycle status

#### Scenario: Refresh a proposal

- **WHEN** a spec's source planning documents are revised
- **THEN** `distil` refreshes its capability proposal before implementation continues

#### Scenario: Complete a spec

- **WHEN** a spec with a capability proposal is completed
- **THEN** completion compares the proposal with current capability records and applies agreed changes before archival

#### Scenario: Cancel a spec

- **WHEN** a spec with a capability proposal is cancelled
- **THEN** its proposal is archived without applying it to the current capability records

## Updated: workflow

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

## Updated: delivery

### Scenario: Apply capability changes

- **WHEN** completion handles a spec with a final capability proposal
- **THEN** it applies the agreed proposal to current capability records before archival

### Scenario: Preserve an existing edit

- **WHEN** applying a proposal would overwrite or delete an existing edit
- **THEN** completion preserves the edit and asks the user for direction with a recommendation

### Scenario: Reconcile a proposal with the current record

- **WHEN** a capability proposal is applied at completion
- **THEN** completion compares its intended changes with the current capability, preserves unaffected content and asks the user when their interaction is ambiguous

### Scenario: Recover a failed archive mutation

- **WHEN** an archive mutation fails before archival succeeds
- **THEN** completion restores capability files and every active status record affected by dependency and reciprocal-link cleanup

An addition of an existing capability or deletion of a missing capability is a conflict; an update requires an existing capability that differs from the intended outcome.

## Updated: inventory

### Scenario: Synchronize capability records

- **WHEN** `syncspecs` delivers pending inventory changes
- **THEN** its scope includes `.specle/capability/` alongside specs and archive while preserving unrelated work

## Updated: distribution

### Scenario: Discover distillation

- **WHEN** a project installs managed Specle skills
- **THEN** `distil` is available through the installed skill index

Source: this spec's `requirements.md` and `design.md`.
