# Requirements: Release Specle 1.0.0

## Purpose

Prepare a coherent first stable release whose package metadata, installation guidance, changelogs and managed blueprint versions accurately describe the shipped product.

## Requirements

### 1. Stable release metadata

1. Set `[project].version` in `pyproject.toml` to `1.0.0` and update generated lock metadata consistently.
2. Provide a carefully written package description in `pyproject.toml` that is accurate, terse, complete and meaningful, comparable in quality to skill descriptions. It SHALL communicate what Specle does and its purpose without unsupported claims or unnecessary wording.
3. Review related release-facing metadata for consistency with the first stable release without claiming unsupported compatibility or features.
4. Exclude the agreed macOS metadata baseline from source and wheel distributions, without deleting local files.

### 2. Product changelog

1. Create or update a discoverable changelog for version `1.0.0`, covering the user-facing features shipped in this release.
2. Base entries on current capabilities and completed work; describe user outcomes rather than internal implementation history.

### 3. Installation guidance

1. Present online installation prominently in the README for supported platforms, with concise usable commands and explicit project initialization.
2. Present the online script and direct `uv tool install` as persistent installation methods, with online installation prominent. Mention `uvx` separately as a way to run individual commands, not as an equivalent persistent installation. Preserve accurate PATH guidance without lengthy or duplicated instructions.
3. State that uv's tool directory must be on PATH to run `specle` by name, without prescribing shell configuration; preserve the installer's fully qualified fallback.

### 4. Documentation accuracy

1. Audit and update the README, documents in `docs/`, and the packaged `specle` skill so they accurately reflect their respective purposes and the shipped product. The `specle` skill describes the installed workflow and inventory and SHALL NOT include installation instructions or a README reference.
2. Keep the installed managed `specle` skill consistent with its packaged blueprint where applicable.
3. Replace the README's status-focused section with a concise CLI overview and provide a complete `SPECLE-CLI.md` reference, covering all commands and options, with practical examples and guidance for common inspection, troubleshooting and integration workflows.

### 5. Skills changelog

1. Provide a `1.0.0` skills changelog listing every shipped managed skill exactly once with a brief, accurate description.
2. Derive the inventory from the packaged blueprints and verify it is complete and current.

### 6. First-release blueprint versions

1. Set `specle_version` to `1.0.0` for every versioned managed skill and policy blueprint, including unchanged documents, as an explicit one-time first-release exception.
2. Preserve the existing future-release rule: a managed document's version changes when that document changes between releases. Do not bump unrelated schema or API versions.

## Verification

Verify metadata and built package presentation, the skill inventory and descriptions, installation instructions, blueprint versions and existing project quality gates. Do not create new tests for any of the release work.
