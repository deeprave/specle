---
name: activate
specle_group: Planning
requires:
  - estimate
  - design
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
    - defined
    - estimated
    - designed
    - planned
    - spiking
  transitions:
    - from:
        status: defined
        kind: spike
      to:
        status: spiking
        kind: spike
      next: activate
    - from:
        status: spiking
        kind: spike
      to:
        status: approved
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
      next: build
    - from:
        status: defined
        kind: refactor
      to:
        status: planned
        kind: refactor
      next: build
    - from:
        status: planned
        kind: bugfix
      to:
        status: planned
        kind: bugfix
      next: build
    - from:
        status: planned
        kind: refactor
      to:
        status: planned
        kind: refactor
      next: build
---

# Activate a change

Commence an explicitly named change using the route for its kind. Normal changes and spikes are selected; bugfixes and refactors remain non-selected.

## Workflow

Before applying or recording a lifecycle transition, consult this skill's `lifecycle` frontmatter declaration.

1. Read `.specle/current-change` when present, the named active directory under `.specle/specs/`, its `status.json`, `.agents/policies/{lifecycle,context}.md`, and applicable `.agents/project/context.md`. Context remains optional and never blocks activation.
2. Require an explicit active directory with that exact name. A normal change may be activated from `defined`, `estimated`, `designed`, or `planned`; a spike may be activated from `defined` or resumed from `spiking`; a bugfix or refactor may be activated from `defined` or `planned`. Reject archived, missing, terminal, ineligible, and unsupported kinds with a clear diagnostic.
3. For a spike, first offer the isolated worktree option described below and apply the user’s choice. For a normal change or spike, check `.specle/current-change` in the worktree where the work will be performed. If it selects another change that is not terminal, stop and ask the user to resolve it; never replace that local selection implicitly. An archived complete record with pending delivery finalisation remains resumable through `complete` and blocks replacement. An archived cancelled record is terminal and may be replaced. When the chosen worktree is separate, preserve the original worktree’s selector.
4. For a normal change or spike, write only the selected name and trailing newline to ignored `.specle/current-change` in the worktree where the work will be performed. Set `activated_at` to current Unix seconds as a JSON number when it is `null`, retain the first activation timestamp on later resumes, and write `updated_at` in the same status update. Activation is the sole selector writer except for complete's matching post-merge or post-push cleanup and cancel's matching terminal cleanup. When activating a `kind: change` target, set the current chat title to the spec name if the host provides that capability. Do not rename the chat for a spike, bugfix, or refactor. If the capability is unavailable or fails, continue activation.
5. For a named bugfix or refactor, preserve `.specle/current-change` even when absent. Read the abbreviated `spec.md` and any existing `tasks.md`; invoke the owning `bugfix` or `refactor` with the internal preparation-only hand-off to complete missing prerequisites and return here. On failure stop without marking the target ready. Once ready, set the record to `planned` if needed and update `updated_at`. Register the sidecar in the worktree-local registry as specified by lifecycle policy. If a normal change is selected, automatically link the pair using the procedure below before proceeding; then invoke `build <spec-name>` and return. Do not audit, stash, or move the user’s work.
6. For a spike, follow the investigation procedure below and return; do not invoke `build`.
7. For a normal change, inspect the worktree-local sidecar registry. For each valid unlinked active sidecar, automatically link the pair using the procedure below before continuing. Report stale entries and do not infer activity from other worktrees or queued records.
8. For a normal change, validate the preparation chain in order, then immediately invoke the first missing stage with the selected spec name:
   - no `estimate.md` — `estimate`;
   - no `design.md` and estimate is M/L/XL — `design`;
   - no `tasks.md` — `tasks`;
   - required artifacts exist — set `status` to `planned` if it is not already planned, then invoke `build`.
   S-sized normal changes skip design; M/L/XL changes require design before tasks. If the estimate is missing or unclear, resolve it before proceeding.
   Activation deliberately commences the selected change and invokes this stage regardless of manual or decision-gated progression policy. `build` owns the sole confirmation boundary before implementation.

## Spike worktree option

Recommend a separate Git worktree to isolate spike experiments from the existing worktree’s staged, unstaged and untracked work. The user may choose the current worktree instead; do not stash or move their existing work. For a separate worktree, determine the project’s configured main or delivery target branch from its delivery guidance. Compare the existing spike definition and its tracked and untracked changes with that branch using Git evidence to establish that the required definition is committed and merged into it. If the branch is unavailable, the definition is missing or differs, or the check cannot establish the prerequisite, explain what is missing and ask whether to continue. Wait for the user’s decision. A decision to continue does not make missing files available: agree on a workable existing-record route with the user before proceeding, such as working in the current worktree or explicitly transferring the definition, and do not silently copy or recreate it.

When the prerequisite is satisfied and the user chooses isolation, create a separate worktree and a branch from the configured main branch, using the project’s branch policy; `spike/<spec-name>` is a suitable conventional name when supported. Operate on the existing spike record in that worktree, write its worktree-local selector there, and preserve the original worktree and its selection. If creation fails or the target branch, path or branch name conflicts, report the obstruction without overwriting or stashing work. Do not assume a separate agent session exists or launch one without the user’s request.

## Investigate a spike

Read the existing `spec.md` and `status.json`. If `estimate.md` is missing, invoke `estimate <spec-name>` and use its S/M/L/XL research budget. Before investigation, capture and retain a worktree-local baseline, including tracked staged and unstaged differences and the contents of untracked files, so existing work can be distinguished and preserved across interruptions. On resume, reuse the original baseline rather than replacing it with the current worktree. Keep baseline material out of committed artifacts and remove it after the disposition is settled. Set the spike to `spiking` with current Unix-second `updated_at` and conduct a bounded, conversational investigation of the brief. Experimental changes are permitted, but the spike is not a production implementation and has no build phase.

Record evidence, findings and recommendations in `findings.json` with `"$schema": "specle://schemas/findings/1.0"`, `findings` and `recommendations` arrays, an `outcome` string, and `outcome_change` containing a resulting spec name or null. Write `outcome.md` in prose summarising the original brief, investigation, findings, recommendations and outcome. The status record is the sole lifecycle authority.

Compare the worktree with the baseline and explain experimental changes and their relationship to the findings. Exclude the spike’s own Specle record-keeping updates (including status, estimate, findings and outcome) and temporary baseline material from experimental changes; preserve any pre-existing work in those files. Those records are delivered through `commit` and `complete`. When experimental changes are present, ask the user to choose whether to keep them, stash them, or restore the affected files before completion. Do not stash or restore without explicit direction. Preserve pre-existing tracked and untracked work; if the requested disposition cannot safely distinguish it from experiments, explain and ask the user how to proceed. Record the chosen disposition and any retained experimental work in `outcome.md`. If the comparison finds no experimental changes, explicitly record that clean result in `outcome.md`; no keep, stash or restore choice is needed. Once the disposition is settled and findings and outcome are recorded, set status to `approved` and update `updated_at`; verification and review remain `not-applicable`. Report that the records are ready for `commit`; do not perform delivery without the user’s explicit authorisation. If the user directs that changes remain, account for them in the outcome.

## Link concurrent work

For each eligible concurrently active parent/sidecar pair, automatically establish its reciprocal joint-delivery relationship without a prompt. Re-read both status records, validate kinds and existing relationships, and update the pair in a recoverable way as required by lifecycle policy. A matching pair is a no-op; report conflicts without overwriting or leaving half a pair. Do not audit which code the user includes in a delivery or automatically stash or move work. Completion determines whether links remain after together or separate delivery.

## Local sidecar stop

When the user explicitly asks to stop local work on a named sidecar, remove only that name from the worktree-local registry under lifecycle policy. This is not cancellation: preserve its durable status, relationships, selection, and files. A later activation or named build registers it again.

## Boundaries

- `define` creates planning artifacts only and does not write `.specle/current-change`.
- Do not commit or make external writes. Experimental spike work is handled as described above.
- Preserve all unrelated changes and status records.

## Next

- The next planning or build stage is invoked by activation.
