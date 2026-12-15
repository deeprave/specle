# Capability: Delivery and completion

## Purpose

Deliver reviewed work and retain an accurate, durable completion history.

## Requirement: Follow the project delivery model

Local approval, implementation commitment and final delivery are distinct events. Project policy selects local, local-branch, direct upstream or branch-and-change-request delivery.

### Scenario: Continue to commit

- **WHEN** review approves work and complete decision-gated policy disables pre-commit confirmation
- **THEN** the workflow continues to `commit`, which still obtains any required authorisation for external delivery

### Scenario: Complete a branch request

- **WHEN** committed work is delivered through an open pull request
- **THEN** completion archives its record on that request and requests auto-merge when permitted

### Scenario: Finish a local branch

- **WHEN** the project uses local branch delivery
- **THEN** completion archives on the delivery branch and merges it into the configured target, with an upstream push only when configured

### Scenario: Recover after an early merge

- **WHEN** the original request merged before its archive update
- **THEN** completion uses a narrowly scoped recovery request for the missing archival delivery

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

## Requirement: Cancel without claiming delivery

### Scenario: Cancel a named active spec

- **WHEN** the user cancels an explicitly named active spec
- **THEN** Specle archives it as cancelled and follows user direction for affected dependencies and in-flight work

Sources: `add-delivery-policy`, `add-wrapup-skill`, `cleanup-complete`, `add-change-cancel`, `add-local-branch-model`, and `address-pr60-review` in `.specle/archive/`.
