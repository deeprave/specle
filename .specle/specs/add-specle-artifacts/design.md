# Design: Display Specle artifacts

## Overview

Add a `specle spec` subcommand that displays one requested spec artifact or a named current capability document without modifying records. Artifact options are mutually exclusive; the selected spec is the default only for artifact options. A bare name identifies a capability.

## Resolution and reading

For spec artifacts, identify active and archived directories including those excluded from discovery because their status cannot be read, and reject duplicate names before choosing a record. Use `SpecRecord.resolve(..., allow_archived=True)` where applicable. Existing artifacts remain displayable when their status is missing or invalid; requested status errors are reported clearly. When the artifact option has no name, use the current selector and report absence clearly. Use `SpeclePaths`, `ArtifactName` and `SpecRecord.artifact` where appropriate, including `capabilities.md`. Capability names resolve under `.specle/capability/`; validate names using existing rules. Read source documents asynchronously and emit their content without altering it. Report missing and unreadable records and artifacts without printing unrelated data.

## Status as YAML

Read status data and present its fields, including extension fields, as readable YAML. Use the existing JSON schema and StrictYAML where suitable, without adding PyYAML. Display ordinary status data, including nulls and empty collections. Specle does not need to parse its displayed YAML back or guarantee round-trip serialization.

## Verification

Test each flag, explicit and selected names, active and archived records, duplicate names including invalid-status records, missing and unreadable artifacts, capability names and read-only behaviour. Check representative YAML display, including empty collections, nulls and extensions. Run all project quality gates.
