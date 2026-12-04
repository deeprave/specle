# Proposed capability changes

## Updated: review

Replace the `Close pull-request review threads` scenario in the existing review capability while preserving the other requirements and scenarios.

### Scenario: Handle change-request feedback

- **WHEN** triage targets a change request and all required decisions have been recorded
- **THEN** resolve responds and resolves threads according to project-configured timing and choices, preserving pending actions for safe retry after follow-up work

### Scenario: Reconcile pending review actions

- **WHEN** follow-up work is ready and change-request review actions remain pending
- **THEN** the next lifecycle action is `resolve` after PR follow-up is committed and all relevant recorded follow-up is complete or jointly committed with matching model-appropriate evidence and reciprocal links; unfinished work blocks completion and eligible grouped deferred routes return to resolve

## Updated: distribution

Add the following scenario to the existing initialise and update capabilities while preserving all existing scenarios.

### Scenario: Ignore local runtime files

- **WHEN** Specle initialises or updates a project
- **THEN** it establishes ignore rules for selectors, top-level JSON, lock and temporary files, and the reviews directory while preserving existing project rules

## Added: workflow-help

### Requirement: Explain the Specle workflow and skills

#### Scenario: View lifecycle overview

- **WHEN** a user requests the Specle workflow overview
- **THEN** Specle presents a vertical Mermaid diagram of supported lifecycle stages, their skills and the review feedback loop

#### Scenario: Request help for a skill

- **WHEN** a user requests help for an installed skill by name
- **THEN** Specle describes its purpose and supported options from that skill’s guidance without invoking it

Source: this spec’s requirements and design.
