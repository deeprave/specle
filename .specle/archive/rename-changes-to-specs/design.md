# Design: Rename changes to specs

## Overview

Use spec as the umbrella term and retain change, bugfix, refactor and spike as kinds. Rename the active store to `.specle/specs/`, the listing command to `specle specs`, and the managed `changes` skill to `specs`. Archive storage and kind values remain unchanged.

## Architecture and data

Update the common active-store readers and every caller, CLI parser and rendering, initialization and validation, and index/inventory integration to use the new path and listing name. Update managed skill names and discovery, including the enum and installed and blueprint directories; ensure normal initialization and updates install the renamed skill and do not retain the obsolete managed skill. Keep durable field names, schema identifiers, and version numbers unless an explicitly authorised decision changes them.

Move this checkout’s existing `.specle/changes/` tree to `.specle/specs/` as part of the implementation, preserving each record and the current selector and sidecar registry. The user will update ghbot separately. There is no general legacy compatibility layer or automatic migration of other installations. The local move must preserve uncommitted work and the separately requested activate-skill chat-title change.

Audit all user-facing documentation, project guidance, policies, steering and every skill and blueprint. Use spec for the managed work item, `change` for the specific kind, and distinguish its `spec.md` overview when necessary. Preserve historical archive contents as historical records rather than rewriting them wholesale.

## Sidecar definition

Extend `define` with kind-aware creation for change, bugfix and refactor. Keep new sidecars at `defined` with their kind-specific definition, no selection or local registry entry, and no task execution. Activation continues to use the owning bugfix or refactor workflow to prepare prerequisites and begin build. Remove the `prepare` skill and make resolve and other callers define follow-up sidecars rather than dispatching the removed skill.

## Failure handling and output

Fail the local move if its destination already exists rather than overwrite work. Preserve existing command error behaviour and visible information while naming the listing command and its output appropriately. Do not introduce speculative compatibility or conflict-resolution machinery.

## Verification

Exercise new installations, spec listing and status, skill inventory/update, active and archived records, selector and relationship preservation, and lifecycle validation. Check the selected spec remains usable after the local move. Run the project quality gates. Avoid document-content assertions; validate actual program and inventory behaviour.
