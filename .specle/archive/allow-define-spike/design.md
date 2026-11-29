# Design: Allow define spike

## Overview

`define` creates an unselected spike brief at `defined`. `estimate` records its T-shirt research effort without moving it into normal change planning statuses. `activate` selects the existing spike, obtains an estimate if needed, conducts the bounded investigation and prepares that same record for delivery through commit and complete. Retire the standalone `spike` skill and update the managed inventory and next-action reporting accordingly.

## Artifacts and lifecycle

- `spec.md`: readable question, or discovery/clarification objective; assumptions; optional hypothesis; and likely risks.
- `estimate.md`: effort in the established S/M/L/XL T-shirt format used by other specs.
- `status.json`: standard versioned spec status with the permitted spike lifecycle; no second status in findings.
- `findings.json`: investigation output, including findings, recommendations and outcome; retain the existing `outcome_change` reference for a resulting spec, while adapting the schema to remove inputs and duplicated status. Record the outcome in a clear result field.
- `outcome.md`: human-readable summary of the original brief and investigation outputs.

Use the existing `findings/1.0` identifier without a version bump, as directed for this unreleased project. Update `define`, `estimate`, `activate`, `summary`, `explain`, lifecycle guidance, schema consumers and documentation together; remove the obsolete `spike` skill. Existing archived records are historical; do not rewrite them. Align validation with the selected representation without inventing a migration framework.

## Investigation and experimental work

Spikes have no `build` phase: activation conducts a bounded, conversational investigation rather than producing a production implementation. Require a completely clean worktree before spike activation, including no untracked files, and start a new investigation from the clean configured default branch. Do not store a baseline snapshot. Other spec kinds retain their existing activation behaviour. Treat Specle records separately from experimental work, and ask the user how to handle experimental changes before delivery; never stash or restore without explicit direction.

## Optional isolated worktree

At spike activation, recommend but do not require a separate worktree. Before entering the isolated route, establish from Git evidence whether the spike definition is committed and merged into the project's configured delivery target. If it is not, explain that a fresh worktree may not contain the definition and ask whether to continue; do not stash, overwrite, or silently transfer user work. Work in the existing context remains an option, subject to the user's decision. Select the target worktree before checking its worktree-local selector; another selected spec in the original worktree does not block an isolated spike. Preserve the existing worktree and avoid creating a replacement spike. Project branch-prefix guidance remains flexible and explicitly lists `spike`, `docs` and `release` as standard options. This work does not depend on the future `specle sync` command.

When no experimental worktree changes are found, record that result in `outcome.md`; otherwise record the user's selected disposition and any retained experiments. On resumption, require a clean worktree and rebase the recorded WIP branch onto the current configured delivery target, stopping on conflicts for resolution. Create a fresh UUID-named WIP branch from the recorded WIP and rebase that replacement. Publish the replacement and durably record its identity before removing the old branch, so handoff references never point to a deleted branch. Do not force-push over a shared WIP ref.

## Failure handling and verification

Do not activate or research during definition. Preserve the current selection; allow optional questions and hypotheses. During activation use the existing spec, and report missing prerequisites rather than creating a replacement. Check the output schema with representative results, and exercise lifecycle, worktree handling and reporting behaviour using project quality gates. Agent-driven execution is a separate limitation unless actually exercised.

## Delivery of spike records

Exclude Specle record-keeping updates from the experimental worktree comparison while preserving any pre-existing changes to those files. After investigation and experimental disposition, route the spike through the configured commit and completion workflows, including archiving and committing the resulting archive and lifecycle updates. Update lifecycle states, next-action reporting, validation and delivery skills coherently so spikes can use this path without entering build or implementation verification.

## Pausing and contributor handoff

`commit` distinguishes a progress pause from final delivery: a pause preserves partial findings and open questions, records `paused` status, appends a completed `spike_activity` start/stop period, and updates `paused_at`; `complete` then delivers the isolated progress records without archiving. Once those records reach the configured delivery target, `activate` resumes the paused record as `spiking`, updates `resumed_at` and incorporates prior findings. An already `spiking` investigation continues directly; it is not reactivated. Initial activity starts at activation; later activity starts at resume. Close the final activity period when the investigation finishes. Activity entries may carry optional branch and created-spec context, without requiring extra metadata. Allow `commit` to retry an incomplete paused progress commit or push without reopening investigation or duplicating an activity entry. Restrict `paused` status and its next action to spikes. The latest timestamps remain accessible independently of history. Implement these extensions in the existing unreleased status schema without changing its version.

For retained experimental commits, use a distinct UUID-suffixed `spike-wip/<spec-name>-<uuid>` branch without a delivery PR; commit and push it first when sharing, then record its branch, commit and remote in the spike record before `complete` creates the isolated progress commit for spike and related spec records. For local delivery, `complete` merges the record branch to the configured default branch; for PR delivery, it pushes the isolated branch, opens or updates the PR and requests auto-merge. Keep the spike `paused` and do not archive it; resume incomplete delivery idempotently and wait for records on the configured delivery target before rebasing WIP. Preserve uncommitted work and keep experimental commits outside spec-record delivery unless explicitly authorised. Record enough handoff context for contributors to coordinate without a concurrency lock. `activate` owns investigation and resumption; `commit` owns both the explicit pause commit and final record delivery, and final approval follows the user's decision that the investigation is finished.

Limit the estimate lifecycle transition to normal changes and tailor the estimate output to the kind. Correct the spike test fixture to represent `not-applicable` verification and use awaited AnyIO paths for its async filesystem calls, without adding extra status validation.

## Branch identity and validation

Use `spike/<spec-name>-<uuid>` and `spike-wip/<spec-name>-<uuid>` with consistent compact UUID suffixes for new branches; record actual WIP and progress-delivery identities and reuse them on retries. Do not require routine collision checks for UUIDs. WIP is optional when no experimental changes are retained. Use the configured default branch for local models and the configured upstream target for upstream models. At final completion, remove a local spike branch with no unique commits relative to its configured base; pausing never triggers that cleanup.

Verification and review must exercise this sequence in a disposable Git repository, including repeated pause and resume, WIP rebasing, durable reference updates before cleanup, interruption or conflict handling, and inspection of local and remote refs for stranded branches. The preliminary trial showed that deleting the old WIP ref before publishing the replacement identity leaves the paused record stale; verification must cover that case.

## Rebase and record-branch ordering

Capture the configured delivery-target commit before creating the replacement WIP branch from the recorded WIP. Rebase that branch onto the captured commit and resolve conflicts before changing tracked status or writing any other record. Synchronise authoritative spec and archive records, then record the new WIP branch and commit, update `resumed_at` and enter `spiking`. Retain the captured target commit for the next isolated progress-record branch; create it from that commit rather than the WIP tip, so earlier and current experimental commits remain excluded even if the target advances. The configured delivery process handles subsequent target changes and conflicts. A local merge runs in the worktree owning the target branch or reports the obstruction without moving user work.
