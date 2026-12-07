# Design: Release Specle 1.0.0

## Overview

Prepare consistent package metadata, documentation, changelogs and managed blueprint versions for the first stable release. Do not publish or modify release automation as part of this change.

## Architecture and data

Use `pyproject.toml` as the package-version source and regenerate `uv.lock` using uv. Add a concise PEP 621 project description that communicates Specle's purpose and capabilities accurately. Review release classifiers and package presentation against the built distribution. Use current CLI behavior, `docs/`, archived work and the managed blueprint inventory as evidence for documentation and changelogs.

Feature the online installer in README guidance and present direct `uv tool install` as another persistent installation method. Describe `uvx` separately for individual commands, preserving the user's control of PATH and explicit target initialization. Audit all documents in `docs/` and the packaged `specle` skill; update the corresponding installed managed skill if applicable. Create a product changelog and a separate skills changelog for 1.0.0, with one concise description for each packaged managed skill.

State that the uv tool directory must be on PATH to invoke `specle` by name, without explaining shell setup, and retain the installer's qualified-command fallback. The `specle` skill concerns the installed workflow and inventory, not installation instructions. Configure `uv_build` source exclusions for the agreed macOS metadata baseline, including both artifact formats, and inspect the built distributions without deleting local files.

Set the `specle_version` metadata on all versioned managed skill and policy blueprints to `1.0.0` for this first stable release. Preserve the established rule for later releases. Do not change unrelated schema or API versions.

## Capability impact

The existing distribution and online-installation capabilities already describe the intended behavior. This release updates presentation and version metadata rather than adding or changing a product capability; no capability proposal is required unless the audit reveals a genuine behavior change.

## Failure handling and verification

Stop and report any unavailable dependency, ambiguous documentation claim or package-build failure rather than inventing behavior. Verify the complete skill inventory and versioned blueprint set against the actual packaged files, check README commands and package metadata, and run existing project quality and blueprint-validation gates. Do not create new tests for release work.
