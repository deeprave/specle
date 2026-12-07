# Capability proposal: Fix early revision

## Updated

### Spec lifecycle and planning

Preserve all existing requirements and scenarios in `.specle/capability/workflow.md`, and update the following planning behavior.

#### Requirement: Prepare a normal change

After activation selects a normal change, Specle explains the current change and obtains confirmation before automatic preparation begins. This early confirmation complements the existing Build confirmation before implementation.

##### Scenario: Confirm planning before preparation

- **WHEN** a normal change is activated
- **THEN** Specle invokes `explain` to present the current change and waits for confirmation before estimate, design, task planning or distillation

##### Scenario: Revise any pre-build planning artifact

- **WHEN** a selected normal change’s definition/requirements, estimate, design, task plan or capability proposal is corrected before implementation
- **THEN** `revise` accepts the active pre-build state, returns the record to the appropriate planning point, preserves unaffected artifacts, and requires refreshed downstream preparation before Build resumes

Sources: `fix-early-revise` spec and tasks.
