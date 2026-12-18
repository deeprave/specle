---
specle_managed: true
specle_version: "1.1.0"
name: activate
specle_group: Planning
requires:
  - explain
  - estimate
  - design
  - distil
  - tasks
  - build
  - bugfix
  - refactor
description: >-
  Commence a named change using the workflow appropriate to its kind.
usage: >-
  Use with a named normal change, spike, bugfix, or refactor to begin or resume its applicable workflow.
lifecycle:
  accepts:
    - distilled
    - defined
    - estimated
    - designed
    - planned
    - paused
    - building
    - verified
    - approved
    - committed
    - review-findings
    - triaged
    - complete
    - cancelled
  transitions:
    - from:
        status: defined
        kind: spike
      to:
        status: spiking
        kind: spike
      next: commit
    - from:
        status: paused
        kind: spike
      to:
        status: spiking
        kind: spike
      next: commit
    - from:
        status: defined
        kind: change
      to:
        status: defined
        kind: change
      next: estimate
    - from:
        status: defined
        kind: bugfix
      to:
        status: planned
        kind: bugfix
      next: distil
    - from:
        status: defined
        kind: refactor
      to:
        status: planned
        kind: refactor
      next: distil
    - from:
        status: planned
        kind: bugfix
      to:
        status: planned
        kind: bugfix
      next: distil
    - from:
        status: planned
        kind: refactor
      to:
        status: planned
        kind: refactor
      next: distil
  routes:
    - statuses:
        - defined
        - estimated
        - designed
        - planned
        - distilled
      kinds:
        - change
      when:
        - unselected
      priority: 10
    - statuses:
        - defined
        - planned
        - distilled
      kinds:
        - bugfix
        - refactor
      when:
        - unselected
      priority: 10
    - statuses:
        - defined
      kinds:
        - spike
      when:
        - always
      priority: 10
---

# Activate a change

Resolve shared record paths through `.agents/policies/control-paths.md` before using the paths in this skill.

Commence an explicitly named change using the route for its kind. Normal changes and spikes are selected; bugfixes and refactors remain non-selected.

## Session association

When activating a normal change or a standalone sidecar, record the session using `specle session register` under the spec name and current absolute worktree path. Use the actual branch, client, and any host-provided session and host identifiers; apply reservation policy first and do not invent host identifiers. A sidecar activated alongside a change uses that change's session association and retains its own reservation. Check the shared registry and report an existing association for another worktree rather than silently replacing it. Retain the session association through pause, completion and cancellation; `session clean` removes unneeded associations during worktree cleanup.

## Short operation locks

Before checking and writing or clearing the current-change selector, acquire the exclusive specs collection lock with `specle lock --specs` and any other required resources as one set. Reread the selector after acquisition and keep the lock through the selector update. Release before user decisions or long-running work; reacquire and revalidate before changing it.

Lock the named active spec and any related spec records needed for each bounded activation or resume update; use `--archive` when checking archived records. Follow `.agents/policies/locking.md` for acquisition, revalidation and release.

## Workflow

Before applying or recording a lifecycle transition, consult this skill's `lifecycle` frontmatter declaration.

After checking whether an existing selected change permits this activation, and before any recovery mutation, branch switch, selection or spec mutation, acquire or check the target reservation according to `.agents/policies/reservation.md`. If a reservation belongs to another session, request explicit user-directed takeover and recheck it under the short lock before changing ownership. Check the reservations of any sidecars whose records will be recovered before mutating them.

Before activation of an unpaused active record whose status is `cancelled`, invoke `cancel` and return. A paused spec retains its recorded status, including `cancelled`, and remains resumable. Before ordinary activation preflight or record discovery, inspect `.specle/specs/<spec-name>/.paused.json` directly. The spec and its `status.json` may be inside the protected ref, so do not require a discoverable active record before reading the pause record. For a paused normal change, check `.specle/current-change` before any recovery mutation, branch switch, rebase, ref application, or selector update. A paused change can be resumed only when there is no active change. If a change is active, report it and stop; preserve its selection and work. This check does not prevent activation of a sidecar alongside an active change. A valid marker is authoritative suspension state even though `status.json` retains its prior lifecycle status. Recovery is supported only in the primary worktree owning the configured default branch. Alternate worktrees are unsupported, and this workflow does not detect them. A change records paused sidecars in `sidecars`; each associated sidecar names its parent in `change`. The change owns its paused-sidecar list; validate that list and each named sidecar marker. When activating the change, if a status record was saved in its protected ref, inspect that saved status read-only for validation before restoring work. Each associated sidecar validates only that it names the parent, has its own numeric `first_build_at`, `stash_ref: null`, and matching `worktree`, `branch`, `pause_base`, `head`, and `phase` evidence. It neither encodes nor validates sibling sidecars. Do not consult relationship metadata to add or exclude a sidecar. The change marker may own an exact `stash_ref`; its associated sidecar markers use `null`. Before detaching or registering a sidecar, enforce the lifecycle policy limit on active sidecars; if no change is selected and another sidecar is registered, stop without mutation. If the named record is an associated sidecar, detach it before ordinary activation without reading or applying the change's ref: capture its own marker's `saved_status` and `restart_spec`; if its change remains active, remove its name from the change pause record's `sidecars` and add it to `detached_sidecars` as recovery history. Cancellation resets and unlinks associated sidecars before archiving their change. Recreate the sidecar from `restart_spec` with a fresh `defined` status: preserve its kind, creation identity and dependencies, clear first-build, activation, delivery, progress, verification, review and former-change relationship evidence. Do not overwrite separately existing work; stop for user-directed handling if it cannot be retained. Remove its old pause record only once the fresh record and any required active-change update are established, then continue ordinary named activation. Retain the change-owned ref unchanged. Malformed, stale or inconsistent internal recovery data is a user-repair condition; do not silently choose another member, branch or ref.

When resuming a standalone sidecar whose pause record has no `change`, use that sidecar’s own recorded branch and protected ref, if any. Refresh the applicable default target, rebase the recorded branch where needed, apply its exact ref, and preserve conflicts for user-directed resolution using the same rules as a change. A null ref is valid. Once recovery succeeds, remove its pause record and retired ref, register the sidecar locally and resume its unchanged lifecycle status. Do not reset it to a fresh spec.

When resuming the change itself, if its pause record has a non-null protected ref, verify that exact ref exists before attempting recovery. This check does not apply when activating a sidecar: its fresh restart must not depend on the change’s ref or status. If it is missing, resumption is unrecoverable: prominently tell the user that the previous saved work is lost. Do not silently fall back to the default-branch status or present this as a resume. Start the change again as a brand new spec through the normal definition and activation workflow, preserving unrelated files and explaining any naming conflict.

For a complete parent-owned paused-sidecar set, refresh `origin/main` for a remote delivery model, or resolve the current configured local default branch for a local model. A pause-time base is diagnostic evidence, not a frozen rebase target. Rebase every non-default context onto that current target before applying an exact recorded protected ref; a default-branch context needs no rebase. Before applying the ref, record the current state of each `detached_sidecars` spec directory, including absence and any ignored marker, and inspect the current target and local work for independently developed sidecar changes. After ref application, preserve that recorded sidecar directory state, including an intentionally absent or archived spec, rather than resurrecting an older stashed sidecar spec. Remove the detached sidecar's historical delivery link from the restored change status without changing unrelated relationships. Inspect overlaps between restored work and the separately developed sidecar even where Git reports no textual conflict. Resolve conflicts in favour of the separately developed sidecar while preserving unrelated change work; do not silently discard ambiguous work. Preserve an unresolved rebase or ref-application conflict for the user to resolve, abort, or explicitly restart; never reset, force-switch, discard, or reapply a ref. Do not overwrite any current ignored sidecar `.paused.json`. A parent with no recorded ref is a valid clean resume. Only after the change and every listed sidecar have recovered, atomically remove their markers and the retired change ref, restore `.specle/current-change` and register the recovered started sidecars without replacing any already active sidecar, then resume the recorded lifecycle action and return. A sidecar already registered without a change remains active; do not infer a relationship from the resumed change. Preserve its existing work and report any recovery obstruction without overwriting it. Do not pass a recovered change through first-activation preparation or impose a lifecycle-status allowlist. Do not partially restore a parent-owned set or change its `status.json` merely because it was paused.

1. Read `.specle/current-change` when present, the named active directory under `.specle/specs/`, its `status.json`, `.agents/policies/{lifecycle,context}.md`, and applicable `.agents/project/context.md`. Context remains optional and never blocks activation.
2. Require an explicit active directory with that exact name. Do not impose a status allowlist on a normal change; derive its next action from its recorded lifecycle. A spike may be activated from `defined` or resumed from `paused`; a `spiking` spike is already active and continues without another activation; a bugfix or refactor may be activated from `defined`, `planned`, or `distilled`. Reject archived or missing records and unsupported kinds with a clear diagnostic; use the applicable kind-specific route for other work.
3. For a spike, first offer the isolated worktree option described below and apply the user’s choice. Before modifying the spike record or selecting it, require the chosen worktree to be completely clean: no staged, unstaged or untracked files. If it is not clean, report the work and stop; never stash, discard or move it automatically. This clean-worktree requirement applies only to spikes. For a normal change or spike, check `.specle/current-change` in the worktree where the work will be performed. If it selects another active, unarchived change, stop and ask the user to resolve it regardless of its recorded status; never replace that local selection implicitly. An archived complete record with pending delivery finalisation remains resumable through `complete` and blocks replacement. An archived cancelled record is terminal and may be replaced. When the chosen worktree is separate, preserve the original worktree’s selector.
4. Before recording first activation, check the lifecycle milestone guidance in `.agents/policies/context.md`; after the durable activation update, reconcile the milestone using `activated_at`. Do not record another milestone on resume. For a normal change, write only the selected name and trailing newline to ignored `.specle/current-change` in the worktree where the work will be performed. Set `activated_at` to current Unix seconds as a JSON number when it is `null`, retain the first activation timestamp on later resumes, and write `updated_at` in the same status update. When activating a `kind: change` target, set the current chat title to `<project>: <spec-name>` if the host provides that capability. Use the current project’s name or established designation for `<project>`; if title changes are unavailable or fail, continue activation. For a spike, defer selector and tracked status writes until the investigation preparation below completes its branch and rebase operations. Activation is the sole selector writer except for complete's matching post-merge or post-push cleanup and cancel's matching terminal cleanup. Do not rename the chat for a spike, bugfix, or refactor.
5. For a normal change, invoke `explain` with `<spec-name>` after selection. Present the recorded purpose, scope, constraints, available planning artifacts, lifecycle state, and the next preparation action, then consult `.agents/policies/automation.md` and `.agents/project/automation.md`. Request confirmation and wait before pre-build planning unless a complete, unambiguous decision-gated policy sets post-activation confirmation to `not required`. Present the explanation in either case. This choice does not replace Build’s separate alignment decision.
6. For a named bugfix or refactor, preserve `.specle/current-change` even when absent. Read the abbreviated `spec.md` and any existing `tasks.md`. Reuse completed preparation, including for an already `distilled` sidecar; revisit preparation when the spec or design has changed. When preparation is needed, invoke the owning `bugfix` or `refactor` with the internal preparation-only hand-off to complete prerequisites and return here; if an already distilled sidecar needs preparation revisited, return it to `planned` first. On failure stop without marking the target ready. Once ready, check the first-activation milestone guidance immediately before updating the record. Set `activated_at` to current Unix seconds only if null, retain it on resume, set the record to `planned` if needed unless already `distilled`, and update `updated_at`. After the durable update, reconcile the activation milestone. Register the sidecar in the worktree-local registry as specified by lifecycle policy. Do not create a relationship at activation; Build creates any applicable historical delivery link when the sidecar first enters `building`. Then invoke `distil <spec-name>` if not already distilled, followed by `build <spec-name>` and return. Do not audit, stash, or move the user’s work.
7. For a spike, follow the investigation procedure below and return; do not invoke `build`.
8. For a normal change, inspect the worktree-local sidecar registry to report stale entries. Do not infer activity from other worktrees or queued records, and do not link registered sidecars before they reach their own first Build.
9. For a normal change, after the confirmation in step 5, reuse completed preparation unless its spec or design has changed and preparation needs revisiting. A pre-build revision resets the record to `defined`; treat every planning artifact as requiring reconciliation and re-run the preparation chain rather than treating existing files as complete. Validate the preparation chain in order, then immediately invoke the first missing or affected stage with the selected spec name:
   - no `estimate.md` — `estimate`;
   - no `design.md` and estimate is M/L/XL — `design`;
   - no `tasks.md` — `tasks`;
   - required artifacts exist — for a pre-Build change, invoke the next applicable preparation or Build action; for work already beyond preparation, preserve its recorded status and continue its existing lifecycle action. Never reset a later status to `planned`.
     S-sized normal changes skip design; M/L/XL changes require design before tasks and distillation. If the estimate is missing or unclear, resolve it before proceeding.
     Activation deliberately commences the selected change and invokes this stage after the explanation and any required confirmation regardless of progression mode. `build` applies its separate alignment policy before implementation.

## Spike worktree option

Use the `syncspecs` skill in preview mode for `<spec-name>` to show uncommitted inventory changes relevant to this spike before checking its committed-target prerequisite. Treat this read-only output as a signal, not proof that the definition is committed or present on the target; verify that separately. If the dry run is unavailable, report it and continue the existing prerequisite check. Recommend a separate Git worktree to isolate spike experiments from the existing worktree’s staged, unstaged and untracked work. The user may choose the current worktree instead; do not stash or move their existing work. For a separate worktree, determine the project’s configured main or delivery target branch from its delivery guidance. Compare the existing spike definition and its tracked and untracked changes with that branch using Git evidence to establish that the required definition is committed and merged into it. If the branch is unavailable, the definition is missing or differs, or the check cannot establish the prerequisite, explain what is missing and ask whether to continue. Wait for the user’s decision. A decision to continue does not make missing files available: agree on a workable existing-record route with the user before proceeding, such as working in the current worktree or explicitly transferring the definition, and do not silently copy or recreate it.

When the prerequisite is satisfied, create a `spike/<spec-name>-<uuid>` branch from the configured delivery target and use the clean chosen worktree; a separate worktree is recommended. Use a consistent compact UUID suffix and record the actual branch name. Do not require routine local or remote collision checks for UUID names. Operate on the existing spike record in that worktree, write its worktree-local selector there, and preserve the original worktree and its selection. If creation fails or the target branch, path or branch name conflicts, report the obstruction without overwriting or stashing work. Do not assume a separate agent session exists or launch one without the user’s request.

## Investigate a spike

Read the existing `spec.md` and `status.json`. If `estimate.md` is missing, invoke `estimate <spec-name>` and use its S/M/L/XL research budget. Start a new investigation from the clean configured delivery target; do not create or retain a baseline snapshot. For local-only and local-branch delivery use the configured local default branch, which need not be named `main` and need not have an upstream. For upstream delivery use the configured upstream target. On paused resumption, update the target reference where applicable and verify the paused progress records, findings, activity history and WIP reference have reached it. If delivery is pending or the record is absent or stale, report it and stop; use `complete <spec-name>` to finish progress delivery. If there is no recorded WIP, resume from that target without rebasing.

Before creating or rebasing the WIP branch, capture the exact current configured target commit hash. For recorded WIP, create a new `spike-wip/<spec-name>-<uuid>` branch from the recorded WIP commit and rebase the new branch onto that captured commit. Perform the branch switch and rebase before any tracked record or lifecycle timestamp writes. If conflicts arise, stop and allow resolution before continuing. Do not force-push over a shared WIP branch. Retain the old WIP branch while the durable spike record still refers to it; do not write the replacement branch and commit into the record until authoritative record synchronisation has finished. When the replacement is safely committed, published if shared, and its identity is durably delivered in the spike record, remove the superseded old local and remote WIP refs as applicable. If a step fails, preserve both references and report how to retry. This may defer cleanup until the next pause or final delivery; never delete the branch referenced by the last delivered record. Because the identity update itself may advance the delivery target after rebasing WIP, read the latest authoritative spike record and inventory from the target and synchronise the clean WIP worktree’s `.specle/specs/` and `.specle/archive/` records before setting the spike to `spiking`. Verify first that WIP commits do not modify those record paths; stop on conflicting or uncommitted record edits rather than overwriting them.

After branch operations and record synchronisation, check the first-activation milestone guidance immediately before the status update. Re-read the authoritative spike record, record the replacement WIP branch and commit if any, and set `spike_base_commit` to the exact target hash used for the rebase (or the initial target hash when starting without WIP). Write the selected name and trailing newline to the chosen worktree’s ignored `.specle/current-change`. Set `activated_at` only if null; on resuming `paused`, preserve the activity history and set `resumed_at` to current Unix seconds. Set the spike to `spiking` with current Unix-second `updated_at`. After the durable status update, reconcile first activation using the recorded `activated_at`; a resume is not a new activation. Conduct a bounded, conversational investigation of the brief. Experimental changes are permitted, but the spike is not a production implementation and has no build phase.

On resume, read and preserve existing partial findings, outcome and open questions; incorporate them rather than replacing prior results. Record evidence, findings and recommendations in `findings.json` with `"$schema": "specle://schemas/findings/1.0"`, `findings` and `recommendations` arrays, an `outcome` string, and `outcome_change` containing a resulting spec name or null. Write `outcome.md` in prose summarising the original brief, investigation, findings, recommendations and outcome. The status record is the sole lifecycle authority.

Identify experimental work from the clean starting checkout and the recorded WIP, and explain its relationship to the findings. Exclude the spike’s own Specle record-keeping updates (including status, estimate, findings and outcome) from experimental changes. Those records are delivered through `commit` and `complete`. When experimental changes are present, ask the user to choose whether to keep them, stash them, or restore the affected files before completion. Do not stash or restore without explicit direction. Preserve pre-existing tracked and untracked work; if the requested disposition cannot safely distinguish it from experiments, explain and ask the user how to proceed. Record the chosen disposition and any retained experimental work in `outcome.md`. If there are no experimental changes, explicitly record that clean result in `outcome.md`; no keep, stash or restore choice is needed. Once the disposition is settled and findings and outcome are recorded, leave the spike `spiking` and offer `commit` for a progress pause or final delivery. The user decides whether the investigation is finished; `commit` records final approval. Verification and review remain `not-applicable`. Do not perform delivery without the user’s explicit authorisation. If the user directs that changes remain, account for them in the outcome.

## Local sidecar stop

When the user explicitly asks to stop local work on a named sidecar, remove only that name from the worktree-local registry under lifecycle policy. This is not cancellation: preserve its durable status, relationships, selection, and files. A later activation or named build registers it again.

## Boundaries

- `define` creates planning artifacts only and does not write `.specle/current-change`.
- Do not commit or make external writes. Experimental spike work is handled as described above.
- Preserve all unrelated changes and status records.

## Next

- The next planning or build stage is invoked by activation.
