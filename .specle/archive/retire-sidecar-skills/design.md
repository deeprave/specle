# Design: Retire sidecar skills

## Overview

Move the complete kind-specific definition contracts and initial task plans from the existing `bugfix` and `refactor` skills into `define`. Retire those two managed skill entry points. Keep `bugfix` and `refactor` as durable spec kinds with their specialised sidecar lifecycle and safeguards.

## Definition and preparation

`define [<type>] <slug>` is the general invocation; `change`, `bugfix`, `refactor`, and `spike` are supported type values and omitted type defaults to `change`. `define` remains the single user-facing creation entry point. For a bugfix, create a concise spec covering the defect, actual and expected behaviour, reproducible steps when inferable, likely cause and fix direction, and regression evidence. Create a test-first task plan covering reproduction, correction and relevant checks. For a refactor, capture current and target state, behaviour-preserving invariants, baseline or characterisation evidence, and the approach; create an incremental plan covering baseline, invariants, small restructuring cycles and checks. Preserve the full useful detail already in the retiring skills rather than inventing a second contract.

Definition leaves the new record `defined`, unselected and unregistered, with no parent relationship or execution. Normal changes and spikes retain their existing definition behavior. A named existing eligible definition is refined in place under its current rules; never replace work or manufacture a second record.

Activation and distillation use shared preparation guidance to inspect existing named sidecar artifacts and fill or reconcile missing prerequisites without invoking the retired skills. Adapt the existing `sidecar-preparation` workflow and its callers rather than recreating duplicate procedures. Preserve existing active and archived records, preparation-only return, selection, first activation and Build ownership, local registry limits, and the rule that first Build establishes any applicable historical link. Existing partial sidecars remain usable without rewriting archives.

## Lifecycle, inventory and distribution

Keep kind values in `ChangeKind` and schema contracts. Remove retired skill entry points from packaged and installed managed guidance, their skill dependencies and user-facing references; retain legitimate mentions of bugfix and refactor as kinds or work types. Ensure `activate`, `build`, `verify`, review, delivery, completion, reporting and resolve routes continue to operate by kind without routing to a retired entry point. An explicit direct-execution review route should use the supported named activation or build path as appropriate, preserving its existing authorisation and state preconditions.

Inspect `ManagedSkill`, lifecycle route resolution and metadata parsing together. Adapt the managed skill inventory and generated index to the supported skill set while retaining enough installed-inventory compatibility for `specle update` to recognize and retire existing managed copies. The regular update and explicit init/force paths must remove the retired managed skill directories while preserving unrelated project-owned content and established conflict and rollback behavior. Do not conflate a user-owned skill directory with a managed one.

Update both installed and blueprint guidance, entrypoint and lifecycle documentation, index resources and relevant CLI reporting. Retain release-time managed document versioning. Do not change archived records or add a dependency on another queued spec.

## Review and release follow-up

For an explicitly authorised review execution route describing new sidecar work, invoke `$define <type> <slug>` to create its record before following the named activation or Build route. For an existing sidecar, retain its recorded lifecycle and authorisation boundaries. Preparation itself never links records; activation may honour an explicit joint-delivery request for an already-built sidecar, without linking an unbuilt sidecar before its first Build.

Update the project release guidance so the next release keeps retired skill rows in `CHANGELOG-SKILLS.md` and marks their version cells *retired*. Preserve prior release history and continue to update version mappings only during release.

## Failure and authority boundaries

If a named sidecar lacks enough information for its kind-specific prerequisites, report the missing information and stop without selecting or building another item. Preserve current selection, unrelated work, existing artifacts and relationships. Maintain separate post-activation, first-Build and delivery authorisation gates. Definition itself never executes tasks or initiates implementation.

## Capability impact

- **Modified — Sidecar work:** define creates the full kind-specific sidecar contract and initial plan; activation and Build preserve the existing named sidecar behavior.
- **Modified — Managed skill distribution:** remove the two managed entry points and update existing installations without removing project-owned content.
- **Modified — Spec lifecycle and planning:** supported guidance and next actions route through generic lifecycle owners while keeping kind-specific safeguards.
- **Modified — Workflow help:** entrypoint and index describe the supported commands and sidecar kinds accurately.

## Verification strategy

Use supported-behavior checks for both kind-specific definitions and plans, activation and preparation, named Build and verification, sidecar registry and relationships, update or initialization of managed guidance while preserving project-owned material, and existing sidecar record compatibility. Check generated index and next-action behavior through supported current workflows. Do not add tests whose purpose is asserting that retired names, files, or interfaces are absent or rejected. Confirm installed and blueprint guidance and lifecycle validation agree, and run project pytest, Ruff, formatting, type checking and Specle validation.

## Interrupted definition recovery

Prepare each new definition in the ignored `.<spec-name>.tmp` directory alongside the final spec path while holding the appropriate spec and archive locks. Write the complete kind-specific artifacts and initial status there, then rename it into place only when the final path remains available. A failed or interrupted preparation does not publish an incomplete spec; a later attempt may use a fresh temporary directory without overwriting an existing definition.

Use a shared spec-names workflow as the single written source for existing naming rules and hidden-entry discovery. Specle CLI discovery and reconciliation scans skip period-prefixed collection entries. Publish new spikes before invoking Estimate; invoke Estimate after either creation or refinement and release locks first.

## Verification boundaries

Inspect instructional guidance directly and exercise executable lifecycle, registry and relationship behavior with appropriate tests. Real-agent skill execution is outside this change. Avoid tests coupled to incidental prose.
