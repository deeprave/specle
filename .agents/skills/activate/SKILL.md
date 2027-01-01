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
description: >-
  Commence a named change using the workflow appropriate to its kind.
usage: >-
  Use with a named change, release, docs change, spike, bugfix, or refactor to begin or resume its applicable workflow.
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
        status: planned
        kind: docs
      to:
        status: planned
        kind: docs
      next: build
    - from:
        status: defined
        kind: docs
      to:
        status: planned
        kind: docs
      next: build
    - from:
        status: defined
        kind: release
      to:
        status: defined
        kind: release
      next: build
    - from:
        status: defined
        kind: spike
      to:
        status: spiking
        kind: spike
      next: complete
    - from:
        status: paused
        kind: spike
      to:
        status: spiking
        kind: spike
      next: complete
    - from:
        status: defined
        kind: feature
      to:
        status: defined
        kind: feature
      next: estimate
    - from:
        status: defined
        kind: tooling
      to:
        status: defined
        kind: tooling
      next: estimate
    - from:
        status: defined
        kind: chore
      to:
        status: defined
        kind: chore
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
        - feature
        - tooling
        - chore
        - release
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
        - docs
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

Use the `control-directory` workflow before accessing Specle records.

Commence an explicitly named change using the route for its kind. Normal changes, releases and spikes are selected; bugfixes, refactors and docs remain non-selected sidecars.

A spike and active sidecars are mutually exclusive in a worktree. Before activating a spike, inspect the local sidecar registry under the selector and affected-change locks; if any active sidecar is registered, stop before changing anything. Before activating a sidecar, check the local selector under those locks; if a spike is selected, stop before recovery or registration. Preserve the existing selection, registry and work; the user may explicitly stop or pause existing work first.

## Session association

When activating a normal change or a standalone sidecar, record the session using `specle session register` under the change name and current absolute worktree path. Release change operation locks before registration, which coordinates shared ownership itself. Supply the registered project name from `specle project current` and the actual branch. Use the `reservation` workflow to establish the Specle session identity before applying reservation policy; use the same identity for registration and do not invent client identifiers. A sidecar activated alongside a change uses that change's session association and retains its own reservation. Check the shared registry and report an existing association for another worktree rather than silently replacing it. Retain the session association through pause and cancellation; `session clean` removes it after completion releases the worktree, including an open-PR hand-off.

When the user explicitly requests joint delivery of an existing sidecar that has entered Build with the selected normal change, re-read both records and establish the reciprocal historical relationship as one recoverable update under lifecycle policy. Do not infer this request from activation or overwrite a conflicting relationship; an unbuilt sidecar is linked only when it first enters Build.

## Short operation locks

Use the `reservation` workflow for applicable reservation checks and updates; preserve the specific boundaries below.

Before checking and writing or clearing the current-change selector, acquire the exclusive changes collection lock with `specle lock --changes` and any other required resources as one set. Reread the selector after acquisition and keep the lock through the selector update. Release before user decisions or long-running work; reacquire and revalidate before changing it.

Lock the named active change and any related change records needed for each bounded activation or resume update; use `--archive` when checking archived records. Use the `operation-locks` workflow.

## Workflow

When detaching a paused docs sidecar from its parent, restore its captured `restart_requirements` as `requirements.md` and, when present, `restart_acceptance` as `acceptance.md`, along with `restart_spec` before removing its pause record. Reset the restored acceptance checkboxes for the fresh start. If the requirements are missing or inconsistent, stop for user-directed repair without discarding recovery data.

Use the `milestones` workflow for any lifecycle milestone recorded by this skill.

Apply the lifecycle policy when recording a transition.

After checking whether an existing selected change permits this activation, and before any recovery mutation, branch switch, selection or change mutation, acquire or check the target reservation according to `.agents/policies/reservation.md`. If a reservation belongs to another session, request explicit user-directed takeover and recheck it under the short lock before changing ownership. Check the reservations of any sidecars whose records will be recovered before mutating them.

Before activation or pause recovery, inspect the named active change for `.completed.json`. If it exists, the change is finally closed: stop without activating or changing it.

Before activation of an unpaused active record whose status is `cancelled`, invoke `cancel` and return. A paused change retains its recorded status, including `cancelled`, and remains resumable. Before ordinary activation preflight or record discovery, inspect `.specle/changes/<change-name>/.paused.json` directly. The change and its `status.json` may be inside the protected ref, so do not require a discoverable active record before reading the pause record. For a paused primary change, check `.specle/current-change` before any recovery mutation, branch switch, rebase, ref application, or selector update. A paused change can be resumed only when there is no active change. If a change is active, report it and stop; preserve its selection and work. This check does not prevent activation of a sidecar alongside an active change. A valid marker is authoritative suspension state even though `status.json` retains its prior lifecycle status. Recovery is supported only in the primary worktree owning the configured default branch. Alternate worktrees are unsupported, and this workflow does not detect them. A change records paused sidecars in `sidecars`; each associated sidecar names its parent in `change`. The change owns its paused-sidecar list; validate that list and each named sidecar marker. When activating the change, if a status record was saved in its protected ref, inspect that saved status read-only for validation before restoring work. Each associated sidecar validates only that it names the parent, has its own numeric `first_build_at`, `stash_ref: null`, and matching `worktree`, `branch`, `pause_base`, `head`, and `phase` evidence. It neither encodes nor validates sibling sidecars. Do not consult relationship metadata to add or exclude a sidecar. The change marker may own an exact `stash_ref`; its associated sidecar markers use `null`. Before detaching or registering a sidecar, enforce the lifecycle policy limit on active sidecars; if no change is selected and another sidecar is registered, stop without mutation. If the named record is an associated sidecar, detach it before ordinary activation without reading or applying the change's ref: capture its own marker's `saved_status` and `restart_spec`; before changing its pause record or the parent link, use the `capability-merge` workflow in cancel mode to remove the sidecar's old pending capability sections for this fresh restart. This cleanup does not cancel the sidecar. If it fails, retain the pause records, links and recoverable preimages and stop. If its change remains active, remove its name from the change pause record's `sidecars` and add it to `detached_sidecars` as recovery history. Cancellation resets and unlinks associated sidecars before archiving their change. Recreate the sidecar from `restart_spec` with a fresh `defined` status: preserve its kind, creation identity and dependencies, clear first-build, activation, delivery, progress, verification, review and former-change relationship evidence. Do not overwrite separately existing work; stop for user-directed handling if it cannot be retained. Remove its old pause record only once the fresh record and any required active-change update are established, then continue ordinary named activation. Retain the change-owned ref unchanged. Malformed, stale or inconsistent internal recovery data is a user-repair condition; do not silently choose another member, branch or ref.

When resuming a standalone sidecar whose pause record has no `change`, use that sidecar’s own recorded branch and protected ref, if any. Refresh the applicable default target, rebase the recorded branch where needed, apply its exact ref, and preserve conflicts for user-directed resolution using the same rules as a change. A null ref is valid. Once recovery succeeds, remove its pause record and retired ref, register the sidecar locally and resume its unchanged lifecycle status. If that status is `complete`, continue to the completed-change follow-up procedure below. Do not reset it to a fresh change.

When resuming the change itself, if its pause record has a non-null protected ref, verify that exact ref exists before attempting recovery. This check does not apply when activating a sidecar: its fresh restart must not depend on the change’s ref or status. If it is missing, resumption is unrecoverable: prominently tell the user that the previous saved work is lost. Do not silently fall back to the default-branch status or present this as a resume. Start the change again as a brand new change through the normal definition and activation workflow, preserving unrelated files and explaining any naming conflict.

For a complete parent-owned paused-sidecar set, refresh `origin/main` for a remote delivery model, or resolve the current configured local default branch for a local model. A pause-time base is diagnostic evidence, not a frozen rebase target. Rebase every non-default context onto that current target before applying an exact recorded protected ref; a default-branch context needs no rebase. Before applying the ref, record the current state of each `detached_sidecars` change directory, including absence and any ignored marker, and inspect the current target and local work for independently developed sidecar changes. After ref application, preserve that recorded sidecar directory state, including an intentionally absent or archived change, rather than resurrecting an older stashed sidecar change. Remove the detached sidecar's historical delivery link from the restored change status without changing unrelated relationships. Inspect overlaps between restored work and the separately developed sidecar even where Git reports no textual conflict. Resolve conflicts in favour of the separately developed sidecar while preserving unrelated change work; do not silently discard ambiguous work. Preserve an unresolved rebase or ref-application conflict for the user to resolve, abort, or explicitly restart; never reset, force-switch, discard, or reapply a ref. Do not overwrite any current ignored sidecar `.paused.json`. A parent with no recorded ref is a valid clean resume. Only after the change and every listed sidecar have recovered, atomically remove their markers and the retired change ref, restore `.specle/current-change` and register the recovered started sidecars without replacing any already active sidecar, then resume the recorded lifecycle action, except for the completed-change follow-up described below. A sidecar already registered without a change remains active; do not infer a relationship from the resumed change. Preserve its existing work and report any recovery obstruction without overwriting it. Do not pass a recovered change through first-activation preparation or impose a lifecycle-status allowlist. If its recovered status is `complete` and `.completed.json` is absent, continue to the completed-change follow-up procedure below rather than returning to ordinary completion. Do not partially restore a parent-owned set or change its `status.json` merely because it was paused.

If a pause marker has `pending_renames`, before switching branches or rebasing use the `change-checkout` workflow where needed to preserve both former and current change paths and affected capability files. Instead of applying the protected ref directly, run `specle recover-renames --apply <change-name>` after checkout preparation. It checks former paths, applies the exact ref under coordination, moves restored records to their registered names, and updates live references. Apply the same procedure for a standalone sidecar. If a former path is in use, stop before applying the ref and preserve the unrelated work. If ref application is interrupted or fails, `rename_recovery: applying` records that its outcome needs inspection; preserve the marker, ref, work and any Git conflict for user-directed resolution. Once the user has resolved the application and confirms it has been applied, use `specle recover-renames --applied <change-name>`. If `rename_recovery` is `applied`, retry with `--applied` without reapplying the ref. If either retry reports ambiguous former paths, saved deletions or another change's saved record, inspect them with the user and add `--confirm-path-ownership` only after the user confirms each belongs to the same change as its rename destination and each existing path contains solely work restored by that ref; preserve unrelated records. If the state is `complete`, do not apply the ref or repeat rename recovery. Do not remove recovery evidence until this step succeeds.

When explicitly activating an unarchived `complete` change without `.completed.json` for follow-up, first perform any required pause recovery above. The original PR may be open, merged or closed; retain its delivery evidence and report its actual state without treating an unmerged or closed PR as merged. Preserve the recorded `complete` status on activation. For a primary change, check that no other primary change is selected. A separately delivered sidecar preserves any active primary selection; when its work requires a different checkout, use a suitable separate worktree or report the obstruction rather than switching an active primary's branch. Sidecars delivered jointly with a parent follow the parent delivery.

Select or register the appropriate target under the normal selector, reservation and session safeguards. For review follow-up, invoke `triage`; do not run ordinary first-activation preparation or automatically complete the change again. When follow-up work is required, choose its base and target case by case from the actual dependency and delivery policy, asking the user when unclear. Prepare a fresh local delivery branch before implementation; `commit` delivers it in a separate PR. Preserve earlier delivery evidence. Use the `change-checkout` workflow if an affected record or capability file obstructs a checkout update; preserve unrelated work and report conflicts without discarding it. Return after handing off to triage; do not continue into first-activation preparation.

After the final-closure, pause-recovery and completed-follow-up procedures above, apply the following kind-specific preparation only when ordinary activation remains applicable.

For a `release`, apply the normal selected-change reservation, selection, session, explanation, recovery and confirmation safeguards. After explanation, require its story, minimal requirements and release tasks, then proceed to `build <change-name>` without requiring an estimate, design or capability proposal. Preserve later recorded lifecycle status on resume.

For a named `docs` sidecar, apply the same reservation, local registry, session and recovery rules as other sidecars while preserving `current-change`. Require its story and requirements, but not a detailed task plan. Register it, record first activation and `planned` when applicable, then invoke `build <change-name>`. Do not establish a relationship until its first Build. These kind-specific rules take precedence over the normal-change and sidecar preparation chains below.

1. Read `.specle/current-change` when present, the named active directory under `.specle/changes/`, its `status.json`, `.agents/policies/{lifecycle,context}.md`, and applicable `.agents/project/context.md`. Context remains optional and never blocks activation.
2. Require an explicit active directory with that exact name. Do not impose a status allowlist on a normal change or release; derive its next action from its recorded lifecycle. A spike may be activated from `defined` or resumed from `paused`; a `spiking` spike is already active and continues without another activation; a bugfix, refactor, or docs sidecar may be activated from `defined`, `planned`, or `distilled`. Reject archived or missing records and unsupported kinds with a clear diagnostic; use the applicable kind-specific route for other work.
3. For a spike, first offer the isolated worktree option described below and apply the user’s choice. Before modifying the spike record or selecting it, require the chosen worktree to be completely clean: no staged, unstaged or untracked files. If it is not clean, report the work and stop; never stash, discard or move it automatically. This clean-worktree requirement applies only to spikes. For a primary change or spike, check `.specle/current-change` in the worktree where the work will be performed. If it selects another active, unarchived change, stop and ask the user to resolve it regardless of its kind or recorded status; never replace that local selection implicitly. An archived complete record with pending delivery finalisation remains resumable through `complete` and blocks replacement. An archived cancelled record is terminal and may be replaced. When the chosen worktree is separate, preserve the original worktree’s selector.
4. Before recording first activation, check the lifecycle milestone guidance in `.agents/policies/context.md`; after the durable activation update, reconcile the milestone using `activated_at`. Do not record another milestone on resume. For a primary change, write only the selected name and trailing newline to ignored `.specle/current-change` in the worktree where the work will be performed. Preserve its recorded kind. Set `activated_at` to current Unix seconds as a JSON number when it is `null`, retain the first activation timestamp on later resumes, and write `updated_at` in the same status update. When activating a primary change, set the current chat title to `<project>: <change-name>` if the host provides that capability. Use the current project’s name or established designation for `<project>`; if title changes are unavailable or fail, continue activation. For a spike, defer selector and tracked status writes until the investigation preparation below completes its branch and rebase operations. Activation is the sole selector writer except for complete's matching selection cleanup and cancel's matching terminal cleanup. Do not rename the chat for a spike, bugfix, refactor, or docs sidecar.
5. For a primary change, invoke `explain` with `<change-name>` after selection. Present the recorded purpose, scope, constraints, available planning artifacts, lifecycle state, and the next preparation action, then consult `.agents/policies/automation.md` and `.agents/project/automation.md`. Request confirmation and wait before pre-build planning unless a complete, unambiguous decision-gated policy sets post-activation confirmation to `not required`. Present the explanation in either case. This choice does not replace Build’s separate alignment decision.
6. For a named bugfix or refactor, preserve `.specle/current-change` even when absent. Read the abbreviated `story.md` and any existing `tasks.md`. Reuse completed preparation, including for an already `distilled` sidecar; revisit preparation when the story or design has changed. When preparation is needed, use the `sidecar-preparation` workflow to complete prerequisites and return here; if an already distilled sidecar needs preparation revisited, return it to `planned` first. On failure stop without marking the target ready. Once ready, check the first-activation milestone guidance immediately before updating the record. Set `activated_at` to current Unix seconds only if null, retain it on resume, set the record to `planned` if needed unless already `distilled`, and update `updated_at`. After the durable update, reconcile the activation milestone. Register the sidecar in the worktree-local registry as specified by lifecycle policy. Do not infer a relationship from activation; Build creates any applicable historical delivery link when the sidecar first enters `building`, and the explicit joint-delivery case above applies only to a sidecar that has already entered Build. Then invoke `distil <change-name>` if not already distilled, followed by `build <change-name>` and return. Do not audit, stash, or move the user’s work.
7. For a spike, follow the investigation procedure below and return; do not invoke `build`.
8. For a primary change, inspect the worktree-local sidecar registry to report stale entries. Do not infer activity from other worktrees or queued records, and do not link registered sidecars before they reach their own first Build.
9. For a normal change, after the confirmation in step 5, reuse completed preparation unless its story or design has changed and preparation needs revisiting. A pre-build revision resets the record to `defined`; treat every planning artifact as requiring reconciliation and re-run the preparation chain rather than treating existing files as complete. Validate the preparation chain in order, then immediately invoke the first missing or affected stage with the selected change name:
   - no `estimate.md` — `estimate`;
   - no `design.md` and estimate is M/L/XL — `design`;
   - no `tasks.md` — `tasks`;
   - required artifacts exist — for a pre-Build change, invoke the next applicable preparation or Build action; for work already beyond preparation, preserve its recorded status and continue its existing lifecycle action. Never reset a later status to `planned`.
     S-sized normal changes skip design; M/L/XL changes require design before tasks and distillation. If the estimate is missing or unclear, resolve it before proceeding.
     Activation deliberately commences the selected change and invokes this stage after the explanation and any required confirmation regardless of progression mode. `build` applies its separate alignment policy before implementation.

## Investigate a spike

Read the spike's change and status. If its estimate is missing, invoke `estimate <change-name>` and use the research budget. Investigate in the current worktree or an explicitly chosen separate session, preserving existing work. Record findings and outcome in the spike; any resulting implementation should be described in a new change or bugfix. Experimental work is not a project delivery and must not be committed as a spike outcome.

On first activation, set `activated_at` and `updated_at`, select the spike in the worktree and set its status to `spiking`; on resumption preserve history and set `resumed_at`. Record the first activation milestone under the context policy. If the user pauses the investigation, preserve its findings and experimental work as directed, set `paused` and the activity timestamps, and leave its records for `sync`. When the investigation is finished, use `complete` to finalise the spike record; `sync` handles record delivery and archival. Do not stash or discard experiments without explicit user direction.

## Local sidecar stop

When the user explicitly asks to stop local work on a named sidecar, remove only that name from the worktree-local registry under lifecycle policy. This is not cancellation: preserve its durable status, relationships, selection, and files. A later activation or named build registers it again.

## Boundaries

- `define` creates planning artifacts only and does not write `.specle/current-change`.
- Do not commit or make external writes. Experimental spike work is handled as described above.
- Preserve all unrelated changes and status records.

## Next

- The next planning or build stage is invoked by activation.
