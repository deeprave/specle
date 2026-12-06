# Capability proposal: Fix agent document formatting

## Updated

### Managed skill distribution

Preserve every existing requirement and scenario in `.specle/capability/distribution.md`, and add the following requirement.

#### Requirement: Produce formatter-compatible managed output

Specle's package-owned blueprints, managed installed documents and generated skill index use a consistent Prettier-compatible representation without changing document meaning, managed metadata or host-project content.

##### Scenario: Install formatted managed guidance

- **WHEN** `specle init` installs Specle into an explicit target
- **THEN** its package-managed `.agents/` documents and generated skill index satisfy the selected formatter baseline, while project-owned files remain unchanged

##### Scenario: Refresh formatted managed guidance

- **WHEN** `specle update` refreshes a managed deployment or `specle index` regenerates its index
- **THEN** the updated managed output uses the same formatter-compatible representation as fresh installation, preserving parsed index data and existing update safeguards

Sources: `fix-dot-agents-formatting` requirements, design and tasks.
