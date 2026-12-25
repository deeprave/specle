# Capability: Workflow help

## Purpose

Explain the Specle workflow and its installed skills.

## Requirement: Explain the Specle workflow and skills

### Scenario: View lifecycle overview

- **WHEN** a user requests the Specle workflow overview
- **THEN** Specle presents a vertical Mermaid diagram of supported lifecycle stages, their skills and the review feedback loop

### Scenario: Request help for a skill

- **WHEN** a user requests help for an installed skill by name
- **THEN** Specle describes its purpose and supported options from that skill’s guidance without invoking it

## Requirement: Browse capability records

`specle capability` SHALL list capability records in deterministic order with no argument and display one validated named capability record when supplied.

### Scenarios

- **WHEN** a user runs `specle capability`
  **THEN** it lists all capability record names deterministically.
- **WHEN** a user runs `specle capability <name>`
  **THEN** it validates and displays that capability record, or reports an actionable read diagnostic.

## Requirement: Explain proposed capability deltas

Repository guidance SHALL distinguish a change's proposed `capabilities.md` delta from the current `.specle/capability/` ledger, and SHALL explain that Complete applies the proposal after delivery.

### Scenario: Explain a proposal in review

- **WHEN** a pull request includes `.specle/changes/<name>/capabilities.md`
  **THEN** its review guidance identifies the file as a proposal and does not require a premature current-ledger edit.

## Requirement: Plan supported behaviour tests

The Design workflow SHALL direct test strategies to supported observable behaviour and specified error contracts, and SHALL prohibit tests whose purpose is to prove that a removed or renamed interface no longer exists or is rejected.

### Scenario: Test a replacement interface

- **WHEN** a design changes, renames, or removes an interface
  **THEN** its test strategy covers the supported replacement behaviour without asserting the old interface's absence.

## Requirement: Explain unified sidecar definition

- **WHEN** workflow help describes sidecar creation
- **THEN** it directs users to `define bugfix <slug>` or `define refactor <slug>` and the generic named lifecycle.

## Requirement: Explain release and documentation work

- **WHEN** workflow guidance describes release or documentation changes
- **THEN** it explains the selected release and requirements-led documentation sidecar paths, prioritises readability and identifies applicable validation and optional Markdown-to-PDF review

## Requirement: Explain independent reviews

- **WHEN** a user requests independent review guidance
- **THEN** it describes configurable reviewers, supported targets, user-owned prompts and the hand-off to triage

### Scenario: Explain subject-aware independent reviews

- **WHEN** independent review guidance covers subjects outside the current change
- **THEN** it explains arbitrary scopes, other-repository comparisons, consistently located outputs and standalone triage
