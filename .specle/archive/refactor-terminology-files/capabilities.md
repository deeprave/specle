# Proposed capability changes: terminology and file model

## Updated: inventory

Change the managed work vocabulary and supported interfaces to `change`, `list`, `.specle/changes/` and `story.md`. When a user lists or inspects work, the supported commands and guidance use those names and preserve the change's identity and state.

The inventory skill and CLI are `list`; the managed conversion, pause and synchronisation skills are `convert`, `pause` and `sync`.

## Updated: workflow

Feature, tooling and chore are primary kinds with the same primary lifecycle, selection, planning and delivery safeguards. Agents determine kind from primary intent. Existing sidecar and spike behaviour remains applicable.

New changes with requirements also receive an acceptance scenario checklist distilled from those requirements. Verification assesses and checks each scenario against evidence. Existing changes without the checklist retain their verification contract; docs sidecar pause and restart preserve any checklist.

In the lifecycle, spike delivery, pause, cancellation, reservation, definition and release scenarios, use change terminology, `story.md`, `pause` and `sync`. Preserve the separate spike, sidecar and expedited release behaviour and stable source references.

## Updated: sidecars

Use change terminology and `specle change` in the local-sidecar reporting scenario. Preserve first-Build linking, standalone concurrency and parent-owned pause recovery; docs sidecars retain their requirements and acceptance scenarios on restart.

## Updated: workflow-help

Describe proposals as change-local `.specle/changes/<name>/capabilities.md`, distinct from the current ledger until completion. Use change terminology for release and documentation work, preserving the existing project-guidance contracts.

## Updated: distribution

When update is requested while a change or sidecar is active, it refuses before updating the installation. When v1 migration is required, update installs temporary migration guidance and the agent converts active and archived changes under locks, resuming incomplete work and preserving unrelated user-owned content. After migration, validation reports remaining unconverted changes or, upon successful validation, removes the migration skill and retires its policy.

Update reads installed managed metadata permissively for planning across releases while retaining strict validation of new blueprints and the resulting installation. When retiring a managed skill, remove a Claude discovery link only if it matches the expected relative target; preserve other links and project-owned files.

## Updated: spec-operation-locking

Migration and update selector checks use the existing bounded operation locks and reread protected state before mutation. Refer to change locks and the `--changes` collection; `sync` releases individual locks before removing obsolete change locks under exclusive collection locks.

## Updated: capability-records

Capability proposal and completion scenarios refer to changes and their renamed artifacts while retaining distillation, cancellation and completion behaviour.

## Updated: context

Refer to durable change records as the source of lifecycle facts, preserving optional hand-off context and historical source references.

## Updated: delivery

Use change terminology and `sync` in the existing completion, archival and cancellation scenarios. Preserve delivery model, completion evidence and failure-handling requirements.

## Updated: isolated-sessions

Describe session registration, uniqueness, selection, pause and cleanup in terms of change records and the shared control directory. Preserve the session registry contract and stable fields.

## Updated: project-quality

Describe release work as a release change while preserving existing release-quality and configuration requirements.

## Updated: review

Verification and review scenarios refer to the change and its requirements and acceptance scenarios. Preserve review decisions, severity and the existing verification and delivery boundaries.

## Updated: sdd-conversion

The managed conversion entry point is `convert <sdd>` and produces ordinary change artifacts. Preserve user-approved source handling, source-reported progress and capability boundaries.

## Updated: spec-reservations

Describe reservations as ownership of changes while preserving their existing record identity fields, takeover rules, operation locks and archival recovery behaviour.
