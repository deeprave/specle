# Rename changes to specs

## Problem

Specle currently uses “change” for both any managed work item and the specific `kind: change` workflow. This makes instructions ambiguous. Active records live in `.specle/changes/`, and that path and terminology are embedded throughout the CLI, skills, policies and documentation.

## Goal

Use **spec** for any Specle-managed unit of work, with `change`, `bugfix`, `refactor`, and `spike` as its current kinds. Store active specs in `.specle/specs/` while preserving `.specle/archive/` for completed and cancelled specs. Retain `kind: change` and the meanings of existing kinds.

## Scope and compatibility

Audit user-facing documentation, all skills and their blueprints, steering, policies and project guidance, CLI and internal readers/writers, schema references and tests. Update wording and paths as appropriate, distinguishing a spec from its `spec.md` overview. Automatically migrate the Specle checkout’s active store as part of this change, preserving its records and workflows. Specle is unreleased; no general migration of other installations is required. The user will update ghbot’s skills and rename its store separately.

Rename the `specle changes` CLI command to `specle specs` and the `changes` skill to `specs`, updating their references and installed/blueprint inventories. Audit other public identifiers and references without assuming a legacy alias or migration framework is needed. Do not bump any API or schema version without explicit user direction and justification.

## Sidecar definition

Remove the obsolete `prepare` skill. Extend `define` to create bugfix and refactor specs at `defined` without activating or planning them. Named activation completes missing prerequisites and advances the selected sidecar workflow; defining it never displaces a selected normal spec. Review resolution routes sidecar creation through `define`.

## Verification

Exercise clean installations, the Specle checkout migration, preservation of active and archived records and lifecycle state, and representative CLI and skill workflows. Audit the documented and distributed terminology and run project quality gates.
