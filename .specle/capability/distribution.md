# Capability: Managed skill distribution

## Purpose

Install, update and validate Specle's managed agent guidance in an explicit target.

## Requirement: Initialise a target

### Scenario: Set up a project

- **WHEN** `specle init` is run for an existing target directory
- **THEN** it installs managed skills, policies and workflows, generates the skill index and establishes root and shared instruction entrypoints while preserving existing content

### Scenario: Ignore local runtime files

- **WHEN** Specle initialises or updates a project
- **THEN** it establishes ignore rules for selectors, hidden JSON, lock and temporary files, and the reviews directory
- **AND** existing user exceptions take precedence over broad managed patterns, while other user rules retain their relative order

### Scenario: Enable Claude links

- **WHEN** the target indicates Claude use
- **THEN** setup establishes a Claude-readable entrypoint and missing managed skill links without replacing existing destinations

## Requirement: Update managed guidance

### Scenario: Compare versions

- **WHEN** `specle update` compares installed managed documents with blueprints
- **THEN** missing or older versions are updated, matching versions retained, and newer versions require force

### Scenario: Resolve collisions

- **WHEN** an unmanaged destination conflicts with an update
- **THEN** the update requires confirmation and does not partially apply an unresolved plan

### Scenario: Validate managed workflows

- **WHEN** managed inventory validation checks a declared workflow reference in a skill or workflow
- **THEN** it resolves the logical name against the policy-relative workflow directory and reports applicable diagnostics
- **AND** updates preserve project-owned files and support force repair of malformed installed managed workflow metadata

## Requirement: Produce formatter-compatible managed output

Specle's package-owned blueprints, managed installed documents and generated skill index use a consistent Prettier-compatible representation without changing document meaning, managed metadata or host-project content.

### Scenario: Install formatted managed guidance

- **WHEN** `specle init` installs Specle into an explicit target
- **THEN** its package-managed `.agents/` documents and generated skill index satisfy the selected formatter baseline, while project-owned files remain unchanged

### Scenario: Refresh formatted managed guidance

- **WHEN** `specle update` refreshes a managed deployment or `specle index` regenerates its index
- **THEN** the updated managed output uses the same formatter-compatible representation as fresh installation, preserving parsed index data and existing update safeguards

## Requirement: Validate and discover guidance

### Scenario: Validate an installation

- **WHEN** `specle validate` inspects an installed target or blueprint
- **THEN** it checks the applicable managed inventory and lifecycle contract

### Scenario: Discover distillation

- **WHEN** a project installs managed Specle skills
- **THEN** `distil` is available through the installed skill index

### Scenario: Export contracts

- **WHEN** a user exports schemas
- **THEN** Specle provides its versioned JSON Schema contracts for external tools

The Python management code uses asynchronous AnyIO filesystem operations. Version equality does not establish that installed content is unmodified.

Sources: `add-skill-blueprints`, `specle-cli-init`, `add-specle-update`, `versioned-json-schemas`, `support-blueprint-validate`, `correct-to-thread-abuse`, `change-manifest-scope`, `refactor-specle-update`, and `add-initial-steering` in `.specle/archive/`.

### Scenario: Resolve shared control records

- **WHEN** a worktree configures `.specle/specle.dir`
- **THEN** its path identifies the control directory itself, while `current-change` and `current-sidecars` remain local to that worktree
- **AND** an empty binding uses the same fallback as an absent binding

## Requirement: Update retired managed skills

- **WHEN** managed sidecar skill entry points are retired from the distribution
- **THEN** updates reconcile their managed installations while preserving unrelated project-owned guidance and the supported sidecar kinds.

## Requirement: Migrate version 1 change records

- **WHEN** `specle update` finds a selected change or active sidecar
- **THEN** it refuses to update before modifying the installation

- **WHEN** version 1 records need migration
- **THEN** update installs temporary migration guidance and an agent converts active and archived records under operation locks, preserving identities, retrying incomplete records and leaving unrelated user-owned content untouched
- **AND** successful validation retires the temporary guidance only after all required records are migrated

- **WHEN** update plans changes to installed managed guidance
- **THEN** it reads installed metadata permissively across releases, while current blueprints and the resulting installation retain strict validation
- **AND** it removes a retired Claude skill link only when the link matches the expected managed target

## Requirement: Preserve user-owned review resources

### Scenario: Install or update independent review resources

- **WHEN** Specle installs or updates the independent review skill
- **THEN** it supplies missing reviewer configuration and prompt resources without replacing existing user-owned copies

## Requirement: Shared guidance and conversion

`init --shared` and `migrate --shared` share collision preflight, resumable local-record transfer and verified final connection. The local control directory remains authoritative until all required records and associated data are copied and verified; the binding is published only at cutover, and incomplete cleanup is reported for retry. Existing shared content and conflicting bindings are preserved.

Managed skills, policies and workflows resolve to one shared installation while project guidance remains local. Optional per-skill discovery links are maintained only when recorded as managed; user-owned skill paths and shared targets are preserved, and later updates refresh links using their recorded mode. Windows supports ordinary symlinks, explicit UAC-elevated symlinks, and explicit non-elevated junctions, with a diagnostic and retry choices when ordinary symlink privileges are unavailable.

Conversion preflights detectable conflicts in local auxiliary files and requested skill-link destinations before moving records. It retires verified locally managed guidance while preserving project-owned skills and review resources, and defers project-local bootstrap and binding until after record preparation. A failure during finalisation remains retryable.

When managed Windows junctions are already in use, refresh retains junction mode without conversion; the recorded mode remains accurate when another link destination conflicts.

Shared guidance bootstrap recognises its generated direction even when the shared path contains words that resemble prose negation, so repeated setup does not append duplicates.

Source: `examine-session-registry`.

## Pending changes

### add-multi-project-support

Shared conversion checks for conflicting project registrations during preflight and registers the project only after record preparation and verification at final connection. An interrupted binding or registration is reported for retry.
