# Proposed capability changes: Common managed workflows

## Added: Managed workflows

Provide Specle-managed reusable procedural documents with concise logical names, meaningful `name`, `description` and `usage` front matter, and managed version metadata. A managed `workflows.md` policy directs agents to resolve and read the named document from `../workflows/<name>.md` relative to the policy itself. Logical references are Specle guidance, not a built-in Codex resolver. Keep skills as discoverable entry points and policies as the home of rules and invariants.

- **WHEN** a skill names the `control-directory` workflow, **THEN** the agent follows the policy to locate and read that workflow relative to the policy location, including in a global installation.
- **WHEN** common procedures or shared rules are extracted, **THEN** skills retain their caller-specific lifecycle, selection, locking, reservation and authority boundaries.

## Modified: Managed skill distribution

Extend the current managed guidance inventory, `init`, `update` and validation to discover, distribute and validate workflow documents and their references. Preserve project-owned documents, conflict handling, dry-run and release-time versioning. Workflows remain managed resources rather than skill-index entries.

- **WHEN** a project is initialized or updated, **THEN** applicable managed workflow blueprints and their policy are installed or updated using the existing safeguards.
- **WHEN** managed inventory validation checks a declared workflow reference, **THEN** it resolves the logical name against the policy-relative workflow directory and reports applicable diagnostics.

## Modified: Spec lifecycle and planning

Refactor applicable skills to share workflows and policies while preserving their existing lifecycle, selection and review behavior. Keep project-only skills outside packaged distribution even when they consume a common workflow.

- **WHEN** a skill carries out a shared procedure, **THEN** it supplies its specific context and retains its own decisions and stop conditions.

Sources: `spec.md`, `requirements.md`, `design.md`, `tasks.md` and `workflow-audit.md`; current `distribution.md` and `workflow.md` capability records.
