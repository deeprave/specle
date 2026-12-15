# Capability: Project onboarding and automation guidance

## Purpose

Establish project-owned workflow guidance using confirmed choices.

## Requirement: Configure alignment confirmations

### Scenario: Choose decision-gated confirmations

- **WHEN** onboarding configures decision-gated progression
- **THEN** it collects and records independent post-activation, pre-build and pre-commit confirmation choices, with existing confirmations required by default

### Scenario: Preserve conservative defaults

- **WHEN** progression is manual or project guidance is missing, incomplete, conflicting or unrecognised
- **THEN** existing confirmation stops remain in effect

### Scenario: Preserve delivery authority

- **WHEN** a project disables a routine confirmation
- **THEN** material decisions, verification failures, review actions and external-delivery authorisation retain their applicable safeguards
