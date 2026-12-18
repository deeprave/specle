# Capability: Managed skill distribution

## Purpose

Install, update and validate Specle's managed agent guidance in an explicit target.

## Requirement: Initialise a target

### Scenario: Set up a project

- **WHEN** `specle init` is run for an existing target directory
- **THEN** it installs managed skills and policies, generates their index and establishes root and shared instruction entrypoints while preserving existing content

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
