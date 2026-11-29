# Design: Consolidate state enums

## Overview

Introduce string-valued enums for change status, change kind, and packaged managed skill names. Use these for runtime checking, conversion and managed-name references while preserving wire strings, existing names, and unrelated user skills.

## Architecture

A small shared enum module owns each vocabulary and exposes the class method `from_string(value: str)` returning the matching member or `None`. Intrinsic classifications are maintained as groupings separate from enum values, with member predicates where useful. Evaluate actual status uses, conditions, placeholders, defaults and terminal states; `ChangeStatus.is_terminal()` is an example, not the sole group. Do not invent values or expand the agreed enum scope merely to populate a group. Group definitions must not become extra `StrEnum` members. Frontmatter validation derives its recognised values from those enums; lifecycle and change-state readers convert or check values at their boundaries and use enum members throughout code for parsing, checking and output of represented values, converting to the existing string form at presentation and serialisation boundaries. Kind-specific lifecycle eligibility remains separate. Managed inventory compares the packaged skill names against the enum and produces actionable drift diagnostics; installed user-defined skills remain outside that exact-package check. Existing metadata, frontmatter dependencies, lifecycle references and generated indexes remain string-compatible.

## Schema compatibility

Specle is unreleased. Tighten the existing `change-status/1.0` schema in place to enumerate supported kind and status values, keeping the existing schema identifier and retaining all existing valid records and immutable archives. Do not introduce a 2.0 schema or migrate records. Check schema values against the Python enums so drift is reported.

## Managed skills

The managed-skill enum contains the current packaged names only. Scan the packaged inventory and compare exact enum and directory/frontmatter identities; check dependencies and lifecycle references through the existing graph validation. Use enum values for hard-coded references to packaged skills while preserving generic discovery, user-owned skills, conflict handling and installation/update paths. Blueprint templating to derive textual values from enums is deferred; keep current blueprint text aligned without introducing templates. A future rename requires coordinated enum, packaged directory, metadata and reference changes; this change does not rename or migrate skills.

## Errors and outputs

Report unsupported kind/status and package-inventory inconsistencies through existing actionable diagnostic paths; do not silently map unknown values to supported values. Preserve the existing CLI and serialised string shapes. Other JSON keys, nested statuses, delivery events and their historical values remain unchanged.

## Verification

Exercise successful and unsuccessful `from_string` conversion, group membership and terminal predicates, frontmatter and runtime validation, schema 1.0 and export, existing active and archived records, unsupported values, and unchanged delivery events. Check packaged skill coverage and drift as well as existing unrelated-skill and collision behaviour. Run project quality gates.

## Accepted review follow-up

Use enum group predicates for actual repeated status and kind checks; remove the unused initial predicate and classify workflow kinds consistently in lifecycle metadata. Format enum-backed diagnostics as strings while retaining the standard enum representation. Validate schema structure before checking schema-enum parity. Keep schema version 1.0 because the project is unreleased. Satisfy Vulture with real production uses and a narrowly justified whitelist for dynamically consumed enum members; do not use tests to satisfy the scanner.
