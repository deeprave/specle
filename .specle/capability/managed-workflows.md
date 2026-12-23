# Capability: Managed workflows

## Purpose

Provide reusable managed procedures for Specle skills while keeping skills as discoverable entry points and policies as the source of shared rules.

## Requirement: Resolve a shared workflow

Managed workflow documents have concise logical names, purpose and usage metadata, and managed version metadata. The managed `workflows.md` policy resolves a workflow relative to its own location, including in a global installation.

### Scenario: Follow a named workflow

- **WHEN** a skill or workflow names a managed workflow
- **THEN** the agent reads the referenced document from the policy-relative workflows directory before carrying out its procedure
- **AND** the calling skill retains its task-specific decisions and stop conditions
