# Capability: Project quality and release preparation

## Purpose

Maintain local checks and release guidance for the Specle repository.

## Requirement: Check project work

### Scenario: Validate product guidance

- **WHEN** project quality checks run
- **THEN** source guidance and code are checked using the configured documentation, lint, test and type-check tools

## Requirement: Prepare a release

### Scenario: Prepare release materials

- **WHEN** a release is prepared in the Specle repository
- **THEN** its project-owned release skill guides the applicable changelog and version preparation

The release skill is local to this repository rather than part of the managed Specle distribution.

Sources: `add-pre-commit`, `document-validation`, `support-blueprint-validate`, `add-release-skill`, and `change-manifest-scope` in `.specle/archive/`.
