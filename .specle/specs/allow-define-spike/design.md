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

Spikes have no `build` phase: activation conducts a bounded, conversational investigation rather than producing a production implementation. Capture the worktree baseline before research, including existing tracked and untracked work. Experiments may change the worktree; identify those changes at the end and explain their relationship to the findings. Before delivery, ask the user whether to keep them for follow-up, stash them, or restore affected files. Do not perform stash or restore without explicit direction; preserve pre-existing work, and record the disposition and retained experimental work in `outcome.md`. A clean starting worktree may be restored when directed; a dirty baseline must not be discarded.

## Optional isolated worktree

At spike activation, recommend but do not require a separate worktree. Before entering the isolated route, establish from Git evidence whether the spike definition is committed and merged into the project's configured main branch. If it is not, explain that a fresh worktree may not contain the definition and ask whether to continue; do not stash, overwrite, or silently transfer user work. Work in the existing context remains an option, subject to the user's decision. Select the target worktree before checking its worktree-local selector; another selected spec in the original worktree does not block an isolated spike. Preserve the existing worktree and avoid creating a replacement spike. Project branch-prefix guidance remains flexible and explicitly lists `spike`, `docs` and `release` as standard options. This work does not depend on the future `specle sync` command.

When no experimental worktree changes are found, record that result in `outcome.md`; otherwise record the user's selected disposition and any retained experiments.

## Failure handling and verification

Do not activate or research during definition. Preserve the current selection; allow optional questions and hypotheses. During activation use the existing spec, and report missing prerequisites rather than creating a replacement. Check the output schema with representative results, and exercise lifecycle, worktree handling and reporting behaviour using project quality gates. Agent-driven execution is a separate limitation unless actually exercised.

## Delivery of spike records

Exclude Specle record-keeping updates from the experimental worktree comparison while preserving any pre-existing changes to those files. After investigation and experimental disposition, route the spike through the configured commit and completion workflows, including archiving and committing the resulting archive and lifecycle updates. Update lifecycle states, next-action reporting, validation and delivery skills coherently so spikes can use this path without entering build or implementation verification.
