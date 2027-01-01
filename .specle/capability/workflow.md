# Capability: Change lifecycle and planning

## Purpose

Manage focused work through durable change records and an explicit lifecycle.

## Requirement: Prepare a normal change

A normal change follows the defined planning and implementation workflow. After selection, Specle explains the change; first Build presents an alignment summary. Complete decision-gated project guidance may independently waive either confirmation, while manual, missing or incomplete guidance retains the existing stops.

### Scenario: Confirm planning before preparation

- **WHEN** a normal change is activated
- **THEN** Specle invokes `explain` and waits for confirmation before preparation unless complete decision-gated project policy explicitly disables that confirmation

### Scenario: Revise any pre-build planning artifact

- **WHEN** a selected normal change's definition, requirements, estimate, design, task plan or capability proposal is corrected before implementation
- **THEN** `revise` resets it to `defined`, preserves unaffected artifacts and resumes at estimate without repeating activation or explanation, refreshing downstream preparation before Build

### Scenario: Start work

- **WHEN** a normal change is activated
- **THEN** Specle selects it and prepares its estimate, design when required, and tasks, then distils its capability proposal before build

### Scenario: Confirm implementation

- **WHEN** a normal change or sidecar enters Build for the first time, identified by an absent `first_build_at`
- **THEN** the agent presents an alignment summary and obtains confirmation unless complete decision-gated project policy disables it

- **WHEN** valid numeric `first_build_at` records a prior Build
- **THEN** corrective re-entry preserves that timestamp and does not repeat the routine alignment confirmation

- **WHEN** first-Build evidence is malformed
- **THEN** Specle reports a status-record defect and does not bypass alignment

### Scenario: Preserve independence

- **WHEN** work is defined or planned
- **THEN** dependencies are recorded only when explicitly established, not inferred from incidental ordering

### Scenario: Prepare capability impact

- **WHEN** normal or sidecar work reaches planned after applicable preparation
- **THEN** `distil` prepares the capability proposal before build, omits it when no capability is affected, and marks the change distilled

### Scenario: Revise planning

- **WHEN** source planning documents are revised
- **THEN** the capability proposal is refreshed without recording capability details in status

### Scenario: Reuse preparation

- **WHEN** a change's preparation is complete and its story and design have not changed
- **THEN** the workflow reuses that preparation, including when activating an already distilled sidecar

### Scenario: Distil a sidecar without capability impact

- **WHEN** distillation prepares a sidecar and finds no capability changes
- **THEN** preparation returns to distil without starting build and the sidecar advances to distilled

### Scenario: Follow shared procedures

- **WHEN** a skill carries out a shared procedure
- **THEN** it follows the managed workflow while retaining its own lifecycle, selection, locking, reservation and authority boundaries

## Requirement: Investigate a spike

Spikes separate investigation inputs, findings and experimental work from normal implementation delivery.

### Scenario: Conduct an investigation

- **WHEN** a defined spike is activated
- **THEN** Specle conducts an investigation and records its findings and outcome rather than invoking build

### Scenario: Pause investigation

- **WHEN** a spike is paused for hand-off
- **THEN** the spike remains resumable and its progress records are handled by `sync` without an experimental project commit

## Requirement: Suspend and resume normal work

Selected normal work may be suspended at any recorded status while its change remains active and unarchived, without changing its lifecycle status.

- **WHEN** an active, unarchived change is paused at any recorded status, including `complete`
- **THEN** activation restores that status and continues its existing workflow; an active `complete` change may continue finalisation or enter follow-up before final closure

### Scenario: Suspend a selected parent and its sidecars

- **WHEN** `pause` runs in the primary worktree for selected normal work
- **THEN** Specle publishes per-member `.paused.json` markers with complete recovery evidence and `stash_ref` as either the exact protected ref or `null` for a clean pause, clears local activity and returns to the configured default branch

- Pause and recovery are supported only in the primary worktree; alternate-worktree support is not provided.

### Scenario: Resume a suspended parent and its sidecars

- **WHEN** `activate <parent>` finds a complete parent marker and its listed sidecar markers in the primary default-branch worktree
- **THEN** Specle refreshes the current target, applies only the parent-owned optional ref, reinstates the remaining local activity and continues unchanged lifecycle routes

- **WHEN** a clean pause has no protected ref and the default branch has a missing or different status
- **THEN** the marker and recorded branch remain authoritative, the branch is restored and rebased, and the unchanged lifecycle route continues without a status allowlist

- **WHEN** a recorded protected ref is missing
- **THEN** resume fails unrecoverably, prominently reports that the saved work is lost, and the change restarts as a brand new change rather than silently resuming

- **WHEN** `activate <sidecar>` names a sidecar of a paused parent
- **THEN** Specle detaches that sidecar, removes its marker and entry from the parent sidecar list, records it as detached for the parent's later recovery, and recreates the sidecar fresh using its own marker without reading or applying the parent-owned ref. Its historical delivery link is removed from the parent status after recovery

- **WHEN** the parent is resumed after a detached sidecar was separately developed
- **THEN** Specle preserves the sidecar's separate work and current marker, resolves conflicts in its favour, and checks overlapping changes even without a textual conflict

- **WHEN** an active change is explicitly cancelled, including while paused
- **THEN** cancellation inspects and removes related work, stash, branch, links and pause data, preserves unrelated work and resets sidecars to defined while retaining their changes and plans; `sync` archives the cancelled change after cleanup

## Requirement: Respect change reservations

- **WHEN** a session activates, resumes or mutates a reserved change
- **THEN** it checks reservation ownership and obtains user-directed takeover if another session owns it
- **AND** pausing retains the reservation while successful completion or cancellation releases it
- **AND** failed archival retains or restores the active change's reservation

Sources: `add-decision-gated-progression`, `restructure-spec-state`, `enhance-define-skill`, `prevent-assumed-dependencies`, `rename-changes-to-specs`, and `allow-define-spike` in `.specle/archive/`.

### Scenario: Recover shared paused work

- **WHEN** the control directory is separate from the worktree repository
- **THEN** pause refs are checked in the recorded worktree repository and the pause record preserves the saved change status

## Requirement: Publish complete definitions

- **WHEN** a change is defined
- **THEN** Specle prepares its required artifacts and initial status in the hidden sibling directory `.<change-name>.tmp` and publishes the completed directory under its final name.

- **WHEN** change collections are enumerated
- **THEN** entries beginning with a period are skipped, while the existing name rules apply to change identities.

- **WHEN** a spike is created or refined
- **THEN** its definition is available and the relevant locks are released before Estimate is invoked.

## Requirement: Prepare a release change

- **WHEN** a release change is activated
- **THEN** it is selected primary work with a story, minimal requirements and release tasks, without requiring a capability proposal or normal-change estimate and design
- **AND** release configuration describes project-specific version, changelog and delivery practices; an available project-local release skill is referenced and may handle applicable activities after activation

- **WHEN** a primary change is selected
- **THEN** shared selection and delivery safeguards preserve its actual kind rather than assuming it is a normal change

## Requirement: Classify primary changes and verify acceptance

- **WHEN** an agent defines primary work
- **THEN** it determines `feature`, `tooling` or `chore` from the primary intent; all three use the same primary lifecycle, selection, planning and delivery safeguards
- **AND** existing release, sidecar and spike behavior remains applicable

- **WHEN** a new change has requirements
- **THEN** it also has an acceptance scenario checklist distilled from those requirements; verification assesses and checks every scenario against evidence
- **AND** existing changes without an acceptance checklist retain their existing verification contract

## Requirement: Reuse or close session worktrees

- **WHEN** `session clean` finishes an open-PR hand-off
- **THEN** the worktree is available for reuse and the PR branch remains intact
- **WHEN** `session close` disposes of a safely removable linked worktree
- **THEN** it performs any needed hand-off and preserves work and the primary worktree
- **WHEN** `session new` reuses a prepared worktree
- **THEN** it checks out the new change branch and registers the updated association
- **AND** cleanup preserves a checkout and association when unrelated active work is present

## Requirement: Stage capability changes

- **WHEN** implemented work changes capabilities before final delivery
- **THEN** a shared workflow records the change’s pending effects without replacing confirmed content
- **WHEN** a change is cancelled or a sidecar is reset or freshly detached
- **THEN** its pending capability sections are removed while unrelated sections remain
- **WHEN** checkout preservation handles affected work
- **THEN** it preserves affected capability files alongside change records

## Pending changes

### add-multi-project-support

The define guidance resolves the current or an explicitly requested registered project and uses the target project's available guidance. Cross-project definitions remain unselected and do not modify the target checkout; foreign existing definitions cannot be refined. Reservation and target guidance require ownership checks before lifecycle mutations, with CLI ownership checks and shared rename safeguards implemented. Shared rename and reconciliation, rename recovery and project ownership checks refuse foreign or unresolved ownership; rename refuses to rewrite another project's live change references. Legacy local protected-ref recovery remains supported.
