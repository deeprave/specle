# Allow define spike

## Problem

`define` creates change, bugfix and refactor specs, while `spike` currently both defines and conducts an investigation. Its creation instructions also appear in the same workflow that activation invokes for an existing spike, leaving the two entry paths unclear.

## Goal

Extend `define` to create an unselected `kind: spike` spec at `defined`. Retire the standalone `spike` skill. Make `activate` commence and conduct the existing spike, taking over investigation; extend `estimate` to handle spike research effort.

## Spike artifacts

`spec.md` is the prose investigation brief: question when there is one, otherwise what to discover or clarify; assumptions, any hypothesis to prove, and likely risks. `estimate.md` holds the T-shirt effort size, and `status.json` is the lifecycle authority with spike-appropriate statuses.

`findings.json` is the product of the investigation, containing findings, recommendations and outcome rather than definition inputs. `outcome.md` summarises the inputs and outputs in regular prose. Retain a way to link any resulting spec. Remove moved inputs from the existing findings schema and update its consumers without bumping its version.

## Boundaries and verification

This is independent future work; the current rename migration limits `define` to change, bugfix and refactor. Preserve the selected normal spec during definition and use a bounded, conversational investigation rather than a build phase. Experiments may modify the worktree, but are not production delivery. Audit activation, lifecycle guidance, skill inventories, status and relevant validation. Verify creating a defined spike does not commence it, and activating an existing spike conducts the investigation without creating another record. Do not bump any API or schema version without explicit user authorisation and justification.

## Experimental work

Record the worktree baseline before research. Before delivery, identify and account for experimental changes and ask the user whether to keep them for follow-up, stash them, or restore affected files. Do not stash or restore without user direction; preserve pre-existing work and record the chosen disposition and any retained experiments in `outcome.md`.

## Isolated spike work

Recommend a separate worktree to isolate spike experiments from existing tracked and untracked work. Before using the isolated route, check whether the spike definition is committed and merged into the project's configured main branch. If it is not, explain the consequence and ask the user whether to continue. Choose the worktree before checking its selector, allowing another spec to remain selected in the original worktree. Do not automatically stash or move existing work, or assume uncommitted files are present in the new worktree. Branch-prefix guidance should remain flexible and explicitly include `spike`, `docs` and `release` as standard options. If no experimental changes are produced, record that clean outcome in `outcome.md`.

## Spike record delivery

Specle record-keeping changes, including the spike’s own artifacts and lifecycle records, are not experimental work. Preserve pre-existing changes to those records. Deliver spike records through the configured commit and completion workflows, including archival and the commit of archive and lifecycle updates.
