# Capability: Delivery and completion

## Purpose

Deliver reviewed work and retain an accurate, durable completion history.

## Requirement: Follow the project delivery model

Local approval, implementation commitment and final delivery are distinct events. Project policy selects local, local-branch, direct upstream or branch-and-change-request delivery.

### Scenario: Complete a branch request

- **WHEN** committed work is delivered through an open pull request
- **THEN** completion archives its record on that request and requests auto-merge when permitted

### Scenario: Finish a local branch

- **WHEN** the project uses local branch delivery
- **THEN** completion archives on the delivery branch and merges it into the configured target, with an upstream push only when configured

### Scenario: Recover after an early merge

- **WHEN** the original request merged before its archive update
- **THEN** completion uses a narrowly scoped recovery request for the missing archival delivery

## Requirement: Cancel without claiming delivery

### Scenario: Cancel a named active spec

- **WHEN** the user cancels an explicitly named active spec
- **THEN** Specle archives it as cancelled and follows user direction for affected dependencies and in-flight work

Sources: `add-delivery-policy`, `add-wrapup-skill`, `cleanup-complete`, `add-change-cancel`, `add-local-branch-model`, and `address-pr60-review` in `.specle/archive/`.
