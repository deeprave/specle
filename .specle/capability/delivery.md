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
- **THEN** completion records the complete state, requests auto-merge when permitted and can release the local selection; after final delivery succeeds it writes ignored `.completed.json` and `sync` archives the record

### Scenario: Finish a local branch

- **WHEN** the project uses local branch delivery
- **THEN** completion merges the delivery branch into its configured target and pushes only when configured; after success it records local archival readiness for `sync`

### Scenario: Recover after an early merge

- **WHEN** the original request merged before its archive update
- **THEN** completion verifies the completed delivery on the original request and records local archival readiness without an archival recovery request

### Scenario: Apply capability changes

- **WHEN** completion handles a change with a final capability proposal
- **THEN** it stages the implemented effects and reconciles them when the relevant work reaches the default branch

### Scenario: Preserve an existing edit

- **WHEN** applying a proposal would overwrite or delete an existing edit
- **THEN** completion preserves the edit and asks the user for direction with a recommendation

### Scenario: Reconcile a proposal with the current record

- **WHEN** a capability proposal is applied at completion
- **THEN** completion compares its intended changes with the current capability, preserves unaffected content and asks the user when their interaction is ambiguous

### Scenario: Recover a failed archive mutation

- **WHEN** an archive mutation fails before archival succeeds
- **THEN** `sync` reports the failed archival and retains affected records for retry

An addition of an existing capability or deletion of a missing capability is a conflict; an update requires an existing capability that differs from the intended outcome.

## Requirement: Cancel without claiming delivery

### Scenario: Cancel a named active change

- **WHEN** the user cancels an explicitly named active change
- **THEN** Specle records it as cancelled, cleans up affected dependencies and in-flight work, and leaves archival to `sync`

Sources: `add-delivery-policy`, `add-wrapup-skill`, `cleanup-complete`, `add-change-cancel`, `add-local-branch-model`, and `address-pr60-review` in `.specle/archive/`.

### Scenario: Final delivery remains pending

- **WHEN** a complete record has no `.completed.json`
- **THEN** its next action is `complete`; after final delivery succeeds the ignored file makes it eligible for `sync`

### Scenario: Follow up a completed change

- **WHEN** an active completed change needs follow-up before `.completed.json` exists
- **THEN** the follow-up uses a separate PR with a case-specific target and retains prior delivery evidence; a merge into an intermediate branch alone is not final delivery

### Scenario: Finalise a named change

- **WHEN** a named completed change reaches final delivery
- **THEN** completion safely synchronises the current checkout without displacing another active selection

### Scenario: Reconcile while follow-up is active

- **WHEN** an earlier delivery reaches the default branch while later follow-up remains active
- **THEN** its evidenced effects can be reconciled without completing or disturbing the follow-up

### Scenario: Retain unmerged capability changes

- **WHEN** a PR closes without merging and its change remains active
- **THEN** its pending capability sections remain visible and are not treated as confirmed
