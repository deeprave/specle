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
