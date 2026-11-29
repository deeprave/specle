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

Spike activation requires a completely clean worktree, with no staged, unstaged or untracked files. A new investigation starts from the clean configured default branch; no baseline snapshot is stored. Other spec kinds have no new clean-worktree requirement. Before delivery, account for experimental changes separately from Specle records and ask the user whether to keep, stash or restore them. Do not stash or restore without user direction.

## Isolated spike work

Recommend a separate worktree to isolate spike experiments from existing tracked and untracked work. Before using the isolated route, check whether the spike definition is committed and merged into the project's configured delivery target. If it is not, explain the consequence and ask the user whether to continue. Choose the worktree before checking its selector, allowing another spec to remain selected in the original worktree. Do not automatically stash or move existing work, or assume uncommitted files are present in the new worktree. Branch-prefix guidance should remain flexible and explicitly include `spike`, `docs` and `release` as standard options. If no experimental changes are produced, record that clean outcome in `outcome.md`.

## Spike record delivery

Specle record-keeping changes, including the spike’s own artifacts and lifecycle records, are not experimental work. Preserve pre-existing changes to those records. Deliver spike records through the configured commit and completion workflows, including archival and the commit of archive and lifecycle updates.

## Pause, resume and handoff

A spike may be paused before its investigation is complete. Preserve partial findings, outcome content and open questions; resumption reads and incorporates those records. `commit` distinguishes a pause from final delivery; `complete` delivers the isolated paused progress records without archiving; `activate` resumes a paused spike. A `spiking` spike is already active and continues without another activation. A pause records status `paused`; resuming restores `spiking`. Keep the latest `paused_at` and `resumed_at` in `status.json`, and append start/stop entries to `spike_activity` on pause or final investigation completion, with optional context such as the WIP branch and specs created.

Keep experimental changes on a separate UUID-named `spike-wip/<spec-name>-<uuid>` branch when they are retained as commits. For handoff, commit and push that branch first where upstream sharing is requested, then record its branch, commit and remote in the spike record before `complete` commits and delivers the in-progress spec records, including any related new specs. The progress commit is not final delivery; avoid bringing experimental commits into the delivery branch unless explicitly authorised. A completed spike may retain a WIP branch, result in separately delivered specs, or both. Handoff should help contributors coordinate shared spike work without adding a locking system.

Spike estimates describe research effort and risks; only normal changes use the `defined` → `estimated` planning transition. Sidecars bypass estimate.

A paused spike resumes in a clean worktree by rebasing its recorded WIP branch onto the current configured delivery target, resolving any conflicts before continuing. A paused progress commit or push can be retried through `commit` without resuming the investigation or duplicating activity history. The `paused` status is restricted to spikes.

For a paused spike, `complete` delivers an isolated progress-record commit using the configured model: merge locally or push a PR and request auto-merge. It does not archive the spike or mark it complete. Resume only after the progress records reach the configured delivery target, so rebasing WIP onto that branch retains the latest paused record.

Use the configured default branch for local delivery without assuming an upstream or a branch named main. Create new spike and WIP branches with compact UUID suffixes; record actual names and reuse recorded delivery branches on retries. When resuming, rebase a new WIP branch onto the configured target and retain the old branch until the replacement and its recorded identity are safely available, then remove the superseded branch. WIP is optional when no experiments are retained. On final completion, remove a local spike branch with no commits of its own relative to its configured base. Exercise the resulting strategy in a disposable Git repository, including reference integrity, repeated pause/resume, conflict and failure recovery, and local and remote branch cleanup.

On resume, capture the exact delivery-target commit, create the replacement WIP branch from the recorded WIP, rebase and resolve conflicts before modifying tracked records. Synchronise authoritative records first, then record the replacement WIP identity and set `spiking`. At the next pause, create the isolated record-delivery branch from the captured target commit rather than the WIP tip. Local delivery must respect the worktree that owns the target branch.
